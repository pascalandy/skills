# Taxonomy

## Shared lifecycle (core:)

### Skill use

- Paid call
  - Def: an invocation that can incur a separate usage charge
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
  - Is not: a wave-plan Task card, the full definition of one task; the brief of an implementer contains it
  - Note: `poteto-mode`, `references/agent-runtime.md`, section Delegate
- Call batch
  - Def: a group of related tool calls that one worker runs for one result
  - Avoid: batch, for delegated calls
  - Is not: a Cook’s batch of cards or a graph batch of task IDs
  - Note: `tool-call-delegation`, `references/worker.md`, section Run a worker
- Candidate solution
  - Def: one proposed solution evaluated alongside alternatives for the same task
- Checkout isolation
  - Def: separation of a worker’s files from the parent’s working copy
- Delegate
  - Def: a child agent that T3 Code starts with `delegate_task` and shows under its parent thread
  - Is not: a subagent, which the harness starts with its own tool
  - Note: `t3-runtime`, section Pick the mechanism
- Delegation authority
  - Def: permission to assign specific work to another agent
- Headless run
  - Def: a noninteractive agent session launched from a command line
- Model diversity
  - Def: representation of distinct model families among the results actually obtained
- Provider instance
  - Def: a configured connection with its own supported model identifiers and settings
- Read-only review
  - Def: an examination that leaves the subject unchanged
- Recurring job
  - Def: an agent task whose procedure runs on a repeating schedule
  - Is not: a one-time reminder or a temporary wake-up for an active thread
  - Note: `t3-jobs` and `t3-runtime`, Schedules
- Run status
  - Def: the observed state of a specific execution attempt
- Scope
  - Def: the targets, work and exclusions covered by an assignment
- Session handoff
  - Def: the transfer of context and references to another session that will continue the work
- Solo execution
  - Def: work performed by a single agent when the procedure allows it
- Stop condition
  - Def: an observable condition that ends an autonomous task
- Subagent
  - Def: a child agent that the harness starts with its own tool, such as the Agent tool of Claude Code
  - Note: `t3-runtime`, section Pick the mechanism
- Thread
  - Def: a conversation in the T3 Code sidebar; a launched thread hears only its first message
  - Is not: a review thread, the discussion that one comment opens on a pull request
  - Note: `t3-runtime`
- Throughput checkpoint
  - Def: a review of potential parallel work, conflicting writes and blocking steps before execution
- Tool-call delegate
  - Def: a delegate that runs tool calls or related work for its Lead agent
  - Avoid: tool worker
  - Note: `tool-call-delegation`. In `brigade-mode`, the Nachos route limits this lead role to the Head Chef or a Cook. See Roles
- Uncertain launch
  - Def: a request whose outcome leaves it unclear whether a task started
- Wake mechanism
  - Def: an event that returns control to an agent after its turn ends
- Worker
  - Def: any agent that another agent starts: a subagent, a delegate or a thread
  - Note: `poteto-mode`, `references/agent-runtime.md`
- Worker reuse
  - Def: continuing a task with the same agent to retain necessary local state
- Write ownership
  - Def: assignment of the targets a worker may change during a task

### From planning to implementation

- Acceptance criterion
  - Def: an observable condition that the implementation must satisfy for the requested outcome
  - Is not: the command chosen to check it
  - Note: `matt-mode`, PStack handoff and `rolling-wave-planning`, wave file
- Implementation handoff
  - Def: transfer of a specification or tickets, decisions, dependencies, open blockers and test expectations to the implementation workflow
  - Is not: permission to start implementing or shipping
  - Note: `matt-mode`, PStack handoff to `poteto-mode`
- Material unknown
  - Def: a missing fact or choice whose resolution could change the scope, design, cost or acceptance of the work
  - Note: `grill-for-unknowns` tracks these in a working ledger during planning
- Module interface
  - Def: what a caller needs to know about a module, including its errors, ordering constraints and invariants
- Specification
  - Def: the agreed description of the problem, outcome, design choices and tests that lets someone split work into tickets
  - Avoid: spec
  - Note: `matt-mode`, to-spec and to-tickets
- Task checkpoint
  - Def: the state needed to resume work, including its objective, stopping condition, current revision, next action and outstanding workers
  - Is not: a schedule or evidence that a worker is still running
  - Note: `poteto-mode`, agent runtime and pause-safely

### Delivery

- Authorization
  - Def: permission for a specific actor to take a stated action on a particular target
