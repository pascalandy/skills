# Wave file

Read this file before you write a file in `plan/waves/`, a task brief, a QA brief or a demo brief.

## Verification scope

When writing or revising a wave, read the repository's agent file and check recipes. Record the commands it supports. Use the same rule for carried tasks and fixes.

- **Fast check**. Put the affected checks in the task's `Verify` line. Run them after each subtask and on the finished task. Keep task-specific acceptance tests. A fast pass is partial evidence
- **Full check**. Put the complete suite and required evidence in the epic entry. Identify the work that completes the epic. The closing implementer runs it on the final candidate and records command, result, revision and required CI evidence. Include earlier work when an epic spans several PRs or waves. A discretionary full check waits until independent final QA passes. Run it earlier only when repository policy makes it mandatory before QA or before the closing PR can open; record that constraint and retain the post-QA run if policy requires it

If the repository offers only a full suite, put a targeted test or a task-specific acceptance check in `Verify` for the task and its subtasks. Run the suite at that stage only when the repository requires it. Otherwise reserve it for after QA. A changed-files command counts as full only when it runs the entire suite. If no complete suite exists, plan it in the CI baseline or a prerequisite task.

Inspect the selection of each `Verify` command. A default check can expand to the full suite. Give discretionary Full to the closing implementer once and keep the targeted checks with QA. If the repository requires Full before opening a PR or as a prerequisite for a QA criterion, record the exception and run it when due. Preserve required post-merge QA, signoff and CI. Reuse a result only if the repository accepts its receipt for that exact revision.

