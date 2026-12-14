# Rolling Wave Planning Beads adaptor plan

Keep planning in conversation. The Coordinator turns each approved change into a revision of the project graph.
Extend the existing `plan_graph.py` to validate that graph, render the Markdown plan and project work through `br`.
Preserve the chain from Project to Wave, Epic, Task and ordered Subtask. Decisions can span the whole project.
Use Beads for execution, GitHub for code and pull requests, and Git for the accepted planning history.
Deliver PR01 through PR16 in dependency order. This document and its local queue authorize no implementation.

## How to read this

One box is one unit of work. Each box names the evidence to retain. Check a box only when its evidence exists.
Read the step table for the route. Read a task section for the work. Its first two numbered steps are ordered commits within one PR.
Use the appendices to look up the proposed data contract, observed limits and recovery rules.

Start in `docs/ideas/references/2026-12-13-beads-adaptor` inside `pascalandy/skills`.
The adjacent `.beads/issues.jsonl` holds this program's tracking issue with external reference `rwp:ADAPTOR:PROJECT` and its executable children.
Keep this bootstrap queue separate from the `.beads` that a future adopter will use in a project.
The checked-in Markdown owns proposed scope. The Beads own current progress. The Steps table records the initial state at publication.

```sh
br --version
br where --json
br ready --json
br list --all --limit 0 --json
```

Use br 0.7.6. Expect the local `.beads` path and only `E01-T01` initially. Read `br show ID --json` for the complete task.
On a fresh checkout, let br import the tracked export. If discovery fails, stop and inspect the directory and environment before initializing anything.
The planning PR does not install a binary, modify a live project, publish a skill version or create product issues.

After explicit authorization, run poteto-mode's `playbooks/autopilot-full.md` with one owner per independent PR.
The Coordinator verifies each result and authorizes landing. The operator reviews interactions in PR11 through PR16 before those PRs land.

> Implement the first eligible ADAPTOR Task in its own skills worktree. Follow its dependencies, scope, proof and review gate. Return the reviewed head, evidence and landed revision to the Coordinator. Stop on mismatched identity or stale input.

Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

## Steps

| Step | Deliverable | Location | State |
| --- | --- | --- | --- |
| 1 of 16 | Capture the current planning round trip | skills PR01 · `E01-T01` | Ready |
| 2 of 16 | Specify a complete project graph | skills PR02 · `E01-T02` | Wait for PR01 |
| 3 of 16 | Probe the supported Beads CLI | skills PR03 · `E01-T03` | Wait for PR01 |
| 4 of 16 | Validate identities and scheduling | skills PR04 · `E01-T04` | Wait for PR02 |
| 5 of 16 | Import legacy plans without losing text | skills PR05 · `E02-T01` | Wait for PR04 |
| 6 of 16 | Render the project and its waves | skills PR06 · `E02-T02` | Wait for PR05 |
| 7 of 16 | Confine CLI operations to one workspace | skills PR07 · `E02-T03` | Wait for PR03 |
| 8 of 16 | Compute a safe projection diff | skills PR08 · `E02-T04` | Wait for PR06, PR07 |
| 9 of 16 | Apply a hierarchy and typed dependencies | skills PR09 · `E03-T01` | Wait for PR08 |
| 10 of 16 | Guard readiness and claims | skills PR10 · `E03-T02` | Wait for PR09 |
| 11 of 16 | Publish a recoverable revision | skills PR11 · `E03-T03` | Wait for PR10 |
| 12 of 16 | Record execution and pull request evidence | skills PR12 · `E03-T04` | Wait for PR11 |
| 13 of 16 | Enforce QA and epic closure | skills PR13 · `E04-T01` | Wait for PR12 |
| 14 of 16 | Preserve demo and wave review | skills PR14 · `E04-T02` | Wait for PR13 |
| 15 of 16 | Connect Nachos and the planning conversation | skills PR15 · `E04-T03` | Wait for PR14 |
| 16 of 16 | Release the paired readers and rehearse rollback | skills PR16 · `E04-T04` | Wait for PR15 |

## Program checklist

### Arm the program

- [ ] Confirm explicit implementation authorization and record its scope with the current tracking issue ID
- [ ] Write `goal.md` outside the repository with the following objective and the pinned tracking export link

> Deliver ADAPTOR PR01 through PR16 in dependency order. Require unit, live and performance evidence at each reviewed head. The Coordinator clears landing after the applicable operator gate. Finish when a clean checkout preserves the second replan and rollback proof.

- [ ] Read the installed execution playbook, swarm, file-pr, commit, review-loop and the applicable repository instructions
- [ ] Run `git show origin/main:authoring/andy/rolling-wave-planning/SKILL.md` and compare its release with the loaded Brigade header
- [ ] Record the 30-minute audit schedule and next wake time or an explicit manual resume checkpoint when scheduling is unavailable
- [ ] Use this tick prompt and retain the status message with the delivery record

> Re-read the playbook and goal. Compare claims with observed commits and checks. Reconcile stalled or transferred ownership first. Report the queue, owners, heads, verdicts, merges, operator gates and blockers even if unchanged.

- [ ] On a hold, stop all writers and confirm their acknowledgements before changing ownership

### Spawn owners

Use the four Epics in order of their first tasks. PR13 precedes PR14 to serialize changes to the same reader. Demo execution remains independent of QA. Their boundaries group related outcomes. Only hard edges determine task readiness.

- [ ] E01 makes the current behavior reproducible and the graph valid, covering PR01 through PR04
- [ ] E02 preserves existing plans and computes changes without writes, covering PR05 through PR08
- [ ] E03 publishes coherent planning and execution records, covering PR09 through PR12
- [ ] E04 proves QA, demo, Brigade and migration compatibility, covering PR13 through PR16
- [ ] Start PR01 alone. Use each subsequent Depends on line as the complete set of direct predecessors
- [ ] Serialize writers to the same file or isolate them in separate worktrees and recheck the combined result before landing
- [ ] Keep one Coordinator as writer of the bootstrap queue. Confirm claims there before handing an owner the selected brief
- [ ] Keep parent records and ordered Subtasks deferred so only whole Tasks enter the work queue
- [ ] Close each Subtask with its commit evidence. Close its Task only after merge and proof. Refresh the export in a reviewed tracking change
- [ ] Keep raw queue changes private to the writer until that change lands. Other agents wait for the acknowledged assignment

### PR mechanics, for every PR

- [ ] Create a fresh worktree from current `origin/main` and check every prerequisite against accepted merge evidence
- [ ] Read root and nested instructions and the specified files. Reconcile changes since the cited baseline before editing
- [ ] Add each new test to the applicable authoring package and follow `docs/references/script-conventions.md`
- [ ] Run `just compile-skills`, `just remote-skills` and `just check`. Inspect generated changes and counts
- [ ] Commit the authoring changes with the generated copies. Remove debug output and unrelated churn before pushing
- [ ] Open a regular PR to main. Include `Part of rwp:ADAPTOR:PROJECT`, the step number, task key, Bead ID and pinned evidence links
- [ ] Run `just signoff` after pushing. Triage each review finding and record its resolution against the head
- [ ] Keep any stacked child marked `appended/ready` until an actual merge is visible. The Coordinator updates the tracking issue after landing

### Verdict and merge, for every PR

- [ ] Record the independent reviewer verdict, unit logs, live transcripts, images and performance samples at the same head
- [ ] Rebase onto current trunk before signoff. Repeat affected evidence for any changed patch or base behavior
- [ ] Confirm clean review, green signoff, intended base, exact head, mergeability and zero unintended issue closures
- [ ] Obtain operator approval for the gated interaction changes and follow the repository merge recipe
- [ ] Record landed SHA, deployment result and proof in the tracking queue. Flush and verify in another checkout before releasing dependents

### Boot recipe, for every live lane

- [ ] Use a separate disposable Git repository per scenario, with the reviewed skills worktree available read-only
- [ ] Set `R` to the absolute authored `rolling-wave-planning` package. Select the pinned `br` in PATH and verify `br --version`
- [ ] Use `uv run "$R/scripts/plan_graph.py" --release` to identify the reader. Check `br where --json` before workspace mutations
- [ ] Run with the real CLI through a shell or PTY. Until PR11 use the named test case to drive the new internal function on a real fixture
- [ ] Run every lane against its PR head. Run lane 1 against the same input on current trunk first. Record unsupported behavior explicitly
- [ ] Capture command, exit, stdout, stderr, observed files and terminal screenshot under the QA evidence root by PR, SHA and lane
- [ ] Retain the raw transcript for machine comparison. Keep screen images and recordings free of credentials and private paths
- [ ] Use the assigned operator review gate for interactions. Run serially when independent environments are unavailable

Performance budgets below are proposed acceptance criteria. Measure each before adopting it. The common probe uses the unmodified legacy fixture on both revisions.
For added work, measure one execution of the named scenario and the full request until the stated observable result. Exclude setup and network waits from local timings.
Include validation, process startup, export and readback when they belong to the requested operation. Never compare two unlike operations as a speed ratio.

## Capture the current planning round trip (PR01)

**Depends on.** None

Unblocks PR02, PR03.

Use `E01-T01` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Freeze a public bilingual fixture before changing readers. The compact wave graph omits prose that an executor needs.

### Inputs and hand-off

- Start with the shipped 5.0.0 reader and a disposable public ACME plan. Record the actual base SHA
- Give PR02 the verified `baseline` fixture and reviewed SHA for its next change, specify a complete project graph
- Give PR03 the verified `baseline` fixture and reviewed SHA for its next change, probe the supported beads cli

**Files.**

- [ ] Use `scripts/tests/test_plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/wave-file.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_plan_graph.py` under the test name `test_adaptor_baseline`

**Build.**

- [ ] `E01-T01-S1` Run the shipped Markdown path on a copy and snapshot normalized output and failures. Keep the first commit SHA
- [ ] `E01-T01-S2` Write a second fixture with a draft, a carried task, a decision and an inactive ready wave. Keep the second commit SHA
- [ ] Save the project inventory and ready results with a fixed GitHub input stream. Attach the resulting comparison to the PR

### Implementation contract

Use `wave`, `task`, `qa`, `brief`, `issue` and `run_script` from the unittest suite. Keep stdout and exit status as separate assertions.

Expose a reusable `acme_plan` fixture factory in `scripts/tests/test_plan_graph.py` that writes a new tree under a supplied empty temporary root. Give ACME a language picker, French fallback and persistence. Include a public business case anchor, a two-target decision and one intentionally absent optional step.

Exercise `--prepare`, `--check`, `--hitl`, `--ready` and `--next` on true input files. Feed the last two their existing piped issue JSON.

Compare identity, blockers, claims, unresolved IDs and next action. Strip only absolute temporary roots and test-generated clocks.

Use a separate invalid fixture for every rejected condition. Do not make the public example depend on access to a product repository.

**You see.**

