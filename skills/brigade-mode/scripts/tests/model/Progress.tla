------------------------------- MODULE Progress -------------------------------
\* Two actors interleave. Head Chef handles reports and wakes. The environment
\* publishes evidence and delivers T3 effects. References below are relative
\* to playbooks/nachos/ at e6bc6d0e802c7b744e854b9195258abf25c0d301.
\* N = nachos.md, H = sop/head-chef.md, C = sop/cook-closing.md,
\* P = sop/cook-run.md, W = sop/watchdog.md. Anchors in Progress.mutations.toml
\* bind the revised rules to their current wording.
\*
\* One displayed graph, four open Epic issues. Only A and B can finish.
\* Each has one completed task, one required QA and mandatory signoff.
\* Two other Epics always lack evidence. No waivers, findings, dropped
\* Epics or required record PRs. Visibility of each successful check and
\* verification of the landed integration can lag execution in any order.
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS
  Recovery,          \* start just after the last report, with both Epics eligible
  RFull,             \* P:113, C:40
  RSignoff,          \* P:119, C:11,40
  RPublished,        \* H:91, C:39
  RIntegration,      \* C:9, H:91
  RCurrent,          \* H:87-91, C:7-9
  RTasks,            \* N:89, C:39
  ROpenEpic,         \* N:89, C:37-42
  RCompareOnWake,    \* H:46-55,61 plus the new wake comparison
  RReadback,         \* N:42,44 plus the new T3 readback
  RSkipEqual         \* H:61 plus the new conditional rename

Epics == {"A", "B"}
Required == {"Full", "signoff", "publishedQA", "integration"}
None == 3
Spent == 4
Overwrote == 5   \* witness that a late rename displaced a correct display

VARIABLES
  receipts, change,   \* A may gain an open task or move to a new candidate
  reports,            \* delivery order, including one possible duplicate of A
  phase, interrupted, \* one lost turn, including after receipt or dispatch
  title, flight, late, \* displayed numerator, outstanding rename, timed-out rename
  assumed             \* only the readback mutant remembers what it asked T3 to do

vars == <<receipts, change, reports, phase, interrupted, title, flight, late, assumed>>
Candidate(e) == IF e = "A" /\ change = "replace" THEN "A2" ELSE e

\* Independent oracle for the two active Epics. Neither receipt of a
\* notification nor closing the parent issue is a prerequisite (N:89, C:42).
Expected == (IF (change = "none" /\ receipts["A"] = Required)
                \/ (change = "replace" /\ receipts["A2"] = Required) THEN 1 ELSE 0)
          + (IF receipts["B"] = Required THEN 1 ELSE 0)

Eligible(e) ==
  LET proof == receipts[IF RCurrent THEN Candidate(e) ELSE e] IN
    /\ ROpenEpic
    /\ ~RTasks \/ e # "A" \/ change # "add"
    /\ ~RFull \/ "Full" \in proof
    /\ ~RSignoff \/ "signoff" \in proof
    /\ ~RPublished \/ "publishedQA" \in proof
    /\ ~RIntegration \/ "integration" \in proof

Projected == Cardinality({e \in Epics : Eligible(e)})

\* H:10,61. Recovery fixes the cut just after the second report has been
\* recorded and before the rename. The same cut is reachable from empty.
Init ==
  /\ receipts = [c \in {"A", "B", "A2"} |-> IF Recovery /\ c \in Epics THEN Required ELSE {}]
  /\ change = "none"
  /\ reports = IF Recovery THEN <<"A", "B">> ELSE <<>>
  /\ phase = IF Recovery THEN "report" ELSE "idle"
  /\ interrupted = FALSE
  /\ title = 0 /\ flight = None /\ late = None /\ assumed = 0

\* P:113,119, H:91,112-113. Publication and notification are separate.
Publish ==
  /\ \E e \in Epics, r \in Required :
       /\ r \notin receipts[Candidate(e)]
       /\ receipts' = [receipts EXCEPT ![Candidate(e)] = @ \cup {r}]
  /\ UNCHANGED <<change, reports, phase, interrupted, title, flight, late, assumed>>

\* H:90-91,169, C:7. One invalidation. Keep A's original receipts so a
\* delayed report can still refer to them. An added task stays open.
Revise ==
  /\ ~Recovery /\ change = "none" /\ receipts["A"] = Required
  /\ change' \in {"add", "replace"}
  /\ UNCHANGED <<receipts, reports, phase, interrupted, title, flight, late, assumed>>

