# Project planning and optional Beads execution

## Choose the backend first

Set `CLI` to the installed `scripts/plan_graph.py` and use it with `uv run`. Read its `--help` for inputs. Before launch, resume, triage, planning or issue access, run `--route-project <repository-root>`. This reads the fetched default branch and the project ref. Pin both returned SHAs. A local Markdown file or SQLite database cannot select the backend.

- On `graph`, [plan without an execution engine](#plan-without-an-execution-engine). No executor may start from this result
- On `legacy`, use the existing Markdown and GitHub issue procedures. Keep 5.x receipts until preparation or revalidation
- On `beads`, follow this page for every role. It replaces Markdown edits, issue calls, labels, hand-off commands and sync steps everywhere in the skill. Keep the planning checks, PM decisions, independence, review gates, delivery rules and evidence requirements
- On error, stop dispatch and writes. Report the last accepted SHA, conflicting paths or IDs and missing proof. Resolve access, mismatched releases, pending review or missing history first. Never fall back to GitHub issues. An initial reservation or missing publication permits only the approved bootstrap procedure below

## Plan without an execution engine

For a new project, keep `plan/00-business-case.md` and `plan/project.graph.json` on the default branch. Use the [schema](project-graph.schema.json) and the [ACME example](../scripts/tests/test_plan_graph.py) in `project()`. Set the project slug, repository and business case SHA-256. Omit `backend` and `.rwp.json`. Keep legacy wave files and Beads exports out of this plan. Existing projects with neither a graph nor a pointer keep the v5 reader.

Edit the graph, review the scope and decisions with the PM, then run these commands from the project root. Choose an empty destination outside the project for the preview.

```sh
uv run "$CLI" --prepare-project plan/project.graph.json --wave W01
uv run "$CLI" --preview-project plan/project.graph.json --output "$PREVIEW"
```

Repeat preparation for affected ready Waves. Review the generated Markdown and dependency indexes, then commit the approved graph through the normal plan review. Keep previews out of Git. After publication, check `--route-project` in a fresh checkout. Expect `graph`, the default branch SHA and `agent_ready: false`. Stop here. Planning requires no Beads installation, registry or issue access.

## Opt in one project

Support requires Git, uv and the tested Linux amd64 `br 0.7.6` binary from [beads_rust](https://github.com/Dicklesworthstone/beads_rust/releases/tag/v0.7.6). Verify the release archive and `br --version`. Remove inherited Beads overrides. Rehearse in a disposable repository first. Run the paired release check as in [versions](versions.md). Preview and ordinary legacy maintenance work without br. Routing a project with a frozen Beads archive requires br to verify that archive.

1. Obtain explicit PM approval for this project. Select one Coordinator. Freeze writers and launchers. If you already have a project graph, skip to step 3
2. For a legacy plan, archive the original plan, issue history and dated provider export. Reconcile assignments and work on a copy. Resolve any differences between the Wave table and the wave files before import. Run `--import-legacy legacy/plan --output candidate --issue-export evidence/issues.json`. Use the supplied directory only as input. Resolve every unmapped line, missing approval or ambiguous issue in a reviewed copy. Compare original prose, receipts, counters, decisions, links and every disposition with the report and `migration.source`. A preview without required history is permanently offline. Repeat conversion with complete evidence. Never commit the raw provider export
3. For a graph on the default branch, prepare the ready Waves and approve the final graph there before switching. Save that exact revision and business case outside the checkout. For a new project, [prepare the graph](#plan-without-an-execution-engine) first
4. Through a reviewed default-branch PR, retain `plan/00-business-case.md`, move the graph off the default branch or retire the legacy plan inputs and add a pointer like this. Set workflow to `nachos` for a Brigade run. Reserve the named branch for the Coordinator

```json
{"backend":"beads","project":"ACME","plan_ref":"refs/heads/rwp/ACME","minimum_reader":"6.0.0","workflow":"standalone"}
```

5. In a clean worktree with full history at the default SHA place the approved graph at `plan/project.graph.json`. For direct legacy imports, prepare the ready Waves. Publish with `--expected-head absent`, including the same historical export for the first migration. In Nachos use the staging procedure below. A pointer by itself never authorizes execution

When the switch removes a graph, the first publication checks the SHA-256 of its canonical JSON against the last graph on the default branch before removal. Nachos checks at reservation and staging. On mismatch restore the revision named in the error. Publish it unchanged, then review any new change separately, including activation of an inactive Wave.

The export is a UTF-8 object containing `repository`, full commit `head`, `complete: true` and `issues`. Include open and closed issues with integer number, title, body, state, state_reason, labels, assignees, comments (author, date, body) and prs (repository, number, head, merged SHA or null, URL in `url`). Use `open` or `closed` for `state`. For REST `state_reason`, use `null`, `completed`, `not_planned` or `duplicate` in lowercase. The importer also accepts the GitHub CLI field `stateReason` and normalizes its case. Review every field for public use before migration. A duplicate or not-planned closure needs a disposition and cannot prove delivery.

The v5 QA line `Output after the QA issue is ready` maps to `output`. Keep the instructions for reporting results separate from `Evidence handoff`.

In the reviewed migration copy, name each designated human on a separate `- Human: <owner>` line. Keep completed briefs as `State: done` in their original Wave. Move unmapped prose into a mapped field without losing its meaning, then repeat the comparison. A completed human task can use a recorded outcome from its designated owner. For closed QA provide completion evidence and exactly one verdict label (`qa:accepted`, `qa:accepted-with-findings` or `qa:rejected`). A rejection never counts as a pass. Keep rejected gates deferred until a successor passes or receives a scoped waiver. Only a rejection can have a verdict label while still open. For an explicit waiver, use an accepted Decision with `- Decision: PM approved waiver` and name the QA ID under `Affects`. Preserve the original approval evidence. Closed findings and discoveries retain their dispositions. Resolve unmapped open discoveries, QA findings and replanning requests through legacy triage before importing again. Only a matching report can carry an open discovery or QA finding label. Only an Epic or finding can retain `needs-replan`. A QA dropped with its Epic has a drop reason and no verdict. It does not count as a PM waiver. The importer names the unresolved issue. A historical Epic closure still needs the E2 evidence below.

For each imported QA verdict requiring a record PR, authenticate the historical report and submit a `record-pr` event with `verdict_key` set to `legacy-<issue number>`, the original tested SHA in `revision` and the matching merged PR. A rejected verdict retains its own record obligation after replacement. A waiver cannot overwrite a recorded verdict. Schedule a fresh independent final QA and Full check if the imported evidence cannot establish E2. Keep the Epic open if required proof is missing.

When a legacy Task marked `done` has a duplicate or not-planned closure, reconcile the migration copy first. Mark the Task `dropped` with the reason and update its dependents. A replacement Decision alone cannot establish delivery.

## Revise the plan in conversation

1. Pin the accepted plan in its own clean worktree. Read the graph and `--project-hitl`, `--project-next` and `--project-ready` with that graph and `--expected-head` at the same SHA. Use the current default branch for implementation. Treat the projected Markdown and dependency indexes as read-only. Preserve claims, historical occurrences, accepted decisions and counters
2. Translate the PM's request into a small change to the graph. For “change the wording for next time”, edit the draft goal, retain its slug and add a new Decision only if a choice changed. Show the exact scope, affected IDs and blockers, obtain checkpoint approval and retain the reason. For a new idea append an inactive draft and stop after publication. Keep the active Wave first among open non-parked rows
3. Write complete self-contained briefs from [wave file](wave-file.md). Keep dependency reasons and checks verbatim. Use one current occurrence per Task, QA or demo. For carry, stop work, preserve the outgoing title, snapshot, revision and destination, and place the same ID in the receiving Wave. When marking a live occurrence done, copy its exact accepted brief into the snapshot and use the accepted plan SHA as its revision. Keep one live Epic parent. A draft listing alone never moves a completed Epic. When continuing work, a later non-parked draft or ready Wave of the same Epic may hold the final QA if it verifies the earlier work too. This includes a new QA after rejection, even when no Task carries. To reopen a closed Epic, prepare a ready Wave with new work and record any approved size exception in the same change. Trim the old demo and publish before evaluating it. A change of Epic requires a reasoned drop and a new ID. Rewire all references. Keep retired IDs and increase scoped counters
4. Reconcile a changed business case only from reviewed default-branch bytes. Copy that file alone, update its digest and review affected work. Recheck the whole plan. Run `--prepare-project` for changed planning or `--revalidate-project` to renew validation only, with the graph and one `--wave`. Repeat for affected ready Waves. An execution event never renews validation. Advancing Epic counters alone leaves the receipt intact. Replace a rejected QA only with a later QA in the same Epic and rewrite every consumer before preparation
5. Use `--preview-project` with a separate empty output folder for unverified prose. Use `--publish-project` with the pinned head and `--dry-run` to examine operations. Never promote preview files. For a refused shorter description, inspect the exact UTF-8 before and after strings. Obtain an accepted Decision targeting only that ID with `field` equal to `description` and exact `before_sha256` and `after_sha256`. Stop the old assignment before changing its scope. Release all active Task and QA assignments in an Epic before changing its outcome, verification contract or parent
6. After standalone PM approval publish the reviewed graph against the pinned head. For Nachos use the gates below. Read back a fresh copy of the accepted revision, announce its SHA, Wave, current validation and `agent_ready` to the executors. Hand off only IDs in the reconciled frontier after published assignment. If the head changes, fetch and repeat from step 1

After a compatible reader upgrade, inspect `--project-hitl` at the accepted revision. The reader verifies the recorded files, receipts and identity bindings. It recalculates holds on publication because scheduling rules can change across releases. No work is available until you run `--revalidate-project` for each ready Wave and publish with the new reader. Keep the original creation and planning versions. A newer graph or a different major requires a compatible reader or a reviewed migration.

## Nachos review

Previews and staged candidates never authorize execution. Review their operations, then use the accepted revision for readiness.

Head Chef is the only Coordinator. Use the protected registry below. First use `--stage-project` with expected head `absent` to reserve a non-executable baseline, then stage against that returned SHA even if the default branch advances. Reconcile any changed business case before staging. For later plans stage against the accepted plan SHA. Open a PR from the returned review branch to the named plan ref. Hold all writers. Apply Plan review 1 then 2, signoff, Checks, Judgment and repository merge rules. On rejection or substantive drift, verify the provider outcome and archive the rejected review outside the project.

After an interrupted reservation, retry with the same protected registry and expected head `absent`. Only a remote revision matching the recorded reservation can be recovered. A mismatch requires reconciliation. Never delete the branch to retry.

If the candidate is unmerged and the remote plan still equals its base, put `abandon_review` in the protected registry with the exact `candidate` and `base` SHAs and `merged` set to false. Run `--stage-project` against that base and verify the `abandon` result. Remove the receipt, then stage the revised graph and repeat both reviews. Retain the private review file throughout. A merged candidate or changed base requires reconciliation before further writes.

Record the verified provider receipt in `plan_review` with the candidate SHA, merged `head`, ordered `reviews` array [1, 2] and true booleans `signoff`, `checks`, `judgment` and `merged`. In the fresh merged worktree run `--publish-project` against that merged SHA. This checks the reserved base, graph and exact tree, then records acceptance in the adjacent private review file. It cannot merge or bypass review. Keep that file with the run registry across sessions.

If the business case changed after the candidate merged, submit the reviewed graph and merge receipt unchanged. A `recovery_base` result keeps execution suspended. Copy the current business case into the planning checkout, correct the graph and revalidate it. Stage against that exact base and obtain both reviews on the correction before acceptance.

## Assign and record

Use `RWP_REGISTRY` only in the trusted Coordinator process. Set it to the real absolute path of an owner-only JSON file outside the worktree in a protected directory. Keep both the registry and its JSONL session log mode 0600. The Coordinator authenticates the orchestrator and provider records independently before writing them. Never accept paths, identities, approvals or receipts from the proposed executor. Protect this process as the sole holder of push authority. A local file cannot authenticate its own author.

- Set `project` to the exact slug in the reviewed pointer. Claims, events and replays must use that project’s registry. Include `coordinator`, absolute `session_log`, `sessions` and `proofs`. Key sessions by executor. Each value gives the orchestrator session `id`, `live`, `target` and unique `request` key
- Run declared needs only as the authorized executor in its environment. Write one JSONL object per check with evidence key in `evidence`, executor, session, request, target, head, check and integer exit. Never put secrets in a check or run it from the publisher
- Pipe one claim to `--claim-project` with the graph, pinned head and trusted `--session-log`. Use the full actual head instead of SHA. Supply an empty list when there are no needs

```json
{"key":"claim-001","target":"E01-T01","executor":"alice","head":"SHA","needs":[{"what":"French catalog","check":"test -f fr.json","exit":0,"evidence":"run-001"}]}
```

A failed check publishes a hold. Retry at the new head with a fresh request and proof. Do not begin before the Coordinator acknowledges the accepted claim. Give the executor its brief, ID, repository rules and pinned revision. Include the returned PR body references and search the linked export by external reference. Use GitHub for branches, commits, PRs, review and verification only.

When replaying a claim, `result` records the original outcome. Acknowledge it only when `assignment.current` is true and its assignee and session still match the live executor. A transfer, release or completion makes the old claim historical.

For `--record-event`, pipe one object with unique key, target, actor, kind, payload and evidence. Before submission, map its key in `proofs` to the accepted `head` and `sha256` of the exact canonical request. Use UTF-8 JSON with sorted keys, compact separators, literal Unicode, original array order and no final newline. Verify the author, session, evidence, reviewed head and provider outcome before attesting. Repeat the identical request after uncertain delivery. A conflicting key stops the writer.

A designated human works without a claim. If the brief declares `needs`, rerun each check before every `step` and again before `complete`. Set `sessions[actor]` to the live session, task and new event request key. Record fresh evidence in the protected log using the actor as `executor`. Include the same top-level `needs` array as for a claim in the signed request and pass `--session-log` to `--record-event`. A failed or missing check leaves the head unchanged. For a task without checks, omit `needs` from the event.

| Event | Verify and send in payload |
|---|---|
| step, complete | Send `step` with the next step ID and `commit` with its SHA. For completion give `pr` with `repository` (owner/repo), integer `number`, `url` (`https://github.com/OWNER/REPO/pull/NUMBER`), `head`, `reviewed` equal to the head SHA and `merged` equal to the reachable merge SHA. For designated human or approved no-PR work give `outcome` and `accepted: true`. The named person completes work only in the validated active Wave after all prerequisites close with proof |
| hold, resume | Coordinator reason. Clear only this operator hold |
| resolve-impediment | The Coordinator supplies a reason and evidence that an imported `0-impediment` has cleared. Other holds remain in effect |
| transfer, release | Only for an in-progress assignment. Verify that the outgoing session ended and set `live: false` on its registry entry, retaining its ID and target. Send the outgoing `session` ID, `terminal: true`, `watches_released: true` and `transfer_log` with a reference to the checked log. For transfer register a distinct live session for the same target and give `successor`, `revision` and `acknowledged: true`. For release give `branch` and `transfer: "none"`. Silence grants no permission |
| discovery, qa-finding | Report from the current owner, summary and target Epic for a demo. Triage the returned X or F ID once in Procedure C. Target the ID in an accepted Decision. Copy the returned kind, origin, Wave, Epic and evidence unchanged into the report. Publication closes a triaged discovery. Link the fix in both directions and update final QA and any unclaimed demo |
| candidate-qa | Independent pre-merge verdict and revision. Pause on missing evidence, scope change or two completed rejections. Infrastructure retries do not count. Obtain PM permission before retry. Name the paused attempt in `retry`. This permission never clears a published rejection or an Epic hold |
| verdict | Independent claimed QA on the landed revision, findings array and verdict. Reject only with linked findings. Keep a rejected gate held. Never drop a QA task with a recorded verdict. Add a successor with replaces, verify fixes and rewrite every surviving blocker with its reason. Preserve dropped briefs unchanged. Revalidate before publishing |
| recheck, waive, permission | After accepted triage, give the tested default-branch revision and passed. The revision must contain the linked fix, or all Epic deliveries when there is no fix. Only a delivered fix can reopen. Keep its original completed snapshot while the active Wave records the retry. An overlapping assignment holds it until the other writer finishes or releases the task. For implemented work, F7 takes precedence over qa-recheck. Publish a new fix ID and a new accepted triage Decision to clear needs-replan. Set `decision` to the ID of an accepted Decision targeting the item. Set `pm_approved: true` in both the Decision and the waiver or permission payload. Name the paused request in retry |
| full, record-pr | Exact Full command, exit and revision. For each required record, give the verified PR, verdict_key and matches_evidence true. Check closure reasons again after a head change |
| demo | Record and index, files or no_visible_change reason and verified PR. Use the scope from the published claim. Record later work separately at review |

A Wave links the Decisions that target its work, subtasks, prerequisites, applicable Epics and Waves, or the project. Revalidate the affected ready Waves when any of these Decisions changes. A Decision targeting a subtask requires the same revalidation as one targeting its parent Task. Only accepted Decisions govern assignments and QA. Release affected assignments before changing those Decisions. A Wave checkpoint targeting only that Wave records approval. Record any change in requirements as a separate Decision.

QA claims capture the applicable Decisions, Epic definition, briefs and deliveries under test. Intermediate QA covers its own brief and verified Tasks. Final QA covers the entire Epic. A transfer preserves that scope. When the scope changes or an old claim lacks this evidence, release the assignment, claim again and repeat QA before recording a verdict.

For E2, record the commit actually tested for final QA and Full, even if another Epic has since landed. Each tested revision must contain every merged Epic delivery and remain in the default branch history. When a relevant accepted Decision changes, preserve prior results, add a new final QA task and run Full again. Unrelated Decisions and report-only triage preserve proof.

After an accepted-with-findings verdict, triage each finding and require reproduction or a scoped PM waiver before closure. Recording the disposition preserves the verdict. If a fix introduces new work, add a fresh final QA task covering all applicable tasks, including the fix, and run Full again. Reserve `replaces` for a rejected QA. On import, a rejected blocking QA can have a finished brief and an open Bead. Keep it deferred while publishing the successor and its revised dependencies.

Pending QA alone does not gate a demo. Before marking a Wave implemented, finish every outstanding QA or carry it to a receiving Wave. Keep a rejected gate open until its successor passes or receives a waiver. Keep `demo_scope` equal to the claimed IDs when adding later work. After a transfer or release, retain the original scope and blockers for the next owner. Deliver the demo, settle outstanding work or carry it, and record PM approval in an accepted Decision targeting the Wave with `pm_approved` true. Set the Wave checkpoint to its ID and status to implemented. Activate only the first eligible successor after approval. Wait for E2 proof before counting an Epic. Its Wave Bead stays deferred until every child closes or moves.

Follow Procedure B on a validated Wave when all remaining implementation and demo work is stopped or waits directly or transitively on stopped work or QA. Failed needs checks and stopped human tasks count as stopped work. Reconcile outstanding assignments first. Only a Wave that is still open can change status. Keep every surviving consumer linked to the replacement QA until it passes or the PM waives it.

## Recovery and rollback

Freeze writers on drift or uncertain delivery. Check the remote ref, complete manifest, approved graph, export and event keys in a clean checkout. Reconcile pending claims and later work first. Discard only an unpublished candidate. Preserve newer evidence separately and recover forward through review. Never force a ref, close, claim or import. An empty frontier alone never proves completion.

Before dropping an inactive Wave, resolve each live occurrence. Record completed work as `done`, carry eligible work forward or mark cancelled work `dropped` with a reason. A demo cannot carry. If an older publication left live work in a dropped Wave, inspect the holds with `--project-next` and publish the corrected occurrences. Empty Epic membership in a parked or dropped Wave does not prevent completion. Open Tasks, QA, demos and reports do.

To return to legacy mode, stop dispatch and finish or release every active assignment. Freeze and archive the exact plan ref, export, registry and legacy sources. Keep the ref frozen throughout recovery.

1. Read the `RWP ` comments in the archived Beads export in increasing `seq` order. Reconcile each non-seed request with the restored plan and issue history, including steps, ownership changes, verdicts and delivery evidence. Preserve task IDs and completed or dropped work. Review the content of the evidence separately from the key list
2. Restore `plan/01-project.md` and the Wave files. Run `--prepare` for each ready Wave and check `--hitl plan/waves`. Submit the restored inputs and `.rwp.json` in a reviewed default-branch PR
3. In the pointer keep `project` and `plan_ref`, set `backend` to `legacy` and `frozen_head` to the archived SHA. Set `recovery_events` to the ordered array of `request.key` strings from step 1, excluding only `request.kind` equal to `seed`. Omit the array only when empty. Set `reconciled: true` after the review
4. Run `--route-project` against the remote default branch and repeat `--hitl plan/waves` in its clean checkout. Resume legacy writes only after both checks pass. The route checks the frozen export, assignments, event keys and restored inventory. The Coordinator verifies the meaning of the recovered evidence
