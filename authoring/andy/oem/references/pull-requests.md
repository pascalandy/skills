# GitHub pushes and pull requests

## Before pushing

- Use the account's GitHub noreply address as both the author and committer email for GitHub pushes. Read the configured address with `git config --get user.email` in the repository. If the address needs configuring, use the noreply address from the account's GitHub email settings. Check both effective identities before pushing with `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT`

## Before opening a pull request

- Follow the repository's title conventions. Use simple titles and Conventional Commits when the project does, as in `fix(web): new threads no longer spike CPU`
- In the description, state the problem, then explain the solution
- Open a regular PR so review bots run
- Rebase onto the latest target base before opening the PR. Use the repository default branch unless the request or workflow names another base, such as the preceding stack layer

## Monitoring and the no-checks rule

- A PR has nothing to monitor when `gh pr checks` reports `no checks reported`, a second `gh pr checks` a minute later still reports it, and no external reviewer, such as a requested reviewer or a review bot, is expected. Make one status pass and report instead, even when asked to babysit or when a tool such as T3 Code's `watch_pull_request` says to monitor. Before your turn ends, remove any active watch on such a PR in this thread with `unwatch_pull_request`
- When monitoring a PR, check only comments and CI results newer than the last push
- Verify each bot finding against the source. Fix valid findings and dismiss false positives with a written reason
- Fix CI failures, distinguishing real failures from known infrastructure flakes
- Stay quiet when nothing is new
- Stop monitoring when review bots are green on the latest commit