- Delivery mode
  - Def: the permission that says whether the agent may merge its own pull request
  - Values:
    - full send: the agent merges the pull request once the merge gate passes
    - full stop: the agent stops with the pull request merge-ready and never merges it
  - Note: `full-send` and `full-stop` define each value, `oem` makes full stop the default, and a `brigade-mode` route can set its own default
- Frozen head
  - Def: a specific branch tip held fixed while evidence and decisions are collected for that revision
  - Note: `gh-stack`, Land and `brigade-mode`, Nachos merge gates
- Gate countersign
  - Def: the additional approval required to raise a limit that automated checks normally permit only to tighten
- Merge ceiling
  - Def: the highest consecutive eligible pull request starting at the bottom of a stack
- Merge gate
  - Def: the set of conditions the applicable workflow and repository require for the proposed integration
  - Is not: permission for this agent to perform the merge
  - Note: `full-send`, Merge gate and `brigade-mode`, Nachos merge gates
- Merge-ready
  - Def: a pull request that passes the merge gate that applies to it, so only the merge remains
  - Avoid: ready, for a PR that has passed its merge gate
  - Is not: a wave-plan Ready task, which can start; a grooming Ready issue, which is specified and checked; the `ready` mode of `babysit-pr`, which watches only part of the gate
  - Note: `full-send`, section Merge gate; `full-stop` uses that gate as its readiness check; a `brigade-mode` route applies its own, such as `playbooks/nachos/nachos.md`, section Merge gates
  - Why: The `🍽️ Batch ready` message in `brigade-mode` asks the Head Chef for a decision. It does not establish merge readiness
- Patch identity
  - Def: the stable patch identifier for the change between two revisions in a Poteto review
- Signoff
  - Def: the green `signoff` status that a project's recipe, such as `just signoff`, posts after it runs the checks
  - Is not: an approval that the user gives in the conversation
  - Note: `oem`, section GitHub; the merge rule of a repository lives in its `AGENTS.md`
- Stack
  - Def: a chain of branches on a trunk, where each branch has one pull request based on the branch below
  - Note: `gh-stack`
- Watch
  - Def: monitoring a PR for a specified change in checks, reviews or merge state
  - Is not: permission to merge or evidence that absent checks passed
  - Note: `babysit-pr` and `poteto-mode`, babysit
- Worktree
  - Def: a checkout of one repository, separate from its main clone
  - Note: `poteto-mode`, `references/agent-runtime.md`; the projects `AGENTS.md` sets its path

### Verification

- Decision log
  - Def: a record of the decisions in one run with a pointer to the evidence for each
  - Avoid: trail, audit trail (`show-me-your-work`)
  - Note: `show-me-your-work`, section The format
- Feature map
  - Def: the index of user-facing features and the journeys that a project verification skill can drive and observe
  - Is not: the QA map of current and accepted scenarios
  - Note: `create-verification-skill` seeds the map and `maintain-verification-skill` checks it
- Finding
  - Def: one problem that a review or a QA round reports, with its evidence
  - Avoid: issue, for a defect
  - Is not: a GitHub issue, the record that can track a finding
  - Note: a QA finding cites a scenario and its evidence, and a review finding cites `file:line` (`qa-loop` glossary)
- Finding ledger
  - Def: a record that keeps each finding’s identity, severity and disposition across rounds on the same subject
  - Avoid: ledger without the subject
  - Is not: a decision log, a planning list of unknowns or a brigade delivery ledger
  - Note: `review-loop` reconciles stable IDs, Nachos transfers open IDs between reviewers and `qa-loop` also records scenario and evidence
- Independent verification
  - Def: examination by a separate reviewer or tester of the subject and evidence within the scope assigned by the workflow
  - Is not: a second pass by the author
  - Note: `poteto-mode`, agent runtime and `qa-loop`, Start the QA agent
- Log review
  - Def: an independent check of the decisions and supporting evidence in a decision log against the run’s transcript
  - Avoid: independent review of the trail (`show-me-your-work`)
  - Is not: a verdict on the change or on the running app
  - Note: `show-me-your-work`, section Independent review of the trail
- Measurement baseline
  - Def: an observation recorded before the change under defined conditions
- Regression test
  - Def: an executable check that exposes the original failure for the intended reason and passes after the fix
  - Note: `tdd` and `poteto-mode`, bug-fix, distinguish this from fallback proof when no practical test exists
- Review approval
  - Def: an independent reviewer’s explicit APPROVE for the covered subject
  - Is not: agreement of all required reviewers, budget exhaustion, user authorization or a passing QA verdict
  - Note: `review-loop`, Stop and report and `full-send`, Merge gate
