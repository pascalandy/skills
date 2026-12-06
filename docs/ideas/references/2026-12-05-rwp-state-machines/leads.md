# Rolling-wave-planning: state machines and leads

The register of every implicit state machine in `rolling-wave-planning` 4.1.0, and of every lead that the reading produced. It was written before any model. [report.md](report.md) gives the outcome of each lead, and the leads L45 to L56 that the models, the real traces and the reviews added.

Line numbers cite the package at commit `8209f0ed`, before this work changed it:

| Short name | File |
|---|---|
| S | `authoring/andy/rolling-wave-planning/SKILL.md` |
| WF | `references/wave-file.md` |
| GS | `references/github-sync.md` |
| QT | `references/qa-task.md` |
| DT | `references/demo-task.md` |
| PG | `scripts/plan_graph.py` |
| PF | `references/project-files.md` |
| MIN | `authoring/andy/brigade-mode/playbooks/minestrone/` |

The column **By** says who applies a rule in 4.1.0: `script` when `plan_graph.py` fails on a breach, `prose` when only the text carries it.

## 1. Wave

States: `proposed`, `planned`, `active`, `done`, `dropped` (S:70-78, WF:11).

| ID | Transition | Actor | Guard | GitHub signal | Source | By |
|---|---|---|---|---|---|---|
| W1 | none → `proposed` | Product Owner | Procedure A step 7 | none, markdown only (GS:21) | S:173 | prose |
| W2 | `proposed` → `planned` | Product Owner | at most one wave is `planned` | label `wave:WNN`, epic issues (GS:22-23) | S:80, S:179, S:283 | prose |
| W3 | `planned` → `active` (W01: `proposed` → `active`) | Product Owner | the wave before it is `done`; table row order; one wave is `active` | task, QA and demo issues (GS:24-28) | S:80-81, S:175, S:283 | prose |
| W4 | `active` → `done` | Product Owner, after the PM checkpoint | the Procedure B trigger; each task is `done`, `dropped` or `carried→WNN`; the demo is done | closed issues keep the wave label (GS:45) | S:146, S:249-251, S:256, S:293 | prose |
| W5 | later wave → `dropped` | Product Owner | bucket (d), with a decision ID | none stated | S:78, S:281 | prose |
| W6 | insert `W01B` | Product Owner | bucket (b) | label `wave:W01B` | S:101, S:279 | prose |
| W7 | hand-off: `agent_ready` false → true | Product Owner, PM | no human task that is not `done` or `dropped`, no `tbd` | none: the Product Owner tells the PM | S:33, S:64-66, S:298-307 | script (`--hitl`, PG:612-662) |

## 2. Task

States in the wave file: `todo`, `done`, `dropped`, `carried→WNN` (S:82). On GitHub: open or closed, the close reason, the labels `0-impediment` and `needs-replan`.

| ID | Transition | Actor | Guard | GitHub signal | Source | By |
|---|---|---|---|---|---|---|
| T1 | none → `todo` | Product Owner | Procedure A step 9, B step 11, C step 2 | sub-issue of the epic, created in batch order | S:175, S:285, S:373, GS:24, GS:44 | prose |
| T2 | `todo` → taken | executor | each `blocked_by` is closed; the wave is `agent_ready`; each `needs` check passes | none for an implementer; assignee for the QA agent (QT:9-11) | WF:124, S:32-33 | prose |
| T3 | `todo` → `done` | implementer, then Product Owner | PR merged, or the result is on the issue | the issue closes | S:28, S:248 | prose |
| T4 | `todo` → stopped by `0-impediment` | executor | a `needs` check fails | label `0-impediment`, comment | S:32, GS:33, QT:13, DT:6 | prose |
| T5 | `todo` → stopped by `needs-replan` | implementer | the work changes a contract, makes a task invalid or exceeds the limits | label `needs-replan`, comment | S:364 | prose |
| T6 | `todo` → `dropped` | Product Owner | a reason in one line | closed as not planned, with a comment | S:110, S:249, GS:46 | script for a `todo` task blocked by a dropped task (PG:837); prose for the rest |
| T7 | `todo` → `carried→WNN` | Product Owner at the wave review | the task is not finished | the label moves to the receiving wave | S:113-116, S:249-250, GS:45, GS:63 | script accepts the state (PG:396); prose for the copy |
| T8 | `done` → `todo` (open again) | QA agent | the reproduction of a finding fails | the fix task issue opens again | QT:32, S:366 | prose |
| T9 | carried task → `done` or `dropped` | Product Owner at the wave review | verdict Fixed or Gone | close as completed or as not planned | S:267-268 | prose |
| T10 | move to another epic | Product Owner | drop, then create a task | old issue closed as not planned, linked | S:117 | prose |

## 3. QA task and verdict

