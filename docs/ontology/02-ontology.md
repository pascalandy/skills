# Ontology

## Shared lifecycle (core:)

- A **Skill call** can request one **Procedure** from another skill
- A **Reference** alone requests no **Procedure**
- A **Worker** is a **Subagent**, a **Delegate** or a **Thread**
- A **Brief** starts each **Worker**
- One **Worker** runs each **Call batch**
- A **Tool-call delegate** is a **Delegate**
- A **Stack** holds one **PR** per branch
- The **Delivery mode** decides whether the agent merges a **Merge-ready** **PR**
- A **PR** merges into `main` only with a green **Signoff**, in a repository that requires one
- An **Issue** can track a **Finding**
- A **Log review** checks a **Decision log** without issuing a **Review verdict** on a **PR**
- A **Verification skill** proves the behavior that a **PR** changes
- Each **Verification run** uses one **Verification skill**

## Wave plan (plan:)

- A **Wave** holds several **Epic**
- An **Epic** holds several **Task**
- Each **Task** has one **Brief**, and the brief that starts its implementer contains it
- A **Subtask** is a step inside the **PR** of its **Task**
- A **QA task** tests the work of one **Epic**
- A final **QA task** tests a candidate before merge. Publishing the result on its **Issue** requires a matching integration and a **Ready** task
- Each **Wave** has one **Demo task**
- The dependency graph of a **Wave** groups task IDs into **Graph batch** entries
- Only a **Ready** **Task** can start

## Brigade (kitchen:)

- A **Batch** that opens pull requests has one **PR** per **Card**
- An implementation **Batch** covers one **Epic** unless a blocker or shared file requires a split
- The **Demo task** has its own **Batch**
- A record-only **Batch** delivers a QA record in a **PR**
- A **Blocker** makes one **Card** wait for another
- A **Barrage** reviews the **Stack** of a **Batch**
- A **Primary role** coordinates the **Wave** or owns a **Batch** at a time
- A **Supporting role** can verify a **Batch** without taking ownership of it
- The closing **Stack** of an **Epic** changes hands within the same **Batch**

## Grooming (groom:)

- An **Epic** groups ranked **Story**
- A **Milestone** groups **Epic**
- A **Rank** orders each **Story** within its **Epic**
- A **Story** is a **Sub-issue** of its **Epic**
- A **Sub-task** follows its parent **Issue**
- The **Backlog** holds each open **Issue** outside any **Epic**, excluding each **Sub-task**

## GitHub (gh:)

- A **Sub-issue** belongs to one parent **Issue**
- A **PR** can be **Ready for review** before it is **Merge-ready**
- A **Review thread** belongs to one **PR**
- A **Label** marks an **Issue** or a **PR**

