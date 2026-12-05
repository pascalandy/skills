# State machines

Read this file before you change a state in `plan/` or on GitHub, and when [the plan state script](../SKILL.md#plan-state) reports an `INV_NN`.

Each machine gives its states and its transitions. A transition that a table does not give is not permitted. The script checks each invariant that has an ID. The TLA+ models in `tla/` check the transitions: see [Model check](#model-check).

## Product Owner

- Run one procedure at a time, from its first step to its commit. Procedure C waits for the commit of Procedure B, and Procedure B waits for the commit of Procedure C
- A state change takes effect at the commit of its procedure. Before the checkpoint of the PM, the Product Owner syncs nothing to GitHub
- When the PM refuses at a checkpoint, revise the plan from the step that the PM names, do the plan checks again and show the checkpoint again
- INV_08: the `Next IDs` line gives the next free epic ID and decision ID

## Wave

| From | To | When |
|---|---|---|
| — | `proposed` | Procedure A step 7, or a wave added in bucket (b) or (c) of Procedure B |
| `proposed` | `planned` | Procedure B step 9: the wave after the new active wave in table order |
| `proposed`, `planned` | `active` | Procedure B step 9: the next wave in table order |
| `active` | `done` | Procedure B step 5. When no wave follows, no wave becomes active and the project is finished |
| `proposed`, `planned` | `dropped` | Bucket (d), with a decision. Close the epic issues of the wave as not planned |

- INV_01: the front matter of a wave file and its row in the wave table give the same status
- INV_02: one wave is `active`, or none when each wave is `done` or `dropped`. At most one wave is `planned`, and it comes after the active wave
- INV_03: a `proposed` or `planned` wave file has no brief
- INV_04: a `done` or `dropped` wave file has no brief in `todo`

## Task and demo task

States: `todo`, `done`, `dropped`, `carried→WNN`. On GitHub, a `todo` task is free, taken (an assignee or a claim comment) or stopped (`0-impediment` or `needs-replan`).

| From | To | When |
|---|---|---|
| — | `todo` | Procedure A or B writes the brief, or Procedure C adds an agent task. Procedure C sends a human task to the next wave, because agents work in the active wave already |
| `todo` | `done` | Its PR merges, or its result is on its issue. The Product Owner writes the state from GitHub |
| `todo` | `dropped` | The Product Owner drops it, with a reason. Close its issue as not planned |
| `todo` | `carried→WNN` | Procedure B step 3. The receiving wave holds a copy in `todo`. The PM sees each carry at the checkpoint and gives no other approval. The demo task is never carried |
| `done` | `todo` | A recheck fails (step 11 of `references/qa-task.md`) and the wave of the fix task is active. When that wave is done, Procedure C adds a new fix task in the active wave |

- INV_05: each `carried→WNN` names a later wave whose file has a brief with the same ID
- INV_09: an issue is open only for a task of the active wave, and the issue of a dropped task is closed

## QA task

States: `todo`, `done` with a verdict (`accepted`, `accepted-with-findings` or `rejected`), `waived`, `dropped`, `carried→WNN`.

| From | To | When |
|---|---|---|
| `todo` | taken | Each blocker is closed. The QA issue has no assignee, no claim comment and no `qa:*` label. The QA agent claims the issue |
| taken | `done` | The QA agent sets the verdict label |
| `todo` | `waived` | The PM waives the QA task before an agent takes it. The Product Owner logs the decision and writes its ID on the `Kind` line. Close the issue as not planned |
| `done` (`rejected`) | — | Procedure C adds one re-QA task with the line `Re-QA of: <ID>`, with or without a finding |

- Change the `verifies` of a QA task only before an agent takes it. Otherwise, create the next QA task
- INV_06: a `done` QA task has a verdict, and only a `done` QA task has one. A `waived` QA task has a decision ID. Only a QA task can be `waived`
- INV_07: each `rejected` QA task has exactly one re-QA task

## Finding

| From | To | When |
|---|---|---|
| — | open | The QA agent opens it, as [Findings and verdicts](../SKILL.md#findings-and-verdicts) says |
| open | fixing | Procedure C adds its fix task, with `Fixes finding: #NN` |
| open | deferred | Procedure C defers it: a line `<task ID> (#NN): <finding> → deferred, D###` in `## Discoveries` of the active wave |
| fixing | closed | Only the QA agent closes it, after the reproduction passes on the default branch |

`discovery` and `needs-replan` issues follow the same machine. A triage task cites its issue in its `Traces` line.

## Epic

An epic is `open` until the wave review closes it. It closes when all these conditions are true:

1. Each task is `done` or `dropped`
2. Each QA task has a verdict or is `waived`
3. The re-QA task of each `rejected` QA task has a passing verdict or is `waived`
4. Each `qa-finding` issue is closed

## Agent readiness

`agent_ready` is true only for the active wave, when each human task of the wave is `done` or `dropped` and no wave or epic is `tbd`. Agents start only after it is true. Procedure C never adds a human task to the active wave, so readiness never goes back to false.

- INV_10: no agent task or QA task of the active wave is closed while one of its human tasks is open

## Model check

Run the models again from this skill folder when you change a transition in this file. Each run needs Java 11 or later (`java -version`) and `tla2tools.jar` from the [TLA+ releases](https://github.com/tlaplus/tlaplus/releases):

```bash
java -cp tla2tools.jar tlc2.TLC -config tla/RWPWave.cfg tla/RWPWave.tla
java -cp tla2tools.jar tlc2.TLC -config tla/RWPQA.cfg tla/RWPQA.tla
```

Each run ends with `Model checking completed. No error has been found.` Change the model, the rules in this file and the script together.