- [ ] A missing acceptance paragraph is visible in the fixture comparison even when both dependency arrays match. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py'` from the repository root
- [ ] Confirm `test_adaptor_baseline` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py' -k test_adaptor_baseline -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Run the bilingual fixture through check and hitl. Save `baseline-01.png`. Pass when valid counts agree
- [ ] Lane 2. Remove a required brief block. Save `baseline-02.png`. Pass when validation identifies the task
- [ ] Lane 3. Change only the reason. Save `baseline-03.png`. Pass when receipt becomes stale
- [ ] Lane 4. Reverse two queue rows. Save `baseline-04.png`. Pass when first open wave changes or activation fails
- [ ] Lane 5. Duplicate one JSON key. Save `baseline-05.png`. Pass when parser refuses ambiguity
- [ ] Lane 6. Open two copies of one task. Save `baseline-06.png`. Pass when carry validation fails
- [ ] Lane 7. Set an executor to tbd. Save `baseline-07.png`. Pass when hand-off waits
- [ ] Lane 8. Block a demo on QA. Save `baseline-08.png`. Pass when graph fails
- [ ] Lane 9. Remove a Full check. Save `baseline-09.png`. Pass when ready validation fails
- [ ] Lane 10. Run twice in different directories. Save `baseline-10.png`. Pass when normalized snapshots agree

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `baseline` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 5 seconds or the local end state exceeds 10 seconds at the median

**Review gate.** None. PR01 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `baseline` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR01 under the repository recipe and record the merged commit on `E01-T01` before releasing successors

## Specify a complete project graph (PR02)

**Depends on.** PR01

Unblocks PR04.

Use `E01-T02` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Separate the editable project from its small per-wave indexes. Old indexes cannot reconstruct a full brief, a decision or the project queue.

### Inputs and hand-off

- Confirm PR01 delivered the following result. A missing acceptance paragraph is visible in the fixture comparison even when both dependency arrays match
- Give PR04 the verified `schema` fixture and reviewed SHA for its next change, validate identities and scheduling

**Files.**

- [ ] Use `references/project-graph.schema.json` for the primary change and retain its targeted diff
- [ ] Check `references/graph.schema.json` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_plan_graph.py` under the test name `test_adaptor_schema`

**Build.**

- [ ] `E01-T02-S1` Define strict versioned objects for the project, policy, decisions, waves, epics, tasks and occurrences. Keep the first commit SHA
- [ ] `E01-T02-S2` Define discriminated task, QA and demo payloads with ordered subtask records and typed links. Keep the second commit SHA
- [ ] Check good and bad fixture objects against the new schema and preserve the legacy schema for readers. Attach the resulting comparison to the PR

### Implementation contract

Use `plan/project.graph.json` as the sole editable planning object after opt-in. Bind a permanent uppercase project slug and a release string.

Require `schema_version`, `backend`, `project`, `decisions`, `waves`, `epics`, `tasks` and ordered `occurrences`. Preserve queue order in `waves`.

Require `backend` equal to `beads`. Keep user text as UTF-8, lists ordered, unknown history null, booleans typed and empty values distinct from absent values.

Model `blocked_by` as objects with `id` and `why`, `needs` as `what` and `check`, `verifies` as IDs. Keep the existing touches shape.

Give each Epic separate monotone counters for findings (`E01-F01`) and discoveries (`E01-X01`). Keep reporting Task or demo, Wave, target Epic, evidence, triage decision, any fix Task and original repository and issue number on imported records. Store accepted triage links in the graph. Untriaged reports live in Beads until Procedure C. Retain retired keys and reject reuse.

Use a strict JSON Schema document plus Python validation in the next change. Keep the deployed script dependency-free. Test both representations against the same examples.

**You see.**

- [ ] A decision can target two epics without becoming an executable blocker. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py'` from the repository root
- [ ] Confirm `test_adaptor_schema` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py' -k test_adaptor_schema -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Validate the bilingual project. Save `schema-01.png`. Pass when all prose survives
- [ ] Lane 2. Omit project slug. Save `schema-02.png`. Pass when root fails
- [ ] Lane 3. Pass an integer as decision ID. Save `schema-03.png`. Pass when type fails
- [ ] Lane 4. Give QA empty verifies. Save `schema-04.png`. Pass when record fails
- [ ] Lane 5. Remove the demo audience. Save `schema-05.png`. Pass when ready demo fails
- [ ] Lane 6. Store two ordered subtasks. Save `schema-06.png`. Pass when order remains explicit
- [ ] Lane 7. Add an unknown top-level key. Save `schema-07.png`. Pass when schema fails
- [ ] Lane 8. Remove draft brief. Save `schema-08.png`. Pass when draft still validates
- [ ] Lane 9. Feed a v2 index to the new schema. Save `schema-09.png`. Pass when index is rejected
- [ ] Lane 10. Use two epic references on D001. Save `schema-10.png`. Pass when both targets survive

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `schema` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 5 seconds or the local end state exceeds 10 seconds at the median

**Review gate.** None. PR02 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `schema` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR02 under the repository recipe and record the merged commit on `E01-T02` before releasing successors

## Probe the supported Beads CLI (PR03)

**Depends on.** PR01

Unblocks PR07.

Use `E01-T03` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Capture the real CLI boundary before writing synchronization. The shapes of list, show and create differ in the same stable build.

### Inputs and hand-off

- Confirm PR01 delivered the following result. A missing acceptance paragraph is visible in the fixture comparison even when both dependency arrays match
- Give PR07 the verified `probe` fixture and reviewed SHA for its next change, confine cli operations to one workspace

**Files.**

- [ ] Use `scripts/tests/test_beads_cli.py` for the primary change and retain its targeted diff
- [ ] Check `references/github-sync.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_probe`

**Build.**

- [ ] `E01-T03-S1` Create an opt-in integration suite pinned to br 0.7.6 using a temporary Git repo per test. Keep the first commit SHA
- [ ] `E01-T03-S2` Record normalized result shapes, exit paths, parent closure and the ready set after defer, close and reopen. Keep the second commit SHA
- [ ] Round-trip the export in a second checkout and remove machine-specific data from expected fixtures. Attach the resulting comparison to the PR

### Implementation contract

Select the binary with a test-only PATH. Use a new Git root and `br init --prefix acme`. Set `--actor coordinator` for deterministic attribution.

Capture `br where --json`, `br list --all --limit 0 --json`, `br show ID --json` and `br ready --json` as separate contracts.

Compare `external_ref` across updates and a fresh import. Assert duplicate rejection by exit status and observed cardinality instead of translated error text.

Pass multiline descriptions with `--description-file -`. Check spaces, apostrophes, a newline and a shell substitution string without executing it.

Skip integration only in the generic suite when br is absent. In the explicit integration job a missing or wrong binary fails the job.

**You see.**

- [ ] Only the unblocked leaf is ready after importing a tree with deferred containers. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_probe` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_probe -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Run the same isolated probe suite on both revisions. Save `probe-01.png`. Pass when the baseline records missing tests and head passes
- [ ] Lane 2. Inspect list results. Save `probe-02.png`. Pass when issues and has_more are present
- [ ] Lane 3. Inspect show on a child. Save `probe-03.png`. Pass when parent and typed edge agree
- [ ] Lane 4. Submit a duplicate external reference. Save `probe-04.png`. Pass when second write fails
- [ ] Lane 5. Create a five-level tree. Save `probe-05.png`. Pass when four hierarchy edges persist
- [ ] Lane 6. Defer only the root. Save `probe-06.png`. Pass when an open child remains ready
- [ ] Lane 7. Close a parent with an unfinished child. Save `probe-07.png`. Pass when parent remains open
- [ ] Lane 8. Close a prerequisite. Save `probe-08.png`. Pass when dependent becomes ready
- [ ] Lane 9. Reopen it. Save `probe-09.png`. Pass when dependent leaves ready
- [ ] Lane 10. Import tracked files alone. Save `probe-10.png`. Pass when IDs and edges survive

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `probe` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 30 seconds or the local end state exceeds 60 seconds at the median

**Review gate.** None. PR03 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `probe` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR03 under the repository recipe and record the merged commit on `E01-T03` before releasing successors

## Validate identities and scheduling (PR04)

**Depends on.** PR02

Unblocks PR05.

Use `E01-T04` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Check cross-record meaning before producing any output. Schema validation alone cannot catch an edge to a retired identity.

### Inputs and hand-off

- Confirm PR02 delivered the following result. A decision can target two epics without becoming an executable blocker
- Give PR05 the verified `validate` fixture and reviewed SHA for its next change, import legacy plans without losing text

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/state-machines.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_plan_graph.py` under the test name `test_adaptor_validate`

**Build.**

- [ ] `E01-T04-S1` Add validate_project to plan_graph.py and reuse unique_object and cycle_in for duplicate keys and directed edges. Keep the first commit SHA
- [ ] `E01-T04-S2` Validate counters, queue, carry chains, roles, coverage, task limits and one active wave across the project. Keep the second commit SHA
- [ ] Derive deterministic batches from sorted ready IDs and existing touches overlap rules without inventing extra blockers. Attach the resulting comparison to the PR

### Implementation contract

Use a map keyed by permanent ID and a separate list of wave occurrences. Equal titles are legal. Repeated identity declarations fail before indexing.

Validate the original edge reasons before extracting prerequisite IDs. Compute cycles across both hard edge families including cross-wave edges.

Reuse overlap to reject simultaneously eligible writers to the same path. Report both IDs and require an explicit ordering edge or disjoint scopes.

Follow the open queue in declared order. Exclude terminal and parking rows from automatic activation. Resolve `tbd` and human prerequisites before dispatch.

Use the reference limits of 3 to 8 ordinary tasks per epic and at most 40 wave tasks with configured limits and documented exceptions applied at preparation.

**You see.**

- [ ] A cycle report lists the IDs on the path and leaves all outputs unchanged. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py'` from the repository root
- [ ] Confirm `test_adaptor_validate` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py' -k test_adaptor_validate -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Validate a complete project. Save `validate-01.png`. Pass when first eligible batch matches the fixture
- [ ] Lane 2. Repeat a Task ID under another epic. Save `validate-02.png`. Pass when identity fails
- [ ] Lane 3. Reuse a dropped ID. Save `validate-03.png`. Pass when allocation fails
- [ ] Lane 4. Reverse a cross-wave dependency. Save `validate-04.png`. Pass when impossible order fails
- [ ] Lane 5. Link a task to itself. Save `validate-05.png`. Pass when cycle path includes that task
- [ ] Lane 6. Break a three-node cycle. Save `validate-06.png`. Pass when all three IDs sort into batches
- [ ] Lane 7. Overlap two touches. Save `validate-07.png`. Pass when validation names both conflicting writers
- [ ] Lane 8. Move an unfinished QA twice. Save `validate-08.png`. Pass when one live occurrence remains
- [ ] Lane 9. Activate a second wave. Save `validate-09.png`. Pass when queue error names both
- [ ] Lane 10. Leave D001 dangling. Save `validate-10.png`. Pass when target error names D001

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `validate` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 5 seconds or the local end state exceeds 10 seconds at the median

**Review gate.** None. PR04 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `validate` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR04 under the repository recipe and record the merged commit on `E01-T04` before releasing successors

## Import legacy plans without losing text (PR05)

**Depends on.** PR04

Unblocks PR06.

Use `E02-T01` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Read original Markdown alongside each historical graph. Recovering prose by guessing from graph edges would silently change a project.

### Inputs and hand-off