States as a task, and a `done` QA task has a verdict: `accepted`, `accepted-with-findings` or `rejected` (S:83).

| ID | Transition | Actor | Guard | GitHub signal | Source | By |
|---|---|---|---|---|---|---|
| Q1 | none → `todo` | Product Owner | one final QA task for each epic; a re-QA after `rejected` | sub-issue with the label `qa` | S:393, S:434, GS:26 | script: keys, `verifies` names tasks only (PG:715-726, PG:842) |
| Q2 | `todo` → taken | QA agent | each blocker is closed, no assignee, no implementation context | assignee | QT:9-11, S:404-405 | prose |
| Q3 | taken → stopped | QA agent | a `needs` check fails, or an interruption | label `0-impediment`; the issue stays open | QT:6, QT:13 | prose |
| Q4 | taken → verdict | QA agent | S:424-426 | label `qa:accepted`, `qa:accepted-with-findings` or `qa:rejected` | QT:35, GS:29 | prose |
| Q5 | verdict → closed | QA agent | not (blocking and `rejected`) | the issue closes after cleanup and report | QT:36, S:417 | prose (`gates` of the graph file tells which QA task is blocking, PG:845) |
| Q6 | blocking and `rejected` → closed | Product Owner | a later QA task has a passing verdict | the issue closes, and keeps `qa:rejected` | S:417 | prose |
| Q7 | `todo` → `carried→WNN` | Product Owner | no verdict at the wave review | the label moves | S:250 | prose |

## 4. Finding

A finding is an issue only (S:430). It has no line in the wave file except `Fixes finding: #NN` in its fix task (WF:45).

| ID | Transition | Actor | Guard | GitHub signal | Source | By |
|---|---|---|---|---|---|---|
| F1 | none → open | QA agent | a scenario, an acceptance item or a criterion fails, or a cosmetic defect | issue `Finding (E04-QA1): …`, labels `qa-finding` and the wave, sub-issue of the epic | QT:18, S:430 | prose |
| F2 | open → open with a fix task | Product Owner in Procedure C | the finding has no task | task with `Fixes finding: #NN` | S:370-382, S:431 | prose |
| F3 | fix task merged | implementer | — | the fix PR does not close the finding | S:30, WF:45 | prose |
| F4 | open → closed | QA agent only | the reproduction passes on the default branch | the issue closes | S:432, QT:29-31 | prose |
| F5 | recheck fails | QA agent | the finding has a fix task | the fix task opens again (T8) | QT:32 | prose |
| F6 | open → `qa-recheck` | Product Owner at the sync of the wave review | verdict Fixed or Gone | label `qa-recheck`, evidence comment | S:271-272, GS:35 | prose |
| F7 | scope or contract change | Product Owner | — | `needs-replan` case of Procedure C | S:438 | prose |

## 5. Epic

States: `open`, `closed` (S:84). The wave file does not record the state: only the issue has it.

| ID | Transition | Actor | Guard | GitHub signal | Source | By |
|---|---|---|---|---|---|---|
| E1 | none → `open` | Product Owner | a `planned` or `active` wave | issue `[E03] …`, label `4-epic` | GS:23 | prose |
| E2 | `open` → `closed` | Product Owner at the sync of a wave review | the epic closure rule: each task `done` or `dropped`; each QA task has a verdict; a later passing QA task follows each `rejected`; each `qa-finding` is closed | the issue closes | S:86-91, S:294 | prose |
| E3 | `open` → `needs-replan` | Product Owner | two `rejected` verdicts in sequence | label `needs-replan` on the epic; the PM decides | S:437 | prose |
| E4 | continue in a later wave | Product Owner | the epic has a carried task | the label moves to the receiving wave | S:115, GS:45 | prose |
| E5 | waive QA | PM | — | a decision | S:93 | prose |

In the `minestrone` route, a Cook also closes an epic, when each child issue is closed and each "Done when" item holds (MIN `sop/cook-closing.md:33`).

## 6. Demo task

| ID | Transition | Actor | Guard | GitHub signal | Source | By |
|---|---|---|---|---|---|---|
| D1 | none → `todo` | Product Owner | each active wave has one | issue `[W02-DEMO] …`, labels `demo` and the wave, no parent | S:444, GS:28 | script: the ID names its own wave (PG:804-807) |
| D2 | `blocked_by` holds each task and no QA task | Product Owner | — | native `blocked by` | S:445 | prose |
| D3 | a triage task joins `blocked_by` | Product Owner | the demo task is `todo` | native `blocked by` | S:379 | prose |
| D4 | trim at the wave review | Product Owner | the demo task is not done | the issue is synced early | S:251 | prose |
| D5 | `todo` → `done` | implementer | each blocker is closed; `needs` pass | the PR merges and the issue closes | DT:18-19 | prose |
| D6 | never carried: the review waits | Product Owner | — | — | S:251 | prose |

