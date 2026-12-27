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
- Lead agent
  - Role: the agent that assigns a **Worker** a task and takes responsibility for its result
- Reviewer
  - Role: an agent that reads work it did not write and reports each **Finding**
  - Limit: never reviews its own work; a second pass by the same agent is self-review
  - Note: `review-loop` starts a reviewer per round for a verdict on its subject. In `show-me-your-work`, a reviewer flags gaps and risks in the decision log. On GitHub, a requested reviewer or review bot has this role

## Wave plan (plan:)

- PM
  - Role: the user in a wave plan, who approves each checkpoint, watches the demo of each **Wave** and does the UAT
  - Note: `rolling-wave-planning`, section Actors, defines each actor of a plan
- Implementer
  - Role: the agent session that executes each assigned **Task** from its task card. A designated successor can take over verification and delivery
- Coordinator
  - Role: the single session that maintains the plan for each **Wave** and coordinates execution when requested
  - Note: The session running `rolling-wave-planning` works on behalf of the PM. See the [role decision](decisions.md#plan-ownership-and-epic-closure)

## Brigade (kitchen:)

- Executive Chef
  - Role: the user as a CTO, who oversees several kitchens
  - Note: The [archived glossary](https://github.com/pascalandy/skills/blob/ebfa4824df3d35dcaa44adf5c160bd8538033fca/skills/brigade-mode/references/glossary.md) describes these historical roles
- Product Manager
  - Role: the user managing one project, who decides what to build and has the last word
- Head Chef
  - Role: **Primary role** that coordinates delivery, maintains the plan and handles plan PRs
  - Limit: leaves implementation and its PRs to Cooks
- Cook
  - Role: **Primary role** that owns a **Batch**, its worktree and its stack until delivery or transfer
- Epic Check Cook
  - Role: the Cook who takes over the closing **Stack** to verify and merge the Epic, while Head Chef logs journal-based completion once landed revisions match the tested integration
  - Note: a specialization of Cook, with one owner at a time
- QA
  - Role: **Supporting role** that independently tests acceptance, supplies evidence and publishes its verdict
  - Note: the QA agent of the QA glossary. It can block a merge
- Reviewer
  - Role: **Supporting role** that examines a proposed change and returns a **Review verdict**
  - Note: the shared lifecycle Reviewer
- Tool-call delegate
  - Role: **Supporting role** that executes a bounded assignment for its lead
- Watchdog
  - Role: **Supporting role** that wakes or reports stalled and failed work