- Confirm PR04 delivered the following result. A cycle report lists the IDs on the path and leaves all outputs unchanged
- Give PR06 the verified `migrate` fixture and reviewed SHA for its next change, render the project and its waves

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/versions.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_plan_graph.py` under the test name `test_adaptor_migrate`

**Build.**

- [ ] `E02-T01-S1` Add import_legacy for a copy of plan including project, QA, decisions, all wave Markdown and available indexes. Keep the first commit SHA
- [ ] `E02-T01-S2` Parse headings and exact prose, normalize recognized fields, report unmatched spans with file and line and stop on ambiguity. Keep the second commit SHA
- [ ] Keep creation and validation history, GitHub references and closed records while producing an inactive migration candidate. Attach the resulting comparison to the PR

### Implementation contract

Accept a path to a complete legacy plan directory. Require a separate empty destination. Compare source tree hashes before and after every run.

Retain raw unmatched content in a diagnostic outside the destination. Abort promotion until a human-readable field can represent it exactly.

Resolve issue numbers using a supplied complete historical export when switching existing execution. Require open and closed records, labels, comments, assignees and linked PR proof.

Use `--issue-export PATH` for a UTF-8 JSON object with `repository` in owner/repo form, `head` as the historical full commit SHA, `complete` true and `issues` as an array. Each issue has a unique integer `number`, string `title`, `body`, `state` (open or closed), required `state_reason` (completed, not_planned, duplicate or null), string arrays `labels` and `assignees`, `comments` with author, date and body, and `prs` with repository, number, head, merged SHA or null and URL. Reject unresolved references, incomplete pagination or conflicting provenance. Preserve the raw dated export outside tracked outputs.

Normalize provider `stateReason` to lowercase. Null on a closed record follows the legacy completed default only with matching completion evidence. Treat duplicate and not_planned as non-delivery. Require the corresponding replacement, drop or waiver decision. Reject inconsistent pairs. In lane 9 include both a completed blocker and a waived QA record. Only completion satisfies a delivery dependency.

Resolve `Fixes finding: #NN` and each `## Discoveries` reference by repository and number. Map once to Epic-scoped F and X keys such as `E01-F01` and `E01-X01`. Preserve the original references, task links and unresolved reports. Refuse an absent Epic or ambiguous match.

Refuse active claims, ambiguous issue links or missing execution history at cutover. Allow an offline planning preview without making that preview executable.

Verify old receipts under their original rules. Archive them as history. Only a successful new preparation or revalidation may grant a current receipt.

**You see.**

- [ ] An old index alone yields a missing-source diagnostic and never a fabricated brief. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py'` from the repository root
- [ ] Confirm `test_adaptor_migrate` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py' -k test_adaptor_migrate -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Import the reference tree. Save `migrate-01.png`. Pass when all recognized fields match
- [ ] Lane 2. Supply an index alone. Save `migrate-02.png`. Pass when missing Markdown blocks migration
- [ ] Lane 3. Import an unversioned graph. Save `migrate-03.png`. Pass when legacy provenance remains v1
- [ ] Lane 4. Load an integer v2 index. Save `migrate-04.png`. Pass when reader retains v2 provenance
- [ ] Lane 5. Load unsupported future version. Save `migrate-05.png`. Pass when source stays unchanged
- [ ] Lane 6. Leave free text between records. Save `migrate-06.png`. Pass when unmapped line is reported
- [ ] Lane 7. Carry an open task once. Save `migrate-07.png`. Pass when one identity has two occurrences
- [ ] Lane 8. Import a missing historical version. Save `migrate-08.png`. Pass when history stays unknown
- [ ] Lane 9. Drop a task with a reason. Save `migrate-09.png`. Pass when tombstone survives
- [ ] Lane 10. Repeat from the same source bytes. Save `migrate-10.png`. Pass when candidate is identical

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `migrate` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 5 seconds or the local end state exceeds 10 seconds at the median

**Review gate.** None. PR05 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `migrate` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR05 under the repository recipe and record the merged commit on `E02-T01` before releasing successors

## Render the project and its waves (PR06)

**Depends on.** PR05

Unblocks PR08.

Use `E02-T02` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Keep familiar review files for people who plan in conversation. A single renderer prevents a generated summary from becoming a second editor.

### Inputs and hand-off

- Confirm PR05 delivered the following result. An old index alone yields a missing-source diagnostic and never a fabricated brief
- Give PR08 the verified `render` fixture and reviewed SHA for its next change, compute a safe projection diff

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/project-files.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_plan_graph.py` under the test name `test_adaptor_render`

**Build.**

- [ ] `E02-T02-S1` Add render_project and render_wave to produce project, decisions, QA and wave Markdown with stable headings and anchors. Keep the first commit SHA
- [ ] `E02-T02-S2` Write per-wave dependency indexes through a versioned projection and keep the current legacy reader intact. Keep the second commit SHA
- [ ] Compare every intended byte before replacement and identify edited projections without overwriting them. Attach the resulting comparison to the PR

### Implementation contract

Project the fixed names `plan/01-project.md`, `plan/decisions.md`, `plan/qa.md`, `plan/waves/<id>-<slug>.md` and their per-wave `.graph.json` siblings.

Keep the original slug after a title edit. Reject absolute paths, traversal, case-folding collisions and unsafe symlink targets. Use LF and exactly one terminal newline.

Sort object keys explicitly while preserving human order in arrays. Do not inject the current time, environment paths or branch name into generated prose.

Render published execution details from a supplied snapshot with its revision. Label offline previews as unverified and never promote preview bytes as current output.

Use the prior manifest to distinguish edits from a stale projection. Refuse unknown existing files. Remove only obsolete generated paths with a matching prior digest.

**You see.**

- [ ] The diff for a decision amendment shows its entry and affected references without unrelated renumbering. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py'` from the repository root
- [ ] Confirm `test_adaptor_render` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py' -k test_adaptor_render -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Render a bilingual plan. Save `render-01.png`. Pass when headings and checks survive
- [ ] Lane 2. Render twice. Save `render-02.png`. Pass when no tracked byte changes
- [ ] Lane 3. Edit only one decision. Save `render-03.png`. Pass when unrelated waves keep their bytes
- [ ] Lane 4. Change the project limits. Save `render-04.png`. Pass when summary displays the new limits
- [ ] Lane 5. Render a parked wave. Save `render-05.png`. Pass when queue position is retained
- [ ] Lane 6. Include backticks in a brief. Save `render-06.png`. Pass when code fences round-trip
- [ ] Lane 7. Use accented paths. Save `render-07.png`. Pass when UTF-8 text survives
- [ ] Lane 8. Edit a generated paragraph. Save `render-08.png`. Pass when drift names its file
- [ ] Lane 9. Render an old occurrence. Save `render-09.png`. Pass when history keeps its carry target
- [ ] Lane 10. Hash the business case before and after. Save `render-10.png`. Pass when bytes match

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `render` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 5 seconds or the local end state exceeds 10 seconds at the median

**Review gate.** None. PR06 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `render` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR06 under the repository recipe and record the merged commit on `E02-T02` before releasing successors

## Confine CLI operations to one workspace (PR07)

**Depends on.** PR03

Unblocks PR08.

Use `E02-T03` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Resolve the workspace explicitly because br can discover an ancestor database. Wrong-directory writes can alter another project.

### Inputs and hand-off

- Confirm PR03 delivered the following result. Only the unblocked leaf is ready after importing a tree with deferred containers
- Give PR08 the verified `transport` fixture and reviewed SHA for its next change, compute a safe projection diff

**Files.**

- [ ] Use `scripts/beads_cli.py` for the primary change and retain its targeted diff
- [ ] Check `scripts/tests/test_beads_cli.py` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_transport`

**Build.**

- [ ] `E02-T03-S1` Add a small run_br function using argument arrays, a fixed cwd, a bounded timeout and parsed stdout. Keep the first commit SHA
- [ ] `E02-T03-S2` Validate br version, where paths, prefix, workspace ownership and full list and show response shapes. Keep the second commit SHA
- [ ] Classify unavailable CLI, schema mismatch, timeout and uncertain writes separately and capture redacted diagnostics. Attach the resulting comparison to the PR

### Implementation contract

Use `subprocess.run` with `shell=False`, UTF-8 stdin, a per-command timeout of 30 seconds and separate captured streams. The timeout is a proposed safety setting.

Reject inherited workspace overrides. Resolve and compare real paths against the expected workspace before mutations. Run only in an isolated candidate root.

Require `br --version` to report 0.7.6. Accept one object from create, a one-item array from show, and an object with issues and completeness fields from list.

Require list total to equal the unique count and has_more to be false. Refuse invalid IDs, dangling parents and unknown statuses on managed records.

Return operation, logical ID, exit code and a sanitized reason on failure. A nonzero result or unknown response never constitutes proof that no write happened.

**You see.**

- [ ] A parent repository containing another .beads directory receives no writes. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_transport` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_transport -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Run a read in a nested scratch repository. Save `transport-01.png`. Pass when where resolves to the intended root
- [ ] Lane 2. Set BEADS_DB to another file. Save `transport-02.png`. Pass when override cannot redirect the write
- [ ] Lane 3. Remove br. Save `transport-03.png`. Pass when diagnostic names required version
- [ ] Lane 4. Return a truncated list. Save `transport-04.png`. Pass when inventory is refused
- [ ] Lane 5. Make a workspace symlink escape. Save `transport-05.png`. Pass when path guard refuses
- [ ] Lane 6. Insert shell syntax in a title. Save `transport-06.png`. Pass when title stays literal
- [ ] Lane 7. Pass multiline UTF-8 input. Save `transport-07.png`. Pass when description matches exactly
- [ ] Lane 8. Force a command timeout. Save `transport-08.png`. Pass when operation becomes uncertain
- [ ] Lane 9. Emit successful stderr diagnostics. Save `transport-09.png`. Pass when stdout JSON still parses
- [ ] Lane 10. Return malformed stdout after a write. Save `transport-10.png`. Pass when reconciliation precedes retry

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `transport` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 30 seconds or the local end state exceeds 60 seconds at the median

**Review gate.** None. PR07 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `transport` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR07 under the repository recipe and record the merged commit on `E02-T03` before releasing successors

## Compute a safe projection diff (PR08)

**Depends on.** PR06, PR07

Unblocks PR09.

Use `E02-T04` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Join by permanent external reference and plan only fields owned by Rolling Wave. Replanning can otherwise erase evidence or duplicate completed work.

### Inputs and hand-off

- Confirm PR06 delivered the following result. The diff for a decision amendment shows its entry and affected references without unrelated renumbering
- Confirm PR07 delivered the following result. A parent repository containing another .beads directory receives no writes
- Give PR09 the verified `diff` fixture and reviewed SHA for its next change, apply a hierarchy and typed dependencies

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/github-sync.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_diff`

**Build.**

- [ ] `E02-T04-S1` Add plan_beads_changes taking validated intent, prior publication manifest and complete observed issues including closed items. Keep the first commit SHA
- [ ] `E02-T04-S2` Compute ordered creates, field patches and owned edge additions and removals using semantic IDs before physical IDs exist. Keep the second commit SHA
- [ ] Detect identity conflicts, unmanaged edges, accidental deletions and edits to claimed scope before allowing any write. Attach the resulting comparison to the PR

### Implementation contract

Use `rwp:<PROJECT>:<ID>` as the external key. Reserve `PROJECT` for the root. The key for a task never contains the wave, title, physical ID or mutable slug.

For the initial empty managed store compare against an empty manifest. Require a bijection between the last manifest and observed managed keys. Check closed and retired keys before planning creates. Fail on a missing previously published ID.

Compare the last managed field and edge values with both current intent and observed state. Reject conflicting manual changes to managed data. Preserve unrelated data.

Own the title, brief, approved parent, `rwp-` labels and manifest-listed edges. Retain assignee, notes, execution comments, checked progress, status and nonreserved labels.

Return a sorted operation list plus reasons and before-values. An empty list is success. No operation may call br from the pure comparison function.

**You see.**

- [ ] A renamed task has one planned title update and zero creates, with its original assignee preserved. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_diff` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_diff -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Compute a diff for an existing task with a changed title. Save `diff-01.png`. Pass when one title patch appears
- [ ] Lane 2. Replay an unchanged snapshot. Save `diff-02.png`. Pass when no operations remain
- [ ] Lane 3. Change the title of a closed task. Save `diff-03.png`. Pass when history guard stops
- [ ] Lane 4. Repeat an external key in observations. Save `diff-04.png`. Pass when identity conflict stops
- [ ] Lane 5. Remove a live node without disposition. Save `diff-05.png`. Pass when deletion stops
- [ ] Lane 6. Introduce a foreign issue. Save `diff-06.png`. Pass when foreign issue is untouched
- [ ] Lane 7. Edit only a comment. Save `diff-07.png`. Pass when no field patch appears
- [ ] Lane 8. Change an assigned task scope. Save `diff-08.png`. Pass when hold identifies owner
- [ ] Lane 9. Remove a manual blocker. Save `diff-09.png`. Pass when ownership conflict prevents deletion
- [ ] Lane 10. Swap two labels outside the reserved set. Save `diff-10.png`. Pass when no label operation appears

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `diff` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 5 seconds or the local end state exceeds 10 seconds at the median

