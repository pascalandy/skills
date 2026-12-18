# Planning Protocol Specification

## 1. Scope and Lifecycle Levels

This specification governs multi-wave planning across an engineering program.
Work decomposes strictly into three hierarchy levels:

1. Program initiative: strategic goal spanning one or more release windows.
2. Wave: bounded delivery slice with one observable objective and two to five
   verifiable exit criteria.
3. Task: atomic implementation item owned by a single implementer and backed by
   one pull request.

Every wave starts in state `draft`. A coordinator refines tasks, resolves
dependencies, and validates the dependency graph before requesting approval.

## 2. Human-in-the-Loop Gate

Before any automated implementer starts on a wave, all four readiness checks
must pass simultaneously:

- The wave state is `active`.
- Graph validation passes with zero cycles and zero missing task cards.
- Zero open product manager questions remain inside the wave scope.
- Every blocking human task assigned to the wave is recorded as `done`.

Strict stop rule: if `status` reports `agent_ready: false`, list every
unresolved blocker to the product manager and stop. Never infer product manager
approval from silence.

## 3. Dependency Ordering

Tasks without shared file ownership may execute in parallel in separate
worktrees. Tasks modifying the same files must serialize into one stacked PR
chain ordered strictly along graph edges.

If a task uncovers a scope expansion or an upstream defect outside its card:

- Record the finding in the wave log with exact reproduction steps.
- Do not silently edit files outside the card boundary.
- Escalate to the coordinator when the blocker affects the wave exit criteria.

## 4. Verification and Quality Escalation

Each task must attach reproducible verification commands and exit codes before
requesting functional quality assurance.

Strict escalation rule: after two consecutive `rejected` functional QA verdicts
on the same epic, the wave log transitions to `next: pm`. Automated rework
stops immediately until the product manager approves a revised scope or grants
an explicit waiver.

## 5. Wave Closure Evidence

A wave closes only when every exit criterion maps directly to durable evidence:

- Independent functional QA reports linked to the tested commit SHA.
- Merged pull request numbers with green required checks.
- Re-run verification command output captured on the default branch.

Partial completion without an explicit deferral entry blocks closure.

## 6. Change Control and Amendments

Mid-wave amendments require a fresh graph check and an updated readiness entry
in the wave log. Editing an active wave's exit criteria without coordinator
signoff invalidates the wave's readiness state.

## 7. Archival and Auditability

Completed wave plans remain read-only after closure. Retrospective notes append
to a dedicated retro ledger rather than rewriting historical wave artifacts.

## 8. Roles Summary

- Product manager: approves wave entry, resolves scope questions, owns waivers.
- Coordinator: maintains the graph, sequences batches, verifies wave closure.
- Implementer: sole writer inside its assigned task worktree.
- QA verifier: independent functional tester operating without reading diffs
  until scenario execution completes.

## 9. Failure Recovery

If a wave check script fails due to missing local prerequisites or malformed
metadata, stop automated dispatch, report the exact failing check name and line
reference, and preserve the previous valid snapshot.

## 10. Handoff to Delivery

Once all wave tasks pass both code review and functional QA on their frozen
candidate commits, hand off to the delivery specification for merge gating and
release tracking.

## 11. Notes on Parallel Waves

Only one wave per repository may enter the release gate at a time. Overlapping
preparation of the next wave is allowed solely in `draft` state and never
authorizes writes against the active release branch.
