# cook-closing

Apply [Statuses, Messages and Decisions](../onigiri.md#statuses) at phase entry and turn end. Keep frozen heads and stack diff per approval.

## Merge gate and merge

On the closing stack Epic Check alone merges. Before each merge, including after a hold or restack, require [Proof](cook-run.md#proof) on the frozen candidate. A new head returns to Fix and Proof. Missing evidence holds the merge. No decision substitutes for required results.

On an unchanged base require matching trees. If trunk advanced, apply the Checks gate. Only for a permitted disjoint advance may the same heads proceed, with an identical delta, unchanged tested inputs and a verified predicted integration tree. Hold on uncertainty. Give Head Chef the tested base, expected tree and actual landed revisions in `Cards merged`. Compare with the actual integration, never a later trunk. Reconcile any partial merge before retrying and leave landed layers intact.

1. Freeze stack: no commit, checkout, restack or push until merge, a restack step 3 needs, or Fix. When required for this stack, run any signoff assigned to merge on each frozen head, or once on the top head under the stack rule of the [Checks gate](../onigiri.md#merge-gates), without merging, under the gate lock in Shared rules (skipping on a `Closing: intermediate` stack exempted by the repository's `AGENTS.md` unless GitHub branch protection requires a status check). Read required GitHub statuses under Checks gate. Try to resolve failing or absent status via [Fix](cook-run.md#fix); carry remaining uncertainty under Decisions. Done when checks support a merge judgment or remaining doubt is noted
2. Apply [Merge gates](../onigiri.md#merge-gates) and [Approval](../onigiri.md#approval) to frozen heads. Note gate results and any kept approval's comparison evidence in Detail. When every gate's purpose is met and no hard stop is open, show 🔀 and send `🔀 Batch merging` with Report. Otherwise send `🍽️ Batch ready`, show 🍽️ and wait for Head Chef's decision under Decisions. A decision for another freeze is stale: note it and keep waiting. On `🔀 Merge`, note decision and frozen heads in Detail, then send `🔀 Batch merging` before step 3. `⏳ Rework` → Fix; `🍽️ Hold` keeps batch ready; `⏹️ Drop` → Closing. Done when merge notice is received, a decision is pending with Head Chef, or Pascal's cut is noted
3. Merge stack:
   - Show 🔀. Check your worktree is clean and pushed, and GitHub holds approved heads
   - After restack, when required for this stack, run any signoff assigned to merge on each new head, or on the new top head under the same stack rule (skipping on an exempted `Closing: intermediate` stack unless branch protection requires a status check), then apply [Approval](../onigiri.md#approval)
   - Right before the merge command, also after a Hold or a rerun, fetch trunk and apply the trunk rule of the [Checks gate](../onigiri.md#merge-gates). After a rebase, send `Readiness withdrawn` for the announced freeze and refresh required reviews and Proof on the new heads before step 2
   - Use project's merge procedure from your worktree. Single PR, even in a one-layer stack: use its merge command. If that command refuses a PR in a GitHub stack, follow 🧰 gh-stack Land. Stack of two or more PRs: follow 🧰 gh-stack Land through its Done, even when project's procedure covers only a single PR. Under the stack rule of the Checks gate, land without moving a head: a native stack with `gh stack merge` and the merge-commit method; a plain stack bottom to top, retargeting each next PR to trunk and merging it at its frozen head, without Land's rebase and push. When project's merge command already deployed, use that result. Otherwise run its required deploy once, from the checkout its procedure specifies
   - Run each merge or deploy command bare, no pipe or redirect, so its permission rule matches. Read each command's whole output: exit 0 can hide a failed deploy
   - Classify deploy from output of the command that ran it. Gates below and step 4 use this one result:
     - `complete`: reached every machine
     - `not_required`: project requires no deploy for this merge
     - `external_gap`: missed only machines no thread of the run uses, counting slots not launched yet, for a cause the run cannot repair, e.g. their credentials, and repository's procedure does not require every machine for this stack, e.g. before it removes an old reader. Note each missed machine, its cause and fix command
     - `blocked`: any other miss

   - Each time GitHub shows PRs of the stack newly `MERGED`, including those that landed before a failed merge, send Head Chef `Cards merged` with those PRs, before the deploy

   Done when GitHub shows `MERGED` for every PR of approved stack and its deploy is `complete`, `not_required` or `external_gap`
4. On failed merge or `blocked` deploy, note landed PRs and fix cause via [Fix](cook-run.md#fix). Continue for `external_gap`. Report partial outcome to Head Chef. Resume at step 1 after Proof. When a merge fails twice for same cause, show ⏸️ and send its history to Head Chef as a fault. Done when stack merged or Head Chef has an unresolved blocker
5. After merge, send Head Chef `Batch merged` with deploy results, naming each `external_gap` machine with its cause and fix command. For `Release: yes`, follow remaining repository release procedure from `main`; report a failure before closing. Done when all merge and release outcomes are noted

If Pascal says Stop, follow [cook-run Stop](cook-run.md#stop). While frozen, a watch finding enters Fix, which withdraws readiness. Passing checks keep readiness.

## Closing

Batch without PRs: begin here.

1. Show 🧹. Confirm all in-batch cards are merged or explicitly stopped and report the outcome to Head Chef, who logs task state in the plan journal. Done when every card has a reported outcome
2. Record any objective run friction not yet logged (skill script error, repeated `Full`, redundant review round, lock wait over 2 minutes, dead skill reference) as one factual line in `<run-root>/frictions/<slot>.md`; Head Chef owns centralized retro issue filing at Close. Done when any new friction is recorded or none occurred
3. Remove remaining watches with `unwatch_pull_request`. Unless project's procedure keeps head branches, delete each merged PR's GitHub head branch that the run created with `git push --no-verify --force-with-lease=refs/heads/<branch>:<merged head SHA> origin :refs/heads/<branch>`; keep and report one the run did not create, such as the branch of a PR the batch took over. Check GitHub: absent branch is done; keep and report a branch whose tip moved. Then remove your work folder under [Work folders](../onigiri.md#work-folders). Done when no watch remains, each branch is absent or reported kept, and your folder is removed or reported kept
4. To compute ⛳ or ⏹️, apply Cook rules in [Statuses](../onigiri.md#statuses). Post your final Detail in your thread, then send `⛳ Batch delivered` or `⏹️ Batch stopped` with Report and set title to final status. Then settle with 🧰 t3-runtime; Head Chef retains and removes worktrees under [Coordinate step 4](head-chef.md#coordinate). Done when the final send succeeds and your settle returns `settlesWhenTurnEnds: true`
