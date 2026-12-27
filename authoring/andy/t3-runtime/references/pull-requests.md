# Pull requests

Pascal’s standing request: when a T3 `pull_request_*` or `ci_*` tool is missing, fails or cannot select the repository, use `gh` for the same step without asking. This is the user request T3 requires before using a forge CLI. Verify the repository first and pass it with `--repo`. It changes the tool, not the authority: opening, merging or commenting still needs its usual approval.

Link PRs with `link_pull_request` or `link_pull_requests` as T3 directs. Before watching, apply the No-checks rule in `$babysit-pr`.

One top-level thread owns each watch. Use the thread the route names, otherwise the thread responsible for the merge. If a delegate executes the merge, its parent keeps the watch.

Comments from the account T3 uses to read the host do not wake the tracking thread. When posting through that account, also report to the tracking thread. A watch stops after ten consecutive wakes caused only by comments.
