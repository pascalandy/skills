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
  - Note: `review-loop` starts a reviewer per round for a verdict on its subject. In `show-me-your-work`, a reviewer flags gaps and risks in the decision log. On GitHub, a requested reviewer or review bot has this role

## Wave plan (plan:)

- PM
  - Role: the user in a wave plan, who approves each checkpoint, watches the demo of each wave and does the UAT
  - Note: `rolling-wave-planning`, section Actors, defines each actor of a plan
- Implementer
  - Role: the agent session that executes assigned tasks from their briefs. A designated successor can take over verification and delivery
- Coordinator
  - Role: the single session that maintains the wave plan and coordinates execution when requested
  - Note: Head Chef in Nachos. The separate Product Owner role is retired. Outside a brigade, the session running `rolling-wave-planning` works on behalf of the PM

## Brigade (kitchen:)

- Executive Chef
  - Role: the user as a CTO, who oversees several kitchens
  - Note: `brigade-mode`, `references/glossary.md`, defines each role and the routes that use it
- Product Manager
  - Role: the user managing one project, who decides what to build and has the last word
- Head Chef
  - Role: primary role that coordinates delivery, maintains the plan and handles plan PRs
  - Limit: leaves implementation and its PRs to Cooks
- Cook
  - Role: primary role that owns a batch, its worktree and its stack until delivery or transfer
- Epic Check Cook
  - Role: the Cook who takes over the closing stack and closes the Epic issue when every closure condition holds
  - Note: a specialization of Cook, with one owner at a time
- QA
  - Role: supporting role that independently tests acceptance, supplies evidence and publishes its verdict
  - Note: the QA agent of the QA glossary. It can block a merge
- Reviewer
  - Role: supporting role that examines a proposed change and returns a review verdict
  - Note: the shared lifecycle Reviewer
- Tool-call delegate
  - Role: supporting role that executes a bounded assignment for its lead
- Watchdog
  - Role: supporting role that wakes or reports stalled and failed work
