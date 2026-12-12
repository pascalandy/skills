# Messages and run status

## Send a message

Send with `t3_thread_send` and `mode: "auto"`. Reuse the same `clientRequestId` for retries of that send. Check the receiver's reply for action on the message.

- `steered` means the running turn received it. If the turn ends without acting, queue it with `mode: "queue"` and a new `clientRequestId`
- `queued` means delivery is pending. Find the message with `t3_queue`, the receiver's `threadId` and `action: "list"`. Once steerable, use `action: "promote_to_steer"` with the message's `queuedRunId` and the active `targetRunId`

## Check a thread

- If `t3_thread_list` omits a thread, read its exact `threadId` with `t3_thread_read` to distinguish settled, archived and missing threads
- To check for a failed turn, inspect `recentRuns[0]` with `limit: 1, runLimit: 1`. The list can show a different status. For a `send_to_user` report, select `view: "activity"`
- When a run fails on a usage or rate limit, send a `mode: "queue"` message immediately so it resumes once the limit resets. For another provider error, retry once in neutral words with `mode: "queue"` and a new `clientRequestId`. Record both run IDs. Report a second failure to the coordinator
