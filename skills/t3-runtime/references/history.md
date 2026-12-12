# History

For all threads in a time window, page through `t3_thread_list`. Search can miss threads. For all worktrees, use `git worktree list`. `t3_worktree_status` covers only the calling thread.

For a recent message, start with `t3_thread_read`, `view: "messages"` and a small `maxCharsPerItem`. Follow the tool's paging contract. With newest-first results, pass `earlierPosition` as `beforePosition` until you find the message or reach the start. Read a clipped message by `itemId` and `nextTextOffset`. For `send_to_user` posts use `view: "activity"`.

## Forward-only readers

If the reader starts at the oldest item and supports only `afterPosition`, work backward in windows of `k` timeline items. Start with `end = itemCount` from the list or read result.

1. Set `start = max(0, end - k)`. Read with `limit: k` and `afterPosition: start - 1`, omitting `afterPosition` when `start` is zero
2. Inspect positions below `end`. Positions include activity while the message limit counts only messages, so a page can repeat later messages
3. Stop at the match or at `start = 0`. Otherwise set `end = start` and repeat
