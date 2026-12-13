# Nachos · One wave under the Head Chef

Pascal prepares W123 with `rolling-wave-planning`. The Head Chef coordinates the wave. The example follows Cook 1 in detail while Cook N works on an independent Epic.

```mermaid
sequenceDiagram
    accTitle: W123 from planning to Epic closure
    accDescr: Pascal prepares W123. The Head Chef checks readiness and launches independent Cooks. Each Cook runs fast checks on Subtasks and Tasks. Loop 1 reviews one high PR at a time. Loop 2 reviews the whole stack. Closing an Epic requires a full check and the QA and finding conditions.
    participant P as Pascal
    participant H as Head Chef
    participant C as Cook 1
    participant N as Cook N
    participant R as Reviewers
    participant Q as QA agent

    Note over P: 0. Prepare W123 with<br/>rolling-wave-planning
    P->>H: Run W123
    H->>H: Read the plan and W123
    H->>H: Plan ready · agent_ready = true
    H->>H: Prepare the hand-off<br/>Map dependencies and files
    H->>H: Arm the Watchdog

    Note over P,Q: 1. Assign independent Epics in parallel
    par Epic E01
        H->>C: Assign E01 and its Tasks
    and Epic E02
        H->>N: Assign E02 and its Tasks
    end

    Note over P,Q: 2. Implement one Task at a time
    loop Each Task in plan order
        loop Subtasks
            C->>C: Implement one step<br/>Run the fast check
        end
        C->>C: Finish the Task<br/>Run the fast check
        C->>C: Open one PR for the Task<br/>Determine its review tier
        opt High PR only
            loop Loop 1 · Single PR
                C->>R: Review this change
                R-->>C: Findings or approval
                C->>C: Fix and rerun checks<br/>when needed
            end
        end
    end

    Note over P,Q: 3. Check the Epic outcome
    C->>C: Update docs and release content
    loop Loop 2 · Epic council
        C->>R: Review the whole stack<br/>in two parallel seats
        R-->>C: Findings and scores
        C->>C: Fix and rerun checks<br/>when needed
    end
    C->>C: Prove acceptance criteria
    C->>C: Run the full check<br/>on the final Epic revision
    C-->>H: Full result and SHA

    Note over P,Q: 4. Deliver and verify closure
    C->>C: Merge when all gates pass
    C-->>H: Cards merged
    H->>Q: Test the merged Tasks
    Q-->>H: Verdict, evidence and findings
    C-->>H: Batch delivered
    H->>H: Review the wave<br/>when all work is final
    alt Full check and closure rules pass
        H-->>P: Report the closed Epic
    else Missing proof or open work
        H-->>P: Report blockers
    end
```

The Head Chef column groups coordination and plan hand-offs. The [role assignments](nachos.md#roles) still govern who edits the plan and closes issues. The [launch rules](sop/head-chef.md#align) require a ready wave. Two Cooks can run in parallel within `max-parallel` when no blocker connects their Tasks and they change no common file.

**Checks** come from the plan and repository. A fast check covers a Task or Subtask. Subtasks share their Task's PR. The full check covers the final combined work of the Epic. Run it earlier if the repository requires it before the closing PR opens. A new head needs fresh proof. Closure also requires completed or dropped Tasks, the required QA verdicts or waivers, and closed findings.

**Reviews** follow [Loop 1 and Loop 2](sop/cook-run.md#loops). A low PR skips Loop 1. A new high PR for docs or release content also goes through Loop 1. Loop 2 covers the entire stack, even a single PR, and checks the Epic outcome against earlier merged work. The example shows the standard path and omits the separate Demo task.