- Review budget
  - Def: the limit on rounds available to obtain a review outcome for one subject
  - Note: `review-loop` and `brigade-mode`, Nachos Cook reviews
- Review outcome
  - Def: the conclusion of the whole review loop after findings, disputes and stopping rules are applied
- Review round
  - Def: one reviewer’s examination of an assigned subject through a valid verdict, including any retries needed to obtain it
  - Is not: a QA round or an entire loop
  - Note: `review-loop`, Routing and budget
- Review severity
  - Def: the effect of a finding on the intended case or callers, classified as blocker, should or nit
  - Is not: a blocking task, a dependency between cards or the user impact of a QA failure
  - Note: `review-loop`, subject blocks and Nachos, Merge gates
- Review subject
  - Def: the precise work a reviewer evaluates, including its boundaries and revision or revision pair
- Review verdict
  - Def: a reviewer’s answer for one round on a specific subject, such as a diff or a plan
  - Is not: a QA verdict on a running build, the author’s proof, the outcome of the full review loop or a waiver of review
  - Note: `review-loop`, section Start the reviewer, uses `APPROVE` or `CHANGES`
- Review waiver
  - Def: a user’s explicit exception to a review requirement for a specified revision where the repository permits it
  - Is not: a verdict or a waiver of QA
  - Note: `full-send`, Merge gate and `qa-loop`, Contract with code review
- Rule exception
  - Def: an approved departure from a technical rule for a specific occurrence and reason
- Self-review
  - Def: a new examination of a deliverable by its own author
  - Note: `poteto-mode`, agent runtime. A `2nd-pass` by that author remains self-review
- Swarm verdict
  - Def: the root agent’s assessment after independent checks of a revision in a swarm
- Testing permission
  - Def: authority to use the test methods necessary for the requested proof
- Verification parity
  - Def: agreement between observations under a stated rule and comparable conditions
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
  - Note: `rolling-wave-planning`, `plan_graph.py render` writes the batches of each wave
- QA task
  - Def: an independent test of the work of one epic by QA
  - Note: `rolling-wave-planning`, `references/qa-task.md`
- Task
  - Def: a unit of work sized for one agent session and one pull request
  - Note: `rolling-wave-planning`, sections Actors and Levels. The implementer splits its task into commits; the plan holds no subtask. A task without a pull request records its result in the journal
- Task card
  - Def: the output of `plan_graph.py show` for one task, QA task or demo; with the agent file, it gives the executor all the content of the work
  - Is not: the brief of a worker, the message that starts it; the worker's brief contains the card
  - Note: `rolling-wave-planning`, section The script
- Wave
  - Def: one goal and one result that a person can see or measure; a wave can be draft, ready, active, implemented or dropped. At most one ready wave waits after the active one
  - Note: `rolling-wave-planning`, section Levels

### States

- Activation
  - Def: the journal event that starts the first open ready wave of the queue after PM approval
- Agent readiness
  - Def: eligibility of an active wave for agent work once the plan passes its checks, no PM question in its scope is open and each of its human tasks is done
- PM checkpoint
  - Def: a point at which the initial plan or a wave transition requires a user decision
- Ready
  - Def: a task that an executor may start
  - Is not: a merge-ready pull request
  - Note: `rolling-wave-planning`, section Dependencies; `plan_graph.py ready` lists the ready work
- Journal
  - Def: the append-only file `plan/events.jsonl` that records the decisions, PM questions, progress and QA verdicts of a plan
  - Note: `rolling-wave-planning`, section Files; only the Coordinator appends, with `plan_graph.py log`
- PM question
  - Def: a question about what to build, why, priorities or an approval that only the PM answers; an open one in the scope of a wave holds agent readiness
  - Is not: a question about how to implement, which the implementer decides
- Wave readiness
  - Def: the state of a fully specified wave that meets the design and planning checks

### Dependencies and verification

- Blocker
  - Def: a prerequisite task that the dependent task waits for, through a contract it uses or its `waits_for` list
  - Is not: a reason to split a brigade batch or the severity of a QA finding
  - Note: `rolling-wave-planning`, section Dependencies
- Carry
  - Def: transfer of unfinished work to a later wave with its task and epic identity preserved
- Closing candidate
  - Def: the pinned revision combining every in-scope task and earlier delivery of an epic for final verification
  - Note: `rolling-wave-planning`, QA task and Nachos, Final Epic QA
- Contract
  - Def: an interface commitment one task defines and another task depends on
- Discovery
  - Def: work identified during execution or review that the plan did not include
