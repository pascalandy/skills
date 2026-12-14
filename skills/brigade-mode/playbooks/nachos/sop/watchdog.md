# watchdog

Run in one delegated thread for the Head Chef, the run's only Watchdog. At each scheduled tick, read this SOP, the brief and its Rules, then run one tick. Use 🧰 t3-runtime for T3 calls. Head Chef owns `watch.toml`, each repair and your work folder; you own `wake.toml` and your schedule. Never relaunch, rename or reconcile a thread yourself.

## Arm

Head Chef delegates you with `delegate_task`, `mode: "async"`, the `[watchdog]` model of its own provider, `🐕 Watchdog · Head Chef <id4>` as delegate and schedule title, and this brief:

```text
$brigade-mode ; nachos ; watchdog
Role: Watchdog for Head Chef <id4>
Parent: threadId <id>, projectId <id>, provider <provider>
Watch file: <absolute run state directory>/watch.toml
Wake file: <absolute run state directory>/wake.toml
Work folder: <absolute watchdog work folder>
Config: watch-minutes <n>
Rules: <rules.md path>
```

1. Create your work folder. Create `wake.toml` only if absent. On recovery, keep its findings and sent flags. Unless `list_scheduled_tasks` already shows a schedule with your title, create one with `schedule_task`, `bindToCurrentThread: true`, `schedule: {type: "interval", everyMs: <watch-minutes> * 60000}`, that title and the prompt `$brigade-mode ; nachos ; watchdog — one tick. Read <absolute sop/watchdog.md>, <watch file> and <wake file>, then run one tick.` Done when the schedule exists
2. Write its id in `wake.toml` and return `armed <scheduledTaskId>`, or the reason scheduling failed, as your delegation result. Head Chef records the id, retries a failure once, then escalates it. Done when the result is returned

## Files

Head Chef updates `watch.toml` with `scripts/watch.py` of this skill. Its root has `parentThreadId`, `projectId`, `subject`, `watchdogTaskId`, `watchdogThreadId` and `watchdogScheduleId`. Each `[[slots]]` record has `slot` (`head-chef` or `cook-<b>.1`), `threadId` (`""` before launch), `projectId`, `workFolder`, `lastReceivedPhase`, `hold`, `reportReceived` and, after a replacement or a split, `replacedBy`. Always watch a pending hand-off, even when the old thread is settled or final. A current record with `handoffAttempt` is pending. So is a legacy `replacedBy = "pending"` without a successor. Otherwise watch only records with a threadId and no `replacedBy`, unless the phase is ⛳ or ⏹️ with `reportReceived = true`.

In `wake.toml`, keep each finding under its key: slot, threadId, and the failed run id, `settled`, or the hand-off key. Record the tick that first saw it and whether its wake and its alert were delivered. Derive each send's `clientRequestId` from that key and `wake` or `alert`.

## One tick

1. Read both files. If the watch file is gone, or its `parentThreadId` is not your parent, delete your schedule and end. Done when you have the watched slots
2. For each pending hand-off, record the finding under `handoffAttempt` or `pending` for a legacy record. Alert Head Chef once under step 3 with `🐕 Watchdog <id4>: pending hand-off <slot> <threadId> <key>`. Skip all thread checks and wakes for that slot. For every other watched slot, read its newest run, and its exact thread when the list omits it, as 🧰 t3-runtime says. Done when each watched slot has a pending hand-off or a T3 state
3. Apply each check below that matches a slot. Write the finding before you send, and mark a send delivered only once it succeeds; retry an uncertain send with the same `clientRequestId` on the next tick. Done when each finding has had at most one wake and one alert
   - **Failed:** its newest run failed; a cancelled run is not a failure. Wake it once with `t3_thread_send` and `mode: "queue"`: `🐕 Watchdog <id4>: wake. Your last turn failed. Check T3, GitHub and any worktree you own for what your current step already did, then resume it. If you owe nothing, set your status and end your turn. Do not reply.` When a later tick finds the same failed run, alert Head Chef once: `🐕 Watchdog <id4>: failed <slot> <threadId> · <run id and error>`. Head Chef's own slot gets the wake only: Pascal sees its failed row
   - **Unreported end:** T3 shows the thread settled or missing while `reportReceived` is false. When a second tick still finds it, alert Head Chef once: `🐕 Watchdog <id4>: unreported end <slot> <threadId>`
4. If no hand-off is pending and every current slot is ⛳ or ⏹️ with `reportReceived = true`, delete your schedule and end. Done when the schedule is gone or the tick is over

Head Chef deletes your schedule and cancels your task as its last step before it settles. If it cannot delete a schedule bound to your thread, it sends you `delete your schedule`.
