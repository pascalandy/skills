# Sign off, merge, and land a stack

Use this guide when a PR branch is ready for its required `signoff` commit status or ready to merge into `main`. For ruleset internals and check routing, see [Checks reference](../references/checks.md).

## Sign off a PR

Each machine needs the GitHub CLI extension once: `gh extension install basecamp/gh-signoff`.

1. Push the branch to `origin`
2. Run `just signoff` (or `just signoff --dry-run` to preview without running checks)

`just signoff` tests the exact pushed commit in a temporary worktree and posts a green `signoff` status on that SHA. Each new push requires a new signoff. Run `gh signoff status` to inspect a commit's current status.

| Refusal or situation | Action |
|---|---|
| HEAD is not on GitHub | Run the `git push` named in the error, then rerun `just signoff` |
| GitHub has newer commits | Run the `git pull` named in the error, then rerun `just signoff` |
| Uncommitted or untracked files | Commit and push them, or remove them, then rerun `just signoff` |
| A check failed | Fix the cause, commit, push, and rerun `just signoff` |
| Remote branch moved during checks | Rerun `just signoff` |
| Stacked PRs | Follow [Land a stack](#land-a-stack) |

## Merge a single PR

Once the pushed head carries a green `signoff`, squash-merge that exact head SHA with the required `<PR title> (#<N>)` commit subject:

```sh
gh pr merge <N> --squash --match-head-commit <head-sha> --subject "<PR title> (#<N>)"
```

On machines with `~/.config/skills/local.just`, a local `merge` recipe may combine signoff, merge, and deploy. Never bypass the gate with `gh pr merge --admin`.

## Land a stack

GitHub refuses `gh pr merge` on PRs that belong to a stack. Follow the stateful procedure in [land-stack.yml](../cookbooks/land-stack.yml) (validated against [cookbook.schema.json](../cookbooks/cookbook.schema.json)), which defines per-layer signoff, conditional cross-OS proof, `gh stack merge`, and single-retry recovery when `main` advances.
