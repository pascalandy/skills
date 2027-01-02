# Actors

## Shared lifecycle (core:)

- User
  - Role: the person who gives the work and decides
  - Responsibilities:
    - chooses the delivery mode; `oem` makes full stop the default
    - settles a question that no evidence can settle
  - Note: other contexts name this actor PM (Brigade, QA), Product Manager (grooming), and operator (`poteto-mode`). A skill that only Pascal uses can name Pascal
- Agent
  - Role: a model session that runs skills for the user
  - Note: a worker is an agent that another agent starts (01-taxonomy.md)
- Lead agent
  - Role: the agent that assigns a **Worker** a task and takes responsibility for its result
- Reviewer
  - Role: an agent that reads work it did not write and reports each **Finding**
  - Limit: never reviews its own work; a second pass by the same agent is self-review
  - Note: `review-loop` starts a reviewer per round for a verdict on its subject. In `show-me-your-work`, a reviewer flags gaps and risks in the decision log. On GitHub, a requested reviewer or review bot has this role

## Brigade planning (plan:)

- Product Manager (PM)
  - Role: settles product questions and gives **Approval** for the three main pages of the **North-star** and each **Wave** revision
  - Limit: implementation needs a separate go after plan approval
- Setup Agent
  - Role: follows `brigade skill init` to check the **North-star** and propose a mapping of open work for conversion
  - Limit: waits for PM approval before migrating a plan
- Planning Agent
  - Role: follows `brigade skill plan` with the PM to turn a **Backlog draft** or a new goal into a **Wave**
  - Limit: leaves execution to `brigade skill run` after the PM asks to implement
