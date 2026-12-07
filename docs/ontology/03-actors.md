# Actors

## Shared lifecycle (core:)

- User
  - Role: the person who gives the work and decides
  - Responsibilities:
    - chooses the delivery mode; `oem` makes full stop the default
    - settles a question that no evidence can settle
  - Note: other contexts name this actor PM (wave plan, QA), Executive Chef (brigade), Product Manager (brigade, grooming), and operator (`poteto-mode`). A skill that only Pascal uses can name Pascal
- Agent
  - Role: a model session that runs skills for the user
  - Note: a worker is an agent that another agent starts (01-taxonomy.md)
- Reviewer
  - Role: an agent that reads work it did not write and reports findings
  - Limit: never reviews its own work; a second pass by the same agent is self-review
  - Note: `review-loop` starts one per round; on GitHub, a requested reviewer or a review bot has this role

## Wave plan (plan:)

- PM
  - Role: the user in a wave plan, who approves each checkpoint, watches the demo of each wave and does the UAT
  - Note: `rolling-wave-planning`, section Actors, defines each actor of a plan
- Product Owner
  - Role: the agent session that writes and revises the plan, and the only actor that edits `plan/`
  - Note: the minestrone route of `brigade-mode` gives this role the same duties
- Implementer
  - Role: the agent session that executes one task from its brief
- Coordinator
  - Role: the session that starts the implementer and QA sessions; the PM when no agent has this role

## Brigade (kitchen:)

- Executive Chef
  - Role: the user as a CTO, who oversees several kitchens
  - Note: `brigade-mode`, `references/glossary.md`, defines each role and the routes that use it
- Product Manager
  - Role: the user managing one project, who decides what to build and has the last word
- Head Chef
  - Role: the thread the user talks to; it splits the plan into batches and guides the Chefs or Cooks, and never edits code
- Chef
  - Role: in the bisque, carpaccio, dolma and escargot routes, coordinates one batch, then validates, merges and closes it
- Cook
  - Role: owns its worktree and stack, and implements each card of its batch
- Watchdog
  - Role: a hidden delegate, scheduled in its own thread, that wakes or reports stalled and failed work
