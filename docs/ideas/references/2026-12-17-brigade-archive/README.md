# Archive of the nachos brigade-mode route

This folder keeps the retired `nachos` route of `brigade-mode` and its exclusive tests for reference. It sits outside `authoring/` because the compiler installs every tracked file of a skill folder: an archived route inside the skill would reach the agent that runs a brigade.

For earlier CU1 routes (`arancini` through `minestrone`), see [the 2026-12-09 brigade archive](../2026-12-09-brigade-archive/README.md).

## Retirement

- **Last working commit:** `598b8bc5` (`main` immediately before archival)
- **Successor:** `onigiri` (`authoring/andy/brigade-mode/playbooks/onigiri/onigiri.md`)
- **Why retired:** `nachos` coordinated waves through GitHub issues, legacy 5.x Markdown plans and QA-record PRs. `onigiri` replaces it by running directly on `rolling-wave-planning` 6.0.0's JSON plan and append-only `plan/events.jsonl` journal, eliminating issue-state drift and QA-record PR overhead.

## What it holds

`sources/` mirrors the folder of `authoring/andy/brigade-mode/` at `598b8bc5`:

- `playbooks/nachos/`: the `nachos` playbook, its SOPs, `config.toml` and `diagram.md`
- `scripts/tests/model/`: the `MergeDecision` and `WaveCycle` TLA+ models, mutations, TLC summaries and `check_models.py` runner that verified `nachos` prose anchors (previously registered as `brigade-models` in `scripts/check.py`)
- `scripts/tests/test_record_review.py`: the Bash check test for `nachos`'s `cook-run.md` `### Record review` QA-record PR rule

Shared brigade tooling (`scripts/watch.py`, `scripts/check_refusals.py`, `scripts/replay/` and their tests) remains active in `authoring/andy/brigade-mode/` for `onigiri`.

This route no longer runs: `brigade-mode` routes only to `onigiri`. No check runs this archived code. Relative links inside `sources/` are historical.
