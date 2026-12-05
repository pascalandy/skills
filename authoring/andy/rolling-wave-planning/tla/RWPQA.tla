----------------------------- MODULE RWPQA -----------------------------
(* One epic of references/state-machines.md: its QA tasks and one finding.
   Two QA agents share one GitHub account. The wave review closes the wave
   without waiting for QA. Triage adds a discovery task and a fix task.
   Assumptions: only the first QA task can be rejected, because finding
   rule 6 hands a second rejection to the PM; a QA agent is always free.  *)
EXTENDS Naturals, FiniteSets, Sequences

Agents   == {"q1", "q2"}
Tasks    == {"t1", "t2", "fix"}
Order    == <<"qa1", "qa2", "qa3">>
QAs      == {Order[i] : i \in 1..Len(Order)}
Verdicts == {"accepted", "awf", "rejected"}
Passing  == {"accepted", "awf"}
Idx(q)   == CHOOSE i \in 1..Len(Order) : Order[i] = q

VARIABLES
    task,      \* "none", "todo", "done"
    home,      \* 1 = the wave of the epic, 2 = the next wave
    qa,        \* "none", "todo", "running", a verdict, or "waived"
    verifies,  \* the `verifies` of each QA brief
    tested,    \* what the QA agent read when it took the QA task
    seen,      \* the QA task that an agent saw as free, or "-"
    runner,    \* the agents that took each QA task
    finding,   \* "none", "open", "fixing", "closed"
    waveDone,  \* the wave review closed the wave of the epic
    reqaOf     \* the `Re-QA of` link of each QA task, or "-"

vars == <<task, home, qa, verifies, tested, seen, runner, finding, waveDone, reqaOf>>

ActiveWave == IF waveDone THEN 2 ELSE 1
FreeQA     == {q \in QAs : qa[q] = "none"}
NewQA      == CHOOSE q \in FreeQA : \A r \in FreeQA : Idx(q) <= Idx(r)
NeedsReQA(q) == qa[q] = "rejected" /\ reqaOf[q] = "-"

Init ==
    /\ task = [t \in Tasks |-> IF t = "t1" THEN "todo" ELSE "none"]
    /\ home = [t \in Tasks |-> 1]
    /\ qa = [q \in QAs |-> IF q = "qa1" THEN "todo" ELSE "none"]
    /\ verifies = [q \in QAs |-> IF q = "qa1" THEN {"t1"} ELSE {}]
    /\ tested = [q \in QAs |-> {}]
    /\ seen = [a \in Agents |-> "-"]
    /\ runner = [q \in QAs |-> {}]
    /\ finding = "none"
    /\ waveDone = FALSE
    /\ reqaOf = [q \in QAs |-> "-"]

DoTask(t) ==
    /\ task[t] = "todo" /\ home[t] = ActiveWave
    /\ task' = [task EXCEPT ![t] = "done"]
    /\ UNCHANGED <<home, qa, verifies, tested, seen, runner, finding, waveDone, reqaOf>>

\* Procedure B: close the wave and carry each open task (ID rule 5)
CloseWave ==
    /\ ~waveDone
    /\ waveDone' = TRUE
    /\ home' = [t \in Tasks |-> IF task[t] = "todo" THEN 2 ELSE home[t]]
    /\ UNCHANGED <<task, qa, verifies, tested, seen, runner, finding, reqaOf>>

\* QA task step 2: ready means each blocker closed, no assignee, no claim
Look(a, q) ==
    /\ seen[a] = "-" /\ qa[q] = "todo" /\ runner[q] = {}
    /\ \A t \in verifies[q] : task[t] = "done"
    /\ seen' = [seen EXCEPT ![a] = q]
    /\ UNCHANGED <<task, home, qa, verifies, tested, runner, finding, waveDone, reqaOf>>

\* QA task step 3: the first claim comment wins; a later claimant reads the
\* comments again and takes a different issue
Claim(a) ==
    /\ seen[a] # "-"
    /\ LET q == seen[a] IN
         IF runner[q] # {}
         THEN UNCHANGED <<qa, tested, runner>>
         ELSE /\ runner' = [runner EXCEPT ![q] = {a}]
              /\ qa' = [qa EXCEPT ![q] = "running"]
              /\ tested' = [tested EXCEPT ![q] = verifies[q]]
    /\ seen' = [seen EXCEPT ![a] = "-"]
    /\ UNCHANGED <<task, home, verifies, finding, waveDone, reqaOf>>

Verdict(q, v, f) ==
    /\ qa[q] = "running"
    /\ v \in (IF q = "qa1" THEN Verdicts ELSE Passing)
    /\ (v = "awf" => f) /\ (v = "accepted" => ~f)
    /\ (f => finding = "none")
    /\ qa' = [qa EXCEPT ![q] = v]
    /\ runner' = [runner EXCEPT ![q] = {}]
    /\ finding' = IF f THEN "open" ELSE finding
    /\ UNCHANGED <<task, home, verifies, tested, seen, waveDone, reqaOf>>