**Review gate.** None. PR08 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `diff` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR08 under the repository recipe and record the merged commit on `E02-T04` before releasing successors

## Apply a hierarchy and typed dependencies (PR09)

**Depends on.** PR08

Unblocks PR10.

Use `E03-T01` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Create every identity before resolving links. A dependent can mention a sibling that occurs later in the input.

### Inputs and hand-off

- Confirm PR08 delivered the following result. A renamed task has one planned title update and zero creates, with its original assignee preserved
- Give PR10 the verified `apply` fixture and reviewed SHA for its next change, guard readiness and claims

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `scripts/tests/test_beads_cli.py` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_apply`

**Build.**

- [ ] `E03-T01-S1` Add apply_beads_changes against an isolated candidate workspace and create deferred nodes in parent order. Keep the first commit SHA
- [ ] `E03-T01-S2` Resolve returned IDs, set descriptions and reserved labels, then apply parent-child, blocks and related edges. Keep the second commit SHA
- [ ] Compare observed fields and typed edge sets to intent after flush and a fresh import before accepting the candidate. Attach the resulting comparison to the PR

### Implementation contract

Call `br create --status deferred --external-ref KEY --type TYPE --title TITLE --description-file - --json` with `--parent ID` when applicable. Store the returned ID verbatim.

Use `br update ID --if-unchanged UPDATED_AT --title TITLE --description-file - --json` with the timestamp from fresh show and only changed fields. Patch labels with `--add-label` and `--remove-label` individually.

On a destructive text refusal preserve the old brief. Require a recorded decision approving the exact before and after digests. Only for an unclaimed adapter-owned description, retry that field alone with fresh `--if-unchanged` and `--force` in the candidate. Verify unchanged status, blockers, owner and evidence. Never force a claim, close or sync.

Record the approval as an accepted Decision targeting the Task with `field` equal to `description`, `before_sha256` and `after_sha256` over the exact respective UTF-8 strings. Read the old value from show. Include no CLI delimiter or trailing newline unless part of the value.

For lane 7 move E01 from W01 to W02 after work stops. Set W02 as its single live parent with `br update ID --parent NEW_ID --json`. Preserve the physical Epic ID, all children and the immutable W01 occurrence including title, exit revision and W02 destination.

Call `br dep add CHILD PREREQUISITE --type blocks --json`. For removal require the observed type and prior ownership, then use `br dep remove CHILD PREREQUISITE --type blocks --json`.

Resolve a repeated endpoint pair once. Keep every semantic reason in the graph. Refuse conflicting physical edge types for one ordered pair. Never edit database or JSONL rows.

Take desired holds as explicit input from the caller. Leave everything deferred in isolated construction tests except the explicitly released fixture leaf. Public integration waits for PR11.

**You see.**

- [ ] The same input applied twice produces one issue per identity and a byte-stable second export. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_apply` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_apply -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Apply E01-T02 and E01-T03 both blocked by E01-T01 and release only E01-T01. Save `apply-01.png`. Pass when ready shows only the eligible first task after release
- [ ] Lane 2. Create a decision with two targets. Save `apply-02.png`. Pass when two related links exist
- [ ] Lane 3. Create ordered substeps. Save `apply-03.png`. Pass when both have the task as parent
- [ ] Lane 4. Apply a forward reference. Save `apply-04.png`. Pass when physical prerequisite matches
- [ ] Lane 5. Remove a planned edge. Save `apply-05.png`. Pass when only that edge disappears
- [ ] Lane 6. Shorten a blocked Task description by 75%. Save `apply-06.png`. Pass when unapproved rewrite fails and approved text-only retry preserves the blocker
- [ ] Lane 7. Carry an epic. Save `apply-07.png`. Pass when receiving membership and history agree
- [ ] Lane 8. Repeat apply. Save `apply-08.png`. Pass when second export matches the first
- [ ] Lane 9. Lose the create response. Save `apply-09.png`. Pass when recovery finds exactly one matching key
- [ ] Lane 10. Fail midway through edges. Save `apply-10.png`. Pass when no incomplete publication reaches readers

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `apply` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 30 seconds or the local end state exceeds 60 seconds at the median

**Review gate.** None. PR09 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `apply` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR09 under the repository recipe and record the merged commit on `E03-T01` before releasing successors

## Guard readiness and claims (PR10)

**Depends on.** PR09

Unblocks PR11.

Use `E03-T02` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Protect plan semantics that a raw queue cannot express. A deferred parent still permits ready children and a closed prerequisite can represent a drop.

### Inputs and hand-off

- Confirm PR09 delivered the following result. The same input applied twice produces one issue per identity and a byte-stable second export
- Give PR11 the verified `ready` fixture and reviewed SHA for its next change, publish a recoverable revision

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/state-machines.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_ready`

**Build.**

- [ ] `E03-T02-S1` Add execution_snapshot and eligible_tasks to combine observed execution with active queue, current validation and typed outcomes. Keep the first commit SHA
- [ ] `E03-T02-S2` Compute deferred holds separately from native blocks and exclude containers, human work and assigned records from dispatch. Keep the second commit SHA
- [ ] Add guarded claim and release operations with needs checks, readback and a durable handoff record. Attach the resulting comparison to the PR

### Implementation contract

Compute structural holds for inactive waves, invalid receipts, pending human or tbd work, failed needs, ownership, stop labels, drops and unsatisfied verdicts.

Select work by kind even if a Task has child Subtasks. Hold both ordered steps from independent dispatch while allowing their Task to start. Compare every manifest file digest before claim, including valid JSONL modified outside publication.

Keep ordinary unfinished prerequisites as native blocks. Defer held work items individually. Keep a separate manifest of adapter holds so lifting one cannot clear an operator deferral.

Expose only eligible unassigned agent tasks, QA and demo. Require a current project publication and a final fresh readiness check before `br update ID --claim --actor NAME --json`.

Accept needs results only from the authorized executor in its project environment. Never execute arbitrary commands read from a graph in the publisher. Record command, revision and result.

On T10 require proof that the prior writer ended and no transfer is pending. Clear its claim and work label with a comment. Require the orchestrator's terminal session record, released watches and a checked transfer log. A missing heartbeat alone is insufficient.

Any unfinished human task holds the entire Wave for agents. Bind needs evidence to the authenticated reporting session matching the proposed executor, task, expected SHA and one-use claim request. Reject free-form actor assertions.

Build an internal claim handler with a request and trusted session lookup. PR11 exposes `--claim-project GRAPH --expected-head SHA --session-log PATH` with one JSON request on stdin. Only the Coordinator selects the protected log outside the candidate. Reject caller-controlled log paths. Use UTF-8 JSONL records keyed by evidence with executor, session, request key, target, head, check and exit status. Verify the session against the live run registry. Example for a Task with one declared need, using the actual accepted SHA in the command and in the request in place of SHA.

```json

{"key":"claim-001","target":"E01-T01","executor":"agent-a","head":"SHA","needs":[{"what":"French catalog","check":"test -f fr.json","exit":0,"evidence":"run-001"}]}

```

Resolve run-001 from the Coordinator's trusted session log. Match the session identity, request key, task, head and exact declared checks. Require one result per declared need, or an empty array for no needs. Reject unknown or reused proof. Only after verification and fresh eligibility set the assignee via claim and read it back against the proposed executor.

Evaluate authenticated results before the final readiness check. A nonzero result publishes a needs hold with its evidence and returns a held outcome without an assignee. Accept a new keyed request on that held Task at the new head. If all checks pass, remove just the needs hold in the candidate and recompute readiness. Preserve any remaining holds. Replay the published outcome for an identical request without consuming its evidence twice.

Implement claims here on disposable snapshots. PR11 supplies durable publication. Accept a passed-in receipt, export digest and keyed request in tests. Reconcile pending requests before granting an executor access.

**You see.**

- [ ] A failed prerequisite check leaves the task held with its command and reason available for triage. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_ready` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_ready -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Evaluate the bilingual active wave. Save `ready-01.png`. Pass when only the first eligible agent task appears
- [ ] Lane 2. Set all waves inactive. Save `ready-02.png`. Pass when no managed work is released
- [ ] Lane 3. Change validation bytes. Save `ready-03.png`. Pass when dispatch stops
- [ ] Lane 4. Add one unfinished human task. Save `ready-04.png`. Pass when agent work waits
- [ ] Lane 5. Mark a blocker dropped. Save `ready-05.png`. Pass when no dependent starts
- [ ] Lane 6. Reject a QA gate. Save `ready-06.png`. Pass when consumer waits for a passing successor
- [ ] Lane 7. Add an assignee. Save `ready-07.png`. Pass when a second claim fails
- [ ] Lane 8. Fail needs, reload the export and retry with fresh passing proof. Save `ready-08.png`. Pass when the hold persists across reload and only the retry obtains one claim
- [ ] Lane 9. Interrupt a transfer. Save `ready-09.png`. Pass when claim remains held
- [ ] Lane 10. End a session with no successor. Save `ready-10.png`. Pass when release records the old branch

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `ready` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 30 seconds or the local end state exceeds 60 seconds at the median

**Review gate.** None. PR10 is not review-gated.

**Merge.**

- [ ] Attach the independent clean verdict and `ready` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR10 under the repository recipe and record the merged commit on `E03-T02` before releasing successors

## Publish a recoverable revision (PR11)

**Depends on.** PR10

Unblocks PR12.

Use `E03-T03` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Expose one verified Git revision to all readers. Separate CLI calls and filesystem replacements cannot make a project-wide transaction.

### Inputs and hand-off