\* H:59,61,111,177 and N:96,118. Assume the original A report is sent
\* before B, once each has its proof. Receive can batch them in either
\* order. A copy about the old head can only trigger a fresh read.
Receive ==
  /\ ~Recovery /\ phase \in {"idle", "report"}
  /\ receipts["A"] = Required
  /\ \E e \in Epics :
       /\ receipts[e] = Required
       /\ IF e = "A" THEN Cardinality({i \in DOMAIN reports : reports[i] # "B"}) < 2
                     ELSE \A i \in DOMAIN reports : reports[i] # "B"
       /\ reports' = Append(reports, IF e = "A" /\ change = "replace" THEN "oldA" ELSE e)
  /\ phase' = "report"
  /\ UNCHANGED <<receipts, change, interrupted, title, flight, late, assumed>>

\* H:46-53, W:33-35. A lost turn can leave a rename in flight.
Interrupt ==
  /\ ~interrupted /\ phase # "idle"
  /\ interrupted' = TRUE /\ phase' = "down"
  /\ UNCHANGED <<receipts, change, reports, title, flight, late, assumed>>

\* H:46-53. Normal wake and resumption enter the same comparison.
Wake ==
  /\ phase \in {"idle", "down"} /\ flight = None
  /\ phase' = "wake"
  /\ UNCHANGED <<receipts, change, reports, interrupted, title, flight, late, assumed>>

\* H:61 requires event-driven recomputation. At H:46-55 an ordinary wake
\* could skip the comparison. The seed keeps event handling and all fairness.
\* A single snapshot and dispatch abstract the read-only CLI and caller.
Compare ==
  LET observed == IF RReadback THEN title ELSE assumed
      send == (phase # "wake" \/ RCompareOnWake) /\ (~RSkipEqual \/ observed # Projected)
  IN /\ phase \in {"wake", "report", "verify"}
     /\ phase' = IF send THEN "waiting" ELSE "idle"
     /\ flight' = IF send THEN Projected ELSE None
     /\ assumed' = IF ~RReadback /\ send THEN Projected ELSE assumed
     /\ UNCHANGED <<receipts, change, reports, interrupted, title, late>>

\* N:42,44. T3 timing is an environment assumption. One timeout can
\* leave a live effect behind, even across a retry and a successful read.
Resolve(timeout) ==
  /\ flight # None
  /\ timeout => late = None
  /\ late' = IF timeout THEN flight ELSE late
  /\ title' = IF timeout THEN title ELSE flight
  /\ flight' = None
  /\ phase' = IF phase = "down" THEN "down" ELSE "verify"
  /\ UNCHANGED <<receipts, change, reports, interrupted, assumed>>

\* N:42,44. This external effect does not wake Head Chef.
LandLate ==
  /\ late \in 0..2
  /\ title' = late
  /\ late' = IF phase = "idle" /\ title = 2 /\ Expected = 2 /\ late = 1
             THEN Overwrote ELSE Spent
  /\ UNCHANGED <<receipts, change, reports, phase, interrupted, flight, assumed>>

Chef == Wake \/ Compare
Next == Publish \/ Revise \/ Receive \/ Interrupt \/ Chef
        \/ Resolve(TRUE) \/ Resolve(FALSE) \/ LandLate

\* The run stays active. Eventually the Chef resumes and keeps waking,
\* T3 accepts renames and each outstanding effect finishes. No fairness
\* on evidence, reports, interruptions or timeouts. Inputs can stop at
\* any prefix, even with missing proof. Permanent denial is out of scope.
Spec == Init /\ [][Next]_vars
             /\ WF_vars(Chef) /\ WF_vars(Resolve(FALSE)) /\ WF_vars(LandLate)

ProjectionMatchesProof == Projected = Expected
Bounded == title \in 0..2 /\ flight \in 0..3 /\ late \in 0..5
\* Display lag and transient regressions are allowed. Evidence changes
\* finitely often, so a fair run must eventually stay correct.
Converges == <>[](title = Expected)
RenamesStop == <>[](flight = None /\ late \notin 0..2)

NotRecoveryCut == ~(phase = "report" /\ reports = <<"A","B">> /\ title = 0
                    /\ Expected = 2 /\ change = "none" /\ ~interrupted /\ late = None)
NotResumed == ~(interrupted /\ phase = "wake" /\ Expected = 2 /\ title = 0)
NotReorderedDuplicate == ~(reports = <<"B","oldA","oldA">> /\ Expected = 1)
NotAddedWork == ~(change = "add" /\ title = 2 /\ Expected = 1)
NotReproved == ~(change = "replace" /\ title = 2 /\ Expected = 2)
NotLateOverwrite == late # Overwrote
NotRepaired == ~(late = Overwrote /\ phase = "idle" /\ reports = <<>>
                 /\ title = 2 /\ Expected = 2)
=============================================================================
