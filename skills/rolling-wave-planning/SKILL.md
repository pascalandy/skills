---
name: "rolling-wave-planning"
id: "593436"
description: "Use to create and maintain a rolling-wave plan, capture ideas, prepare waves, triage findings, report progress and sync plan/ to GitHub. In Nachos, Head Chef coordinates the plan. An agent working one task follows its brief instead."
kind: "dev"
version: "5.1.1"
---
# Rolling Wave Planning

This skill turns a large business case into a plan that coding agents execute one task at a time.
Capture an idea as a `draft`. When the PM asks to plan a wave, make it `ready` for implementation, wherever it sits in the queue. Use the decisions already made in the discussion.

## Actors

| Actor | Who | Responsibility |
|---|---|---|
| PM | The product manager, Pascal | Approves checkpoints under [the checkpoint rule](#actors). Gives the implementation instructions. Watches the demo of each wave. Does the UAT. Can waive QA |
| Implementer | An agent session that executes assigned tasks | Follows each brief and the implementation instructions. A designated successor can take over verification and delivery |
| QA | The independent session on the QA machine | Tests the work of each epic and hands evidence to a separate record owner. The QA session makes no commit and no PR |
| Coordinator | The session using this skill for the PM. In Nachos this is Head Chef | Maintains the plan, handles triage and wave review, and alone edits `plan/` in `plan:` commits. When execution is authorized, assigns one executor at a time, preserves planned transfers under [T10](references/state-machines.md#task) and relays QA and demo notices |

- **Checkpoints:** Outside Nachos, wait for explicit PM approval. In Nachos, apply its PM item rule at the initial and wave review checkpoints within the scope Pascal authorized. Record the scope, evidence and decisions. Explicit refusal, outstanding blockers, hard stops and QA waivers stay with Pascal. Never infer approval from silence
- **Who loads this skill:** the Coordinator and reviewers of plan changes. The implementer and QA take their steps from the brief and from the implementation instructions
- **QA machine:** the dedicated machine on which QA tests. Use the machine the PM names, or the `qa` role in the fleet skill when installed. Record the choice in `01-project.md`
- **UAT (user acceptance test):** the PM does every UAT. The PM reads the QA reports, then decides which tests to do and how detailed they are. The plan defines no UAT scenario, no UAT task and no UAT status
- **Implementation instructions:** the PM gives them when implementation starts. Do not write a branch rule, a PR rule or an implementer procedure in `plan/`, in a brief or in the agent file
- **Signals:** the procedures read these eight signals. The implementation instructions of the PM must produce them:
  - A finished task closes its issue. A task is finished when its PR is merged or, for a task without a PR, when its result is on its issue
  - A PR and its branch refer to the task by its ID (ID rule 4)
  - A fix PR does not close its finding
  - The implementer reports work that the plan did not include, as [Procedure C](#procedure-c-triage-during-a-wave) says
  - Run each `needs` check before work. On failure stop, comment the command and output on the issue and add `0-impediment`. During [pre-merge QA](references/qa-task.md#before-merge), report the blocker to the Coordinator without writing to the issue
  - Agents start a wave only after the Coordinator reports `agent_ready: true` for it ([Hand off a wave](#hand-off-a-wave))
  - Only one executor works on a task at a time. Apply [Ready](references/state-machines.md#ready) to issue work, including final QA publication. Pre-merge proof leaves the QA issue unclaimed
  - An executor does not edit the body of an issue of the plan. It reports its progress in its PR or in a comment

## Rules

- A brief is the full definition of a task in the wave file. The brief and the agent file (`CLAUDE.md` or `AGENTS.md`) give the implementer all the content of the task. The implementer does not open `00-business-case.md`
- The plan says what to build and how QA tests it. The plan does not say how to implement a task: see [Actors](#actors)
- Do not write the word "milestone" in the plan. Do not use GitHub Milestones or GitHub Projects
- Write each epic entry and each brief in English with the `asd-ste100` skill, because GitHub issues get this text. Write the other plan prose in the PM's language
- Keep IDs, file names, labels, commands and the section headings of a wave file in English

## Levels

| Level | Definition |
|---|---|
| Project | The full initiative that the business case defines |
| Wave | One goal and one result that a person can see or measure. 2 to 5 exit criteria. Target 10 to 30 tasks. Split a wave that has more than 40 tasks |
| Epic | A block of work in a wave that gives one outcome. Its name is that outcome in plain words. Its `Traces` line links it to sections of the business case. Its `Problem (CMO)` line gives the current mode of operation, and its `Outcome (FMO)` line gives the future mode of operation. 3 to 8 tasks |
| Task | Size for one agent session and one PR. Split a task that exceeds a task limit, or that defines and also uses a new contract |
| Subtask | An ordered step of commit size in the PR of its task. Optional. Never a separate PR |
| QA task | A test of the work of an epic by QA. At most 8 QA scenarios |
| Demo task | One task for each wave. It shows the PM what the wave changed for a user, or tells the PM that the wave changed nothing that a user can see |

The initial task limits are: one module or at most 8 files, approximately 400 changed lines, at most 5 acceptance items, and no open decision.
`01-project.md` records the task limits and the QA limits.

**Executor:** each wave, epic and task has one executor:

- `agent`: an agent session does the work. A QA task counts as `agent`
- `human`: the PM or a different person does the work
- `tbd`: the PM wants the work, but nobody knows how to do it yet

1. A brief has `agent` or `human`, never `tbd`. A `tbd` wave or epic stops the [hand-off](#hand-off-a-wave) of its wave until the Coordinator resolves it, for example with a spike or a human task
2. A wave or an epic that has a human task is `human`
3. A human task blocks each task that names it in `blocked_by`. It also blocks its wave: agents start a wave only when each human task of the wave is `done` or `dropped`. Thus, a human task that needs agent work of its wave goes to a later wave

## Statuses

| Status | What the PM can expect |
|---|---|
| `draft` | An idea or an incomplete plan. Keep the goal, known scope, decisions and any useful detail, including epics or partial tasks |
| `ready` | The plan passes the [plan checks](#plan-checks). No design decision remains open |
| `implemented` | The wave review passed its checkpoint. The demo is done and the closed file records the results, any transfers and Learnings |

Keep `dropped` only for an abandoned wave, with a reason and a decision ID.

**Execution.** Any number of waves can be `ready`. Set `active: true` only on the one selected for execution, and write `ready (active)` in its table row. Otherwise omit the flag. Follow row order in `01-project.md`. Only the first open wave in the queue can be active. Apply the [version checks](references/versions.md) before launch. A plan can wait without an active wave. Agents still need [hand-off](#hand-off-a-wave) and task readiness.

**Parking.** W800–W899 (including letter suffixes) stay `draft`, outside the queue. Skip them for activation, carry and project completion. To plan a parked idea for delivery, link it to a regular wave, move the scope there and keep the parking record. Preserve existing IDs.

**Existing plans.** Read `proposed` and `planned` as `draft`, `active` as `ready` with `active: true` and wave `done` as `implemented`. The script accepts old files and graphs. Use current names for new waves and when revising a wave, changing the file, table and graph together. If a legacy active wave lacks a required part such as the demo brief, report the gap and keep its original status during execution. Complete the brief before converting it. Preserve issue links, history, creation version and task states.

## Prepare a wave

1. For “add this idea” or an outline request, record the idea as a draft with its [creation version](references/versions.md) in the table and wave file, preserve any ready work and stop. For “plan this wave”, prepare it in full now. Apply this to each requested wave even while another runs
2. Use the [wave template](references/wave-file.md). Write the goal, exit criteria, epics with traces, current problem and outcome, full task briefs, subtasks where useful, acceptance checks, dependencies, QA for each epic and one demo. Resolve design choices from the discussion and repository
3. Set the candidate to `ready` in the wave file and table. Generate and check the [graph](#dependency-graph), then run the [plan checks](#plan-checks). After they pass, record preparation with [`--prepare`](references/versions.md). If a decision or required part is missing and you cannot resolve it, keep the work as `draft` and tell the PM exactly what is missing. A defined human task can wait for execution
4. Keep the status in sync across the table, wave and graph. For a standalone planning request, sync according to [GitHub sync](references/github-sync.md) and commit the plan with its graphs. In Procedures A and B, use their sync and commit steps. Preparing a future wave leaves the active wave unchanged. Recheck any ready wave affected by a change. If it can no longer pass, restore the missing detail or return the inactive wave to draft with the reason

[State machines](references/state-machines.md) gives the states of a task, a QA task, a finding and an epic. For each permitted change of a state, it gives the actor, the guard and the GitHub signal. It also gives the invariants of a plan, the conditions that make a task ready, and the **epic closure rule**. Read it before you change a state, or close or open an issue of the plan.

## IDs

| Item | Format | Notes |
|---|---|---|
| Project | `ACME` | A short slug in uppercase |
| Wave | `W01`, `W02` | Use two digits for regular waves up to W99. Reserve W800–W899 for parking |
| Inserted wave | `W01B`, `W01C` | The letter follows the wave that the inserted wave comes after. There is no `W01A` |
| Epic | `E01`, `E02` | Global. Independent of waves |
| Task | `E03-T01` | |
| Subtask | `E03-T01-S1` | |
| QA task | `E03-QA1`, `E03-QA2` | One sequence for each epic, for all its QA tasks |
| Demo task | `W02-DEMO` | One for each wave. It belongs to the wave, not to an epic |
| Decision | `D001` | |

1. Never renumber an ID and never use an ID again
2. A dropped item keeps its ID, takes the state `dropped` and gets a reason in one line
3. `01-project.md` has a `Next IDs:` line, such as `E12, D007`. Update the line each time you allocate an ID
4. Waves change. Thus, in commits, PRs, branches and code, refer to a task as `E03-T02`, without its wave
5. A task or QA task that is not finished keeps its ID and its epic:
   - In the closed wave file, keep the task line and mark it `carried→W02`
   - In the receiving wave file, add `### E03 (continued from W01) → #41` and list only the open tasks
   - The receiving wave is the wave that becomes `active`, unless a decision names a different wave
6. A task never changes its epic. If the task must move, drop it and create a task that refers to the old ID. In each `blocked_by` and `verifies` that names the old ID, write the new ID. On GitHub, close the old issue as not planned and link the new issue

## Files

```
CLAUDE.md / AGENTS.md            # agent file: stack, layout, `just check`, how to start the system
                                 # (start command, seed data, test accounts)
plan/
├── 00-business-case.md          # source document, read-only
├── 01-project.md                # summary, open questions, limits, QA machine, next IDs, wave table
├── decisions.md                 # D###: plan-structure and technical decisions
├── qa.md                        # QA playbook: requirements, environments, ordered QA steps
└── waves/
    ├── W01-walking-skeleton.md  # implemented
    ├── W01B-auth-foundation.md  # implemented, inserted at W01 review
    ├── W02-user-onboarding.md   # ready (active)
    ├── W02-user-onboarding.graph.json  # dependency graph of W02, written by the graph script
    ├── W03-billing.md           # ready
    ├── W03-billing.graph.json   # checked before activation
    ├── W04-reporting.md         # draft
    └── W05-admin-console.md     # dropped
```

- Never delete a wave file
- Never edit a `.graph.json` file. Regenerate it from the wave file
- Never edit the business case, so that its section anchors stay stable for `Traces`

## Pick the procedure

For a request to capture an idea or plan specific waves, [prepare a wave](#prepare-a-wave) directly. For routine execution, find which procedure is due by piping the issue list into the graph script ([Next step](references/state-machines.md#next-step)):

```bash
gh issue list --state all --limit 1000 --json number,state,stateReason,labels,assignees \
  | uv run <this-skill-folder>/scripts/plan_graph.py --next plan/waves
```

- When `--next` reports `validation: revalidate`, [revalidate](references/versions.md) before execution. When it returns `plan`, prepare the first open queue row and select it for hand-off once approved
- To make the first plan from a business case, follow **Procedure A**
- When each task of the active wave is finished, dropped, stopped by a `needs-replan` or `0-impediment` label, or blocked, directly or through other tasks, by a stopped task or by a QA task, follow **Procedure B**. Pending QA alone does not delay review. When the execution route has a stricter review trigger, the Coordinator applies it. Keep each epic open until all closure conditions hold
- When a `discovery`, `qa-finding` or `needs-replan` issue is open, follow **Procedure C**
- To do a QA task, or to check again a finding that has the label `qa-recheck`, follow [QA task](references/qa-task.md)
- To do a demo task, follow [Demo task](references/demo-task.md)
- When the PM asks where the plan stands or what agents can implement, write the [status report](#status-report)

Before you write a plan file, read its template:

- [Project files](references/project-files.md): `01-project.md`, `decisions.md` and `qa.md`
- [Wave file](references/wave-file.md): the wave file, the task brief, the QA brief, the graph block and the brief rules

Before you write the plan to GitHub or read issue states from GitHub, read [GitHub sync](references/github-sync.md).

## Procedure A: decompose the business case

1. Read the full business case
2. Write the summary in `01-project.md`: objective, stakeholders, success criteria, constraints and out of scope
   - Number the success criteria `SC1`, `SC2`
   - Give each item 1 to 3 lines and a link to its section. Do not write the business case again
   - Write the requirements of `qa.md` from each applicable section of the business case ([QA playbook](#maturity-checkpoints))
3. Write `## Open questions` in `01-project.md`. Order the questions by how much each answer can change the plan, largest change first
4. For each question whose answer can change the waves, write a `spike` task in W01 or ask the PM
   - A spike is a task that answers a question. It has no PR
   - The result of a spike is a recommendation on its issue. The Coordinator logs the recommendation as a decision
5. Divide the project into 3 to 7 waves. Order them by risk and by dependency
   - W01 is a walking skeleton (a thin slice from end to end) or a test of the assumption with the highest risk
6. Write the wave table in `01-project.md`
7. Write one `draft` file for each wave in `waves/`, with its `executor`
8. **Checkpoint:** show the PM the waves, each wave `executor` that is `human` or `tbd`, the open questions and the signals of [Actors](#actors). Apply the [checkpoint rule](#actors)
9. [Prepare](#prepare-a-wave) W01 with the [maturity checkpoints](#maturity-checkpoints). [Activate it](#activate-a-wave) once ready
10. Prepare each other wave the PM asked to plan in full
11. Keep the other ideas as drafts with all known decisions
12. Log `D001`: the initial waves and the reason for them
13. Do the [plan checks](#plan-checks). Correct each failure, then do the checks again
14. Sync the plan to GitHub
15. Commit `plan: initial decomposition` after the sync, so that the commit includes the issue numbers
16. [Hand off](#hand-off-a-wave) W01 once active

### Plan checks

Check each item that applies to the change. Apply full planning checks (epics, tasks, graph, QA and demo) to every ready wave you prepare or revise. Check execution and hand-off only for the active wave. Correct each failure, then check again.
Report one line with only the IDs that you checked, such as `RWP: Pass: RWP_01–RWP_05 · n/a: RWP_07`. Add `Fail:` with each ID that still fails. Never report a voided ID.

- [ ] **RWP_01 PM boundaries** (§Actors, §Rules): No plan file, brief or agent file has an implementation instruction or a UAT scenario. The word "milestone" is not in the plan. Each epic entry and each brief is in English, written with `asd-ste100`
- [ ] **RWP_02 Task limits** (§Levels): Each task is in the task limits of `01-project.md`
- [ ] **RWP_03 Brief rules** (§Rules): Each brief obeys the brief rules in [Wave file](references/wave-file.md)
- [ ] **RWP_04 Epic outcome** (§Levels): For each epic of a ready wave, if each task of the epic that is not `dropped`, in all waves, is done, the `Outcome (FMO)` of the epic is true. Each epic of a ready wave has `Traces`
- [ ] **RWP_05 Executor** (§Levels): No brief has `tbd`. A wave file created with 3.0.0 or later gives the `Executor` of the wave, of each epic entry and of each brief
- [ ] **RWP_07 IDs** (§IDs): No ID is renumbered or used again. `Next IDs` is current. Each carried task obeys ID rule 5
- [ ] **RWP_08 Files** (§Files, §Pick the procedure): No wave file is deleted, no graph file is edited by hand, and the business case is unchanged. Each plan file follows its template
- [ ] **RWP_09 Success criteria** (§Procedure A): The exit criteria of at least one wave cover each success criterion
- [ ] **RWP_10 Graph** (§Dependency graph): [The graph script](#dependency-graph) answers `{"ok":true,…}` for each ready wave file, and the graph file is committed with it
- [ ] **RWP_11 Wave review** (§Procedure B): Each carried task and each discovery has a verdict with its evidence in the closed wave file. Each changed wave has `## Changes since original plan` with a decision ID
- [ ] **RWP_12 Hand-off** (§Hand off a wave): The PM saw each unresolved item. No agent starts the wave before `agent_ready: true`
- [ ] **RWP_13 Triage** (§Procedure C): Each triage task has its QA, and the active wave has at most 40 tasks
- [ ] **RWP_14 QA coverage** (§Quality assurance, §Which QA tasks to plan): Each epic has a final QA task. Its QA scenarios come from the `Traces` of the epic, and at least one goes through more than one task
- [ ] **RWP_15 Independence** (§Independence): The executor of each QA brief is QA on the QA machine
- [ ] **RWP_16 Blocking QA** (§Blocking): Each QA task in a `blocked_by` has a permitted reason in `why`, and no QA task blocks a full wave
- [ ] **RWP_17 Findings** (§Findings and verdicts): Each open finding has a fix task with `Fixes finding`. Each `rejected` QA task has a re-QA task
- [ ] **RWP_19 Maturity review** (§Maturity checkpoints): Each mandatory checkpoint whose trigger is true, and each optional checkpoint that the PM chose, has its task, or a decision logs the waiver of the PM. Until its trigger is true, the verification loop is a scope bullet of a `draft` wave
- [ ] **RWP_20 QA playbook** (§Maturity checkpoints): For each `FR-NN` and `NFR-NN` that an epic of a ready wave traces, a QA scenario cites the ID, or a decision logs the waiver of the PM
- [ ] **RWP_21 Traps** (§Traps): Each `Traps` line has the form `Want: … Not: …` and names an effort sink inside the deliverable
- [ ] **RWP_23 Demo** (§Demo): Each ready wave has one demo task `WNN-DEMO` with `Executor: agent`. Its `blocked_by` names each task of the wave and no QA task. Its `After` lists each change that a user can see, or says why the wave changed nothing that a user can see. `qa.md` has a `## Demo` section
- [ ] **RWP_24 States** (§Statuses): Each state that the change wrote is a permitted change of [State machines](references/state-machines.md). `plan_graph.py --hitl plan/waves` answers `{"ok":true,…}`
- [ ] **RWP_26 CI baseline** (§Maturity checkpoints): W01 starts with the CI baseline unless the PM waived it in a decision. Each later agent task is `blocked_by` that baseline when present
- [ ] **RWP_27 Fast and full checks** ([Verification scope](references/wave-file.md#verification-scope)): Each agent implementation task other than the baseline names the fast check in `Verify` for the task and its subtasks. Each epic of a ready wave names its full check and the evidence required for closure. The commands match the repository
- [ ] **RWP_28 Epic QA** ([Final epic QA](references/qa-task.md#final-epic-qa)): The final QA brief covers the combined revision, acceptance criteria, verdict recipient and correction loop. Closure uses the matching results
- [ ] **RWP_29 Wave readiness** (§Statuses): Each wave requested for implementation planning is `ready` or names what prevents it. Parked waves stay `draft`. Only the first open queue row may have `active: true`
- [ ] **RWP_30 Epic hand-off** ([Epic hand-off](references/wave-file.md#epic-hand-off)): Each epic can reach a combined candidate without waiting for its own final QA. The Coordinator can identify the work, verification, exceptions and evidence needed for delivery
- [ ] **RWP_31 Version** ([Versions](references/versions.md)): New waves record creation. Preserve past preparation. Record current validation after full checks and require it at hand-off

IDs never change and are never used again. To change the meaning of an item, move its line under `#### Voided` with `void <date>, replaced by RWP_NN`. Give the new item the next free ID.

#### Voided

- **RWP_22 Version** (§Version): Each new wave file records the current skill version in `skill_version`. Void 2026-12-13, replaced by RWP_31
- **RWP_25 Detail by status** (§Statuses): Each wave has the detail of its status. Only the active wave has open tasks. One wave is `active`, or the project is complete. At most one wave is `planned`. Void 2026-12-12, replaced by RWP_29
- **RWP_18 CI baseline** (§Maturity checkpoints): The first task of W01 is the CI baseline, or a decision logs the waiver of the PM. Each agent task after it is `blocked_by` it and has `just check` in `Verify`. Void 2026-12-12, replaced by RWP_26 and RWP_27
- **RWP_06 Detail by status** (§Statuses): Each wave has the detail of its status. Only the active wave has tasks. One wave is `active`, and at most one wave is `planned`. Void 2026-12-05, replaced by RWP_25

### Dependency graph

- **Source:** the wave header, epic entries and briefs, including the graph block at the end of each brief. Only the Coordinator writes them, as [Wave file](references/wave-file.md) says
- **Graph file:** `plan/waves/<wave file name>.graph.json`, beside the wave file. The graph script writes one [current graph](references/graph.schema.json) per wave with briefs.

  | Key | Content |
  |---|---|
  | `schema_version`, `wave`, `executor` | Shared planning release, wave ID and executor. [Version history](references/versions.md) also travels with the graph |
  | `epic_count`, `epics` | Number of distinct local epics and their entries by ID, including continuations. Each entry lists `tasks` and `qa` in graph order, `final_qa` IDs, executor and, when given, title, `continued_from` and `full_check` |
  | `status`, `active`, `tbd` | The status, the active flag for a ready wave, and each wave or epic of it that has the executor `tbd` |
  | `issues`, `unread` | The issue number of each ID of the wave, and of each blocker in a different wave file. `unread` has each heading whose issue is not written as `→ #57` |
  | `nodes` | Each graph block, with its `kind` (`task` or `qa`), its `state` and, for a task, its `executor` and `verify` when given |
  | `edges` | Each blocker as `{"from": "E03-T02", "to": "E04-T01", "why": "…"}`. The `why` of a `verifies` edge is `verifies` |
  | `batches` | IDs grouped by dependency depth within the wave. Check live readiness before launch |
  | `gates` | For each blocking QA task, the tasks that it blocks |

The graph script needs `uv` ([install](https://docs.astral.sh/uv/getting-started/installation/)); confirm it with `uv --version`. Run it after each change to a wave with briefs, and commit the graph file with the wave file:

```bash
uv run <this-skill-folder>/scripts/plan_graph.py plan/waves/W02-user-onboarding.md
```

- It answers `{"ok":true,"file":"…","epic_count":2}`, with `changes` when it wrote the graph file
- It fails and writes nothing when a brief has no valid graph block, a `todo` brief lacks a required line of the [brief rules](references/wave-file.md#brief-rules), an ID is unknown or dropped, the graph has a cycle, two parallel tasks that are `todo` have a common path in `touches`, an `Executor` breaks a rule of [Levels](#levels), or the states of the wave file break an invariant of [State machines](references/state-machines.md). The last line of stderr lists each error with its correction. Correct the wave file and run it again
- If a graph is unreadable, verify the source wave and run `plan_graph.py --repair <wave.md>`. This rebuilds the graph without renewing validation. For an unsupported version, use a compatible reader
- With `--check`, it writes nothing and fails when the graph differs from current output. Generating or comparing a graph never validates a wave for execution
- Prefer short, independent chains to long serial chains across epics. Report the longest chain, the number of `batches`, in the hand-off
- With `--hitl plan/waves`, the script checks wave order, status, activation, the table, executors, `Next IDs` and each new-format ready graph without writing. It reports normalized `status`, `active`, `executor`, `unresolved` and `agent_ready`. Only the active wave can return `agent_ready: true`. Open human tasks and `tbd` executors prevent it. A carried task counts in its receiving wave
- To check which IDs are [ready](references/state-machines.md#ready), pipe the issue states into `--ready`:

  ```bash
  gh issue list --state all --limit 1000 --json number,state,stateReason,labels,assignees \
    | uv run <this-skill-folder>/scripts/plan_graph.py --ready plan/waves/W02-user-onboarding.graph.json
  ```

- For `--next`, see [Pick the procedure](#pick-the-procedure)
- `--ready` and `--next` refuse a terminal on stdin and time out on a stalled pipe; run `uv run <this-skill-folder>/scripts/plan_graph.py --help` for options such as `--timeout`

## Procedure B: review a wave

1. Get the issue states from GitHub: `gh issue list --label wave:W01 --state all --limit 500 --json number,title,state,stateReason,labels,assignees`
2. Write the task states and the QA verdicts in the wave file
3. Give each task one state: `done`, `dropped` with a reason, or `carried→WNN`
   - Carry each QA task that has no verdict, together with its epic (ID rule 5)
   - Never carry the demo task. If it is not done, remove each unfinished task from its `blocked_by` and its `After` (write "No demo" when no visible change remains). Run the graph script, commit the two files, such as `plan: trim W01-DEMO`, and sync its issue. Then wait until it is done. The demo shows the work that merged
4. Map each exit criterion to the existing QA reports. Ask the PM for independent QA on the QA machine only for criteria that still lack current evidence. Record each result and its evidence under `## Exit criteria`. Do not rerun a passed epic suite at wave review
5. For each unmet criterion, record a carried task or discovery and tell the PM what remains. Propose the scope to close. Keep the current wave active until approval
6. Write `## Learnings` in the closed wave file
7. Compare each carried task and each discovery with the default branch, and give it one verdict. A discovery is work that the plan did not include
   - The discoveries come from the open `discovery`, `needs-replan` and `qa-finding` issues, from `## Discoveries` and from Learnings
   - Write each verdict and its evidence in the closed wave file
   - Do the plan action now. Do the GitHub action only at the sync, after the PM approves

   | Verdict | Evidence | Plan action | GitHub action |
   |---|---|---|---|
   | Holds | The current files still need the work | None | None |
   | Fixed | A merged PR or a commit on the default branch does the work | Set a carried task to `done` | Close the issue as completed, and cite the change |
   | Gone | The problem does not occur, and no change fixed it | Set a carried task to `dropped` | Close the issue as not planned, and cite the proof |
   | Stale | The current files still need the work, but the brief or the issue quotes code that changed | Write the brief of the item from the current files | None |

   - Exception: do not close a `qa-finding` issue that has the verdict Fixed or Gone. At the sync, comment the evidence on it and add the label `qa-recheck`
   - QA runs the reproduction of each `qa-recheck` finding and closes it (finding rule 3). If the epic of the finding has no open QA task, ask the PM to start a QA session for the recheck

8. Put each discovery that has the verdict Holds or Stale in one bucket

   | Bucket | Condition | Action |
   |---|---|---|
   | (a) | The discovery agrees with the goal of the next wave | Amend the next wave. This bucket is the default |
   | (b) | The discovery is a separate block that must come first, such as a foundation or an architecture correction | Insert a wave, such as `W01B`. Use this bucket only if (a) weakens the goal of the next wave |
   | (c) | The discovery belongs to a later wave | Add it to the scope of a later wave, or add a wave at the end |
   | (d) | The discovery makes a later wave invalid | Drop that wave, or merge it into a different wave |

9. Find the first open row after this wave, skipping parked drafts. If work remains and there is no such row, add a regular wave. If no work remains and no row follows, skip to step 14
10. Do the [maturity checkpoints](#maturity-checkpoints)
11. [Prepare or recheck](#prepare-a-wave) the next wave with the carried work. Reuse its existing briefs and IDs. Propose activation only when ready
12. Recheck later waves affected by discoveries or changed dependencies. Keep unrelated drafts and ready plans intact
13. If an unresolved decision blocks the next wave, report it at the checkpoint and leave that wave inactive
14. Add `## Changes since original plan` to each wave that changed: the change, the reason and the decision ID
15. Log one decision for each change to the plan structure
16. Set the task limits and the QA limits again from the PR sizes and the rejection rate of the closed wave
17. Update the wave table and `Next IDs` in `01-project.md`. Keep the current activation in both the table and the wave files. Regenerate changed graphs before the checks, including for the last wave
18. Run the [plan checks](#plan-checks). **Checkpoint:** show the PM the demo record of the closed wave first. Then show the QA verdicts, the open findings, the criteria that are not met, the verdicts of step 7 and the changes to the plan structure. Apply the [checkpoint rule](#actors). If the PM refuses, revise the plan and show the checkpoint again
    - After approval, apply the transition. Mark the reviewed wave `implemented` in the file and table, remove its active flag and regenerate its graph. [Activate](#activate-a-wave) the approved next wave only if ready. Otherwise keep the queue inactive and rerun `--hitl plan/waves`. Resolve failures before sync
19. Sync the plan to GitHub. Keep an Epic open until all [closure conditions](references/state-machines.md#epic) hold. Reconcile each issue under E2/E5. In Nachos, Epic Check closes an Epic with an implementation stack. Head Chef closes an eligible Epic without one at wave review. Do the actions of step 7
20. Commit, for example `plan: review W01, insert W01B, amend W02`
21. [Hand off](#hand-off-a-wave) the new active wave if there is one

## Activate a wave

When no wave is active, recheck the first open non-parked wave and its dependencies. Once ready and approved for execution, set `active: true`, write `ready (active)` in its table row and regenerate its graph. Run `--hitl plan/waves` before sync. If this is a standalone activation, sync now. Otherwise use the calling procedure’s sync step. Regenerate affected graphs with the issue numbers.

## Hand off a wave

If no wave is active, [activate the first eligible wave](#activate-a-wave). Stop if it cannot start and report why. Perform the steps below only for the active wave.

1. Get the issue states of the wave, as step 1 of Procedure B says. Get each carried task by the issue number of its heading (`→ #NN`)
2. Write the states in the wave file. Automatically [revalidate the selected wave](references/versions.md), including a legacy active wave. Hold on failure. Commit changes together, such as `plan: hand off W02`
3. Run `uv run <this-skill-folder>/scripts/plan_graph.py --hitl plan/waves`
4. If the wave has `agent_ready: false`, show the PM its version gaps or unresolved items by ID, and stop
5. When the PM closes a human task, or when you resolve a `tbd` item, do this procedure again from step 1
6. When the wave has `agent_ready: true`, prepare the [epic hand-off](references/wave-file.md#epic-hand-off). Report any gaps before assigning the affected work. Tell the PM which work can start

## Status report

The status report tells the PM what agents can implement and which decisions the plan waits for.

1. If a wave is active, get its issue states as step 1 of Procedure B says. Otherwise omit the first tree and explain what is next
2. Run `uv run <this-skill-folder>/scripts/plan_graph.py --hitl plan/waves`
3. Lead with `upcoming_epic_count` from `--hitl` (distinct known epics in regular draft and ready waves, including the active wave), then `epic_count` (also includes implemented waves). Both exclude parked and dropped waves. These are planning counts, independent of GitHub closure. A continuation counts once per wave and once in each applicable project total. Never sum the rows. Name `draft_waves` as provisional, even when no epic is defined yet
4. Include the shared release and [per-wave versions](references/versions.md) in every report. Done when each open task of the active wave is in the tree and each 🙋 cites an item of the list

````markdown
# ACME: implement the plan

**5 known epics ahead · 7 in the project · Planning <release>**. W03 and W05 are drafts. Their counts can change.

Plan: `plan/` on `main` of `acme/app`. The active wave is W02, and it is ready for agents. Each task below has its brief in `plan/waves/W02-user-onboarding.md` and on its issue. The `blocked by` links of each issue give the order.

```
W02 user-onboarding (ready, active) · 2 epics · planned 4.9.0 · validated <release> · current · agents can start
├── E03 Users sign in with a password (#41)
│   ├── E03-T01 (#56) Session table
│   ├── E03-T02 (#57) Login endpoint
│   └── E03-QA1 (#60) QA: Users sign in with a password
├── E04 A new user gets a welcome email (#52)
│   ├── E04-T01 (#61) Email template
│   └── E04-QA1 (#63) QA: A new user gets a welcome email
└── W02-DEMO (#64) Demo: user onboarding
```

## Needs the PM decisions

1. Billing provider: choose the provider. W03 cannot start without this answer
2. Admin console (W05): decide who operates it

```
W03 billing (draft, missing provider decision) · 1 known epic · 🙋 item 1
W04 reporting (ready) · 2 epics · planned 4.9.0 · validated 4.9.0 · revalidate before launch
W05 admin-console (draft, `tbd`) · no epics defined yet · 🙋 item 2
W801 data export (draft, parked) · excluded
```
````

- **First tree:** the active wave, then its epics, then each task and QA task that is not `done` or `dropped`, in ID order, then the demo task. When `agent_ready` is false, write `not ready for agents`
- **List:** only what waits for the PM: each `unresolved` item of `--hitl` that the PM must do or decide, unless it has an issue and that issue is closed, each open question of `01-project.md` that the PM must answer, and each PM checkpoint to come
- **Second tree:** show each other wave on one line with its status and local `epic_count`. Mark excluded waves and name any missing decision or work for a requested plan. Include implemented waves in a full inventory
- **🙋:** put it, with its item number, only on the wave, epic or task that waits for that item. A QA task and a `needs` never get it
- The report contains no task state, no dependency, no graph batch and no implementation instruction. The issues and the graph file give them

## Procedure C: triage during a wave

An implementer never adds scope without a report and never edits `plan/`. Only one Coordinator writes `plan/` at a time. End a triage before a wave review starts.
When a task shows something that the plan did not include, one of these cases applies:

| Case | Result |
|---|---|
| The work is in the scope of the task and changes no contract | The implementer does the work and reports it in the PR |
| The work is new, agrees with the wave goal and has no effect on other tasks | The implementer opens an issue that gives the task ID, with the labels `discovery` and the active wave. No agent executes it before triage |
| The work changes a contract, makes a different task invalid or exceeds the task limits | The implementer stops, comments on the issue and adds the label `needs-replan` |

Before changing the wave file, the Coordinator gets the issue states of the wave from GitHub, as step 1 of Procedure B says, and writes the state of each task in the wave file, including a task that is open again. Thus the graph script does not compare a new task with finished work.

For each `needs-replan` issue, the Coordinator amends the wave file, logs a decision and removes the label, or defers the issue to the wave review. To defer an issue, comment `Deferred to the wave review` on it, and add a line that names the issue to `## Discoveries` of the active wave file. That line tells a later session that the plan has the issue.

For each open `discovery` or `qa-finding` issue that has no task, the Coordinator does these steps:

1. If the wave would exceed 40 tasks, or if the new task is a human task and agents started the wave, defer the issue to the wave review and stop
2. Add a task to the active wave file, with the next free task ID of its epic
   - For a `discovery` issue, the epic is the epic of the task that reported the issue. Add a line that names the issue to `## Discoveries`, with the ID of the new task
   - For a `qa-finding` issue, the epic is the parent of the issue
3. Give the task its QA:
   - For each added task, update [pending final QA](references/wave-file.md#verification-scope). Coordinate with the current owner before changing scope. Amend only unclaimed `todo` briefs. For a `discovery` without a pending final QA, create the next final QA task and preserve past verdicts
   - For a `qa-finding` issue, obey rules 4 and 5 of [Findings and verdicts](#findings-and-verdicts)
   - If the demo task is `todo`, add the new task to its `blocked_by`, and to its `After` when a user can see the change, in place of a "No demo" line
4. Do the [plan checks](#plan-checks) on the new task and on each QA brief that changed
5. Sync the plan to GitHub
6. Commit `plan: triage`

## Quality assurance

The implementer runs fast checks. The closing implementer owns Full. Independent QA verifies acceptance before discretionary Full and returns its evidence through the Coordinator. Preserve mandatory repository gates. Keep the final QA issue untouched until publication.
QA is not UAT: see [Actors](#actors).

### Which QA tasks to plan

- **For each epic (default):** a final QA task tests all the tasks of the epic against the `Traces` of the epic. Plan [final epic QA](references/qa-task.md#final-epic-qa) on the combined candidate before merge. Give the QA brief the acceptance items, scenarios and expected results
  - At least one QA scenario of the final QA task goes through more than one task. The acceptance items of one task alone do not cover that scenario
- **Intermediate:** when an epic has more than 5 tasks or more than 2 graph batches, add a QA task after its first slice that a user can see
- **For one task (exception):** only for high risk, add a QA task with `"verifies": ["E04-T03"]` and the title `QA: <task title>`
  - High risk is a shared contract, security, a data migration, money or a change that cannot be reversed
- Do not let all the epics end in the last graph batch, so that the QA tasks do not all start at the end of the wave
- For an enabler epic (infrastructure or tooling), the user is the next developer or agent that uses its result
- For a spike epic, the QA task checks that the answer resolves the open question

### Independence

- Use a fresh QA session on the QA machine, with no implementation context for the tasks that it tests. It can be the same model
- A session that wrote or reviewed code for a task must not do the QA of that task
- The QA report records the independence, because a shared GitHub account cannot prove it
- A QA brief has no step for a person

### Blocking

- Keep `verifies` dependencies for publishing the verdict. Final epic QA tests the closing revision before merge. Claim the issue only when [ready](references/state-machines.md#ready). Intermediate and single-task QA still test merged work
- By default, no task names a QA task in its `blocked_by`. Later tasks, epics and graph batches continue while QA tests
- A QA task is blocking when a task names it in `blocked_by`. Add it only to the tasks for which work without a passing verdict is expensive to reverse, never to a full wave, and give the reason in `why`. Name only a QA task that is open or that has a passing verdict. The permitted reasons are:
  - A later task uses a contract or schema that the QA task tests
  - The work includes security, possible data loss, money or a migration that cannot be reversed
  - A release or a deployment follows
- A blocking QA issue closes only on a passing verdict, as rows Q4 and Q5 of [State machines](references/state-machines.md#qa-task) say
- A QA task never gates the wave review

### Findings and verdicts

Apply the first matching verdict. Keep an independent QA rejection in force while a `blocker` or `should` remains open, including outside Nachos.

- `rejected` if a QA scenario fails, if an acceptance item or the `Verify` command of a tested task fails on the tested revision, if a traced success criterion is not met, or if any `blocker` or `should` is open. A `rejected` verdict has one finding or more
- `accepted-with-findings` if each scenario passes and the only remaining findings are nonblocking cosmetic issues or edge cases rated `nit`
- `accepted` in all other cases

Apply the rules below to published findings and verdicts. Before publication, use the [candidate correction loop](references/qa-task.md#before-merge).

1. A finding is an issue named `Finding (E04-QA1): <title>`. It has the labels `qa-finding` and the active wave, and is a sub-issue of the epic. It gives the steps to reproduce, the expected result and the actual result
2. The Coordinator creates one fix task for each finding in Procedure C. The fix task has `Fixes finding: #71`, and its acceptance items include the reproduction
3. Only QA closes a finding, after the reproduction passes on the default branch (row F5 of [State machines](references/state-machines.md#finding)). The one exception is a waiver of the PM (row F8)
4. After `accepted-with-findings`, the reproduction check of rule 3 is sufficient. When only the fixes continue in another wave, keep the QA verdict in the original wave without adding duplicate QA
5. After `rejected`, the Coordinator also adds one re-QA task for the rejected QA task. A re-QA task is a QA task with the next free QA ID
   - The re-QA task verifies the fixes and repeats the failed scenarios. For a rejected final QA, mark the replacement as final and cover the combined candidate again
   - If the rejected QA task was blocking, the re-QA task replaces it in each `blocked_by` that names it
6. After two `rejected` verdicts in sequence on one epic, the Coordinator stops, adds the label `needs-replan` to the epic and asks the PM. When the PM answers, the Coordinator logs the answer as a decision, removes the label, and continues with rules 2 and 5 or drops the work
7. If a finding changes the scope or a contract, it is a `needs-replan` case of Procedure C

## Demo

QA proves the work to the agents. The demo task tells the PM what to watch: what the wave changed for a user, or that it changed nothing that a user can see. A demo is not UAT: it has no scenario and no verdict.

- Each ready wave has one demo task, `WNN-DEMO`, under a `## Demo` heading after the epics
- Its `blocked_by` names each task of the wave, with the `why` `the demo shows the work of the wave`, so that it runs last. It names no QA task
- Its `After` lists each change that a user can see. A wave with no such change still has its demo task: its `After` tells the PM that the wave changed nothing that a user can see, and names the work that the wave did instead
- Its executor is `agent`. It tests nothing, so it needs no QA task and no independence
- It does not wait for QA verdicts. The demo record gives the verdict of each QA task that tested a change that it shows, or `pending`
- The `## Demo` section of `qa.md` gives the demo folder, the recipe, the video format, the record template and the index of the project
- The PM sees the demo record first at the checkpoint of the wave review

## Maturity checkpoints

Do these checkpoints in Procedure A and at each wave review. A mandatory checkpoint whose trigger is true adds its task, unless the PM waives it. An optional checkpoint adds its task only when the PM chooses it. Log each waiver as a decision.

- **CI baseline** (always, the first task of W01): a chore task writes the agent file, a `justfile` and a lefthook pre-commit configuration.
  - Document how to run [fast and full checks](references/wave-file.md#verification-scope), including the task-specific fallback when no fast recipe exists. `just signoff` refuses a dirty tree, runs the required checks on the pushed HEAD, and posts a green status with `gh signoff`
  - Each pre-commit hook calls a `just` recipe. Each recipe is one line. The logic is in scripts
  - Each agent task after the CI baseline is `blocked_by` it. Use task-specific proof for the baseline itself and for human tasks
- **CI mature** (optional: when `just check` is slow, or the project has more than one contributor or makes releases, the PM chooses): `just check` selects checks from changed files, `--only NAME` runs one check and a separate command or flag runs the full suite. `just merge` squash-merges a PR only at the head SHA that has a green signoff. Add a GitHub Actions runner only for a mature private repository with more than one contributor or with releases
- **Verification loop** (once, when the checkout builds and starts as-is, and one real user journey can be driven end to end): a chore task runs `create-verification-skill`. Until then, keep a placeholder scope bullet in a `draft` wave. After that, when a wave changes the feature map, a user journey, the launch or the harness, add a task that runs `maintain-verification-skill`
- **QA playbook** (always): `plan/qa.md` holds the requirements, the environments and the ordered QA steps, as [Project files](references/project-files.md) says. At each wave review, update it from the QA reports

## Traps

A trap is work inside the deliverable that uses effort but adds no value. When a task has a probable trap, name it in the `Traps` line of the brief. Avoid these planning traps:

- Want: a task that stops when its acceptance items pass. Not: a task that polishes a detail without value
- Want: a late human task, such as an approval before a deploy, in the next wave. Not: that task in the active wave, where it stops all agents

## Version

This file owns the common release. Follow [Versions](references/versions.md) for history, automatic revalidation and release changes.