- Confirm PR10 delivered the following result. A failed prerequisite check leaves the task held with its command and reason available for triage
- Give PR12 the verified `publish` fixture and reviewed SHA for its next change, record execution and pull request evidence

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/versions.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_publish`

**Build.**

- [ ] `E03-T03-S1` Add the public graph-first modes and a Coordinator-only publication sequence with compare-and-swap on the plan branch. Keep the first commit SHA
- [ ] `E03-T03-S2` Stage render, CLI apply and readiness reconciliation in a disposable worktree with a fresh import and content-bound receipt. Keep the second commit SHA
- [ ] Verify all tracked outputs at one commit, recover uncertain pushes by remote SHA and refuse stale or dirty writers. Attach the resulting comparison to the PR

### Implementation contract

Implement `--preview-project`, `--publish-project`, `--project-ready` and `--import-legacy` as proposed mutually exclusive modes. Take a graph path except for legacy import, which takes a directory, `--output` and optional `--issue-export PATH`. Expose PR10's `--claim-project GRAPH --expected-head SHA --session-log PATH` through the same publication writer with the Coordinator's trusted session lookup.

Run `uv run "$R/scripts/plan_graph.py" --import-legacy legacy/plan --output candidate --issue-export evidence/issues.json` in a disposable ACME checkout. Require `candidate/plan/project.graph.json` and a complete migration report before preparing the Wave. A plan with issue references and no export stays preview-only.

Define the publication manifest here from PR08 bindings, PR10 holds and content receipts. Require explicit expected published SHA and a clean candidate based on that revision. Use a dedicated protected-by-convention plan ref `refs/heads/rwp/<PROJECT>` and one Coordinator writer.

Freeze legacy writers before cutover. Merge a reviewed `.rwp.json` pointer on the default branch containing backend `beads`, project key, plan ref and minimum reader release. Retire the legacy plan as execution input and disable old launchers. A pointer without a valid published manifest holds all dispatch. Fresh readers fetch the default branch and named ref before routing. A missing pointer with a matching remote plan ref or managed artifacts is an error.

Build and test code from the current default branch. Use the separate ref only for planning and execution data. Reject changed paths outside plan/ and the managed .beads export in a publication candidate. Compare the default branch's `plan/00-business-case.md` bytes with the manifest before each write and dispatch. On change freeze dispatch, import only that file from the reviewed default commit into the next planning candidate, record its source SHA and digest, renew affected receipts and require plan review. Never merge unrelated code into the plan ref.

Prepare a temporary Git worktree from that commit, copy only the reviewed input changes, reconstruct execution from the approved export, then validate, diff, apply, render and read back.

For standalone plans approved by the PM and execution-only events publish by normal fast-forward push from that base. For Nachos planning hold the sole writer through review. Target the plan ref with a candidate PR and require both sequential Plan reviews, signoff and the repository merge gates. `--publish-project` verifies the merged candidate tree and records the accepted remote revision in the run registry. It must never push around this gate. Reject a changed base or tree and repeat review on substantive drift. A sibling update cannot fast-forward. After uncertain delivery fetch the ref, compare ancestry and event keys and reconcile before retry.

Bootstrap with `--expected-head absent` from the checked default branch and an empty managed store or reviewed migration. Push the new plan ref with `git push --force-with-lease=refs/heads/rwp/ACME: origin HEAD:refs/heads/rwp/ACME` for project ACME. A competing creator must fail. Never force an existing ref. For Nachos create only a baseline at the pinned default SHA this way. Keep it non-executable. Use that base for the initial candidate PR. Treat a verified, manifest-free baseline matching the reserved bootstrap operation as resumable only by its Coordinator.

For a new project with no history use an empty store and skip seeding. Only for a reviewed migration with historical issues, seed execution once in the unpublished initial candidate after PR09 builds identities and edges. Verify the PR05 export digest and repository against the reviewed migration. Use br comments and labels to retain historical text, authors, dates, verdicts, findings and PR evidence, keyed by original source and occurrence. Keep approved metadata only. Close completed prerequisites and children before consumers and parents. Apply drop and waiver reasons separately, preserving holds until reviewed edges agree. Keep rejected gating QA open as required by Q4.

Recompute holds and reconcile readiness before publication. Never seed over a published store. On failure rebuild the disposable candidate from the same verified inputs. In lane 10 check a completed prerequisite releases its successor, a dropped one does not and a second checkout has exactly one copy of each event.

Expose `--prepare-project` and `--revalidate-project` on the reviewed candidate, requiring an explicit Wave ID and the existing plan checks. Only preparation changes planned_with. No output mode can grant approval.

Provide `--project-hitl` and `--project-next` over the same accepted snapshot. Keep legacy `--hitl`, `--next` and `--ready` unchanged. Preserve inventory counts, active and current flags, `agent_ready`, due, waits, taken and complete.

For Procedure C select unresolved discoveries and QA findings awaiting triage even when their Beads are deferred. Route Epic needs-replan to a PM wait, honor deferrals, exclude pending qa-recheck and route F7 back to triage. Match accepted Task links and Wave decisions by immutable ID to prevent duplicate work.

Test the existing priority of sync, Procedure C, Procedure B, plan and hand-off. Require a Coordinator announcement of the accepted revision and `agent_ready` before dispatch. An empty queue alone never means completion.

Store the prior SHA, graph digest, receipts, bindings, managed holds, edge ownership, SHA-256 of the exact flushed issues.jsonl bytes and SHA-256 for each generated path in `plan/publication.json`. Exclude its own hash and the future commit SHA from its digest inputs.

**You see.**

- [ ] A second Coordinator racing the first receives a stale-base error and cannot overwrite accepted work. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_publish` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_publish -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Publish a fixture to a disposable bare remote. Save `publish-01.png`. Pass when one coherent revision is visible
- [ ] Lane 2. Run dry-run against changed intent. Save `publish-02.png`. Pass when working bytes and remote ref stay fixed
- [ ] Lane 3. Kill before flush. Save `publish-03.png`. Pass when readers see the prior commit
- [ ] Lane 4. Kill after flush before commit. Save `publish-04.png`. Pass when no partial revision appears
- [ ] Lane 5. Kill after local commit. Save `publish-05.png`. Pass when remote remains unchanged
- [ ] Lane 6. Lose push acknowledgement. Save `publish-06.png`. Pass when readback resolves the result
- [ ] Lane 7. Advance remote during validation. Save `publish-07.png`. Pass when stale writer stops
- [ ] Lane 8. Edit a tracked projection locally. Save `publish-08.png`. Pass when dirty writer stops
- [ ] Lane 9. Change valid exported JSONL outside publication. Save `publish-09.png`. Pass when digest mismatch prevents claim and publication
- [ ] Lane 10. Resume from a clean checkout. Save `publish-10.png`. Pass when receipt and ready IDs agree

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `publish` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 60 seconds or the local end state exceeds 120 seconds at the median

**Review gate.** The operator reviews PR11 before merge.

- [ ] Copy lane 1 and the failure case from lane 9 into the review evidence directory as screenshots
- [ ] Record a 30 to 60 second terminal video from the initial command through the observed result as `publish-review.mp4`
- [ ] Show the video and screenshots to the operator and record approval for this head

**Merge.**

- [ ] Attach the independent clean verdict and `publish` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR11 under the repository recipe and record the merged commit on `E03-T03` before releasing successors

## Record execution and pull request evidence (PR12)

**Depends on.** PR11

Unblocks PR13.

Use `E03-T04` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Keep traceability through squash merges and later replans. A Git object cannot include its own final commit hash.

### Inputs and hand-off

- Confirm PR11 delivered the following result. A second Coordinator racing the first receives a stale-base error and cannot overwrite accepted work
- Give PR13 the verified `trace` fixture and reviewed SHA for its next change, enforce qa and epic closure

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/github-sync.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_trace`

**Build.**

- [ ] `E03-T04-S1` Add record_event for claimed work, stop reasons, transfer, subtask evidence, completion, drop and reopening. Keep the first commit SHA
- [ ] `E03-T04-S2` Build PR references from an already published graph and JSONL commit plus logical and physical issue IDs. Keep the second commit SHA
- [ ] Append the PR URL and verified landed SHA to the next execution snapshot using idempotent event keys. Attach the resulting comparison to the PR

### Implementation contract

Add `--record-event` with a graph path, `--expected-head` and one JSON object on stdin. Use the PR11 writer and record the unique event key, actor, target, kind, payload and evidence.

Handle `discovery` and `qa-finding` events from verified reporters. Allocate the next Epic X or F key across the graph and accepted Beads under the single writer. Create a deferred task or bug under that Epic with `rwp-discovery` or `rwp-finding`. Require an explicit target Epic for a Wave demo. Preserve event key, origin, Wave and evidence. Replays return the same ID. Procedure C records deferral or adds a linked Task through plan review, updating final QA and unclaimed demo coverage. Test duplicate submission and exactly one triage action.

Check the event key against published history. Same key and same canonical payload returns the original result. Same key with changed payload fails. Keep execution events in Bead comments.

Include `RWP ACME E01-T01`, `Bead <id>`, graph permalink and JSONL permalink at the prior published SHA in PR bodies. Search by external reference to avoid unstable line numbers.

Require provider proof of repository, PR number, reviewed head and merged commit reachable from the target. Store both revisions. For no-PR work require the accepted outcome link instead.

Close completed substeps bottom-up with their commit evidence before the parent. For T9 reopen the failed fix only in its active Wave. Preserve first-merge evidence and already started successors. Under F7 keep an implemented fix done, flag the finding needs-replan and allocate a new fix in triage.

**You see.**

- [ ] A fresh reader can travel from a PR to its exact brief and from the Bead back to the landed revision. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_trace` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_trace -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Record a squash merge. Save `trace-01.png`. Pass when landed SHA differs from head and both survive
- [ ] Lane 2. Record the same event twice. Save `trace-02.png`. Pass when one ledger entry exists
- [ ] Lane 3. Submit a stale PR head. Save `trace-03.png`. Pass when receipt is rejected
- [ ] Lane 4. Close only a subtask. Save `trace-04.png`. Pass when parent task stays open
- [ ] Lane 5. Attempt completion before merge. Save `trace-05.png`. Pass when task remains claimed
- [ ] Lane 6. Record a no-PR outcome. Save `trace-06.png`. Pass when evidence is mandatory
- [ ] Lane 7. Drop an unclaimed task. Save `trace-07.png`. Pass when references are cleaned together
- [ ] Lane 8. Reopen a failed fix. Save `trace-08.png`. Pass when history retains its first merge
- [ ] Lane 9. Transfer an active claim. Save `trace-09.png`. Pass when no second writer can start
- [ ] Lane 10. Read a later revision. Save `trace-10.png`. Pass when original PR links still resolve

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `trace` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 60 seconds or the local end state exceeds 120 seconds at the median

**Review gate.** The operator reviews PR12 before merge.

- [ ] Copy lane 1 and the failure case from lane 9 into the review evidence directory as screenshots
- [ ] Record a 30 to 60 second terminal video from the initial command through the observed result as `trace-review.mp4`
- [ ] Show the video and screenshots to the operator and record approval for this head

**Merge.**

- [ ] Attach the independent clean verdict and `trace` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR12 under the repository recipe and record the merged commit on `E03-T04` before releasing successors

## Enforce QA and epic closure (PR13)

**Depends on.** PR12

Unblocks PR14.

Use `E04-T01` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Preserve the distinction between a merged fix, a passing reproduction and an Epic ready to close. Native closed status cannot encode those facts.

### Inputs and hand-off

