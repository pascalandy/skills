# Taxonomy

## Shared lifecycle (core:)

### Skill use

- Procedure
  - Def: the part of a skill that carries out a specific step, with its own checks and safeguards
  - Note: `oem`, section Skills. In `file-pr`, publishing a change includes the procedure for writing PR text
- Reference
  - Def: a mention of a convention or a pointer to data that asks for no procedure to run
  - Is not: a skill call, even when the reference names the skill that owns the data
  - Note: `oem`, section Skills. Citing the `tk` convention in another skill only identifies its source
- Skill call
  - Def: an instruction to use another skill for a procedure or a whole task
  - Is not: a reference or proof that the condition for a call was met
  - Note: `oem`, section Skills

### Delegation

- Brief
  - Def: the message that starts a worker: a bounded task, input paths, permitted writes, the evidence to return and a completion criterion
  - Is not: a wave-plan Brief, the full definition of one task; the brief of an implementer contains it
  - Note: `poteto-mode`, `references/agent-runtime.md`, section Delegate
- Call batch
  - Def: a group of related tool calls that one worker runs for one result
  - Avoid: batch, for delegated calls
  - Is not: a Cook’s batch of cards or a graph batch of task IDs
  - Note: `tool-call-delegation`, `references/worker.md`, section Run a worker
- Delegate
  - Def: a child agent that T3 Code starts with `delegate_task` and shows under its parent thread
  - Is not: a subagent, which the harness starts with its own tool
  - Note: `t3-runtime`, section Pick the mechanism
- Subagent
  - Def: a child agent that the harness starts with its own tool, such as the Agent tool of Claude Code
  - Note: `t3-runtime`, section Pick the mechanism
- Thread
  - Def: a conversation in the T3 Code sidebar; a launched thread hears only its first message
  - Is not: a review thread, the discussion that one comment opens on a pull request
  - Note: `t3-runtime`
- Tool-call delegate
  - Def: a delegate that runs tool calls or related work for the Head Chef or a Cook
  - Avoid: tool worker
  - Note: `brigade-mode`, nachos route, section Roles
- Worker
  - Def: any agent that another agent starts: a subagent, a delegate or a thread
  - Note: `poteto-mode`, `references/agent-runtime.md`

### Delivery

- Delivery mode
  - Def: the permission that says whether the agent may merge its own pull request
  - Values:
    - full send: the agent merges the pull request once the merge gate passes
    - full stop: the agent stops with the pull request merge-ready and never merges it
  - Note: `full-send` and `full-stop` define each value, `oem` makes full stop the default, and a `brigade-mode` route can set its own default
- Merge-ready
  - Def: a pull request that passes the merge gate that applies to it, so only the merge remains
  - Avoid: ready, for a PR that has passed its merge gate
  - Is not: a wave-plan Ready task, which can start; a grooming Ready issue, which is specified and checked; the `ready` mode of `babysit-pr`, which watches only part of the gate
  - Note: `full-send`, section Merge gate; `full-stop` uses that gate as its readiness check; a `brigade-mode` route applies its own, such as `playbooks/nachos/nachos.md`, section Merge gates
  - Why: The `🍽️ Batch ready` message in `brigade-mode` asks the Head Chef for a decision. It does not establish merge readiness
- Signoff
  - Def: the green `signoff` status that a project's recipe, such as `just signoff`, posts after it runs the checks
  - Is not: an approval that the user gives in the conversation
  - Note: `oem`, section GitHub; the merge rule of a repository lives in its `AGENTS.md`
- Stack
  - Def: a chain of branches on a trunk, where each branch has one pull request based on the branch below
  - Note: `gh-stack`
- Worktree
  - Def: a checkout of one repository, separate from its main clone
  - Note: `poteto-mode`, `references/agent-runtime.md`; the projects `AGENTS.md` sets its path

### Verification

- Decision log
  - Def: a record of the decisions in one run with a pointer to the evidence for each
  - Avoid: trail, audit trail (`show-me-your-work`)
  - Note: `show-me-your-work`, section The format
- Finding
  - Def: one problem that a review or a QA round reports, with its evidence
  - Avoid: issue, for a defect
  - Is not: a GitHub issue, the record that can track a finding
  - Note: a QA finding cites a scenario and its evidence, and a review finding cites `file:line` (`qa-loop` glossary)
- Log review
  - Def: an independent check of the decisions and supporting evidence in a decision log against the run’s transcript
  - Avoid: independent review of the trail (`show-me-your-work`)
  - Is not: a verdict on the change or on the running app
  - Note: `show-me-your-work`, section Independent review of the trail
- Review verdict
  - Def: a reviewer’s answer for one round on a specific subject, such as a diff or a plan
  - Is not: a QA verdict on a running build, the author’s proof or the outcome of the full review loop or a waiver of review
  - Note: `review-loop`, section Start the reviewer, uses `APPROVE` or `CHANGES`
- Verification run
  - Def: one execution of a project’s verification skill
  - Avoid: verify-loop run
  - Note: `diagnose`, `references/parity.md`, section Verification run
- Verification skill
  - Def: the `verify-<app>` skill of a project, which launches the real app and proves the behavior of each feature
  - Avoid: verify loop
  - Note: `create-verification-skill` and `maintain-verification-skill`

## Wave plan (plan:)

### Levels

