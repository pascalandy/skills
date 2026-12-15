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
- A **Worktree** holds the checkout of a **Worker** during isolated work
- A **Task checkpoint** records the outstanding **Worker** assignments
- A **Material unknown** can change an **Acceptance criterion**
- A **Specification** supplies the **Acceptance criterion** in an **Implementation handoff**
- An **Implementation handoff** can supply context for a **Brief** once execution is authorized
- Each **Finding ledger** tracks the disposition of a **Finding** across rounds
- A **Review approval** is a **Review verdict** from **Independent verification**
- A **Review waiver** excuses a specified requirement of a **Merge gate** without producing a **Review verdict**
- Expiry of a **Review budget** supplies no **Review approval**
- **Self-review** cannot satisfy **Independent verification**
- The **Merge gate** determines whether a **PR** is **Merge-ready** on its **Frozen head**
- The **Feature map** describes what a **Verification skill** can exercise
- A **Regression test** checks an **Acceptance criterion** that failed before the fix
- A **Recurring job** schedules a **Procedure** beyond a single run
- A **Review round** consumes **Review budget** when it returns a valid **Review verdict**
- A **Finding ledger** records the **Review severity** of each **Finding**
- A **Watch** can stop before its **PR** is **Merge-ready**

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
- A **Blocker** can keep a **Task** from becoming **Ready**
- A **Task** has a **Fast check** whose scope can be narrower than the **Full check**
- **Final Epic QA** tests the **Closing candidate** before merge
- **Intermediate QA** tests merged work after its **QA task** becomes **Ready**
- The **Full check** covers the **Closing candidate** even with a **QA waiver**
- A **QA waiver** can excuse a **QA task** for its recorded scope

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
- The **Delivery ledger** tracks each **Batch** independently of its **Finding ledger**
- **Fast track** can skip **Loop 1** and **Loop 2** without supplying a **Review approval**
- A change to **Shipped behavior** affects the scope of **Review approval**
- The **Review tier** of a **PR** determines whether it receives **Loop 1**
- Each **Review seat** in **Loop 2** reviews the **Stack** independently
- A **Review round** can cover a **PR** in **Loop 1** or a **Stack** in **Loop 2**

## Grooming (groom:)

- An **Epic** groups ranked **Story**
- A **Milestone** groups **Epic**
- A **Rank** orders each **Story** within its **Epic**
- A **Story** is a **Sub-issue** of its **Epic**
- A **Sub-task** follows its parent **Issue**
- The **Backlog** holds each open **Issue** outside any **Epic**, excluding each **Sub-task**
- A **Ready** **Story** meets the grooming criteria for its **Epic**
- **Proposal approval** covers the proposed **Issue** edits even when a **Story** already meets **Ready**

## GitHub (gh:)

- A **Sub-issue** belongs to one parent **Issue**
- A **PR** can be **Ready for review** before it is **Merge-ready**
- A **Review thread** belongs to one **PR**
- A **Label** marks an **Issue** or a **PR**

## Authoring (doc:)

- A **Route** selects a **Procedure** in a particular mode
- An **Ontology map** traces its concepts to each **Source** in a **Corpus**
- A **Glossary** supplies the language of an **Architecture decision record** while keeping the rationale in the record

## Presentation (view:)

- An **HTML artifact** can present a **Mockup** or a **Prototype**
- A **Publication receipt** identifies a published **HTML artifact**
- A **Prototype** can illustrate a path without proving a **State invariant**
