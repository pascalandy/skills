# Nachos · One wave under the Head Chef

Pascal prepares W123 with `rolling-wave-planning`. Cook 1 and Cook N work on independent Epics. Follow Cook 1 from its first Task to the closing revision of E01. Use the step numbers to refer to individual exchanges.

```mermaid
sequenceDiagram
    accTitle: W123 from planning through Epic acceptance and delivery
    accDescr: Pascal prepares the wave. The Head Chef launches Cooks in parallel. Four barrages cover two review loops. The Cook runs the full check while independent QA verifies acceptance on the same revision. A failure returns to the Cook before merge. Delivery uses the passing results.
    participant P as Pascal
    participant H as Head Chef
    participant C as Cook 1
    participant N as Cook N
    participant R as Reviewers
    participant Q as QA agent

    Note over P: 0.1 Prepare W123 with<br/>rolling-wave-planning
    P->>H: 0.2 Run W123
    H->>H: 0.3 Read the plan and W123
    H->>H: 0.4 Plan ready · agent_ready = true
    H->>H: 0.5 Prepare the hand-off
    H->>H: 0.6 Arm the Watchdog

    Note over P,Q: 1. Assign independent Epics in parallel
    par Epic E01
        H->>C: 1.1 Assign E01 and its Tasks
    and Epic E02
        H->>N: 1.2 Assign E02 and its Tasks
    end

    Note over P,Q: 2. Implement and review each Task
    loop Each Task in plan order
        loop Subtasks
            C->>C: 2.1 Implement one step<br/>and run the fast check
        end
        C->>C: 2.2 Finish the Task<br/>and run the fast check
        C->>C: 2.3 Open one PR<br/>and set its review tier
        opt High PR only
            loop Loop 1 · Single PR
                C->>R: 2.4 Review this PR
                Note over C,R: Barrage manic-1 · Adversarial<br/>Barrage manic-2 · Blast radius
                R-->>C: 2.5 Findings or approval
                C->>C: 2.6 Fix and recheck<br/>as needed
            end
        end
    end

    Note over P,Q: 3. Verify the Epic before merge
    C->>C: 3.1 Update docs<br/>and release content
    loop Loop 2 · Epic council
        C->>R: 3.2 Both seats review<br/>the whole stack
        Note over C,R: Barrage manic-3 · Docs<br/>Barrage manic-5 · Pristine
        R-->>C: 3.3 Findings and scores
        C->>C: 3.4 Fix and recheck<br/>as needed
    end
    loop Until both pass on the same revision
        C->>H: 3.5 Submit the closing SHA
        par Full check
            C->>C: 3.6 Run the full check
        and Independent QA
            H->>Q: 3.7 Test the same SHA
            Q->>Q: 3.8 Verify acceptance criteria<br/>and Epic scenarios
            Q-->>H: 3.9 Verdict and evidence
            H-->>C: 3.10 Relay the QA verdict<br/>and findings
        end
        opt A check fails or QA rejects
            C->>C: 3.11 Fix and repeat<br/>the affected reviews
        end
    end

    Note over P,Q: 4. Deliver the verified revision
    C-->>H: 4.1 Both passed on this SHA
    C->>C: 4.2 Merge when all gates pass
    C-->>H: 4.3 Report delivery
    H->>H: 4.4 Match the landed tree<br/>to the saved evidence
    H-->>P: 4.5 Report closure<br/>or remaining blockers
```

[Loop 1](sop/cook-run.md#loops) applies both [barrages](../../references/glossary.md#barrages) to each high PR, including a new docs or release PR. Low PRs skip it. In Loop 2 both seats apply both barrages to the entire stack. `manic-4` selects fast track. It skips reviews and keeps the full check and QA.

At **3.5**, the closing Cook supplies the combined revision, including earlier merged work. A different head requires fresh results. A blocked run holds the merge. The Head Chef relays the independent verdict so the Cook can act on it.

At **4.4**, the QA agent records the saved verdict once the issue is ready. The Head Chef coordinates closure under the [existing roles](nachos.md#roles). Matching evidence needs no second test or review. A mismatch keeps the Epic open. The example omits intermediate QA, the Demo and PM waivers.