- Confirm PR12 delivered the following result. A fresh reader can travel from a PR to its exact brief and from the Bead back to the landed revision
- Give PR14 the verified `qa` fixture and reviewed SHA for its next change, preserve demo and wave review

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/qa-task.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_qa`

**Build.**

- [ ] `E04-T01-S1` Add QA verdict, finding, fix, re-QA and waiver events plus an epic_closable predicate with explicit failure reasons. Keep the first commit SHA
- [ ] `E04-T01-S2` Check final revision, independent QA actor, Full command results, evidence links and required record PRs. Keep the second commit SHA
- [ ] Route rejected chains through their successor and reopen an invalid closure without deleting previous proof. Attach the resulting comparison to the PR

### Implementation contract

Treat `verifies` as a prerequisite for normal post-merge QA. For pre-merge final QA record a candidate-head check outside the post-merge queue to avoid a merge waiting on itself.

For candidate QA pause on missing evidence. Count consecutive completed rejections across agents, excluding infrastructure retries. Stop for a PM decision on the second rejection or a scope change. Reset only on pass or explicit permission to retry. Leave the candidate unmerged and paused, without a published verdict. Separately, two consecutive published rejections put the Epic in `needs-replan` under E3. Resume only after logging the PM decision under E4.

Tie rejection to at least one finding ID. Record the tested revision and independent actor. A rejected issue alone can never release a consumer through native close semantics.

Keep a successor chain ending in pass or explicit scoped PM waiver. Apply RReplace in the canonical graph. Set `replaces` on the new QA record and rewrite every affected `blocked_by` to its successor, preserving reasons. Update `verifies` with the fixes. Preserve prior IDs in history. While waiting for reviewed replacement hold consumers, keep the rejected gate open and block dispatch on stale validation. In lane 4 revalidate and compare rendered Markdown, graph and native edges before retiring the previous gate.

Require no unresolved findings, all implementation outcomes, the final independent result, matching Full command and results, and required merged record PRs before closing the Epic.

Invalidate evidence on new work or head changes. Retain historical verdicts. Apply T9 only to an active Wave. In an implemented Wave invoke F7 and allocate a new fix. Reopen the Epic if the closure check fails later. Only a PM decision may waive a named QA obligation or finding.

**You see.**

- [ ] A merged fix leaves its finding open until the default-branch reproduction passes or the PM waives it. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_qa` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_qa -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Record a final pass at the tested revision. Save `qa-01.png`. Pass when closure succeeds with all other evidence
- [ ] Lane 2. Reject with no finding. Save `qa-02.png`. Pass when transition fails
- [ ] Lane 3. Reject two completed candidate attempts, then test two published rejections independently. Save `qa-03.png`. Pass when the candidate pauses for the PM and only the published pair sets needs-replan
- [ ] Lane 4. Create a re-QA successor. Save `qa-04.png`. Pass when consumer remains held
- [ ] Lane 5. Pass the successor. Save `qa-05.png`. Pass when consumer can proceed
- [ ] Lane 6. Merge a fix only. Save `qa-06.png`. Pass when finding stays open
- [ ] Lane 7. Fail reproduction in active and implemented Waves. Save `qa-07.png`. Pass when only active fix reopens and implemented work gets a fresh fix
- [ ] Lane 8. Waive QA while Full fails. Save `qa-08.png`. Pass when closure fails
- [ ] Lane 9. Advance the tested revision. Save `qa-09.png`. Pass when old proof is stale
- [ ] Lane 10. Omit a required record PR. Save `qa-10.png`. Pass when closure names the missing record

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `qa` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 60 seconds or the local end state exceeds 120 seconds at the median

**Review gate.** The operator reviews PR13 before merge.

- [ ] Copy lane 1 and the failure case from lane 9 into the review evidence directory as screenshots
- [ ] Record a 30 to 60 second terminal video from the initial command through the observed result as `qa-review.mp4`
- [ ] Show the video and screenshots to the operator and record approval for this head

**Merge.**

- [ ] Attach the independent clean verdict and `qa` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR13 under the repository recipe and record the merged commit on `E04-T01` before releasing successors

## Preserve demo and wave review (PR14)

**Depends on.** PR13

Unblocks PR15.

Use `E04-T02` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

The PM needs a demonstration of committed work even while independent QA is pending. A blanket dependency on Epic closure would delay that demonstration.

### Inputs and hand-off

- Confirm PR13 delivered the following result. A merged fix leaves its finding open until the default-branch reproduction passes or the PM waives it
- Give PR15 the verified `demo` fixture and reviewed SHA for its next change, connect nachos and the planning conversation

**Files.**

- [ ] Use `scripts/plan_graph.py` for the primary change and retain its targeted diff
- [ ] Check `references/demo-task.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_demo`

**Build.**

- [ ] `E04-T02-S1` Add a demo predicate over the committed implementation set with no direct QA or epic closure gate. Keep the first commit SHA
- [ ] `E04-T02-S2` Snapshot scope at demo claim and handle triage, trimmed blockers, carry and no-visible-change evidence. Keep the second commit SHA
- [ ] Validate PM checkpoint decisions before closing a wave and advancing the queue. Attach the resulting comparison to the PR

### Implementation contract

Give `<wave>-DEMO` a Wave parent and implementation prerequisites covering all committed todo and done ordinary tasks directly or transitively. Never parent it under an Epic.

Validate demo coverage before scheduling. Preserve the rule for an ordinary task that itself requires QA. The demo does not independently wait for a verdict after implementation lands.

If triage adds work before claim, include the new task. After claim retain the claimed scope. Record later work for the PM review without retroactively changing the demonstration.

At carry, trim unfinished blockers, publish, then evaluate the demo from that accepted revision. A carried Epic keeps its original identity and its historical membership.

In lane 10 also review a final Wave with no successor while an Epic awaits a required QA record PR. After PM approval persist `wave.status = "implemented"` in the graph. Leave its Wave Bead deferred until every child closes or moves by approved carry. On each reconciliation close eligible containers bottom-up without force. Verify the pending Epic closes only on full E2 evidence and the Wave Bead then closes without a second review.

Keep demo delivery, Epic closure and PM wave approval as separate facts. Require the existing wave-review rules for each terminal transition and prevent automatic activation by code merge alone.

**You see.**

- [ ] A pending QA verdict alone cannot hide a demo whose implementation prerequisites have landed. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_demo` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_demo -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Merge all demo prerequisites while QA waits. Save `demo-01.png`. Pass when demo becomes eligible
- [ ] Lane 2. Leave one ordinary task open. Save `demo-02.png`. Pass when demo waits
- [ ] Lane 3. Link directly to QA. Save `demo-03.png`. Pass when validation refuses
- [ ] Lane 4. Add work before claim. Save `demo-04.png`. Pass when demo scope grows
- [ ] Lane 5. Add work after claim. Save `demo-05.png`. Pass when recorded scope stays fixed
- [ ] Lane 6. Carry a task at review. Save `demo-06.png`. Pass when trim occurs in a published revision
- [ ] Lane 7. Try to carry the demo. Save `demo-07.png`. Pass when transition fails
- [ ] Lane 8. Record no visible change. Save `demo-08.png`. Pass when PM gets an explicit result
- [ ] Lane 9. Omit checkpoint approval. Save `demo-09.png`. Pass when wave remains open
- [ ] Lane 10. Insert a new wave after review. Save `demo-10.png`. Pass when only first open wave may activate

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `demo` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 60 seconds or the local end state exceeds 120 seconds at the median

**Review gate.** The operator reviews PR14 before merge.

- [ ] Copy lane 1 and the failure case from lane 9 into the review evidence directory as screenshots
- [ ] Record a 30 to 60 second terminal video from the initial command through the observed result as `demo-review.mp4`
- [ ] Show the video and screenshots to the operator and record approval for this head

**Merge.**

- [ ] Attach the independent clean verdict and `demo` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR14 under the repository recipe and record the merged commit on `E04-T02` before releasing successors

## Connect Nachos and the planning conversation (PR15)

**Depends on.** PR14

Unblocks PR16.

Use `E04-T03` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Route both standalone and Brigade work through the same backend choice. A leftover GitHub issue writer would split execution history.

### Inputs and hand-off

- Confirm PR14 delivered the following result. A pending QA verdict alone cannot hide a demo whose implementation prerequisites have landed
- Give PR16 the verified `nachos` fixture and reviewed SHA for its next change, release the paired readers and rehearse rollback

**Files.**

- [ ] Use `SKILL.md` for the primary change and retain its targeted diff
- [ ] Check `../brigade-mode/playbooks/nachos/sop/head-chef.md` against the result and record the agreement or include the corresponding contract update
- [ ] Cover this case in `scripts/tests/test_plan_graph.py` under the test name `test_adaptor_nachos`

**Build.**

- [ ] `E04-T03-S1` Update planning and Head Chef procedures to revise graph intent from conversation and publish through plan_graph.py. Keep the first commit SHA
- [ ] `E04-T03-S2` Switch Cook, QA, demo and closure instructions to the same execution snapshot with a per-project backend guard. Keep the second commit SHA
- [ ] Add route tests proving graph-first runs use Beads for work and GitHub only for code review and commits. Attach the resulting comparison to the PR

### Implementation contract

Read `.rwp.json` at fetched origin/HEAD before every launch and resume. Fetch its `refs/heads/rwp/<PROJECT>`, pin its SHA and use that revision for plan, demo and execution reads, including `--project-ready`. Use current default-branch code for implementation. An unmarked legacy project requires confirmed absence of the pointer, project plan ref and managed artifacts. For explicit rollback require the reviewed legacy marker and exact frozen ref and SHA described in PR16. Missing access, mixed or incomplete state stops before any issue calls.

Prepare Nachos plan PRs against the pinned plan ref under the Coordinator lock. Require Plan review 1 then 2 with the existing fix and re-review rules, signoff, merge gates and PR11 merged-tree verification before hand-off. Exercise a fresh checkout, an unapproved candidate, a changed business case on main and a stale hand-off. All but a verified current pair must stop.

Choose one Coordinator. In Nachos that role belongs to Head Chef. Executors report through that writer. Give each Cook the public brief, repo instructions, selected ID and accepted revision.

Audit `../brigade-mode/playbooks/nachos/nachos.md` and the shared launch, closure, triage and permission rules. Retain the legacy launch anchor or update `../brigade-mode/scripts/tests/model/WaveCycle.mutations.toml` with the equivalent rule. Cover both routes in `../brigade-mode/scripts/tests/test_demo_ready.py` and run `just check --only brigade-models` from the repository root.

Audit `planning.md`, `cook-run.md`, `cook-closing.md`, `qa.md` and `head-chef.md` under the Nachos SOP. Replace issue-specific reads, mutations and completion assumptions on the opted-in route.

Keep PR checks, code review, branches and landed commit verification on GitHub. Reject any issue fallback if br fails. Test with a recording provider and offline public data.

Keep the new path gated until the paired release. Compare the second session with the first using the same project and execution export. Verify the diff contains only the requested amendment.

**You see.**

- [ ] A second planning session changes a wave goal while an existing claim, its evidence and its PR still resolve. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py'` from the repository root
- [ ] Confirm `test_adaptor_nachos` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_plan_graph.py' -k test_adaptor_nachos -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Run planning twice on one fixture. Save `nachos-01.png`. Pass when second session reuses prior identities
- [ ] Lane 2. Add a draft by conversation. Save `nachos-02.png`. Pass when no executable Bead leaks
- [ ] Lane 3. Read the active queue through Head Chef. Save `nachos-03.png`. Pass when selection matches standalone
- [ ] Lane 4. Start a Cook. Save `nachos-04.png`. Pass when only its selected brief is required
- [ ] Lane 5. Start QA. Save `nachos-05.png`. Pass when verified implementation set matches
- [ ] Lane 6. Start a demo. Save `nachos-06.png`. Pass when no QA verdict is requested
- [ ] Lane 7. Run Epic Check. Save `nachos-07.png`. Pass when closure uses the same evidence
- [ ] Lane 8. Select a legacy plan. Save `nachos-08.png`. Pass when old GitHub route remains intact
- [ ] Lane 9. Mix backend markers. Save `nachos-09.png`. Pass when route stops before writes
- [ ] Lane 10. Record attempted issue calls. Save `nachos-10.png`. Pass when graph-first trace has none

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `nachos` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 60 seconds or the local end state exceeds 120 seconds at the median

