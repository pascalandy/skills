# Run a worker

Handle setup and worker communication yourself. Group related calls into one call batch per distinct result. Reuse verified setup for later call batches.

## Select a worker

- Use the mechanical profile `tool-call-delegation` for exact calls or fixed rules, such as extracting every failed test name. Use `tool-call-delegation-judgment` when the worker must decide what matters, such as grouping failures by likely cause, or when unsure
- Check `uv --version` ([install uv](https://docs.astral.sh/uv/getting-started/installation/)). Read candidates in order with `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile <profile>`. Use each candidate's driver, model and effort together. Use `resolve <alias>` only for an explicit alias. Report lookup failures before launching
- Honor the caller's model, effort, driver and provider choices. If an explicit choice is unavailable, report it and use only an authorized fallback
- In T3, load `$t3-runtime`. Check `orchestrator_capabilities` for an enabled child provider, driver, model and supported effort. Search by exact ID if the short catalog omits the model

## Brief the worker

Include only the context for this call batch. Give each operation an ID, exact tool, arguments or derivation rule, and required evidence. For commands include the machine and absolute working directory. Mark parallel calls and order the rest. Split at decisions you need to make. Request long outputs as authorized artifacts or identified chunks.

For a merge, specify the PR, approved base and head SHA, and repository procedure (`$fleet` for synced repositories). Require the worker to pin the head SHA, stop on mismatches, conflicts or failed checks, run merge and deployment commands bare, and return the merge commit and each deployment outcome.

Include these rules in the brief.

- Run the calls yourself, concurrently where marked. Leave project edits and worktree management to the lead. Only an assigned merge procedure may change the worktree
- Follow commands to completion. When a long command permits redirection, capture both streams and status with `<command> >file 2>&1; echo "exit=$?" >>file` and read the file
- Return each ID, exit code or status, and requested evidence. Quote requested excerpts and relevant errors verbatim. Flag missing or truncated output
- Use only assigned choices and exact fallbacks whose triggers occurred. Continue independent work and report blockers only to the lead in your final reply. Send no messages to other threads or agents

## Launch and verify

1. Launch a fresh worker per ready call batch within caller and harness limits. Start independent call batches asynchronously before waiting. Assign each attempt a unique ID, request its acknowledgement and record the worker handle
2. In T3, include the brief and operations at launch. Verify settings before using the result. For the final read-only call batch, use `delegate_task` with `mode: "wait"` and `timeoutMs: 45000`. A timeout leaves the task running. Elsewhere, verify settings before sending operations to a new or recovered worker
3. Check the provider instance, driver, exact model and effort against harness metadata. In T3, get the driver from capabilities. On mismatch, failed verification or refusal, cancel the active attempt and discard its result. Apply [Retries](../SKILL.md#retries) to any operation that may have run
4. For an uncertain launch, recover only a unique match. If still uncertain, reserve the slot, report the blocked call batch and dependents, and continue independent work. For an unavailable provider, failed launch, settings mismatch or refusal, try the next eligible candidate in the original profile only for work confirmed safe to run
5. If candidates run out, report each failure. Run remaining safe calls yourself unless an explicit delegation or model choice, workflow restriction or uncertain launch prevents it. Keep follow-ups needing local state with the same worker. Close it when required and reuse the slot once released

## Escalate a reasoning error

A failing test or denied operation is evidence for the lead. If a worker misreads the evidence, give one targeted correction. If the error persists, read `delegation-profile tool-call-delegation-escalation` with the same resolver. Escalate only the unresolved question and evidence. Keep caller restrictions and never replay writes.

Find the verified driver, model and effort in the sequence and advance one eligible entry at a time. For a verified technical fallback outside the sequence, try only the final entry once if permitted and available. Stop when verified, when no eligible step remains or when another handoff costs more than finishing directly. Resolve or report any remaining gap yourself.
