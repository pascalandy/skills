# Primary repository

Keep the conversation with the project the user is changing. Edit supporting tools or skills in their own worktrees without moving the conversation. Check before creating a worktree or editing. Repeat after a move or a change of primary project or workspace.

## Verify the workspace

Identify the intended checkout, branch and execution machine from the task and repository rules. Read the applicable instructions. On the thread’s machine, call `t3_worktree_status`. Resolve symlinks and compare `projectWorkspaceRoot` to the intended checkout. A parent folder containing the repository fails this check.

- **Attached** — Check that `worktreePath` is the intended worktree. For both paths run `git -C <path> rev-parse --path-format=absolute --git-common-dir --show-toplevel`. Require the same Git directory and the expected top level for each path
- **Unattached** — Use the project root only if direct edits are allowed and `git -C <root> rev-parse --show-toplevel` confirms that root. Otherwise follow the worktree rules below
- **Either** — Compare `git -C <target> branch --show-current` with the intended branch and any branch T3 reports. Stay here when all checks pass. A missing required path, failed Git check or branch mismatch needs resolution before edits

In every editing path, verify each target in Git, use an explicit working directory or `git -C`, name each repository in progress reports and link its PR.

## Keep this thread

For a matching project with no attached worktree, use `t3_worktree_handoff` for a **new worktree on a new branch** only when T3 placement is allowed and no pending work needs moving. For both handoff and launch, use the agreed `baseRef` or the remote default branch. Set `startFromOrigin: true` for a remote base and `false` for local or unpublished work, including a local default without a remote.

Call the handoff last. Put the goal, base, branch, remaining work and verification steps in `continuationPrompt`. Check `startedFromOrigin` in the result for a remote base. On resumption verify the workspace and base before editing. Inspect actual state after a failure before retrying.

For a local project switch or binding an existing worktree, the current thread tools offer no such move. `t3_thread_update` changes the title. Never repoint a shared project. Reserve `t3_thread_handoff` for an actual move to another machine. When only commands run remotely, verify Git there and explain the local visibility limit. Local T3 status cannot verify a remote checkout.

If the workspace cannot be matched, pause before edits. Name both locations and offer a new conversation or explicit paths here with limited Git visibility. Ask once. If the user stays, prepare any required worktree under repository rules and apply the Git and reporting checks above.

## Continue in a new conversation

Only on explicit request, use `t3_thread_launch`. For a linked destination, resolve `environmentId` with `t3_environment_links` and pass it to both project lookup and launch. Page through `t3_project_list` to match the exact checkout path. Resolve a missing or ambiguous match before launch. Pass its `projectId` and choose `workspaceStrategy`:

- `existing_worktree` with absolute `worktreePath` for an existing target. If T3 placement is disallowed or the branch already exists, prepare the required worktree first under repository rules
- `worktree` for a new branch when T3 placement is allowed, using the base rules above
- `root` only when direct edits are allowed and intended

The new conversation sees only its first message. Include the task, decisions, completion criteria, paths, branch and next step. Uncommitted edits stay in their original worktree. Bind that worktree when needed. Require workspace verification there before editing. Check the returned project ID and read the new thread to confirm launch. Share its verbatim `link` and leave edits there. This is a continuation, with no worker reporting or automatic settling.