**Review gate.** The operator reviews PR15 before merge.

- [ ] Copy lane 1 and the failure case from lane 9 into the review evidence directory as screenshots
- [ ] Record a 30 to 60 second terminal video from the initial command through the observed result as `nachos-review.mp4`
- [ ] Show the video and screenshots to the operator and record approval for this head

**Merge.**

- [ ] Attach the independent clean verdict and `nachos` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR15 under the repository recipe and record the merged commit on `E04-T03` before releasing successors

## Release the paired readers and rehearse rollback (PR16)

**Depends on.** PR15

Unblocks program closure.

Use `E04-T04` in `pascalandy/skills`. Work from current main after the listed predecessors land.
Use `authoring/andy/rolling-wave-planning` as the base for the paths below. Keep generated copies in the same PR.

### Why this step exists

Move the shared major only when both consumers and a recovery route are ready. Mixed releases cannot safely interpret new validation receipts.

### Inputs and hand-off

- Confirm PR15 delivered the following result. A second planning session changes a wave goal while an existing claim, its evidence and its PR still resolve
- Give the Coordinator the paired release, compatibility evidence and the independently verified rollback transcript

**Files.**

- [ ] Use `SKILL.md` for the primary change and retain its targeted diff
- [ ] Check `../brigade-mode/SKILL.md` against the result and record the agreement or include the corresponding contract update
- [ ] Update `scripts/plan_graph.py`, `scripts/tests/test_plan_graph.py`, `references/graph.schema.json` and `references/project-graph.schema.json`. Preserve `references/graph-v5.schema.json`
- [ ] Cover this case in `scripts/tests/test_beads_cli.py` under the test name `test_adaptor_release`

**Build.**

- [ ] `E04-T04-S1` Set the paired release to 6.0.0 if main still carries 5.x and update the schema, release checks and compatibility fixtures together. Keep the first commit SHA
- [ ] `E04-T04-S2` Document installation, explicit opt-in, legacy maintenance, rollback and support boundaries for the pinned CLI. Keep the second commit SHA
- [ ] Run an independent end-to-end rehearsal on a public synthetic project from legacy import through two replans and a fresh checkout. Attach the resulting comparison to the PR

### Implementation contract

Re-read `references/versions.md`. Before bumping, archive the exact 5.0.0 wave schema in `references/graph-v5.schema.json` and test its historical reader. Extend `release_files()` to compare and synchronize both current schema_version constants and the Brigade header. Change the test fixture to copy the project schema too. Assert the dry run names all three derived files, leaves the archive untouched and returns zero changes on repetition after sync.

Bump the authored Rolling Wave header once. Run `uv run scripts/plan_graph.py --sync-version` from that package to derive the other release locations.

Check `--release` and `--brigade-version` with matching and mismatched readers. Keep fixtures for v1, integer v2 and the prior major. Reject an unknown future major without mutation.

Use an isolated installed copy for the rehearsal. Start with one active branch, a draft, a legacy issue export and a small language picker. Approve a rename, then move unfinished work to a later wave.

Compare all permanent IDs, owned links, comments, verdicts and PR evidence in a second checkout. Prove release refusal on drift and verify opt-out before any live conversion.

Before claims, roll back by freezing writers, archiving the verified export and plan history, restoring legacy inputs and changing the pointer through a reviewed default-branch PR to explicit legacy mode with the archived ref and SHA. Accept that ref only as frozen history. Require exact readback and a reconciled legacy inventory before re-enabling legacy writes.

For a rollback after claims, freeze dispatch, export current history and reconcile new events into a reviewed recovery revision. Never restore an obsolete snapshot over newer execution.

**You see.**

- [ ] A fresh agent can find one eligible brief, verify its prerequisites and reconstruct its publication without chat history. Attach the observed output

**Verify, unit.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py'` from the repository root
- [ ] Confirm `test_adaptor_release` ran, retain the failure against the prior behavior and the passing result at the reviewed head

Run `uv run --no-project python -m unittest discover -s authoring/andy/rolling-wave-planning/scripts/tests -p 'test_beads_cli.py' -k test_adaptor_release -v` for focused replay.
Use a new temporary ACME tree for each case from PR01's `acme_plan` factory. Capture stdout, exit code and file changes. Run from the repo root with br 0.7.6 for Beads cases.
The review gate below concerns operator approval. Independent technical review applies to every PR.

**Verify, live.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked. Ten verification lanes at the PR head.

- [ ] Lane 1. Regression lane against trunk. Check both installed headers and release output. Save `release-01.png`. Pass when versions agree
- [ ] Lane 2. Run a mismatched Brigade reader. Save `release-02.png`. Pass when hand-off fails
- [ ] Lane 3. Open a legacy v5 project. Save `release-03.png`. Pass when old route is readable
- [ ] Lane 4. Attempt unsupported migration. Save `release-04.png`. Pass when original source remains intact
- [ ] Lane 5. Render without br. Save `release-05.png`. Pass when Markdown preview still works
- [ ] Lane 6. Publish without br. Save `release-06.png`. Pass when action fails before writes
- [ ] Lane 7. Import clean tracked data. Save `release-07.png`. Pass when ready set is exact
- [ ] Lane 8. Repeat an approved replan. Save `release-08.png`. Pass when second run is stable
- [ ] Lane 9. Revert an untouched migration. Save `release-09.png`. Pass when legacy checkout still validates
- [ ] Lane 10. Replay a post-claim rollback drill. Save `release-10.png`. Pass when new evidence is retained

**Verify, perf.** Tests alone are not sufficient verification. A PR is verified only when its unit, live, and perf boxes are all checked.

- [ ] Metric. Measure elapsed seconds for legacy `--hitl` on both revisions, the `release` operation and the full lane 1 result
- [ ] Probe. Time five alternating trunk and head pairs on the same machine with `time -p`, resetting fixture state before each sample
- [ ] Baseline. Capture the first trunk measurement and the median of its five runs before interpreting head results
- [ ] Rule. Fail if the common median grows by over 25% and over 0.2 seconds, or the new local operation exceeds 60 seconds or the local end state exceeds 120 seconds at the median

**Review gate.** The operator reviews PR16 before merge.

- [ ] Copy lane 1 and the failure case from lane 4 into the review evidence directory as screenshots
- [ ] Record a 30 to 60 second terminal video from the initial command through the observed result as `release-review.mp4`
- [ ] Show the video and screenshots to the operator and record approval for this head

**Merge.**

- [ ] Attach the independent clean verdict and `release` evidence at the exact reviewed head SHA
- [ ] Record applicable bot findings and dispositions or confirm there were none
- [ ] Compare patch IDs on current main after rebase. Recheck the head, signoff and all affected evidence
- [ ] Land PR16 under the repository recipe and record the merged commit on `E04-T04` before releasing successors

## Close the program

- [ ] Verify the 16 landed PRs against the tracking Task IDs and actual default-branch commits
- [ ] Rebuild the execution store from the accepted Git tree in a clean location and compare identifiers, comments, parents, blockers and readiness
- [ ] Require a complete proof bundle for every checked box and an empty list of outstanding operator gates
- [ ] Close each Epic and Wave after its children. Check the ready list and all remaining open records before closing the root
- [ ] Have the Coordinator update late stack merges and deliver the final report with release, migration, rollback and known limitations

## Appendix A. Prototype evidence

### Identify the tested boundary

The reference checkout is `pascalandy/skills` at `4eb13285ea1fd1e62a1b14bf73355fe3242fe0a7` on the `beads-adaptor` planning branch before the plan commit.
The tested binary is upstream `br 0.7.6` for Linux amd64. The release tag resolves to `ad4212f562ca59864946b8620c1361f0933ee4a8`.
The archive SHA-256 matched `56baae2df5e7cc6f6537e05fd5f560192a9d5ceb02659c61b10b9610b45eb3ef`.
The following probes used disposable Git repositories. They exercise the CLI independently of any proposed Python change.

### Reproduce a readiness transition

Run in an empty temporary directory with `git`, `jq` and the pinned binary on PATH.

```sh
git init -q
br init --prefix ba
p=$(br create -t epic 'Plan' -s deferred --json | jq -r .id)
a=$(br create --parent "$p" 'A' --json | jq -r .id)
b=$(br create --parent "$p" 'B' --deps "blocks:$a" --json | jq -r .id)
br ready --json | jq 'map(.title)'
br close "$a" --reason merged --json
br ready --json | jq 'map(.title)'
br reopen "$a" --json
br ready --json | jq 'map(.title)'
```

The observed titles were `["A"]`, `["B"]`, then `["A"]`. The parent remained deferred throughout.
The first result rules out a hold based only on the parent. The next two show which direction the blocker points.

### Reproduce structure and recovery limits

| Observation in 0.7.6 | Consequence for the adapter |
| --- | --- |
| Five nested records were accepted with `--parent` | Keep all five levels and store returned physical IDs |
| A parent with a deferred unfinished child refused closure | Complete or explicitly dispose of every child first |
| Repeating `--external-ref` failed with exit 7 | Read the existing key after an ambiguous create |
| `br list --json` returned an object with `issues` | Require completeness before computing a diff |
| `br show ID --json` returned an array | Validate cardinality and the requested ID |
| `br ready --json` returned an array | Compare ID sets independently of priority order |
| A fresh directory with just configuration, metadata and issues restored the frontier | Keep the database, locks and base cache local |
| Replacing 59 characters with one failed without explicit force | Guard a reviewed description-only rewrite against stale data |
| An explicit flush after automatic export reported zero new rows | Compare the actual export instead of counting flush operations |

The smoke tests establish CLI behavior only. The graph reader, transactional publication, QA integration and conversation workflow remain implementation work.
A new binary, platform, workspace configuration or changed command shape needs its own probe before support expands.

## Appendix B. Alternatives rejected

### Keep one planning authority

Making the generated plan editable alongside a graph creates two explanations of the next Wave. A later session could accept a prose amendment while preserving old blockers.
Use one canonical graph after opt-in. A Coordinator reads the conversation and the latest accepted graph, presents a scoped diff, and records the approved revision.

### Reuse the existing entry point

A second top-level adapter would have to reproduce queue, version and receipt checks. Keep the orchestration in `plan_graph.py` so preview and publication share validation.
Private functions can separate rendering, intent comparison and command execution. Add no daemon, network service or new mandatory library.

### Preserve the source document

The business case anchors traceability. Regenerating the business case would let plan edits rewrite the original request.
Hash its bytes as an input and link its sections from the graph. A deliberate source revision requires a separate review and fresh validation.

### Use the supported write interface

A direct JSONL editor would need to reproduce the CLI's history, relationship checks and database synchronization. Use br for mutations and Git for publication.
Keep tracked exports inspectable and portable. Treat failed import, rejected mutation or mismatched readback as a failed publication.

### Preserve execution across sessions

Recreating issues at every replan would discard references to discussions and reviews. Use stable external keys and patch only the owned fields that changed.
A worker can then retain a claim when an unrelated decision changes. A change to its actual scope requires a coordinated stop and hand-off.

### Separate containment from scheduling

A Task belongs to its Epic regardless of which other Task must finish first. Parent links cannot express this prerequisite and a closed parent would be the wrong gate.
Use one parent per record and `blocks` for work prerequisites. Keep informational traces separate to avoid artificial cycles.

### Use one authority for assignments

