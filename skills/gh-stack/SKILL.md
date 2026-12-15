---
name: "gh-stack"
id: "996819"
description: "Use for stacked or dependent PRs, splitting work into reviewable branches, any `gh stack` command, or when a stack is checked out."
kind: "dev"
---

# gh-stack

## Pick the shape

The active playbook decides what to stack and which heads must stay frozen. Read the project's merge rules.

- Keep inseparable changes in one PR. Give unrelated work separate PRs or stacks
- Use a plain stack (one PR per branch targeting the branch below) when the project pushes a head directly to trunk, unless its procedure unstacks first
- Otherwise use a native GitHub stack. Fall back to plain on exit 9 (stacks disabled)

Fetch first and branch from the remote trunk. A local trunk in another worktree can lag.
Before opening PRs check `gh auth status --active --hostname github.com`. If signed out, push only authorized branches with Git and report that PRs are pending authentication.

## Native stack

Check `gh stack --version`. Install with `gh extension install github/gh-stack` if missing.
Enable `rerere.enabled` locally before init and select `remote.pushDefault` when several remotes exist.
Use explicit targets to avoid interactive prompts. Consult `gh stack <command> --help` for flags.

1. Adopt the bottom branch with `gh stack init --base <trunk> <bottom>`. Commit each layer before `gh stack add <next>`
2. Verify trunk and branch order with `gh stack view --json`. Stop here for local work
3. Open with `gh stack submit --auto --open`. For existing PRs use `gh stack link --open --base <bottom-base> <PRs bottom to top>` to preserve the bottom target, then `gh stack checkout <stack-number>` for local tracking
4. After a fix on its owning layer, run `gh stack rebase --upstack`, adding `--no-trunk` if another worktree holds trunk. Verify ancestry before `gh stack push`
5. To sync, check `git worktree list`. If another worktree holds trunk, fetch and rebase from the top with `git rebase --update-refs <remote>/<trunk> <top>`, verify ancestry, then run `gh stack push`. Otherwise run `gh stack sync > /dev/null` and check stderr for `Sync aborted`. Verify the fetched trunk is an ancestor of the bottom

## Update and verify

- Before any rewrite, check push permissions. Native submit, sync, rebase and push can rewrite history. When force pushes need approval, preserve published history by committing on the owning layer, merging each updated branch into the next with `git merge --no-ff --no-edit <lower>` and pushing normally. For trunk updates start by merging the fetched trunk into the bottom
- For plain stacks open each PR against its predecessor, starting with trunk. After a new commit below, run `git rebase --update-refs <lower> <top>` from the top. For a rewritten lower branch add `--onto <lower>` and use its old tip as upstream. Push rewritten branches with `--force-with-lease` only when authorized
- Start each `--update-refs` rebase on the highest branch being rebased (the top for full updates, the ceiling for partial merges). Git skips branches held in other worktrees. Before pushing, require `git merge-base --is-ancestor <lower> <upper>` for each pair from the new base through that branch. Stop and report any stale layer
- After autosquash compare the old and new top trees with `git diff --exit-code <old-top> HEAD` to catch lost changes
- Even after exit 0, fetch and compare each local tip with its remote tip. Verify each PR's head, base and draft status. For two or more native PRs, require the exact bottom-to-top PR order from `gh api 'repos/{owner}/{repo}/stacks?pull_request=<bottom PR>' --jq '.[].pull_requests[].number'`. Repair mismatches and repeat before landing

## Land

Start at the lowest unmerged PR. Stop at the first layer outside the request or missing required checks or approval.
The last eligible PR is the ceiling. If none qualifies, stop. For A → B → C with only A and B cleared, land at most through B and leave C open.
Recheck eligibility after any head or base change. If the method would affect a frozen head or require changing a layer above the ceiling, stop and report the constraint.
Before merging through GitHub, if the bottom PR still targets a branch whose PR merged outside the stack, retarget it to trunk and verify the new base. For native stacks, follow [Recovery](#recovery) only if every layer is eligible. Otherwise stop before unstacking.

- **Native GitHub merge.** Use `gh stack merge <ceiling PR> --yes` with the project's explicit merge method. A stack number selects every layer. Drafts block the merge
- **Plain GitHub merge.** Apply the project's merge command bottom up. Between eligible PRs, retarget the next PR to trunk and fetch. If needed and permitted, rebase only the remaining eligible layers onto the fetched trunk using the merged branch's old tip as upstream. Verify and push before continuing
- **Direct push to trunk.** Native stacks require the ceiling to be the top layer. Otherwise stop before any change. For native stacks only, run `gh stack unstack <stack-number>` and stop unless the stacks API confirms removal. For both types, retarget eligible PRs to trunk, recheck their heads and gates, then apply the project's push procedure once to the ceiling branch

Verify every intended PR reports `MERGED`. For merges into a non-default branch, check issues named by closing keywords in their own repositories and report any still open with the PR.

## Recovery

- Native PRs reject individual merges and base edits. To change a base, unstack within scope, verify removal, retarget and relink with the explicit base. A partially merged stack may persist. Stop if removal fails
- On exit 3 from rebase, resolve and stage conflicts, then run `gh stack rebase --continue` or `--abort`. Sync already rolls back on conflict. Replay with rebase using the same trunk precautions
- On divergence, confirm which history to keep. To adopt GitHub's stack run `gh stack unstack --local` then check it out again. To rebuild from local branches, verify scope before unstacking, then init with all branches in order and submit again
- For other errors read stderr and the [CLI reference](https://github.github.com/gh-stack/reference/cli/). Repeat the affected verification after recovery