Keep the complete `Full check` on one line in each epic entry, including a continuation. Keep each `Verify` on one line. Mark only a final QA brief with `- Final epic QA:` and give the instructions on that line. For ready waves created with 4.8.0 or later and for every current preparation or revalidation, the graph script requires the Full check and an explicit final marker when the epic has QA. A [carried fix](../SKILL.md#findings-and-verdicts) that needs only a reproduction check can still have no new QA brief.

Plan [final epic QA](qa-task.md#final-epic-qa) for the combined candidate. During preparation and revalidation, each pending final QA must list all local `todo` and `done` tasks of its epic in `verifies`. Include earlier deliveries in the acceptance criteria. Use intermediate QA for a dependency within the epic. Waiting for the final verdict there would prevent the candidate from being built. Give QA expected behavior without implementation context.

During wave review, verify proof and publication against the [epic closure rule](state-machines.md#epic). Keep the epic open if evidence is missing, failed or stale. Record what the implementer must rerun before another QA pass.

## Epic hand-off

Include the [planning release and validation result](versions.md), published plan revision, active wave, `--hitl` command and result, wave epic count and separate demo ID and issue. For each in-scope epic, follow the graph’s `epics` and `issues` entries. Identify the tasks in dependency order, blockers, affected paths, prerequisites, fast checks and Full evidence. Separate final QA IDs from intermediate QA. Use the briefs for acceptance criteria, scenarios and evidence transfer. Check node states and original entries for continuations. Resolve missing metadata from older plans and repository rules. Verify recorded waivers and any finding-only recheck. An empty `final_qa` list grants no waiver.

When Brigade Mode runs Nachos, use this mapping in the hand-off. Keep the execution roles, session IDs and PR assignments out of the plan and graph.

- Head Chef is the Coordinator. Record the verified hand-off in the run registry. Head Chef selects one closing stack per epic, including earlier deliveries. Work that needs a prerequisite merged or tested goes in a later batch. Graph batches indicate dependency depth. They do not assign Cooks
- The implementation Cook completes the tasks, fast checks, required documentation and applicable Loop 1 reviews. Only the last implementation stack transfers to a fresh Epic Check Cook. Head Chef keeps the same slot and worktree under [the ownership rule](state-machines.md#task). Intermediate batches, the demo and QA records keep their owners
- Epic Check is the closing implementer. It owns Loop 2 under the route’s review rules, requests independent QA through Head Chef, handles corrections and merges under the repository gates. Run discretionary Full after every required QA passes or has a recorded waiver. Use the [final QA procedure](qa-task.md#final-epic-qa) for proof and publication. A changed candidate needs fresh proof
- Epic Check certifies delivery. Head Chef tracks progress within the displayed scope using the closure conditions. The project forecast counts planned epic IDs. Neither a hand-off nor a merge alone earns completion. Epic Check closes the issue only under [E2](state-machines.md#epic). Head Chef checks for deferred closures and reopens invalid ones under E5. Follow the route’s trigger for wave review, including waiting for running QA to finish

## `waves/WNN-<slug>.md`

The example uses a repository with separate fast and full recipes. Substitute the commands and CI requirements of the target repository.

Use the full template for a ready wave. Follow [Versions](versions.md) to record planning and validation. For drafts keep known sections and decisions. Use ordinary notes for unfinished briefs. Add issue numbers as they become available.

````markdown
---
id: W02
project: ACME
status: ready   # draft | ready | implemented | dropped
active: true    # omit unless selected for execution
label: wave:W02
created_with: "<release>"   # copy the version from plan_graph.py --release at creation
executor: agent   # agent | human | tbd
---

# W02: <name>

## Goal
One sentence.

## Exit criteria
- [ ] …

## Epics

### E04: <outcome in plain words> → #52
- Traces: [BC §4](../00-business-case.md#4-onboarding), SC2, FR-03
- Executor: agent | human | tbd
- Problem (CMO): what is wrong or absent today, with its cost.
- Outcome (FMO): what is true when the epic is closed.
- Full check: `just check-full --keep-going` on the closing PR for E04. Require a local pass and full CI on the same head SHA.

#### E04-T01: <imperative title> → #57
- Kind: feature | spike | chore | fix · Executor: agent | human · State: todo
- Today: the current behavior or state, with evidence. A reader understands it without the business case.
- After: what is true when the task is done.
- Traces: [BC §4.2](../00-business-case.md#42-login), D005
- Contract: `POST /login {email,password} → 200 {token} | 401` (or none)
- Acceptance:
  - [ ] `pnpm test tests/auth/login.test.ts` passes (valid login, wrong password, unknown user)
  - [ ] `curl -s -XPOST localhost:3000/login -d @fixtures/ok.json` returns 200 with `token`
- Verify: `just check-fast`
- Out of scope: password reset, rate limiting (E04-T03)
- Traps: Want: one error message for each failure. Not: a new error framework
- Fixes finding: #71 (fix tasks only; #71 stays open until QA closes it)
- Ready review: Coordinator, YYYY-MM-DD, plan checks pass
- Steps (optional):
  - [ ] E04-T01-S1: …

```json
{
  "id": "E04-T01",
  "blocked_by": [{"id": "E03-T02", "why": "contract: it defines `/session`"}],
  "needs": [
    {"what": "Stripe test key", "check": "test -n \"$STRIPE_API_KEY\""},
    {"what": "QA machine access", "check": "ssh -o BatchMode=yes qa-host true"},
    {"what": "Auth tests pass before the change", "check": "pnpm test tests/auth"}
  ],
  "touches": ["src/auth/**", "tests/auth/**"]
}
```

#### E04-QA1: QA: <epic name> → #60
- Kind: qa · Executor: QA on the QA machine · State: todo · Verdict: —
- Procedure: Read <absolute path to rolling-wave-planning/references/qa-task.md on the QA machine> and follow every applicable step
- Context: what the epic delivers for the user, in 2–3 sentences.
- Traces: [BC §4](../00-business-case.md#4-onboarding), SC2, FR-03
- QA scenarios (≤ 8):
  - [ ] FR-03: A new user signs up, logs in and lands on the dashboard (`<exact steps or command>` → `<observable result>`)
  - [ ] FR-03: A wrong password shows an error and does not create a session
- Final epic QA: test the combined E04 revision before merge. Check each task's Acceptance and targeted Verify commands. Send the verdict and evidence to the closing implementer via the Coordinator. Repeat after a fix. Publish only after Ready, a claim and a verified match with the landed revision.
- Traps: Want: each scenario run once with its evidence. Not: a full audit of the screens.
- Output after the QA issue is ready: QA report comment, verdict label and one issue per finding; PM relay with exactly three summary lines (Scope, Verdict and Next), scenario results, findings and verdict. For visible QA, include 4–6 inline PNGs in the PM conversation, a `What each picture shows` table, links to the durable QA disk's `index.html`, `shots/` and `qa.json`, and guided videos for each new or changed journey. For wholly nonvisual QA, state `no visual evidence: <reason>`
- Record owner: <local worker or implementer when this run proves its own task>; record PR implementer: <owner of required checks and merge under the project's delivery instructions>. Name the durable run root, evidence/import recipes and repository record path, such as `docs/qa/<run>.json`. The QA session makes no commit or PR; the local owner commits the delivered run record for the small record PR
- Evidence handoff: <authorized transfer actor, durable inline-PNG relay folder on the coordinator's machine outside worktrees/caches, recipient machine and transfer recipe>; confirm copies and delivered run record are readable there
- Ready review: Coordinator, YYYY-MM-DD, plan checks pass

```json
{"id": "E04-QA1", "verifies": ["E04-T01", "E04-T02", "E04-T03"], "needs": []}
```

## Demo

#### W02-DEMO: Demo: <wave name> → #64
- Kind: demo · Executor: agent · State: todo
- Procedure: Read <absolute path to rolling-wave-planning/references/demo-task.md> and follow every step
- Today: what the PM saw in the demo of the previous wave, in 1–2 sentences.
- After: what the PM can watch, one line for each change that a user can see, with its journey or screen: "A new user signs up (journey `signup`)". For a wave that changed nothing that a user can see: "No demo: <what the wave did instead, in plain words>".
- Acceptance:
  - [ ] The demo folder of `qa.md` holds one file for each line of `After`, named `W02-NN-<journey or screen>`, in viewing order (omit for a "No demo" wave)
  - [ ] The demo record and its line in the index exist, and the record gives the QA verdict of each change, or `pending`
- Verify: `just check`
- Ready review: Coordinator, YYYY-MM-DD, plan checks pass

```json
{
  "id": "W02-DEMO",
  "blocked_by": [{"id": "E04-T01", "why": "the demo shows the work of the wave"}],
  "needs": [],
  "touches": ["docs/demos/**"]
}
```

## Discoveries
- E04-T02, issue #80: <discovery> → E04-T07 | deferred to the wave review | bucket (a|b|c|d), D###

## Changes since original plan
- <change>. Why: … (D003)

## Learnings
````

## Brief rules

- Each acceptance item and each QA scenario is a command with an expected result, or exact steps with a result that a person can see. Never write "works correctly"
- A QA scenario starts with each `FR-NN` or `NFR-NN` of `qa.md` that it tests
- Before handoff, resolve the `Procedure` path of each QA brief and of the demo brief to an installed or source skill, and confirm the executor can read it
- `Traps` is optional, as [Traps](../SKILL.md#traps) says
- The graph script refuses a `todo` brief that lacks a required line in any ready wave or a wave file with `skill_version` 4.5.0 or later. A task has `Today`, `After`, `Acceptance` and `Verify`. A QA task has `Procedure` and `QA scenarios`. The demo task has the lines of a task and `Procedure`. `Acceptance` and `QA scenarios` have one `- [ ]` item or more

## Graph block

Each brief ends with one fenced `json` block. The blocks of a wave file define the dependencies, and [the graph script](../SKILL.md#dependency-graph) checks them and writes them as one graph file. A task block and a demo block have exactly the keys `id`, `blocked_by`, `needs` and `touches`. A QA block has exactly the keys `id`, `verifies` and `needs`. An empty list is `[]`.

- Use each JSON key once. Each dependency goes from a prerequisite to the dependent brief. List each prerequisite once per brief. Self-links and cycles are invalid
- **`blocked_by`:** the tasks and QA tasks that must be closed before this task starts. The `Ready` section of `state-machines.md` gives the conditions that make a task ready. Use wave table order for external blockers. Each dependency chain can reach earlier waves. Each closed transfer chain ends at one current brief. Batches measure depth within one wave
- **`why`:** the reason for the blocker. The permitted reasons are: an acceptance item or the current code needs the other task first, the other task defines a contract that this task uses, both tasks have a common path in `touches`, the demo task shows the work of the wave, or the task must wait for a passing verdict of a QA task ([Blocking](../SKILL.md#blocking)). Possible later work is not a reason
- A task that uses a contract is `blocked_by` the task that defines the contract
- **`verifies`:** the tasks of the same epic that a QA task tests. The QA task is blocked by each of them
- **`needs`:** what the executor must have before the work starts, and that the agent file does not give: an installed application, access to a machine, an API key or a test that passes before the change. Each `check` is one command that exits 0 when the need is met. A `check` never prints a secret
- **`touches`:** the paths that the PR of the task changes or creates, from the repository root. Each entry is one relative file path, or `dir/**` for all the files below a folder. Use `/` separators. Omit `..`, absolute paths and root wildcards. Use `[]` for work that changes no file
- Two tasks are parallel when no `blocked_by` path connects them, in the two directions. Two parallel tasks have no common path in `touches`. If they have one, add the task that must merge first to the `blocked_by` of the other task
- A graph batch is a group of IDs in `batches` of the graph file. It is a view of the graph, not a gate, and the wave file does not record it. Only the Coordinator and the graph script use it: a brief, an issue, and a message to the PM or to an implementer never name a graph batch