## 7. Sync between the markdown and GitHub

The markdown owns the definition. GitHub owns the execution state (GS:12-15).

| ID | Transition | Actor | Guard | Source | By |
|---|---|---|---|---|---|
| Y1 | create or update an issue | Product Owner | find the exact title prefix first, in the 500 most recent issues | GS:42-43 | prose |
| Y2 | write the issue number in the wave file, then commit | Product Owner | the commit comes after the sync | GS:41, S:184, S:295, S:382 | prose |
| Y3 | read the issue states into the wave file | Product Owner | at the wave review, the hand-off and the triage | S:247-248, S:302-303, S:366 | prose |
| Y4 | write an issue body again | Product Owner | keep the execution state that GitHub owns | GS:15, GS:40, GS:48 | prose |
| Y5 | read back, compare, correct, repeat | Product Owner | — | GS:47-49 | prose |
| Y6 | mirror each `blocked_by` as a native `blocked by` | Product Owner | remove a link that the graph block does not have | GS:32 | prose |
| Y7 | detect a stale graph file | Product Owner | `--check` | S:240 | script (PG:940-945) |

## 8. ID carry

The carry of an unfinished task is T7 and Q7 with ID rule 5 (S:113-116): the closed wave file keeps the line as `carried→W02`, and the receiving wave file lists the task under `### E03 (continued from W01)`. `--hitl` ignores a carried task "because the receiving wave has its copy" (PG:639, S:242). Nothing checks that the copy exists.

## 9. Discovery, `needs-replan` and `0-impediment`

| ID | Transition | Actor | Guard | Source | By |
|---|---|---|---|---|---|
| X1 | discovery issue opens | implementer, or the demo executor | new work that agrees with the wave goal | S:363, DT:10 | prose |
| X2 | discovery → task | Product Owner | the wave stays at 40 tasks or fewer | S:370-382 | prose |
| X3 | discovery or `needs-replan` → deferred to the wave review | Product Owner | — | S:368, S:372 | prose |
| X4 | `needs-replan` → amended | Product Owner | a decision | S:368 | prose |
| X5 | discovery → verdict Holds, Fixed, Gone or Stale, then a bucket | Product Owner | the wave review | S:259-281 | prose |

## Leads

Each transition was read for four things: its error path, a stop in the middle, a reopening, and a race between two actors. A lead is a hypothesis to prove or to refute.