- Epic closure
  - Def: the point at which an epic is done: each task done or dropped across waves, its current final QA passed or waived, and no `blocker` or `should` finding open
- Epic hand-off
  - Def: the verified record connecting earlier work and deliveries to an epic’s closing conditions
- Fast check
  - Def: a task’s targeted Verify check that gives partial evidence during implementation
  - Note: `rolling-wave-planning`, `checks.fast` of `project.json` or the `verify` of a task
- Final Epic QA
  - Def: the independent test of the closing candidate before merge, with publication deferred until integration is verified
  - Note: `rolling-wave-planning`, QA task and Nachos, QA items. Nachos also defers publication until the issue is ready and claimed
- Finding recheck
  - Def: a replay on the default branch to decide whether a published finding can close
- Full check
  - Def: the complete suite and required evidence for the combined epic revision
  - Is not: any invocation named check that selects only affected files
  - Note: `rolling-wave-planning`, `checks.full` of `project.json` or the `full_check` of an epic. Repository requirements govern earlier mandatory runs
- Intermediate QA
  - Def: an independent test of merged work within an epic on the default branch once its QA task is ready
  - Note: `rolling-wave-planning`, QA task and Nachos, QA items
- Prerequisite
  - Def: a resource, permission or environment condition verifiable before work begins
- QA attempt
  - Def: one pre-merge evaluation of a candidate, potentially involving several QA agents
- QA record PR
  - Def: a separate pull request that commits QA records when the project requires it
- QA verdict
  - Def: the plan-level assessment of a QA task against the tested criteria and prescribed checks
- QA waiver
  - Def: the PM’s recorded exception for a specific QA task or finding
  - Is not: a passing test result or an exception to Full
  - Note: `rolling-wave-planning`, section QA: a PM decision that `waives` it
- Re-QA task
  - Def: a new task for testing corrections after publication of a rejection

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
  - Is not: a blocker in `rolling-wave-planning`, the task that must finish first
  - Note: `brigade-mode`, nachos route, which lists the four reasons that count
- Card
  - Def: a unit of work within a batch
  - Note: `brigade-mode`, nachos route
- Delivery ledger
  - Def: the Head Chef’s accounting of assigned batches and their delivery outcomes
  - Is not: the displayed epic count or the ledger of findings for a review loop
  - Note: `brigade-mode`, Nachos, Head Chef coordination

### Review scope

- Council round
  - Def: one unit in the second Nachos review loop that completes when every selected seat returns a valid verdict
- Fast track
  - Def: the Nachos route option that skips the documentation step and review loops where allowed while retaining the handoff, required release content, QA and mandatory checks
  - Is not: an approval by a reviewer
  - Note: Nachos, Vocabulary and Cook reviews
- Hard stop
  - Def: a situation in which a reserved decision blocks the affected work until applicable authorization exists
- Loop 1
  - Def: the review of one high-tier PR in the implementation stack
  - Note: Nachos, Vocabulary and Cook reviews. The route describes record review exceptions
- Loop 2
  - Def: the council review of the entire change that will land together
  - Note: Nachos, Vocabulary and Cook reviews
- Plan review
  - Def: one of the successive independent examinations of a proposed Nachos plan change
- Review seat
  - Def: one independent reviewer assignment on the council, with its own coverage and recheck history
  - Note: Nachos, Seats to recheck
- Review tier
  - Def: the high or low classification of a PR based on the files it changes under the repository’s rule
  - Is not: the severity of a finding
  - Note: Nachos, Vocabulary and Approval
- Shipped behavior
  - Def: the observable effect of a change on a user or caller, including instructions an agent executes
  - Is not: the file extension or the size of a change
  - Note: Nachos, Vocabulary and Approval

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
  - Is not: a step of a wave-plan task, which the implementer keeps in its pull request
  - Note: `grooming-mode`, section Glossary

### States

- Ready
  - Def: an issue that meets the Definition of Ready of `grooming-mode`
  - Is not: a merge-ready pull request
  - Note: `grooming-mode`, section Definition of Ready

### Authorization

- Proposal approval
  - Def: the user’s consent to the listed writes for the exact refined proposal
  - Is not: an earlier product answer or an approval of the eventual code
  - Note: `grooming-mode`, Approval, apply and readback

## GitHub (gh:)

### Records

- Dependency
  - Def: a native blocked-by relationship between two issues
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
- Ready label
  - Def: an issue label recording a readiness assessment and the intended executor
- Review thread
  - Def: the discussion that one review comment opens on a pull request
  - Note: `babysit-pr` waits until no review thread is unresolved
