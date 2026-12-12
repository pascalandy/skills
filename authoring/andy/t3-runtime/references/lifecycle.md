# Thread lifecycle

## Launch a thread

Use `t3_thread_launch` or `create_threads`. A top-level thread has no parent lineage and sees only its first message. Include the task, completion criteria, the coordinator's `threadId`, how to report with `t3_thread_send`, and instructions to load `$t3-runtime` and settle itself when done. Keep every returned `threadId` for the final check.

## Wait for a report

Arrange a message to resume work before ending a turn. A first-run notification is best effort. A linked PR alone cannot keep a thread active, and settling can end background jobs.

`t3_thread_send` cannot reach a thread with broader permissions than the sender's. If the coordinator's permissions widen, read the worker's report with `t3_thread_read`. Reconcile the work before launching a replacement.

## Done and settled

1. Finish owed reviews, fixes, replies and reports. Release or transfer schedules and finish any required watches. Settling ends watches and clears the pin. A message reactivates a settled thread
2. Before reporting completion, check each launched thread in its project with `t3_thread_list`. For missing or failed threads, follow [Messages and run status](messages.md). If a finished thread did not settle itself, confirm its turn ended with `t3_thread_wait` before settling it. Account for each thread as settled or name what it still owes
3. Once your own work is complete, settle yourself with `t3_thread_organize` and `action: "settle"`. Confirm `settlesWhenTurnEnds: true`
