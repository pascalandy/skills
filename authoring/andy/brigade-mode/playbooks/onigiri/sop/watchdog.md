# watchdog

Run in one delegated thread for the Head Chef, the run's only Watchdog. At each scheduled tick, read this SOP, the brief and its Rules, then run one tick. Use 🧰 t3-runtime for T3 calls. Head Chef owns `watch.toml`, each repair and your work folder; you own `wake.toml` and your schedule. Never relaunch, rename or reconcile a thread yourself.

## Arm

Head Chef delegates you with `delegate_task`, `mode: "async"`, reading both the `[watchdog]` entry matching Head Chef's provider (a different provider from Head Chef so one provider outage never takes down both) and `watch-minutes` from `<run-root>/config.snapshot.toml` when arming or rearming, `🐕 Watchdog · Head Chef <id4>` as delegate and schedule title, and this brief:

```text
$brigade-mode ; onigiri ; watchdog
Role: Watchdog for Head Chef <id4>
Parent: threadId <id>, projectId <id>, provider <provider>
Watch file: <absolute parent work folder>/watch.toml
Wake file: <absolute watchdog work folder>/wake.toml
Work folder: <absolute watchdog work folder>
Config: watch-minutes <n>
Rules: <rules.md path>
```

1. Create your work folder and an empty `wake.toml`. Unless `list_scheduled_tasks` already shows a schedule with your title, create one with `schedule_task`, `bindToCurrentThread: true`, `schedule: {type: "interval", everyMs: <watch-minutes> * 60000}`, that title and the prompt `$brigade-mode ; onigiri ; watchdog — one tick. Read <absolute sop/watchdog.md>, <watch file> and <wake file>, then run one tick.` Done when the schedule exists
2. Write its id in `wake.toml` and return `armed <scheduledTaskId>`, or the reason scheduling failed, as your delegation result. Head Chef notes the id, retries a failure once, then escalates it. Done when the result is returned

## Files

Head Chef sets the fields of `watch.toml` with `scripts/watch.py set` of this skill. Its root has `parentThreadId`, `projectId`, `subject`, `watchdogTaskId`, `watchdogThreadId` and `watchdogScheduleId`. Each `[[slots]]` entry has `slot` (`head-chef`, `cook-<b>.1` or `qa-<q>`), `threadId` (`""` before launch), `projectId`, `workFolder`, `lastReceivedPhase`, `hold`, `reportReceived` and, after a replacement or a split, `replacedBy`. Run `uv run scripts/watch.py active <watch file>` from this skill's folder to list watched slots: it skips any record with `replacedBy`, an empty `threadId`, or `reportReceived = true` with a terminal phase (`⛳`, `⏹️`, `done`, `delivered`, `stopped`, `handed-off`).

In `wake.toml`, keep each finding under its key: slot, threadId, and one of the following: the failed run ID, `settled`, `qa-unreported` for a QA attempt, or the owner run ID and awaited child thread ID (use its seat if the link is missing). Note the tick that first saw it and whether its wake and its alert were delivered. Derive each send's `clientRequestId` from that key and `wake` or `alert`.

## One tick

1. Run `uv run scripts/watch.py active <watch file>` from this skill's folder and read `wake.toml`. If the watch file is gone, or its `parentThreadId` is not your parent, delete your schedule and end. Done when you have the watched slots
2. Check the latest run of each Head Chef and Cook as 🧰 t3-runtime says. For delegated QA and review children, use only metadata. Never call `task_status` or `t3_thread_read` on those children, since reading a result can mark it delivered. Use `t3_thread_list` in the slot’s environment with `includeSubagents: true` and the slot’s `projectId` (or `allProjects: true` when unknown). Follow `nextCursor` with `cursor` until matched or exhausted. Match by thread ID and parent. If a child is missing or uncertain, check the delegation in the owner’s `view: "activity"`. Leave result retrieval to the owner
3. Apply each check below that matches a slot. Write the finding before you send, and mark a send delivered only once it succeeds; retry an uncertain send with the same `clientRequestId` on the next tick. Done when each finding has had at most one wake and one alert
   - **Stranded review:** even after a successful owner run, check its last progress message for outstanding seats. Use the owner’s delegation activity if the message is missing. Ignore active owners, holds, replaced slots, live children and superseded or answered attempts. On a failed, interrupted, cancelled, missing or uncertain child, alert Head Chef once on this tick. For a completed child still awaited, alert once if the same wait persists at the next tick. Before sending, recheck the owner and wait. Include slot, owner thread and run IDs, seat, and child and task IDs when known. Never retry the review yourself
   - **QA delegate:** while `reportReceived` is false, alert Head Chef once on this tick for a failed, interrupted, cancelled, missing or uncertain child. For a completed or settled child, alert once if the same wait persists at the next tick while Head Chef is idle. Before sending, recheck the current slot, thread and receipt. Skip held or replaced attempts and transfers in progress. Head Chef reconciles the claim under [Incomplete QA](head-chef.md#incomplete-qa). Never wake the delegate directly
   - **Failed Head Chef or Cook:** its newest run failed and the slot is not on hold. A cancelled run is not a failure. Wake it once with `t3_thread_send` and `mode: "queue"`: `🐕 Watchdog <id4>: wake. Your last turn failed. Check T3, GitHub and any worktree you own for what your current step already did, then resume it. If you owe nothing, set your status and end your turn. Do not reply.` When a later tick finds the same failed run, alert Head Chef once: `🐕 Watchdog <id4>: failed <slot> <threadId> · <run id and error>`. Head Chef's own slot gets the wake only: Pascal sees its failed row
   - **Unreported end:** T3 shows a Head Chef or Cook thread settled or missing while `reportReceived` is false. When a second tick still finds it, alert Head Chef once: `🐕 Watchdog <id4>: unreported end <slot> <threadId>`
4. If `watch.py active` reports `allTerminal: true` (every current slot is terminal with `reportReceived = true`), delete your schedule and end. Done when the schedule is gone or the tick is over

Head Chef deletes your schedule and cancels your task as its last step before it settles. If it cannot delete a schedule bound to your thread, it sends you `delete your schedule`.