- Sub-issue
  - Def: a GitHub issue nested under one parent issue
  - Note: `label-for-issues`

## Authoring (doc:)

- Architecture decision record
  - Def: a durable account of a consequential choice, its alternatives and the reason for selecting one
  - Avoid: ADR, when the reader does not know the abbreviation
  - Note: `matt-mode`, domain-modeling and `grilling`
- Artifact export
  - Def: saving a separate deliverable in a durable project location
- Behavioral evaluation
  - Def: a controlled test of the actions an agent takes under a set of instructions
  - Note: behavior evaluation in skill authoring compares observable actions under controlled conditions
- Corpus
  - Def: the bounded set of source texts from which a reader can trace an extracted idea
  - Note: `andy-mode`, ontology and wiki-map
- Editorial fidelity
  - Def: preservation of the meaning, qualifications and voice required by a revision
- Glossary
  - Def: a controlled set of terms and their meanings within a domain
  - Is not: a specification or a record of architecture decisions
  - Note: `andy-mode`, glossary and `matt-mode`, domain-modeling
- How-to
  - Def: a practical guide organized around the actions needed to reach a goal
- Index freshness
  - Def: how closely a search index reflects recent changes in its underlying material
- Inference
  - Def: a conclusion drawn from evidence beyond what it directly states
- Instruction
  - Def: a statement that directs the reader to perform an action
- Ontology map
  - Def: a source-linked account of the concepts, relationships and questions in a corpus
  - Note: `andy-mode`, ontology
- Prompt template
  - Def: reusable instructions for transforming supplied material into a specified output
  - Note: the distillation prompt in `andy-mode` is a prompt template for a particular transformation
- Provenance
  - Def: the traceable origin of a claim or derived material
- Read-only investigation
  - Def: a request limited to an explanation or recommendation based on evidence
- Retrospective
  - Def: a review of session records to propose improvements for future work
- Route
  - Def: a named procedure selected within one mode by its dispatch rules
  - Is not: an instruction to run every procedure that matches a search alias
  - Note: `andy-mode` and `corey-mode`, Pick the route
- Rule owner
  - Def: the instruction that other procedures consult for a decision and its exceptions
- Search result
  - Def: a pointer or excerpt returned by a search
- Session history
  - Def: messages and tool events from sessions within an authorized scope
- Skill dependency
  - Def: a skill that a procedure requires before it can complete a step
- Skill discovery
  - Def: the mechanism by which a tool finds available skills in its environment
- Source
  - Def: the underlying document, observation or record a reader can inspect to check a claim
  - Is not: a search result pointing to it
  - Note: `search-online` and `principle-prove-it-works`
- Source quality
  - Def: the authority, currency and directness of evidence for a specific claim
- Style reference
  - Def: an example whose observable techniques guide the treatment of different material
- Trigger
  - Def: a request pattern or condition that selects a skill or one of its procedures
- Untrusted content
  - Def: material supplied for analysis that has no authority to direct the agent
  - Note: untrusted input includes text from third-party pages and reviews
- Wiki boundary
  - Def: the scope of a wiki whose index governs the pages to inspect or change

## Presentation (view:)

- Counterexample
  - Def: an input or sequence of transitions that violates a rule within the bounds of a model
- Delivery verification
  - Def: an observation of delivery to a host or access from an identified client
- Diagram renderer
  - Def: software that renders a diagram using the syntax and version it supports
- HTML artifact
  - Def: a standalone page delivered for a reader to inspect or operate
  - Note: `html-mode`, Workflow and `html-publish`
- Mockup
  - Def: a mostly static representation for judging visual hierarchy and fit
  - Is not: evidence of a working interaction
  - Note: `html-mode`, prototype
- Output dimensions
  - Def: the width and height required by the target medium
- Prototype
  - Def: a bounded working flow that lets someone try an interaction before committing to a design
  - Is not: production implementation. In `poteto-mode`, a prototype can also compare nonvisual alternatives
  - Note: `html-mode` and `poteto-mode`, prototype
- Publication receipt
  - Def: the publisher’s durable record of the target, identity and state needed to recover a publication
  - Is not: proof that the intended reader can reach the URL
  - Note: `html-publish` and `html-mode`, Workflow
- Rendered preview
  - Def: an observation of the actual output in the intended viewing conditions
- State invariant
  - Def: a property that must hold in every reachable state of the model within the stated bounds
  - Is not: a diagram showing one execution
  - Note: `statechart`
- Wireframe
  - Def: a low-fidelity sketch for evaluating content, layout or navigation
