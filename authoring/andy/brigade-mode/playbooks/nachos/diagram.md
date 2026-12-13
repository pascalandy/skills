# CU1. How Nachos delivers a wave

Pascal owns the scope. The Head Chef reads the wave plan and assigns work to Cooks. Only the Product Owner edits `plan/`. If `Plan ready` already names a wave that agents can start, the Head Chef can skip a new Product Owner hand-off.

Follow two independent Epics in W01 from top to bottom. The numbering here includes preparation before the [Nachos process](nachos.md#process) begins.

## 0. Pascal prepares the wave

Before starting Nachos, Pascal uses `rolling-wave-planning` to prepare the wave and chooses the scope to run.

## 1. The Head Chef launches two Cooks

```mermaid
sequenceDiagram
    accTitle: From a prepared wave to two parallel Cooks
    accDescr: Pascal selects W01. The Head Chef reads the plan, arms the Watchdog and prepares a brief for each Cook. Cook 1 and Cook 2 take independent epics.
    participant P as Pascal
    participant H as Head Chef
    participant O as Product Owner
    participant A as Cook 1
    participant B as Cook 2
    Note over P: 0. Prepare W01 with<br/>rolling-wave-planning
    P->>H: Run W01
    H->>H: Read the plan and W01
    H->>H: Arm the Watchdog
    H->>H: Check Plan ready for W01
    opt W01 needs a hand-off
        H->>O: Check W01
        O->>O: Verify the published plan
        O-->>H: Plan ready for W01
    end
    Note over H,B: Launch only with agent_ready = true for W01
    H->>H: Map dependencies and files<br/>Prepare each Cook's brief
    par Epic E01
        H->>A: Assign E01 and its Tasks
        A->>A: Implement E01
    and Epic E02
        H->>B: Assign E02 and its Tasks
        B->>B: Implement E02
    end
```

If the latest `Plan ready` report identifies no wave that agents can start, the Head Chef requests a [hand-off](sop/product-owner.md#task) from the Product Owner and waits. The Product Owner checks the published plan and sends blocking PM items through the Head Chef to Pascal.

The Head Chef normally assigns one Epic to one Cook. A blocker or a shared file can require splitting an Epic. Cooks can [work in parallel](nachos.md#decisions) within `max-parallel` when their Tasks share no changed file and no blocker connects them in either direction. When in doubt, the Head Chef runs them in sequence.

## 2. Each Cook implements Tasks and checks the Epic outcome

Follow Cook 1 through E01. Cook 2 follows the same steps for E02. Each Task adds one PR to the stack. Optional Subtasks such as `E01-T01-S1` are steps inside the PR for `E01-T01`.

```mermaid
sequenceDiagram
    accTitle: Two review scopes for one Epic
    accDescr: The Cook implements each Task and its Subtasks. Loop 1 reviews a high PR before the next Task. In Loop 2 two reviewers check the whole stack against the Epic outcome.
    participant C as Cook 1
    participant R as Loop 1 reviewer
    participant A as Loop 2 seat 1
    participant B as Loop 2 seat 2
    loop Each Task in plan order
        C->>C: Implement the Task<br/>and its Subtasks
        C->>C: Open one PR<br/>Set its review tier
        opt Review tier is high
            C->>R: Loop 1 on this PR
            R-->>C: Findings
            C->>C: Resolve findings<br/>Finish Loop 1
        end
    end
    C->>C: Update docs and release content<br/>Run Loop 1 on any new high PR
    Note over C,B: Loop 2 · Epic council<br/>Does the stack deliver the Epic outcome?
    par First seat
        C->>A: Review the whole stack
        A-->>C: Findings and score out of 10
    and Second seat
        C->>B: Review the same stack
        B-->>C: Findings and score out of 10
    end
    C->>C: Resolve findings<br/>Repeat as needed
```

[Loop 1](sop/cook-run.md#loops) reviews the changes in one `high` PR. A `low` PR skips Loop 1. **Loop 2**, the epic council, covers everything that will merge together, even a single PR. Both reviewers check whether that work and any earlier merged PRs for the Epic deliver its **Outcome**. The example shows one round of each loop and omits [fast track](nachos.md#vocabulary).

## 3. The Cook delivers and the Product Owner reviews the wave

```mermaid
sequenceDiagram
    accTitle: From proof to the next wave
    accDescr: The Cook proves acceptance criteria and merges when permitted. The Head Chef starts independent QA on merged work. The Product Owner triages new work and reviews the wave after delivery and QA.
    participant C as Cook 1
    participant H as Head Chef
    participant Q as QA agent
    participant O as Product Owner
    C->>C: Prove acceptance criteria<br/>Check the merge gates
    opt Doubt or hard stop
        C->>H: Batch ready
        H-->>C: Merge, Rework or Hold
    end
    Note over C,H: Continue when<br/>the merge is allowed
    C->>H: Batch merging
    C->>C: Merge the stack
    C-->>H: Cards merged
    par Delivery
        C->>C: Deploy and release<br/>if required
        C-->>H: Batch delivered
    and QA on merged Tasks
        H->>Q: Test the merged work
        Q-->>H: Verdict, evidence and findings
    end
    opt New work before wave review
        H->>O: Triage findings or unplanned work
        O-->>H: Report plan changes
    end
    Note over H,O: All work is final and no QA task is running
    H->>O: Request wave review
    O->>O: Check exit criteria<br/>Plan the next wave if any
    O-->>H: Plan ready with next wave or none
```

The Cook [merges](sop/cook-closing.md#merge-gate-and-merge) when the gates pass. The Head Chef resolves doubts and takes hard stops to Pascal. The diagram follows the path that reaches delivery. It uses the [message names](nachos.md#messages) the threads exchange.

The [Product Owner](sop/head-chef.md#product-owner) handles new work during the wave or includes it in the wave review when due. The Head Chef sends Pascal the QA report, the wave demo and the wave review summary. The separate Demo task and its Cook are omitted here.

## Roles

The [glossary](../../references/glossary.md#roles) defines each role. This chart shows who talks to whom. Agents executing SOPs do not read this file.

```mermaid
flowchart LR
    accTitle: Who talks to whom
    accDescr: Pascal talks only to the Head Chef. The Head Chef launches the Product Owner, the Cooks, the QA agents and the Watchdog. A reviewer answers the Cook or the Product Owner that delegated it. The Watchdog wakes a thread whose last turn failed and alerts the Head Chef.
    PM["Product Manager<br>Pascal, human in the loop"] <-->|"$feel-me questions, answers"| HC[Head Chef]
    subgraph Roles
        PO[Product Owner]
        C[Cook]
        R[Reviewer]
        Q[QA agent]
        W[Watchdog]
    end
    HC <-->|"plan tasks, PM items"| PO
    HC <-->|"Epic assignments"| C
    HC <-->|"QA items"| Q
    C <-->|"loop 1, loop 2"| R
    PO <-->|"plan reviews"| R
    W -->|"failed turn, end without report"| HC
```

The chart omits optional tool-call delegates for Head Chef and Cooks, and Watchdog wakes after failed turns.