Atomic claim within one local database cannot arbitrate independent clones. Accept a claim only after its publication wins the shared ref update and the Coordinator acknowledges it.
No executor begins on the strength of an unpublished local claim. A lost response is resolved against the accepted revision before reassignment.

### Retain a compatible reader

An in-place rewrite of every existing plan would make adoption irreversible for users on older readers. Keep the legacy Markdown route available and migrate one reviewed copy at a time.
Do not infer a successful migration from the presence of a `.beads` directory. Require a valid backend marker and complete publication manifest.

## Appendix C. Risks

| Trigger | Owner | Required response |
| --- | --- | --- |
| Missing original prose | PR05 | Halt promotion and name every uncovered source span |
| Edited generated view | PR06 | Surface the changed path and port the intended change through the graph |
| Unexpected workspace | PR07 | Stop before mutation and report the resolved location |
| Duplicate or missing binding | PR08 | Reconcile the last accepted manifest and closed records |
| Partial CLI write | PR09 | Inspect the candidate by external key or rebuild from the accepted tree |
| Local holds drift | PR10 | Fail dispatch and preserve the user's separate hold |
| Concurrent update | PR11 | Discard the losing candidate and recompute against the new base |
| Unverifiable landing | PR12 | Keep the claim and request provider readback |
| Rejected final QA | PR13 | Open the finding chain and require a new scoped result |
| Carry leaves a demo blocked | PR14 | Correct the committed scope before asking for the demo |
| Legacy issue calls remain | PR15 | Fail the opted-in integration test and audit the route |
| Unsupported release pair | PR16 | Hold hand-off and use the last compatible reader |

### Test representative scale

Use a synthetic language-selection initiative. Include an active Wave, five later drafts, four Epics, 31 implementation Tasks, eight QA tasks and one demo in the active Wave.
Build the 31 Tasks in groups of eight, eight, eight and seven. Give each Epic two QA tasks with at most eight scenarios per task.
Include one root implementation Task, a fan-out, a join, cross-Epic dependencies and repeated decision references.
Generate an acyclic stress variant with 116 unique hard edges. Add only earlier prerequisites and exclude QA from the demo's direct blocker list.
Record the actual batch count and compare both readers on the same input. Do not force a target batch count by adding fake dependencies.
Measure cold import, initial publication, single-title update, no-op replan and fresh checkout separately. Report median, individual samples, CLI invocation counts and environment.
Use the small fixture for the per-PR budgets. Establish a separate observed baseline before setting any large-project service target.

## Appendix D. Links and reading list

- [Rolling Wave rules at the inspected revision](https://github.com/pascalandy/skills/blob/4eb13285ea1fd1e62a1b14bf73355fe3242fe0a7/authoring/andy/rolling-wave-planning/SKILL.md) define IDs, task limits, roles and the queue
- [Reader and graph writer](https://github.com/pascalandy/skills/blob/4eb13285ea1fd1e62a1b14bf73355fe3242fe0a7/authoring/andy/rolling-wave-planning/scripts/plan_graph.py) contain `graph_of`, `check`, `hitl`, `readiness`, `next_step` and `main`
- [Version rules](https://github.com/pascalandy/skills/blob/4eb13285ea1fd1e62a1b14bf73355fe3242fe0a7/authoring/andy/rolling-wave-planning/references/versions.md) govern joint release and historical receipts
- [State machines](https://github.com/pascalandy/skills/blob/4eb13285ea1fd1e62a1b14bf73355fe3242fe0a7/authoring/andy/rolling-wave-planning/references/state-machines.md) specify S01 through S15, T1 through T10, E2 and D1 through D3
- [Current brief format](https://github.com/pascalandy/skills/blob/4eb13285ea1fd1e62a1b14bf73355fe3242fe0a7/authoring/andy/rolling-wave-planning/references/wave-file.md) supplies the acceptance and evidence fields
- [Current synchronization](https://github.com/pascalandy/skills/blob/4eb13285ea1fd1e62a1b14bf73355fe3242fe0a7/authoring/andy/rolling-wave-planning/references/github-sync.md) identifies legacy issue fields to preserve
- [Nachos Head Chef](https://github.com/pascalandy/skills/blob/4eb13285ea1fd1e62a1b14bf73355fe3242fe0a7/authoring/andy/brigade-mode/playbooks/nachos/sop/head-chef.md) identifies the Coordinator in this route
- [Beads Rust release](https://github.com/Dicklesworthstone/beads_rust/releases/tag/v0.7.6) supplies the tested binary
- [Pinned upstream README](https://github.com/Dicklesworthstone/beads_rust/blob/ad4212f562ca59864946b8620c1361f0933ee4a8/README.md) describes the CLI and sync boundary
- [Pinned CLI definitions](https://github.com/Dicklesworthstone/beads_rust/blob/ad4212f562ca59864946b8620c1361f0933ee4a8/src/cli/mod.rs) supplement the installed subcommand help

Use `how` on PR01, PR08 and PR15 to trace readers and consumers. Use `interrogate` on PR11 if a competing publication protocol changes the concurrency guarantee.
Keep a local decision log with timestamp, phase, decision, reason, evidence and result under `show-me-your-work`. Publish only public evidence.

## Appendix E. Implement the graph contract

### Map planning records to Beads

| Logical key | Parent | Beads type | Execution policy |
| --- | --- | --- | --- |
| `PROJECT` | none | epic | Deferred container with project summary |
| `D001` | Project | task | Deferred decision with related targets |
| `W01` | Project | epic | Deferred container until all children close or move |
| `E01` | Wave | epic | Current Wave parent with earlier memberships in the graph |
| `E01-T01` | Epic | task | One claim and one implementation PR |
| `E01-T01-S1` | Task | task | Deferred commit step closed by its Task owner through the Coordinator |
| `E01-QA1` | Epic | task | Independent QA evidence and verdict |
| `W01-DEMO` | Wave | task | Demonstration of committed implementation scope |
| `E01-F01` | Epic | bug | Deferred QA finding with a linked fix and `rwp-finding` |
| `E01-X01` | Epic | task | Deferred discovery with reporter, evidence and `rwp-discovery` |

Reserve `rwp-<kind>` labels for distinction. Prefix all external references with the immutable project key. Keep human-readable names in titles and briefs.
Store decision status, date, context, alternatives, rationale, consequences, target IDs and supersession. A replacement decision receives a new ID and retains its predecessor.
Keep next counters for Wave, Epic, Decision, finding, discovery, Task, QA and Subtask in their respective scopes. Validate against retired as well as current IDs.
Store the project's objective, stakeholders, acceptance measures, constraints, exclusions, open questions, QA environment, limits and policy in the graph.
The graph owns Wave review status. An implemented Wave can have an open Epic pending QA evidence. Keep its Bead deferred until the last child closes or moves. Never force closure or infer Wave status from this container.
Store each Wave's goal, ordered exit criteria, owner class, stage, selection, slug, release history and membership. Allow partial drafts and forbid hand-off of drafts.
Give each Epic traces, current problem, intended outcome, executor, verification scope and Full check requirements.
Include in every executable brief the current state, desired result, traces, contract, acceptance checks, verification commands, exclusions, traps, executor, file scope and prerequisites.
Keep QA scenarios, tested IDs, environment, evidence expectations and independent role in QA briefs. Give the demo an audience, path through the change and expected result.
Preserve every other required legacy brief field in the schema. Require a lossless mapping or a named migration refusal for each legacy section.

### Distinguish the graph from the execution snapshot

Keep structural disposition, carry history, checkpoint decisions and intended relationships in the graph. Store observed claims, progress, verdicts, comments and delivery evidence in Beads.
Derive effective state from the accepted pair. A completed Task displays `done` only after a verified outcome. A drop requires coordinated edits in both views.
Record each closed occurrence with its historical title, brief snapshot, wave, destination and accepted revision. Never rewrite a historical occurrence to match a later edit.
A continued Epic has one live Wave parent. Change that parent via `br update ID --parent NEW_ID --json` only after prior work ends and membership is unambiguous.
Refuse a split across two simultaneous live Wave parents. Preserve the source occurrence and explicitly split scope into distinct new identities if the PM requests parallel outcomes.
A Task cannot move to a different Epic. Drop it with a reason, allocate a replacement and update all affected references together.

### Bind validation to actual inputs

Compute SHA-256 over canonical UTF-8 JSON using sorted object keys, compact separators, original array order and no nonfinite numbers.
For each Wave include applicable project constraints, source digest, linked decisions, live definitions, occurrences, relevant dependency contracts, QA policy, selection and reader release.
Keep receipt fields, execution progress and generated output hashes outside that input to avoid self-reference and claim-induced invalidations.
Keep `created_with` immutable. Only preparation changes `planned_with`. Successful preparation or revalidation records `validated_with` and the input digest.
Keep v5 `wave_digest` behavior for old Markdown. No read, diff, preview, issue sync or execution event may renew an outdated receipt.
Require current validation for release of work. Recompute before every claim and compare the accepted export digest with the manifest.

### Reconcile the frontier

Start from all managed Task, QA and demo records by kind, including Tasks with Subtasks. Apply structural holds before considering native dependencies. Compare the resulting eligible set with managed IDs in `br ready --json`.
Unrelated issues in a shared database can appear in the raw list. Select the managed external references from the full inventory first. Refuse unexplained managed entries or omissions.
Close a blocked record only after native prerequisites permit the transition. For a planned drop remove obsolete owned edges in the same unpublished candidate before closing.
A retained manual edge can further restrict eligibility. Report that edge and honor it. Never remove it or open a dependent merely to match an expected count.
Keep a human task deferred from agent dispatch. Accept its completion only with the designated person's evidence. Recompute holds on every execution event.
After an operator hold, clear only the adapter's own reasons. Record explicit operator releases as separate events. A direct out-of-band mutation triggers reconciliation.

### Follow a replan through two sessions

1. Read ACME's accepted graph and matching Beads snapshot. The PM wants a language selector and French fallback. D001 records the fallback rule
2. Prepare W01 with E01, three implementation Tasks, one QA task and the Wave demo. Keep W02 draft. Place S1 and S2 under E01-T01
3. Add blockers from T02 and T03 to T01. QA verifies all three. The demo depends on T02 and T03 and covers T01 transitively
4. Validate and publish. Expect only E01-T01 in the managed frontier. Claim it and record S1 evidence
5. Resume in a fresh session. The PM changes the display wording of the later draft and adds D002. Preserve the active claim, S1 evidence and all physical IDs
6. Edit an active acceptance check in a separate rehearsal. Expect stale validation and a held hand-off until review and revalidation complete
7. Finish S2 and verify the merged PR. Close T01 with evidence. Expect T02 and T03 together only if their writes are disjoint
8. Complete both. Observe QA and demo together. Reject QA with a finding. The demo remains independent. Require a passing successor before Epic closure
9. Publish the checkpoint and reconcile a fresh checkout. Compare the original graph permalink, current task identity, execution history and new frontier

### Restore an accepted revision

Inspect the remote plan ref and the latest accepted event keys first. Stop new writes and confirm no live successor owns an interrupted claim.
Import a clean export with `br sync --import-only --json` in an isolated copy. Compare complete inventory, manifest bindings, typed edges, descriptions and comments.
When the accepted Git snapshot is coherent, discard only the failed disposable candidate. Recompute changes against that snapshot.
When newer execution evidence exists, retain it separately, reconcile every key and publish a forward recovery revision. Never force an older database over newer work.
When a collision, stale claim or missing proof cannot be reconciled, report the affected IDs, last accepted SHA and missing evidence. Keep affected work held.