| Lead | Machine | Kind | Hypothesis | Source |
|---|---|---|---|---|
| L01 | Wave | error path | Procedure B step 9 has no case for the last wave. With no next wave, "one wave is `active`" (S:80, RWP_06) cannot hold, and nothing says that the project ends | S:80, S:283 |
| L02 | Wave | two places | The status of a wave is in its front matter and in the wave table of `01-project.md`. Nothing compares them | WF:11, PF:30-37 |
| L03 | Wave | no check | Nothing applies "one `active`, at most one `planned`" or the table order: `plan_graph.py` reads `status` only to scope the executor rules | S:80-81, PG:556 |
| L04 | Wave | insert, drop | An inserted wave, or a dropped `planned` wave, can leave two `planned` waves or none in order | S:279-283 |
| L05 | Hand-off | wrong state | `--hitl` answers `agent_ready: true` for a `proposed`, `planned` or `done` wave that has no human or `tbd` item | PG:655 |
| L06 | Hand-off | race | `--hitl` reads the states of the wave file. A human task that opens again on GitHub after the hand-off does not stop the agents | S:302-307 |
| L07 | Hand-off | error path | `--hitl` does not run the rule "a human task never waits for agent work of its wave" (PG:627) | PG:627, S:303 |
| L08 | Hand-off | stop in the middle | A triage adds a human task to a wave that agents already started. The text does not say if agents stop | S:66, S:373 |
| L09 | Task | race | Two implementers read the same ready task and both start it. The six signals define no claim for an implementer | S:27-33, WF:124 |
| L10 | Task | race | An implementer starts a task from a list of issues that is stale: a blocker opened again after the read | QT:32, WF:124 |
| L11 | Task | no exit | Nobody removes `needs-replan` or `0-impediment`. A stopped task stays stopped, is carried at each wave review, and never ends | S:32, S:147, S:364-368 |
| L12 | Wave review | ambiguity | The Procedure B trigger counts a task "blocked by a stopped task". Read as a direct blocker, a chain of two blockers keeps the trigger false for ever | S:147 |
| L13 | Demo | deadlock | Procedure B step 3 waits until the demo task is done and never carries it. A demo task that is stopped by a label blocks the wave review for ever | S:251, DT:6 |
| L14 | Task | wrong state | A task is `done` in the wave file while one of its blockers is `todo` or carried | WF:124 |
| L15 | QA | redundant rule | After `rejected`, the re-QA task replaces the rejected QA task in each `blocked_by` (S:436). The Product Owner also closes the rejected blocking issue when a later QA task passes (S:417). One of the two can be enough | S:417, S:436 |
| L16 | QA | no check | A `todo` task can name a QA task that has a `rejected` verdict in `blocked_by`: `plan_graph.py` does not read `Verdict` | S:413, PG:392 |
| L17 | Sync | race | The sync writes GitHub before the plan commit. An implementer reads the old graph file with the new issue states: a blocker closed as not planned looks finished | S:184, S:382, GS:46 |
| L18 | QA | error path | A `rejected` verdict with no finding opens no `qa-finding` issue. Procedure C never starts, and a re-QA task has no fix task to put in `verifies`, which the script rejects when empty | S:147, S:424, S:434-435, PG:725 |
| L19 | QA | undefined state | A blocking QA task that is `rejected` has a verdict, and its issue is open. The text does not give its state in the wave file | S:83, S:417 |
| L20 | QA | format | Real `Verdict` values have code marks or text after the verdict. A strict parser gives false errors | WF:64 |
| L21 | QA | race | Two QA agents read the same ready QA issue before one assigns it (QT:9-11) | QT:9-11 |
| L22 | QA | stop in the middle | The QA agent sets the verdict label (QT:35), then closes the issue (QT:36). A stop between the two leaves a passing blocking QA issue open, and its dependents wait | QT:35-36 |
| L23 | Epic | no exit | After two `rejected` verdicts the epic gets `needs-replan` and the PM is asked. The text gives no transition after the answer | S:437 |
| L24 | Wave review | carry | A blocking QA task with no verdict is carried with its epic. The tasks that wait for it must be carried too | S:250, S:418 |
| L25 | Epic | two closers | A Cook of `minestrone` closes an epic when each child issue is closed. The Product Owner closes it by the epic closure rule. The two rules can differ | S:86-91, MIN `sop/cook-closing.md:33` |
| L26 | Finding | reopening | The QA agent opens a fix task again after its wave is `done`. No wave file has the task as `todo`, and Procedure C skips a finding that has a task | QT:32, S:370 |
| L27 | Finding | liveness | After `accepted-with-findings`, no QA task follows the fix task. The recheck runs only in a later QA task or after `qa-recheck` at the wave review | S:433, QT:29, S:271-272 |
| L28 | Finding | race | A fix PR closes its finding with a closing keyword, against signal 3 | S:30, S:432 |
| L29 | Finding | no exit | A finding that the PM does not want to fix has no final state: only the QA agent closes a finding, after a reproduction that passes | S:93, S:432 |
| L30 | Demo | no check | The demo `blocked_by` can name a QA task, or miss a task of the wave: nothing checks RWP_23 | S:445, PG:804 |
| L31 | Demo | race | A triage adds a task to the `blocked_by` of a demo task that an agent already started (S:379 tests only `todo`) | S:379 |
| L32 | Carry | lost task | A `carried→WNN` task has no copy in the receiving wave file. `--hitl` then ignores an open human task | S:113-116, PG:639 |
| L33 | Carry | wrong state | A `done` wave file has a `todo` task, or an `active` wave file has a `carried→WNN` task | S:249 |
| L34 | Carry | stale read | `other_wave_briefs` keeps the last file in name order when an ID is in two wave files (PG:739). The state of a blocker can come from its `carried→WNN` line | PG:734-740 |
| L35 | Carry | layout | Wave files in a subfolder of `plan/waves/` are outside `--hitl` and outside the lookup of blockers | PG:622, PG:737 |
| L36 | IDs | reuse | An ID is defined in two wave files and neither line is `carried→WNN` | S:109 |
| L37 | Sync | lookup window | Sync rule 4 looks for the title prefix in 500 issues. In a repository with more issues, an existing issue is not found and a second issue is created | GS:42-43 |
| L38 | Sync | lost update | The Product Owner reads an issue body, an implementer checks a subtask, and the Product Owner writes the body again | GS:15, GS:31, GS:48 |
| L39 | Sync | wording | The mapping row "Discovery in a wave: labels `discovery`, `needs-replan`" joins two different signals | GS:34, S:363-364 |
| L40 | Sync | signal | The label `1-ready-for-agent` does not mean that the task can start: "an open blocker does not prevent the label" | GS:27 |
| L41 | Triage | no state | A deferred `discovery` or `needs-replan` issue has no mark. The trigger of Procedure C stays true | S:147, S:368, S:372 |
| L42 | Wave review | PM | The checkpoint of step 18 waits for the PM with no time limit | S:293 |
| L43 | QA | coverage | A task that no QA task names in `verifies` is never tested, and its epic can close | S:393 |
| L44 | Plan | authority | An actor other than the Product Owner changes `plan/`, or the Product Owner changes it outside a `plan:` commit | S:19 |
