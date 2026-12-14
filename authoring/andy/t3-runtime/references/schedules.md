# Schedules

## Recurring work

For new and existing recurring agent jobs, including procedures still stored in T3, use `t3-jobs` before creating or changing the task. Temporary schedules for an active thread follow the rules below.

The thread responsible for the objective owns the schedule. Record its ID and stopping condition. Pause it when the objective pauses. Before settling, delete it or record which thread takes it over.

A delegate can bind a schedule to itself with `bindToCurrentThread: true`. Its ticks run there. Send the parent an explicit message when it needs to act.

## One-time work

Schedule only when the work must start at a set time. Use `type: "once"` with `runAt` when available. Verify that `nextRunAt` in UTC matches the requested instant. On mismatch, delete the schedule, confirm removal with `list_scheduled_tasks` and report the failure.

If the tool only supports recurring schedules, use `fixed_time` on the requested weekday with the same time check. In the scheduled prompt, require the run to delete this recurring schedule first and confirm removal with `list_scheduled_tasks`. Stop before doing the work if removal fails or cannot be confirmed.