\* Procedure C, discovery: add t2 to a QA task that no agent took,
\* else create the next QA task
TriageDiscovery(q) ==
    /\ task["t2"] = "none"
    /\ task' = [task EXCEPT !["t2"] = "todo"]
    /\ home' = [home EXCEPT !["t2"] = ActiveWave]
    /\ IF q = "new"
       THEN /\ FreeQA # {}
            /\ \A r \in QAs : ~(qa[r] = "todo" /\ runner[r] = {})
            /\ qa' = [qa EXCEPT ![NewQA] = "todo"]
            /\ verifies' = [verifies EXCEPT ![NewQA] = {"t2"}]
       ELSE /\ qa[q] = "todo" /\ runner[q] = {} /\ \A a \in Agents : seen[a] # q
            /\ verifies' = [verifies EXCEPT ![q] = @ \cup {"t2"}]
            /\ UNCHANGED qa
    /\ UNCHANGED <<tested, seen, runner, finding, waveDone, reqaOf>>

\* Procedure C, qa-finding: one fix task (finding rule 2)
TriageFinding ==
    /\ finding = "open" /\ task["fix"] = "none"
    /\ task' = [task EXCEPT !["fix"] = "todo"]
    /\ home' = [home EXCEPT !["fix"] = ActiveWave]
    /\ finding' = "fixing"
    /\ UNCHANGED <<qa, verifies, tested, seen, runner, waveDone, reqaOf>>

\* Procedure C: each rejected QA task gets its re-QA task, with or without a
\* finding; it verifies the fix task when one exists (finding rule 5)
TriageRejected(q) ==
    /\ NeedsReQA(q) /\ FreeQA # {}
    /\ qa' = [qa EXCEPT ![NewQA] = "todo"]
    /\ verifies' = [verifies EXCEPT ![NewQA] =
                     IF task["fix"] # "none" THEN {"fix"} ELSE tested[q]]
    /\ reqaOf' = [reqaOf EXCEPT ![q] = NewQA]
    /\ UNCHANGED <<task, home, tested, seen, runner, finding, waveDone>>

\* QA task step 11: recheck the finding after its fix task closes. A failed
\* recheck opens the fix work again in the active wave.
Recheck(pass) ==
    /\ finding = "fixing" /\ task["fix"] = "done"
    /\ IF pass
       THEN /\ finding' = "closed"
            /\ UNCHANGED <<task, home>>
       ELSE /\ task' = [task EXCEPT !["fix"] = "todo"]
            /\ home' = [home EXCEPT !["fix"] = ActiveWave]
            /\ UNCHANGED finding
    /\ UNCHANGED <<qa, verifies, tested, seen, runner, waveDone, reqaOf>>

\* The PM waives a QA task that no agent took
Waive(q) ==
    /\ qa[q] = "todo" /\ runner[q] = {}
    /\ qa' = [qa EXCEPT ![q] = "waived"]
    /\ UNCHANGED <<task, home, verifies, tested, seen, runner, finding, waveDone, reqaOf>>

\* The epic closure rule of references/state-machines.md
EpicClosed ==
    /\ \A t \in Tasks : task[t] \in {"none", "done"}
    /\ \A q \in QAs : qa[q] \in {"none", "waived"} \cup Verdicts
    /\ \A q \in QAs : qa[q] = "rejected" =>
          reqaOf[q] # "-" /\ qa[reqaOf[q]] \in Passing \cup {"waived"}
    /\ finding \in {"none", "closed"}

Terminal == EpicClosed /\ waveDone /\ UNCHANGED vars

Next ==
    \/ CloseWave \/ TriageFinding \/ Terminal
    \/ \E t \in Tasks : DoTask(t)
    \/ \E a \in Agents, q \in QAs : Look(a, q)
    \/ \E a \in Agents : Claim(a)
    \/ \E q \in QAs, v \in Verdicts, f \in BOOLEAN : Verdict(q, v, f)
    \/ \E q \in QAs \cup {"new"} : TriageDiscovery(q)
    \/ \E q \in QAs : TriageRejected(q) \/ Waive(q)
    \/ \E p \in BOOLEAN : Recheck(p)

Spec == Init /\ [][Next]_vars

----------------------------------------------------------------------------
\* Rules. TLC also checks for deadlock: a state where nothing can happen and
\* the epic cannot close.

\* QA independence: one QA agent runs each QA task
OneRunner == \A q \in QAs : Cardinality(runner[q]) <= 1

\* A passing verdict covers every task in the `verifies` of its QA brief
VerdictCoversVerifies ==
    \A q \in QAs : qa[q] \in Passing => verifies[q] \subseteq tested[q]

\* INV_09: an open task is in the active wave, where agents can reach it
NoOrphanTask == \A t \in Tasks : task[t] = "todo" => home[t] = ActiveWave
============================================================================
