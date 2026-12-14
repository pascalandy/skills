# Planning versions

Rolling Wave Planning, Brigade Mode and newly generated graphs share one release. In the commands below, run `uv run <rolling-wave-planning>/scripts/plan_graph.py` with the arguments shown.

## Read a plan

Run `--release` to check the installed release. In Nachos, pass `--brigade-version` with the value from the loaded Brigade Mode header. This also checks skills loaded from different roots. A standalone Coordinator can work without Brigade Mode.

Run `--hitl plan/waves` for a read-only inventory. Show the release beside the project and upcoming epic counts. For each wave show its status, epic count, planning version, last validation version and validation state. Include creation when it differs. Name drafts as provisional. Use “unknown” for missing history and “not yet planned” for an unplanned draft. Never infer a past release from the installed copy or a graph timestamp.

| Field | Meaning |
|---|---|
| `created_with` | Copy the release once when creating any wave, including a draft. Keep the original value forever. Legacy `skill_version` records creation only |
| `planned_with` | Release used to prepare or replan the briefs. Only `--prepare` sets it |
| `validated_with` | Release of the last successful validation. A current receipt also requires a matching `validation_sha256` for the wave content |
| `schema_version` | Release of the graph writer. In older files the integer 2 means [graph v2](graph-v2.schema.json). An unversioned graph is v1 |

The [current schema](graph.schema.json) uses `null` for absent history. In Markdown, omit unknown fields. A graph can be newer than the plan it describes. The graph command, `--check`, `--hitl`, `--ready` and `--next` never renew a receipt.

In the inventory, `schema_version` is the version on disk, 1 for an unversioned graph, or `null` when unavailable. Show it when it differs from the current release. Report `incompatible` and `version_errors` for an unsupported wave. Hold that wave. A broken queue or a graph that disagrees with the briefs still fails the project check.

## Prepare or revalidate

1. Work in the plan worktree. For a new plan or a real replan, finish the briefs, mark the candidate ready and update the project table. For a hand-off, select only the requested eligible wave. Preserve history, activation, task states and issue links. Leave other waves and closed records alone
2. Run all applicable [plan checks](../SKILL.md#plan-checks) against current rules. Use `--prepare --dry-run <wave.md>` or `--revalidate --dry-run <wave.md>` for structural checks, including the project table, Full and final QA. The Coordinator checks meaning, repository commands, QA coverage and exceptions. A dry run cannot replace these checks
3. After success, run the same command without `--dry-run`. Use `--prepare` only for actual planning. For a selected older ready wave, an unknown validation or any edit to a ready wave, automatically use `--revalidate`. This includes legacy `active` waves. It preserves the planning version. A version change alone needs no new PM decision
4. Commit the wave and generated graph together. Repeat validation after sync writes issue numbers or any other wave edit. After interruption, inspect both files and repeat the operation. Keep the existing plan reviews and publication gates
5. Read back the published plan with `--hitl plan/waves`. Require `validation: current`, an active wave and `agent_ready: true` before agent hand-off. Check each task with [Ready](state-machines.md#ready). A valid wave can still wait on a human task, an unresolved executor or a dependency

On failure, hold the affected work. Give the wave ID, expected and recorded versions, and the missing requirements. Preserve the last successful validation. Never change a historical version to bypass a check. For an unsupported release, align the installed skills or migrate a copy with a compatible reader. Do not downgrade the original.

## Release maintenance

Change the version in Rolling Wave Planning’s `SKILL.md` once for a joint release. Use three decimal components. Increment the major version for incompatible formats, the minor version for compatible behavior and the patch for fixes. From the source package, run `uv run scripts/plan_graph.py --sync-version` to derive the Brigade Mode header and both current schema constants. Verify with `--release`, compile both skills and run repository checks. Keep historical schemas and reader tests. A new incompatible major needs a migration and explicit reader support.

## Paired readers

Release 6.0.0 adds the [project graph](project-graph.schema.json) for planning. Execution through Beads requires a separate opt-in for that project. Keep the [5.0.0 dependency schema](graph-v5.schema.json) with the v1 and v2 readers. Legacy Markdown remains supported. The two current schemas describe distinct inputs. A dependency index cannot recover a brief. For conversion, pinned CLI support and rollback follow [Planning with Beads](beads.md) before changing execution backends.
