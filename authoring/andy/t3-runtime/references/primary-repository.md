# Primary repository

Keep the conversation with the project the user is changing. If the task also changes a supporting tool or skill, use its own worktree and keep the original project primary. Recheck only when the primary project or workspace changes, or after a move.

## Check before editing

1. Identify the primary checkout and intended worktree from the task and repository instructions. Resolve paths on the machine doing the work. Read the applicable instructions before editing
2. Call `t3_worktree_status`. Compare `projectWorkspaceRoot` with the primary checkout and `worktreePath` with the intended worktree, resolving symlinks. If either path is missing or outside Git, resolve the mismatch below. Check `git -C <path> rev-parse --path-format=absolute --git-common-dir --show-toplevel` in both. The common Git directory must match and each top level must be the expected directory. Compare the intended branch and the branch reported by T3 with `git -C <worktree> branch --show-current`. A matching branch name or `attached: true` alone proves nothing
3. If the project, worktree and branch match, stay here. Use an explicit working directory or `git -C` for each repository. Name the repository when reporting changes and link each PR so secondary work stays visible

## Resolve a mismatch

- If the project matches, the thread is unattached and the task needs a new worktree, use `t3_worktree_handoff` only if its placement meets the repository rules and no pending work needs moving. Use the agreed base, otherwise the remote default branch with `startFromOrigin: true` when available. Call it last. Include the goal, base, branch, remaining work and the checks above in `continuationPrompt`. Verify the result before editing. Do not retry a failed move blindly
- For a different project, an existing worktree or a failed check, use a supported same-thread move only if it covers the required change and preserves pending work. Changing shell directories or setting a worktree path alone does not establish project identity. Never change a shared project root to move one conversation
- If you cannot verify the move, pause before editing. Name the current and intended locations and offer to continue in a new thread or stay here with explicit paths and limited Git visibility. Ask once. If the user stays, verify the target worktree in Git and keep the original thread
- Only on an explicit request for a new thread, follow [Thread lifecycle](lifecycle.md). Find the project by exact checkout path in `t3_project_list`, paging as needed. If missing or ambiguous, resolve it before launch. Pass its `projectId` and `workspaceStrategy` to `t3_thread_launch`. For a prepared worktree use `type: "existing_worktree"` and its absolute `worktreePath`. Otherwise use `type: "worktree"` with the agreed base and placement if allowed. Include decisions, paths, pending edits and the next step in the first message. Require the new thread to verify and report its actual workspace before editing. Confirm the returned project ID, share the thread link and leave edits to that thread
