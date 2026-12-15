# Primary repository

Keep the user’s primary project. If unspecified, choose the repository holding the main deliverable, breaking ties by user mention order. Edit supporting tools or skills in their own worktrees without moving the conversation. Check before creating a worktree or editing. Repeat after a move or a change of primary project or workspace.

## Verify the workspace

Identify the intended checkout, branch and execution machine from the task and repository rules. Read the applicable instructions. On the thread’s machine, call `t3_worktree_status`. Resolve symlinks and verify that `git -C <projectWorkspaceRoot> rev-parse --show-toplevel` resolves to the intended project checkout. A subdirectory within that checkout qualifies. A parent folder containing the repository fails this check.

- **Attached** — Check that `worktreePath` is the intended worktree. For both paths run `git -C <path> rev-parse --path-format=absolute --git-common-dir --show-toplevel`. Require the same Git directory and the expected top level for each path
- **Unattached** — Edit directly only if allowed and the verified project checkout is the target. Otherwise follow the worktree rules below
- **Either** — Compare `git -C <target> branch --show-current` with the intended branch and any branch T3 reports. Stay here when all checks pass. A missing required path, failed Git check or branch mismatch needs resolution before edits

In every editing path, verify each target in Git, use an explicit working directory or `git -C`, name each repository in progress reports and link its PR.

## Keep this thread

For a matching project with no attached worktree, use `t3_worktree_handoff` for a **new worktree on a new branch** only when T3 placement is allowed and no pending work needs moving. For both handoff and launch, use the agreed `baseRef` or the remote default branch. Set `startFromOrigin: true` for a remote base and `false` for local or unpublished work, including a local default without a remote.

Call the handoff last. Put the goal, base, branch, remaining work and verification steps in `continuationPrompt`. Check `startedFromOrigin` in the result for a remote base. On resumption verify the workspace and base before editing. Inspect actual state after a failure before retrying.

For a local project switch or binding an existing worktree, there is no verified local move. `t3_thread_update` changes the title. Never repoint a shared project. Reserve `t3_thread_handoff` for an actual move to another machine. When only commands run remotely, verify Git there and explain the local visibility limit. Local T3 status cannot verify a remote checkout.

If T3 cannot match the workspace, stay in this thread by default without asking where to continue. Ask which repository to edit only if the target remains ambiguous. Prepare any required worktree under repository rules. Verify the target checkout and branch independently of T3 before editing, then use the explicit paths and reporting rules above.

## Continue in a new conversation

Only on explicit request, use `t3_thread_launch`. For a linked destination, resolve `environmentId` with `t3_environment_links` and pass it to project lookup, launch and thread readback. Page through `t3_project_list` to match `workspaceRoot` to the main checkout (first entry of `git worktree list --porcelain`) or the intended project subdirectory there. Pass a linked worktree separately in `worktreePath`. Resolve a missing or ambiguous match before launch. Pass its `projectId` and choose `workspaceStrategy`:

- `existing_worktree` with absolute `worktreePath` for an existing target. If T3 placement is disallowed or the branch already exists, prepare the required worktree first under repository rules
- `worktree` for a new branch when T3 placement is allowed, using the base rules above
- `root` only when direct edits are allowed and intended

The new conversation sees only its first message. Include the task, decisions, completion criteria, paths, branch and next step. Uncommitted edits stay in their original worktree. Bind that worktree when needed. Require workspace verification there before editing. Check the returned project ID and read the new thread to confirm launch. Share its verbatim `link` and leave edits there. This is a continuation, with no worker reporting or automatic settling.
