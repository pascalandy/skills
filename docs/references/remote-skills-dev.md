---
name: remote-skills-dev
description: Use andy's dev skills remotely
---

<!-- Generated from skills/*/SKILL.md and skills/*/playbooks/* by `just remote-skills`; do not edit -->

URL: https://raw.githubusercontent.com/pascalandy/skills/main/skills/[$skill]/SKILL.md

A mode's routes run through that mode's SKILL.md.

## Modes

- `brigade-mode`: Use only when explicitly invoked as `brigade` or `brigade-mode`, followed by `;` and a route name, where `brigade` may be any voice-to-text spelling that sounds like it, such as `brigad` or `brigade mode`.
  - `arancini`: Run rounds in one Chef: one Cook per card, then the barrages in order, then closing.
  - `bisque`: Run batches under one Head Chef: one Chef per batch, a Cook thread per stack, the barrages and the DocWriter as delegates, then a merge the Head Chef green-lights.
  - `carpaccio`: Run batches under a Head Chef: Cooks implement, document, watch and delegate reviews; each Chef validates, merges and closes its batch.
  - `dolma`: Run batches under a Head Chef: one Cook per batch implements every card in one stack, documents and watches it, and runs each review pair on it; each Chef validates, merges and closes its batch.
  - `escargot`: Run batches under a Head Chef: one Cook per batch implements every card in one stack, documents and watches it, and runs each review pair on it; each Chef validates, merges and closes its batch.
  - `falafel`: Run batches under a Head Chef with no Chef: one Cook per batch runs Pascal's solo recipe, one PR per card in one stack, with a review loop on each PR and one on the whole stack, then merges, releases and closes its batch.
  - `gravlax`: Run batches under a Head Chef with no Chef: one Cook per batch runs Pascal's solo recipe, one PR per card in one stack, with a review loop on each PR and one on the whole stack, then merges and releases under full-send and closes its batch.
  - `halloumi`: Run batches under a Head Chef with no Chef: the Head Chef maps blockers and parallel batches at Align, one Cook per batch runs Pascal's solo recipe, one PR per card in one stack, with a review loop on each PR and one on the whole stack, then merges and releases under full-send and closes its batch; QA items test delivered batches and send findings back to their Cook.
  - `involtini`: Run batches under a Head Chef with no Chef: the Head Chef maps blockers and parallel batches at Align, one Cook per batch runs Pascal's solo recipe, one PR per card in one stack, with a review loop on each high-risk PR and one on the whole stack, one check pass on the stack's top head when the repository allows it, then merges and releases under full-send and closes its batch; QA items start once their cards merge and send findings back to their Cook.
  - `minestrone`: Run batches under a Head Chef with no Chef: for a wave plan, a Product Owner writes each wave's tasks and lists what waits on Pascal; the Head Chef maps blockers and parallel batches at Align, one Cook per batch runs Pascal's solo recipe, one PR per card in one stack, with a review loop on each high-risk PR and an epic council on the whole stack, one check pass on the stack's top head when the repository allows it, then merges and releases under full-send and closes its batch; QA items start once their cards merge, relay durable evidence to Pascal and send findings back to their Cook, or to a Product Owner triage in a wave plan; each wave ends with a demo of guided videos and screenshots for Pascal; every named role delegates its tool calls.
  - `nachos`: Run batches under a Head Chef with no Chef: for a wave plan, a Product Owner writes each wave's tasks and lists what waits on Pascal; the Head Chef maps blockers and parallel batches at Align, one Cook per batch runs Pascal's solo recipe, one PR per card in one stack, with a review loop on each high-risk PR and an epic council on the whole stack, one check pass on the stack's top head when the repository allows it, then merges and releases under full-send and closes its batch; QA items start once their cards merge, relay durable evidence to Pascal and send findings back to their Cook, or to a Product Owner triage in a wave plan; each wave ends with a demo of guided videos and screenshots for Pascal; every named role delegates its tool calls.
- `code-review-mode`: Use for a code review of a branch or code area, an architecture review, a test audit, a thermonuclear review, or a sweep for bugs and unfinished code outside any diff, and whenever writing or changing tests.
  - `architecture-review`: Review the module shape across a code area and propose refactors that turn shallow modules into deep ones.
  - `sweep`: Sweep code that no diff touches for bugs, hard-coded values that should vary, and unfinished code, and draft one issue per finding.
  - `test-audit`: Audit tests, and production code that exists only for tests, keeping only tests that add real confidence.
  - `thermo-quality-review`: Run an unusually strict review of production code for structure, file size, branching, types, and layering.
- `grooming-mode`: Use only when explicitly invoked as `grooming-mode`, with an optional route after `;`. Recognize dictated spellings such as `grooming mode`. A project with `plan/01-project.md` plans with `rolling-wave-planning` instead.
  - `epic`: CU1: before one final approval, verify backlog issues, then assemble and refine Epics and, when useful, a Milestone.
  - `milestone`: CU2: assemble and refine eligible Epics into a Milestone that has its own checkable outcome, then deliver one combined proposal.
  - `refine`: CU3: refine an existing Epic or Milestone and its Stories until ready, including gaps returned by Brigade.
- `matt-mode`: Use only when explicitly invoked as `matt-mode`.
  - `codebase-design`: Shared vocabulary for designing deep modules.
  - `domain-modeling`: Build and sharpen a project's domain model.
  - `grill-me`: A relentless interview to sharpen a plan or design.
  - `grill-with-docs`: A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go.
  - `to-spec`: Turn the current conversation into a spec and publish it to the project issue tracker: no interview, just synthesis of what you've already discussed.
  - `to-tickets`: Break a plan, spec, or the current conversation into a set of tracer-bullet tickets, each declaring its blocking edges, published to the configured tracker (edges as text in one file per ticket locally, or native blocking links on a real tracker).
  - `wayfinder`: Plan a huge chunk of work (more than one agent session can hold) as a shared map of decision tickets on your issue tracker, and resolve them one at a time until the way to the destination is clear.
- `poteto-mode`: Use only when explicitly invoked as `poteto` or `poteto-mode`.
  - `authoring-a-skill`: Write or edit a skill's SKILL.md and supporting files.
  - `autonomous-run`: Drive one long task to completion without stopping, until a stated exit condition holds.
  - `autopilot-full`: Run a queue of independent PRs to merged with full autonomy, one owner per PR and each merge verified first.
  - `autopilot-stack`: Build and verify a queue of changes autonomously, then hand over one reviewed stack for the operator to land.
  - `babysit`: Drive a PR or a stack to merge-ready by resolving conflicts, review threads, and CI.
  - `bug-fix`: Diagnose and fix a reported defect with runtime evidence.
  - `eval`: Test how a skill, structure, or prompt change affects agent behavior before promoting it.
  - `feature`: Build new or changed behavior, starting from a named data shape.
  - `hillclimb`: Improve one metric toward a target through measured hypotheses, a decision log, and one commit per accepted win.
  - `investigation`: Answer a read-only question about how code works, why it was built that way, or which option to pick, with cited evidence.
  - `multi-phase-plan`: Write the plan for work that spans several phases or stacked PRs, as a checklist an owner runs box by box.
  - `pause-safely`: Suspend in-flight work at a safe boundary, with a checkpoint another session can resume from.
  - `perf-issue`: Trace a measured slowness and improve it against a baseline.
  - `prototype`: Build a throwaway sketch to settle a design or behavior question by observing it.
  - `refactoring`: Restructure code without changing its behavior, such as a rename, extraction, or move.
  - `runtime-forensics`: Diagnose a runtime symptom such as a leak, idle CPU spin, or glitch from live instrumentation.
  - `session-pickup`: Resume or take over another agent's in-flight work from a transcript, a cloud-agent URL, or a pushed branch.
  - `shipping`: Independently verify each PR of a green stack, then land the verified run from the bottom.
  - `trace-forensics`: Diagnose a captured profiling artifact such as a CPU profile, trace, or heap snapshot.
  - `visual-parity`: Make two UI implementations match pixel for pixel, or migrate a styling system without visual change.
  - `worktree-cleanup`: Reclaim disk space by pruning merged or abandoned git worktrees and stale iOS simulators.

## Skills

- `ag-loop`: Use when the user says 'ag loop', 'antigravity loop', 'neon loop', or 'better call neon'.
- `architect`: Use when the user invokes `architect` or requests software architecture design.
- `automate-me`: Use when the user wants their recurring working preferences captured or updated in a personal `-mode` skill. Do not use for a single task-specific workflow.
- `babysit-pr`: Use when asked to monitor, watch, or babysit a PR.
- `blast-radius`: Use for 'blast radius of X', 'what could this break', or reviewing a small diff you don't trust.
- `cc-loop`: Use when the user says 'cc loop', 'claude loop', 'opus loop', or 'better call opus'.
- `codex-loop`: Use when the user says 'codex loop', 'sol loop', or 'better call sol'.
- `coding-eng-laws`: Use when analyzing code, architecture, team, or planning decisions using software engineering laws and principles, or when `coding-eng-laws` is mentioned.
- `coding-language`: Use when writing, debugging, linting, or reviewing Bash, Python, TypeScript, JavaScript-with-types, or Starlette/ASGI code.
- `coding-standard`: Use when designing, implementing, or reviewing a script or an agent-friendly CLI, including commands, flags, help text, output, errors, and safety behavior.
- `commit`: Use when creating atomic git commits, staging logical changes, splitting commits, or formatting commit messages.
- `correct`: Use only when explicitly invoked as `correct`.
- `council`: Use only when explicitly invoked as `council`.
- `create-formal-verification-skill`: Use only when explicitly invoked as `create-formal-verification-skill`.
- `create-verification-skill`: Use only when explicitly invoked as `create-verification-skill`.
- `diagnose`: Use for any request to debug, find a root cause, or explain why something fails or got slower, before reading code. Also use when a verify-loop run fails, or to check a claimed cause, repro, or fix.
- `dsf-loop`: Use when the user says 'dsf loop', 'deepseek loop', or 'better call deepseek'.
- `file-pr`: Use when asked to file, open, or create a PR.
- `full-send`: Use only when explicitly invoked as `full send`.
- `full-stop`: Use only when explicitly invoked as `full stop`.
- `gh-stack`: Use for stacked or dependent PRs, splitting work into reviewable branches, any `gh stack` command, or when a stack is checked out.
- `git-local`: Use instead of `git clone` when a request gives a GitHub URL or `owner/repo`, or when a task needs the code of an external GitHub repository.
- `grill-for-unknowns`: Use when a complex implementation plan has material unknowns that require evidence from source or authoritative documentation before implementation. Do not use for ordinary idea stress tests or work with settled acceptance criteria.
- `headless`: Use when running `codex exec`, Claude Code, Grok, OpenCode, or Pi headlessly, including a scripted review. `headless` may arrive dictated as `endless` or `adless`.
- `how`: Use for questions about how code works, code walkthroughs before changes, or questions about placement, ownership, and layering. Use `why` for design motivation.
- `interrogate`: Use when the user asks for an adversarial or multi-model review, wants code or a plan stress-tested, or asks to uncover blind spots.
- `json-config-schema`: Use when creating, reviewing, changing, versioning, or validating the JSON Schema of a JSON config file.
- `label-for-issues`: Use when triaging GitHub issues, managing issue labels or decision comments, creating issues or PRs, or starting work on an issue.
- `leaving-pr-comments`: Use whenever leaving comments on GitHub.
- `maintain-verification-skill`: Use when the user invokes `maintain-verification-skill` or asks to audit a project's existing verification skill.
- `modernize`: Use when asked to rebase or modernize an old PR.
- `qa-loop`: Use when the user says 'qa loop', asks for QA or a functional review of a running app, or when another skill hands over a change or a wave for QA.
- `right-sized-architecture`: Use when writing the architecture section of a build plan for an end-user app, or when judging whether an existing app's modules, layers, or deployables are the right size.
- `rolling-wave-planning`: Use as the Product Owner of a rolling-wave plan: breaking a plan into waves, triaging findings into it, re-planning, reporting where it stands, or syncing `plan/` to GitHub issues. An agent working one task follows its brief instead.
- `rust`: Use when writing, fixing, or reviewing Rust code, setting up a new Cargo crate or workspace, adding lints or a check recipe to an existing Rust project, or when a Clippy lint, a failing test, or a borrow-checker error tempts a shortcut.
- `statechart`: Use only when explicitly invoked as `statechart`.
- `takeover`: Use when asked to take over a PR, branch, or agent thread.
- `tool-call-delegation`: Use when asked to delegate every tool call.
- `verify-skills`: Use when verifying `just compile-skills`, `just remote-skills`, `just install-skills`, or `just skills-discover` in the skills repository, such as after changing their scripts or adding, renaming, or moving a skill.
- `verify-transcript`: Use when validating transcript CLI behavior, locating its verification features, or running the paid YouTube end-to-end check.
- `verify-video-archive`: Use when validating the macOS or Linux archive workflow reached by `just convert-video`, including real media, prerequisites, terminal progress, source safety, locking, and recovery.

## Helpers

- `arena`: Use when the user invokes `arena`, or when competing designs or implementations should be compared before choosing an approach for a non-trivial artifact.
- `figure-it-out`: Use when the user invokes `figure-it-out`, for a large migration or cross-cutting effort, for work a human will review after stepping away, or when no narrower playbook fits.
- `make-bot-ui`: Use when building a custom UI that starts agent tasks through a webhook or local runner.
- `no-comments`: Use only when explicitly invoked as `no-comments`, including `No comments` as an instruction.
- `principle-prove-it-works`: Use before declaring done, before acting on a claim or hypothesis, or when asked to prove something empirically.
- `recall`: Use only when explicitly invoked as `recall`.
- `reflect`: Use only when explicitly invoked as `reflect`.
- `review-loop`: Use when the user says 'review loop', or when codex-loop, cc-loop, ag-loop, or dsf-loop hands over its reviewer.
- `show-me-your-work`: Use when the user invokes `show-me-your-work`, for long-running, autonomous, or multi-phase work, or for work a human will review after stepping away.
- `swarm`: Use for /swarm, 'swarm this', or parallel coverage, races, gauntlets, and exploration.
- `tdd`: Use only when explicitly invoked as `tdd`.
- `teach`: Use when the user asks to be taught, requests a guided technical explanation, or wants one account combining how something works with why it was designed that way.
- `technical-writing`: Use for /technical-writing or when writing or reviewing docs, RFCs, readmes, PR descriptions, or commit messages.
- `typescript-best-practices`: Use when TypeScript work centers on type safety, domain modeling, narrowing, casts, or runtime boundaries. Use `coding-language` for general TypeScript implementation and tooling.
- `why`: Use for questions about design rationale, the history of regressions or incidents, or the evidence behind thresholds and tradeoffs. Use `how` for runtime behavior. Do not use for plain commit or date lookups.
