# Run a worker

Consult this reference only for routine PR merges, provider or candidate fallbacks, launch or verification failures, worker reuse, non-T3 harnesses, or reasoning escalation. Common routing, T3 cold-start setup, brief rules and targeted verification live in [Tool call delegation](../SKILL.md).

Group related calls into one call batch per distinct result. Reuse verified setup for later call batches.

## Routine PR merge

Once authorized and merge-ready, delegate execution through the mechanical profile (`tool-call-delegation`) unless the caller specifies otherwise or the workflow reserves the merge or external writes for a role.

In the brief, specify the PR, approved base and head SHA, and repository procedure (`$fleet` for synced repositories). Require the worker to pin the head SHA, stop on mismatches, conflicts or failed checks, run merge and deployment commands bare, and return the merge commit and each deployment outcome. Keep any PR watch and verify the merge commit and required deployments yourself.

## Candidates and fallbacks

- Read candidates in order from `delegation-bundle` (or `delegation-profile <profile>`). Use each candidate's driver, model and effort together
- Honor the caller's model, effort, driver and provider choices. If an explicit choice is unavailable, report it and use only an authorized fallback
- In T3, check `orchestrator_capabilities` for an enabled child provider, driver, model and supported effort. Search by exact ID if a filtered catalog omits the model, and re-call `orchestrator_capabilities` only after an error (such as an unavailable provider or failed launch) or a user-named provider change
- Outside T3, verify settings before sending operations to a new or recovered worker

## Launch failures, mismatches and reuse

1. Launch a fresh worker per ready call batch within caller and harness limits. Start independent call batches asynchronously before waiting. Assign each attempt a unique ID, request its acknowledgement and record the worker handle
2. In T3, prefer `mode: "async"`. If a caller explicitly uses `mode: "wait"` and it times out, remember: a timeout leaves the task running. Check state before retrying or launching a replacement
3. Check the provider instance, driver, exact model and effort against harness metadata. In T3, get the driver from capabilities. On mismatch, failed verification or refusal, cancel the active attempt and discard its result. Apply [Retries](../SKILL.md#retries) to any operation that may have run
4. For an uncertain launch, recover only a unique match. If still uncertain, reserve the slot, report the blocked call batch and dependents, and continue independent work. For an unavailable provider, failed launch, settings mismatch or refusal, try the next eligible candidate in the original profile only for work confirmed safe to run
5. If candidates run out, report each failure. Run remaining safe calls yourself unless an explicit delegation or model choice, workflow restriction or uncertain launch prevents it. Keep follow-ups needing local state with the same worker. Close it when required and reuse the slot once released

## Escalate a reasoning error

A failing test or denied operation is evidence for the lead. If a worker misreads the evidence, give one targeted correction. If the error persists, read `delegation-profile tool-call-delegation-escalation` with the same resolver (or read it from the cached `delegation-bundle` output). Escalate only the unresolved question and evidence. Keep caller restrictions and never replay writes.

Find the verified driver, model and effort in the sequence and advance one eligible entry at a time. For a verified technical fallback outside the sequence, try only the final entry once if permitted and available. Stop when verified, when no eligible step remains or when another handoff costs more than finishing directly. Resolve or report any remaining gap yourself.