- Brief
  - Def: the full definition of one task in its wave file; with the agent file, it gives the implementer all the content of the task
  - Is not: the brief of a worker, the message that starts it
  - Note: `rolling-wave-planning`, section Rules
- Demo task
  - Def: the one task of each wave that shows the PM what the wave changed for a user
  - Note: `rolling-wave-planning`, `references/demo-task.md`
- Epic
  - Def: a block of work in a wave that gives one outcome, named by that outcome
  - Is not: a grooming Epic, which groups Stories toward one outcome, possibly across repositories
  - Note: `rolling-wave-planning`, section Levels, which sets its size
- Graph batch
  - Def: a group of task IDs that can run in parallel in a wave’s dependency graph
  - Avoid: batch, for one entry of `batches`
  - Is not: a gate or the set of cards assigned to one Cook
  - Note: `rolling-wave-planning`, `references/wave-file.md`, section Graph block
- QA task
  - Def: an independent test of the work of one epic by QA
  - Note: `rolling-wave-planning`, `references/qa-task.md`
- Subtask
  - Def: an ordered step of commit size inside the pull request of its task
  - Is not: a grooming Sub-task, which is a GitHub sub-issue
  - Note: `rolling-wave-planning`, section Levels
- Task
  - Def: a unit of work sized for one agent session and one pull request
  - Note: `rolling-wave-planning`, sections Actors and Levels. A successor can take over the same task. A task without a pull request records its result on its issue
- Wave
  - Def: one goal and one result that a person can see or measure; a wave can be draft, ready or implemented. Several waves can be ready. Only the active one executes
  - Note: `rolling-wave-planning`, section Levels

### States

- Ready
  - Def: a task that an executor may start
  - Is not: a merge-ready pull request
  - Note: `rolling-wave-planning`, `references/state-machines.md`; `plan_graph.py --ready` lists the ready tasks

## Brigade (kitchen:)

### Units of work

- Barrage
  - Def: a delegated review that checks a stack from one angle, named `manic-<n>`
  - Note: `brigade-mode`, `references/glossary.md`, section Barrages; in the nachos route, a barrage is an angle of a review loop
- Batch
  - Def: the work assigned to one Cook in one repository for implementation, a demo or a QA record
  - Is not: a call batch or a graph batch
  - Note: `brigade-mode`, nachos route
- Blocker
  - Def: a reason a card waits for another card
  - Is not: a blocker in `rolling-wave-planning`, the task in `blocked_by` that must finish first
  - Note: `brigade-mode`, nachos route, which lists the four reasons that count
- Card
  - Def: a unit of work within a batch
  - Note: `brigade-mode`, nachos route

### Roles

- Primary role
  - Def: a role accountable for coordinating delivery or delivering assigned work
  - Note: `brigade-mode` distinguishes the Head Chef and the Cook, including the Epic Check specialization
- Supporting role
  - Def: a role with a bounded assignment to check, monitor or assist delivery
  - Note: A required independent verdict can block delivery. The role category conveys no permission to waive a check

## Grooming (groom:)

### Levels

- Backlog
  - Def: the open issues outside any Epic, without the Sub-tasks
  - Note: `grooming-mode`, section Glossary
- Epic
  - Def: Stories that aim at one outcome, possibly across repositories, held by a `4-epic` issue in the home repository
  - Is not: a wave-plan Epic, a block of work inside one wave
  - Note: `grooming-mode`, section Glossary
- Milestone
  - Def: Epics that serve one shared outcome that a check can verify, held by a GitHub milestone in the home repository
  - Note: `grooming-mode`, section Glossary; `rolling-wave-planning` uses no milestone
- Rank
  - Def: the work order of a Story within its Epic, or of an Epic within its Milestone
  - Note: `grooming-mode`, section Glossary
- Story
  - Def: an issue that grooming placed in an Epic and ranked against the other Stories of that Epic
  - Is not: a user story written as "As a…, I want…", which `matt-mode` uses
  - Note: `grooming-mode`, section Glossary
- Sub-task
  - Def: a sub-issue of an issue that is not an Epic; it follows its parent
  - Is not: a wave-plan Subtask, which is never an issue
  - Note: `grooming-mode`, section Glossary

### States

- Ready
  - Def: an issue that meets the Definition of Ready of `grooming-mode`
  - Is not: a merge-ready pull request
  - Note: `grooming-mode`, section Definition of Ready

## GitHub (gh:)

### Records

- Issue
  - Def: a GitHub record of work to do or of a problem to fix
  - Note: `label-for-issues` owns its labels, states and relationships
- Label
  - Def: a GitHub tag on an issue or a pull request
  - Note: `label-for-issues` owns the label set
- PR: pull request
  - Def: a proposed change from one branch into another, which GitHub reviews and merges
- Ready for review
  - Def: an open pull request that is out of draft and can receive reviews
  - Avoid: ready PR (`poteto-mode`, `autopilot-full` and `autopilot-stack`), regular PR (`file-pr`)
  - Is not: confirmation that a PR is merge-ready
  - Note: `poteto-mode` opens a PR for review before the author supplies proof
- Review thread
  - Def: the discussion that one review comment opens on a pull request
  - Note: `babysit-pr` waits until no review thread is unresolved
- Sub-issue
  - Def: a GitHub issue nested under one parent issue
  - Note: `label-for-issues`

