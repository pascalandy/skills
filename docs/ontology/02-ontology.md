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
- A **Tool-call delegate** can run a **Call batch** for its Lead agent
- A **Brief** records the limits of **Delegation authority**
- A separate **Worktree** provides **Checkout isolation**
- A **Read-only review** leaves the subject of a **Procedure** unchanged
- **Worker reuse** preserves the state of a **Worker**
- An **Uncertain launch** can leave a **Worker** running
- A **Task checkpoint** preserves pending work while a **Wake mechanism** resumes it
- A **Headless run** can execute a **Procedure** without streaming its progress
- A **Provider instance** supplies the model of a **Worker**
- **Independent verification** can occur without **Model diversity**
- A **Brief** can request a **Candidate solution** against common criteria
- A **Session handoff** can include a **Task checkpoint**
- A **Brief** specifies **Write ownership** for concurrent work
- A **Task checkpoint** records the last known **Run status**
- A **Procedure** sets the permission and retry rules for a **Paid call**
- **Delivery mode** sets the limits of **Authorization** for delivery
- A **Brief** states the **Scope** of a worker’s assignment
- **Delivery mode** can grant **Testing permission** for a particular task
- **Solo execution** cannot supply **Independent verification**
- A **Regression test** can exercise the same **Module interface** as a caller
- A **Measurement baseline** supplies the comparison for a measurable **Acceptance criterion**
- **Verification parity** compares observations from a **Verification run**
- A **Task checkpoint** can record a pending **Stop condition**
- A **Throughput checkpoint** identifies constraints on **Write ownership**
- **Review approval** covers a specific **Review subject**
- A **Merge ceiling** limits which part of a **Stack** can land
- **Patch identity** can remain unchanged after a **Frozen head** moves
- A **Swarm verdict** depends on **Independent verification**
- A **Gate countersign** can satisfy one condition of a **Merge gate**
- A **Review outcome** accounts for each required **Review verdict**
- A **Rule exception** has a limited **Scope**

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
- **Activation** selects one **Wave** from the queue
- **Validation** covers a **Wave** and the external definitions on which it depends
- **Agent readiness** of a **Wave** leaves individual task prerequisites in force
- A **Carry** preserves the identity of a **Task**
- A **Contract** can make a defining **Task** a **Blocker** for its consumer
- **Epic closure** reconciles the work of one **Epic** across waves
- A **PM checkpoint** governs the transition of a **Wave**
- A **QA attempt** for **Final Epic QA** precedes publication
- A **Re-QA task** replaces a rejected **QA task** in dependent work
- A **Discovery** can become a new **Task** after triage
- An **Epic hand-off** brings the history of the **Epic** to the closing team
- A **QA record PR** preserves evidence of a **QA task**
- A **QA verdict** records the assessment of a **QA task**
- A **Finding recheck** preserves the original **QA verdict**
- **Wave readiness** can precede **Activation** of a **Wave**
- An unmet **Prerequisite** can be a **Blocker**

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
- A **Council round** in **Loop 2** collects a verdict from each selected **Review seat**
- A **Hard stop** requires **Authorization** for the exact action and scope
- Each **Plan review** examines the **PR** that changes the plan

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
- A **Ready label** is a **Label** that can coexist with an open dependency
- A **Dependency** records which **Issue** must finish first

## Authoring (doc:)

- A **Route** selects a **Procedure** in a particular mode
- An **Ontology map** traces its concepts to each **Source** in a **Corpus**
- A **Glossary** supplies the language of an **Architecture decision record** while keeping the rationale in the record
- A **Trigger** can select one **Route** among competing matches
- A **Procedure** can refer to a single **Rule owner** for a shared decision
- Each **Retrospective** draws its observations from a **Source**
- A **Skill call** can identify a required **Skill dependency**
- A **Behavioral evaluation** compares how agents execute a **Procedure**
- **Skill discovery** makes a package visible before a **Skill call**
- A **Session history** can serve as a **Source** for actions taken
- **Index freshness** limits what a search can establish about a **Corpus**
- A **Route** can choose a **Prompt template** for a particular input
- A **Search result** points to a potential **Source**
- **Provenance** connects a claim to its **Source**
- **Source quality** determines the weight given to each **Source**
- An **Inference** draws on a **Source**
- A **Procedure** determines how to handle **Untrusted content**
- The **Procedure** for a **Read-only investigation** excludes implementation
- A **Route** sets the conditions for an **Artifact export**
- **Editorial fidelity** depends on comparing the result with the **Source**
- An **Instruction** can specify a conditional step of a **Procedure**
- A **Style reference** is a **Source** for techniques
- A **Wiki boundary** limits the **Corpus** used for a particular edit
- A **How-to** explains how to carry out a **Procedure**

## Presentation (view:)

- An **HTML artifact** can present a **Mockup** or a **Prototype**
- A **Publication receipt** identifies a published **HTML artifact**
- A **Prototype** can illustrate a path without proving a **State invariant**
- A **Wireframe** tests structure before a polished **Mockup**
- **Output dimensions** determine the target size of a **Rendered preview**
- A **Diagram renderer** can supply a visual for an **HTML artifact**
- A **Rendered preview** shows an **HTML artifact** at a chosen viewport
- **Delivery verification** tests an outcome beyond the **Publication receipt**
- A **Counterexample** disproves a **State invariant** under the model’s assumptions
