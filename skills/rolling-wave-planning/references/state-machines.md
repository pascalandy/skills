# State machines

For an opted-in project use [Planning with Beads](beads.md) for every read, claim, update and publication. Apply the content and verification rules here. All GitHub issue operations and direct Markdown edits below are legacy only.

Read this file before you change the state of a wave, a task, a QA task, a finding or an epic, before you close or open an issue of the plan, and before you write the implementation instructions that tell an executor when a task can start.

## Contents

- [How to read the tables](#how-to-read-the-tables)
- [Invariants](#invariants)
- [Ready](#ready)
- [Next step](#next-step)
- [Wave](#wave)
- [Task](#task)
- [QA task](#qa-task)
- [Finding](#finding)
- [Epic](#epic)
- [Demo task](#demo-task)
- [Sync](#sync)
- [Models](#models)

## How to read the tables

Each table gives all the permitted changes of one entity. A change that is not in a table is an error: correct the plan, or ask the PM.

- **Actor:** the only actor that makes the change. In Nachos, Head Chef is the Coordinator
- **Guard:** what must be true before the change
- **Signal:** what GitHub shows after the change
- **Held by:** what refuses a breach:
  - `graph`: the graph script fails on the wave file
  - `--hitl`: `plan_graph.py --hitl` fails on the waves folder
  - `--ready`: the [Ready](#ready) command does not answer `ready`
  - `actor`: only the actor holds the rule
- **Rule:** the name of the rule in the [models](#models). TLC proves that an invariant breaks without it

## Invariants

A plan that breaks one of these rules is wrong, whatever the step that produced it.

**Safety: what never occurs**

| ID | Rule |
|---|---|
| S01 | Two executors never work on one task at the same time |
| S02 | A task never starts while one of its blockers is open, and never merges before each blocker merged one time. A fix task that opens again (T9) does not stop the work that followed it |
| S03 | An agent never starts a task of a wave that is not `active`, that has an open human task, or that has a `tbd` executor |
| S04 | A task that waits for a QA task never starts before a QA task of that gate has a passing verdict, or the PM waives it |
| S05 | A finding closes only after its reproduction passes on the default branch, or when the PM waives it. A fix PR never closes it |
| S06 | An epic never closes against the [epic closure rule](#epic) |
| S07 | At most one wave is active. It must be ready and first in the open queue. An `implemented` or `dropped` wave never changes status |
| S08 | An `implemented` wave never has a `todo` task. A carried task always has one copy, in its receiving wave |
| S09 | The demo task never waits for a QA verdict, never starts before each task of the committed plan of its wave is merged, and is never carried |
| S10 | One ID never names two tasks or two issues |
| S11 | A sync never removes execution state that GitHub owns |
| S12 | A `rejected` verdict always has a finding |
| S13 | Nobody works on a task whose `needs` check fails |
| S14 | Nobody works on a task that the plan dropped |
| S15 | A wave never closes before the PM approves its checkpoint |

**Liveness: what always occurs in the end**, when each actor continues to act and the PM answers. When an executor leaves work without a successor, the Coordinator releases its task (T10) for another session

| ID | Rule |
|---|---|
| V01 | Each wave in the queue becomes `implemented` or `dropped`. A QA task never delays a wave review |
| V02 | Each task becomes `done` or `dropped`. `carried→WNN` is not an end |
| V03 | Each finding closes |
| V04 | Each epic closes |
| V05 | Each stop label is removed |
| V06 | No deadlock: while the project is not complete, one actor can act. This includes each mix of a demo task, a blocking QA task, a `needs-replan` label and a human task |
| V07 | The project ends: each non-parked wave is `implemented` or `dropped`, and no task remains |

## Ready

A task, a QA task or the demo task is ready when all these conditions are true:

1. Its issue is open, has no `0-impediment` label and no `needs-replan` label, and no executor has it
2. Each `blocked_by` and each `verifies` of its graph block is closed as completed. An issue that is closed as not planned is not a finished blocker: wait for the plan commit that removes it or replaces it
3. Each QA task in its `blocked_by` also has a passing verdict label
4. Its wave is active and its [validation](versions.md) is current for this revision and release. For agent work, including QA, each human task is closed and no wave or epic executor is `tbd`

The graph script answers these conditions from the graph file and from the issue states, with no network call:

```bash
gh issue list --state all --limit 1000 --json number,state,stateReason,labels,assignees \
  | uv run <this-skill-folder>/scripts/plan_graph.py --ready plan/waves/W02-user-onboarding.graph.json
```

It answers each ID with one `status` and its `reason`:

| Status | Meaning |
|---|---|
| `ready` | An executor can start it now |
| `blocked` | It waits: the `reason` names each blocker, each open human task, the missing issue, the wave that received a carried task, or the verdict that a QA task already has |
| `impediment` | Its issue has a stop label. Only the actor that resolves the cause removes the label |
| `taken` | Its issue has an assignee or a `1-wip-*` label. It stays `taken` through an ownership transfer. For abandoned work the Coordinator releases it (T10) |
| `closed` | Its issue is closed, as completed or not |

- An executor that has the open PR of a blocker can put the blocked task on that PR, in one stack. The blocked task then merges after its blocker. No other executor starts it before the blocker is closed
- **One executor for each task (S01):** one coordinator gives each task to one executor. Without a coordinator, each executor needs its own GitHub login. It assigns the issue to itself before the work, then reads the issue again. It starts only when it is the only assignee. If a login that comes before its own is also assigned, it leaves the task. If only later logins are assigned, it waits for them to leave. Agents that share one login cannot use the assignee as a claim: they need the coordinator
- An executor reads the readiness again immediately before the work starts: a blocker can open again after the first read
- A `blocked` answer also has `waits_for`, when an ID holds it: each blocker, each open human task and each `tbd` item

## Next step

The graph script answers which planning procedure is due. The Coordinator also checks live execution before starting B. The script cannot see a review, pre-merge QA or a hand-off in progress. It reads the wave files, the graph file of the `active` wave and the issue states. It makes no network call and writes nothing:

```bash
gh issue list --state all --limit 1000 --json number,state,stateReason,labels,assignees \
  | uv run <this-skill-folder>/scripts/plan_graph.py --next plan/waves
```

`due` gives each procedure that is due, in the order to do them:

| `procedure` | Due when | With |
|---|---|---|
| `sync` | An open issue has a brief that is `dropped`, or a brief in an `implemented` or `dropped` wave (Y5). Or a `todo` brief of the `active` wave has no issue | `items`: each ID with its `why` |
| `C` | An open issue has the label `discovery`, `qa-finding` or `needs-replan`, and the plan does not have it | `issues` |
| `B` | Each task of the `active` wave is finished, stopped, or blocked, directly or through other tasks, by a stopped task or by a QA task | |
| `plan` | No wave is active and the queue has unfinished work. Prepare or select the first open wave in table order | |
| `hand-off` | The wave file has an open human task, and each human task of the wave is closed on GitHub | |

- The plan has an issue when a line of `## Discoveries` in a wave file names its number, or when a `Fixes finding` line names it. An issue that has `needs-replan` is due until `## Discoveries` of the `active` wave file names it or the label is removed: a record of an earlier wave, or a `Fixes finding` line, does not hold a finding that row F7 sent to a triage
- A finding that has `qa-recheck` waits for QA, and is not due
- A task that is `todo` in the wave file and closed on GitHub is not a `sync` item: GitHub owns that state, and each procedure starts with a read of it
- `waits` gives what holds the plan and that no procedure resolves: an open human task, a `tbd` item, an epic that has `needs-replan`, and a heading that names an issue of a different repository. When no procedure is due and no executor can work, it gives each open ID with its reason
- `validation` gives the active wave’s validation state or `null`. When it is `revalidate`, recheck the selected wave first. `ready` gives the IDs that `--ready` answers as `ready`. `complete` is true when each non-parked wave is `implemented` or `dropped`
- `taken` gives each ID that `--ready` answers as `taken`, with its issue and who has it. The Coordinator reconciles this list with current owners and pending transfers before using T10
- It fails when `--hitl` fails, and when the `active` wave has no graph file

## Wave

Use [Statuses](../SKILL.md#statuses) for planning, parking and legacy names. Change the wave file, the table and any generated graph in the same commit. Activation is a flag on a ready wave.

| ID | From → To | Actor | Guard | Signal | Held by | Rule |
|---|---|---|---|---|---|---|
| W1 | none → `draft` | Coordinator | Capture an idea or begin planning a wave | None | actor | |
| W2 | `draft` → `ready` | Coordinator | [Prepare a wave](../SKILL.md#prepare-a-wave) passes for any non-parked wave | Wave label and epic issues at sync | graph | `RPrepare` |
| W3 | Set `active: true` | Coordinator | First open queue row, ready and approved to start, no other wave active | Task, QA and demo issues | `--hitl` | `ROrder` |
| W4 | Active → `implemented`, clear flag | Coordinator at review | The results and transfers passed the [checkpoint rule](../SKILL.md#actors). Each task is `done`, `dropped` or `carried→WNN`. Demo is `done` | Closed issues keep their label | graph | `RCarry`, `RCheckpoint` |
| W5 | Inactive `draft` or `ready` → `dropped` | Coordinator at review | Bucket (d), outside parking, decision ID | Close epic issues as not planned | actor | |
| W6 | Hand-off: `agent_ready` false → true | Coordinator | The wave is active with current [validation](versions.md). No human task is open. No `tbd` item remains | The Coordinator tells the PM | `--hitl`, `--ready` | `RAgentReady` |
| W7 | Inactive `ready` → `draft` | Coordinator | A change invalidates the plan. Keep its details and record the gap | Preserve issue links | actor | |

- **Last wave:** when no non-parked wave follows the active wave, the wave review first adds a wave at the end for each carried task and each discovery that has the verdict Holds or Stale. With no such work, the project is complete: no wave is `active` (`RLastWave`)
- **Refused checkpoint:** when the PM refuses the checkpoint of a wave review, the Coordinator revises the plan and shows the checkpoint again. The wave stays `active` until the PM approves (`RResubmit`)
- An `implemented` or `dropped` wave is final. Never give its ID to a different wave

## Task

States in the wave file: `todo`, `done`, `dropped`, `carried→WNN`. A human task and the demo task are tasks.

| ID | From → To | Actor | Guard | Signal | Held by | Rule |
|---|---|---|---|---|---|---|
| T1 | none → `todo` | Coordinator | Wave preparation, Procedure A or B, or a triage. A triage adds no human task to a wave that agents started: defer it to the wave review | Sub-issue of its epic | graph | `RNoHumanTriage` |
| T2 | `todo` → in work | Executor | The task is [ready](#ready), and each `needs` check passes | The claim of the executor | `--ready` | `RBlockedBy`, `RCompleted`, `RClaim`, `RRecheck` |
| T3 | in work → stopped | Executor | A `needs` check fails | Label `0-impediment`, and a comment with the command and its output | `--ready` | `RNeeds` |
| T4 | in work → stopped | Implementer | The work changes a contract, makes a different task invalid or exceeds the task limits | Label `needs-replan`, and a comment | `--ready` | |
| T5 | stopped → `todo` | The actor that resolves the cause: the Coordinator for `needs-replan`, after it amends the wave file and logs a decision; the PM or the executor for `0-impediment`, after the `needs` check passes | The cause is resolved | The label is removed | actor | `RClearStop` |
| T6 | in work → `done` | Executor, then the Coordinator writes the state | The PR is merged or, for a task without a PR, the result is on the issue | The issue closes as completed | graph | |
| T7 | `todo` → `dropped` | Coordinator | No executor has the task. A reason in one line. The same commit removes the task from each `blocked_by` and each `verifies` | The issue closes as not planned, with the reason | graph | `RDropFree`, `RDropCleans` |
| T8 | `todo` → `carried→WNN` | Coordinator, in a wave review | The task is not finished | The wave label changes to the receiving wave | graph | `RCarry`, `RCarryCopy` |
| T9 | `done` → `todo` | QA, then the Coordinator writes the state | The reproduction of a finding fails after its fix task merged | The fix task issue opens again | actor | `RReopenFix` |
| T10 | in work → `todo` | Coordinator | The previous session stopped or ended. No successor owns the work and no transfer is pending | The assignee and the `1-wip-*` label are removed. A comment names the session, and the PR or the branch that it left | actor | `RRelease`, `RReleaseEnded` |

- **T8:** the closed wave file keeps the line as `carried→WNN`. The wave file WNN lists the task under `### E03 (continued from W01)`
- **Ownership transfer (S01):** A planned successor continues the same assignment in work. The Coordinator reserves it, confirms the previous owner stopped writing and released its watches, transfers the current revision, outstanding reviews and evidence, then obtains the successor’s acknowledgement before it writes. Keep the claim throughout. If interrupted, reconcile ownership before resuming or applying T10. A transfer creates no task or delivery
- **T10** also applies to a QA task that has no verdict. A session that does not answer is not a session that ended: the Coordinator stops it before the release, so that two executors never have the task (S01)
- **T9** applies only while the wave of the fix task is `active`. When that wave is `implemented`, the fix task stays `done`: QA adds `needs-replan` to the finding, and the Coordinator adds a new fix task in a triage (F7)

## QA task

[Final epic QA](qa-task.md#final-epic-qa) proves the closing candidate before merge without changing the QA issue. Once tested issues close and the QA task is [ready](#ready), independent QA publishes matching evidence and verdict without repeating scenarios. Proof does not assign the issue, release a dependency or set a verdict. Intermediate and single-task QA use Q2 before testing.

States as a task. A `done` QA task has one verdict: `accepted`, `accepted-with-findings` or `rejected`. The first two are passing verdicts. A QA task that is not `done` has the verdict `—`.

| ID | From → To | Actor | Guard | Signal | Held by | Rule |
|---|---|---|---|---|---|---|
| Q1 | none → `todo` | Coordinator | [Which QA tasks to plan](../SKILL.md#which-qa-tasks-to-plan), or a re-QA task after `rejected` | Sub-issue with the label `qa` | actor | `RReQa` |
| Q2 | `todo` → in work | QA | The QA issue is [ready](#ready). The independent agent claims it for publication of final QA or for ordinary testing | Assignee | `--ready` | `RQaBlocked` |
| Q3 | in work → `done` with a verdict | QA | The report and findings are on the claimed issue. A `rejected` verdict has one finding or more | One verdict label. The issue closes, unless Q4 applies | graph | `RRejectedFinding` |
| Q4 | `done` with `rejected` → its issue stays open | QA | A task names the QA task in `blocked_by` | The issue stays open, with `qa:rejected` | `--ready` | `RKeepOpen` |
| Q5 | Q4 → issue closed | Coordinator | The last QA task of its chain of re-QA tasks has a passing verdict, or the PM waived it | The issue closes | actor | `RCloseRejected` |
| Q6 | `todo` → `dropped` | Coordinator | The PM waives the QA task, or its epic is dropped. The same commit removes it from each `blocked_by` | The issue closes as not planned | graph | `RDropCleans`, `RWaivedCounts` |
| Q7 | `todo` → `carried→WNN` | Coordinator, in a wave review | It has no verdict | The wave label changes | graph | `RCarry` |

- Proof attempts do not change QA task state. A QA task in work that has no verdict goes back to `todo` as a task does: the Coordinator releases it (row T10 of [Task](#task))
- The re-QA task of a `rejected` QA task is a later QA task of its epic, and its `verifies` names the fix tasks. It replaces the rejected QA task in each `blocked_by` that names it (`RReplace`)
- A triage adds a task to the `verifies` of a QA task only while that QA task is `todo` and QA has not claimed it. A verdict covers the tasks that QA tested
- A verdict never changes. A second test of the same work is a new QA task

## Finding

A finding is an issue. Its states are open, open with `qa-recheck`, open with `needs-replan`, and closed.

When the PM waives the finding of a `rejected` QA task that has no re-QA task, the waiver also stands for that re-QA task: no fix task remains to test.

| ID | From → To | Actor | Guard | Signal | Held by | Rule |
|---|---|---|---|---|---|---|
| F1 | none → open | QA | A QA scenario, an acceptance item or a traced criterion fails, or a defect is cosmetic | Issue `Finding (E04-QA1): <title>`, label `qa-finding`, sub-issue of the epic | actor | `RRejectedFinding` |
| F2 | open → open with a fix task | Coordinator, in a triage or a wave review | The finding has no task | The fix task has `Fixes finding: #NN` | actor | `RFixTask` |
| F3 | The fix task merges | Implementer | — | The finding stays open | actor | `RFixKeeps` |
| F4 | open → `qa-recheck` | Coordinator, at the sync of a wave review | The verdict of the finding is Fixed or Gone | Label `qa-recheck`, and a comment with the evidence | actor | `RRecheckLabel` |
| F5 | open or `qa-recheck` → closed | QA only | The reproduction passes on the default branch | The issue closes. The label `qa-recheck` is removed | actor | |
| F6 | open or `qa-recheck` → open | QA | The reproduction fails, and the finding has no fix task or the wave of its fix task is `active` | The label is removed. The fix task opens again (T9). A finding with no fix task gets one (F2) | actor | `RReopenFix` |
| F7 | open or `qa-recheck` → open with `needs-replan` | QA | The reproduction fails, and the wave of the fix task is `implemented` (legacy `done`) | Label `needs-replan` on the finding. The Coordinator adds a new fix task in a triage, then removes the label | actor | |
| F8 | open, `qa-recheck` or `needs-replan` → closed | Coordinator | The PM waives the finding. The Coordinator logs the waiver as a decision | The issue closes as not planned, with the decision ID in a comment | actor | `RWaivedCounts` |

## Epic

States of the epic issue: open, open with `needs-replan`, and closed.

**Epic closure rule:** In Nachos the Epic Check Cook closes the GitHub Epic in a separate action after delivery evidence is available. Head Chef coordinates any deferred closure and handles E5. Outside Nachos, or for an epic with no implementation stack, the Coordinator checks and closes it at wave review. Recheck the current plan and issues across all waves immediately before closing. Record the evidence and read back the issue. Closure requires all these conditions:

1. Each task is `done` or `dropped`
2. Each QA task that is not `dropped` has a verdict
3. Each `rejected` QA task has a re-QA task. When that re-QA task is `rejected` too, it has its own re-QA task. The last QA task of that chain has a passing verdict, or the PM waived it
4. Each `qa-finding` issue is closed
5. Independent final QA passed (or Pascal waived the specified QA) and the [Full check](wave-file.md#verification-scope) passed on the final revision. Verify recorded revision, evidence, command and every required result again at closure. A new head or more work on the Epic requires fresh proof. A fast pass alone cannot close the Epic
6. Each required QA record PR is merged, and its contents match the published evidence

Only the PM can waive a QA task or a finding. The Coordinator logs each waiver as a decision. A waiver stands for a passing verdict in conditions 2 and 3; it never waives the Full check. A waived finding is closed.

| ID | From → To | Actor | Guard | Signal | Held by | Rule |
|---|---|---|---|---|---|---|
| E1 | none → open | Coordinator | Its wave is `ready` | Issue `[E03] <outcome>`, label `4-epic` | actor | |
| E2 | open → closed | Epic Check in Nachos, otherwise the Coordinator as specified above | The epic closure rule | The issue closes | actor | `RClosureTasks`, `RClosureVerdict`, `RClosureFindings` |
| E3 | open → `needs-replan` | Coordinator | Two `rejected` verdicts in sequence | Label `needs-replan`. The Coordinator asks the PM | actor | |
| E4 | `needs-replan` → open | Coordinator | The PM answered. The Coordinator logged the answer as a decision | The label is removed. The Coordinator then adds the fix tasks and the re-QA task, or drops the work | actor | `REpicExit` |
| E5 | closed → open | Coordinator | The epic closure rule is false again: a triage or a wave review added a task to the epic, or a different actor closed the issue | The issue opens again | actor | |

## Demo task

The demo task is a task with these rules more:

| ID | Rule | Held by | Rule name |
|---|---|---|---|
| D1 | Its `blocked_by` names each task of the wave that is `todo` or `done`, directly or through other tasks, and no QA task | graph | `RDemoAll` |
| D2 | A triage adds its new task to the `blocked_by` of a demo task that is `todo`. A demo that is in work at that time does not show that task | graph | `RDemoTriage` |
| D3 | It is never carried. In a wave review, the Coordinator removes each unfinished task from its `blocked_by`, runs the graph script and commits the two files before it waits for the demo: the executor reads the committed graph file | actor | `RTrim` |

## Sync

The wave file owns the definition, and GitHub owns the execution state, as `github-sync.md` says.

| ID | Rule | Rule name |
|---|---|---|
| Y1 | A heading that has `→ #NN` names the issue to update. With no number, find the exact title prefix in all the issues before you create one | `RNumberFirst`, `RLookup`, `RSearchAll` |
| Y2 | Write the issue number in the heading, then commit after the sync | `RWriteNumber`, `RCommitAfter` |
| Y3 | Only the Coordinator writes the body of an issue of the plan. An executor reports its progress in its PR or in a comment, and does not edit the body | `RBodyIsBrief` |
| Y4 | Only one Coordinator writes `plan/` at a time. A triage ends before a wave review starts | Not in a model |
| Y5 | An open issue never has a brief that is `dropped`, or a brief in an `implemented` or `dropped` wave. The one exception is a blocking QA issue that stays open after `rejected` (Q4). `--next` lists each breach, but no QA issue that has `qa:rejected`: after the re-QA task replaces it, no file says that it was blocking | Not in a model |

## Models

The models are in `scripts/tests/model/`, beside this skill. `Wave.tla` has two implementers, one QA session, the PM and the Coordinator, the time between a read of GitHub and the action that follows, and an implementer session that ends. `Lifecycle.tla` models preparation, activation and carry in the execution queue, assuming preparation succeeds at review. The script tests cover parking and waiting for decisions. `Sync.tla` has the sync of one task.

- Each `*.cfg` file is one scenario with small bounds: at most 2 implementers, 4 tasks, 3 QA tasks, 5 waves and 2 stops of each kind. TLC checks each invariant, each liveness property with fairness, and deadlock
- `mutations.toml` removes each rule of the tables, one at a time, and names the invariant that then breaks. A rule that no mutation detects alone has its reason there
- Run them with `just check --only rolling-wave-models` in the repository of this skill
- Each scenario checks the invariants and the properties that its config names
- `--next` is not in a model: fixtures test it. Its condition for Procedure B is the condition that `Wave.tla` checks with `RTransitive`
- The model treats the executor as one owner throughout a planned transfer. It does not verify the session hand-off. Its Q2 is the QA issue claim after dependencies close. It does not model the pre-merge proof run, which leaves issue state untouched. The model checks the issue conditions at wave review. It does not model who performs E2 or verify commands, revisions or CI evidence
- The models do not have: a QA session that ends, discoveries, more than one epic, more than one QA session, two simultaneous plan writers, the wave of a fix task whose reproduction fails, the independence of the QA session, the content of a brief, and the plan checks
