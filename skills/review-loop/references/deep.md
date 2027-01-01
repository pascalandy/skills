# Deep mode

Read this file only when the user explicitly requests Deep. It adds to
[review-loop](../SKILL.md), whose family, ledger and launch rules still apply.

## Select the reviewers

1. Check that `deep.max_rounds` and any user cap cover every `full_reviews`
   entry. Otherwise stop and report the conflict
2. Resolve every `profile` with
   `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-bundle <profile...>`.
   Stop if Fleet is missing or a profile is unknown or invalid
3. In each entry, drop candidates from the author's family. If none remains, use
   the first eligible candidate of the other entries, in order
4. Start with the first remaining candidate, using its `driver`, `model` and
   `effort`. Try the next only for confirmed
   lack of access or an unsupported route or effort, and record the reason. If
   none can run, stop as blocked
5. Read the loader matching the `driver` (`codex-loop`, `ag-loop`, `cc-loop`, or
   `dsf-loop` for Pi) only for its T3 provider, effort option and native route

A model, version or effort the user names replaces this selection for the rounds
it covers.

## Run the full reviews

Walk `full_reviews` in order. Each entry gets a fresh reviewer of the entire
current subject, even after APPROVE or nits alone. Outside T3, start a new
session for every round, rechecks included.

- Add the entry's `focus` to the round 1 brief and ask for risks within it, even
  rare ones. Withhold prior verdicts and findings
- Record in the ledger the focus that raised each finding, and any fix or
  rebuttal with its evidence
- Reconcile each reply with the ledger yourself, keeping stable IDs for
  duplicates and checking open items against the current subject. Silence does not resolve an earlier finding
- Answer findings before the next entry. Approve or recheck only after the last

## Recheck

For `recheck: last_reviewer_model`, each recheck is a fresh agent with the model
and effort of the final full review. Send each open finding's original focus and
every change addressing it, even from earlier rounds. Ask the reviewer to apply
that focus.

An item is stuck only after a rechecker read and rejected two rebuttals for that
ID. Full reviews do not count toward this limit.
