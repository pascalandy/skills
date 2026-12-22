# Run a worker

Use this procedure only for an authorized [call batch](../SKILL.md#choose-one-profile-per-call-batch). Group related calls into one call batch per distinct result.

## Launch

1. Resolve the selected profile with `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile <profile>`. Use only the first candidate. Verify its driver, model and effort against the resolved profile. Ignore extra candidates from older registries. Reuse verified settings within the task
2. Follow the harness's delegation rules. In T3, load `$t3-runtime` and check `orchestrator_capabilities` before the first `delegate_task`. Verify the enabled provider, driver, model and effort. Use a unique `clientRequestId`, pass the exact settings and record the handle. Outside T3, verify settings before sending operations
3. Give the worker the working directory, exact calls, order or parallel groups, extraction criteria and output limit. Require exit status, concise verbatim evidence with file and line or log anchors, and any missing or truncated results. Forbid further delegation, project edits and external writes

## Verify and recover

- Check the provider instance, driver, exact model and effort against harness metadata. On mismatch, cancel the active attempt and discard its result
- Verify consequential claims at the source. Request only missing evidence. Keep follow-ups needing local state with the same worker. Resolve reasoning errors yourself
- A timeout leaves the task running. For an uncertain launch, recover only a unique match. Check actual state before repeating a call. If still uncertain, report the blocked calls and continue independent work
- If lookup, launch or verification fails, report the failure. Run remaining safe calls yourself where permitted. If the user requires a particular worker, stop the affected calls and report the blocker
