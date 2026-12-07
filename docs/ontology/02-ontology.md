# Ontology

## Shared lifecycle (core:)

- A **Worker** is a **Subagent**, a **Delegate** or a **Thread**
- A **Brief** starts each **Worker**
- Each **Worker** writes in its own **Worktree**
- A **Stack** holds one **PR** per branch
- The **Delivery mode** decides whether the agent merges a **Merge-ready** **PR**
- A **PR** merges into `main` only with a green **Signoff**, in a repository that requires one
- An **Issue** can track a **Finding**
- A **Verification skill** proves the behavior that a **PR** changes

## Wave plan (plan:)

- A **Wave** holds several **Epic**
- An **Epic** holds several **Task**
- Each **Task** has one **Brief**, and the brief that starts its implementer contains it
- A **Subtask** is a step inside the **PR** of its **Task**
- A **QA task** tests the work of one **Epic**
- Each **Wave** has one **Demo task**
- Only a **Ready** **Task** can start

## Brigade (kitchen:)

- A **Batch** holds several **Card**, and one **PR** delivers each **Card**
- In a wave plan, a **Batch** holds the **Task** of one **Epic**
- A **Blocker** makes one **Card** wait for another
- A **Barrage** reviews the **Stack** of a **Batch**

## Grooming (groom:)

- An **Epic** groups ranked **Story**
- A **Milestone** groups **Epic**
- A **Rank** orders each **Story** within its **Epic**
- A **Story** is a **Sub-issue** of its **Epic**
- A **Sub-task** follows its parent **Issue**
- The **Backlog** holds each open **Issue** outside any **Epic**

## GitHub (gh:)

- A **Sub-issue** belongs to one parent **Issue**
- A **Review thread** belongs to one **PR**
- A **Label** marks an **Issue** or a **PR**
