-------------------------------- MODULE Wave --------------------------------
(***************************************************************************)
(* The execution of one epic through the waves of a rolling-wave plan.     *)
(*                                                                         *)
(* Actors: the implementers of Impl, one QA session, the PM and the        *)
(* Coordinator. GitHub holds the execution state. The                      *)
(* committed graph file holds the blockers. An implementer decides from a  *)
(* read of both, then acts later: the time between Pick and Begin is the   *)
(* sync latency.                                                           *)
(*                                                                         *)
(* Each constant that starts with R is one rule of the skill. TRUE applies *)
(* the rule. A mutation sets one rule to FALSE, and an invariant or a      *)
(* property must then break. Each constant that starts with T is a guard   *)
(* of `plan_graph.py --ready`.                                             *)
(*                                                                         *)
(* The model does not count waves. A wave review closes the active wave,   *)
(* and the tasks that are not finished continue in the next wave.          *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS
  Impl,        \* the implementers, as numbers: the lower number wins a tie
  First,       \* agent tasks with no blocker. The first QA task tests them
  Gated,       \* agent tasks that name the QA task in `blocked_by`
  Human,       \* human tasks
  Unmet,       \* tasks whose `needs` check fails until somebody repairs it
  Droppable,   \* tasks that the Coordinator can drop
  MaxStops,    \* how many times an implementer can set `needs-replan`
  MaxRejects,  \* how many QA tasks can end `rejected`
  MaxFails,    \* how many times the reproduction of a finding can fail
  MaxRefuse,   \* how many times the PM can refuse the checkpoint of a wave review
  Findings,    \* TRUE: the first QA task can end `accepted-with-findings`
  HumanFix,    \* TRUE: the fix task of the first finding is a human task
  HasDemo,     \* TRUE: the wave has a demo task
  Waivable,    \* TRUE: the PM can waive a QA task that nobody started
  OneAccount,  \* TRUE: the implementers share one GitHub login
  Coordinator, \* TRUE: one coordinator gives each task to one implementer
  QaActs,      \* FALSE: the QA agent is not fair, so it can stay idle for ever
  Mortal       \* the implementers whose session can end while it has a task

CONSTANTS
  RBlockedBy,       \* a task starts only when each `blocked_by` is closed
  RCompleted,       \* a blocker that is closed as not planned is not finished
  RAgentReady,      \* agents start a wave only after `agent_ready: true`
  RNeeds,           \* a failed `needs` check stops the executor: `0-impediment`
  RClaim,           \* the executor assigns the issue, then reads it again
  RRecheck,         \* the executor reads the readiness again before the work
  RRelease,         \* the Coordinator releases the task of a session that ended
  RReleaseEnded,    \* the Coordinator releases a task only after its session ended
  RClearStop,       \* who resolves a stop label removes it
  RDropCleans,      \* a dropped task leaves each `blocked_by`
  RDropFree,        \* the Coordinator drops only a task that no executor has
  RFixKeeps,        \* a fix PR does not close its finding
  RRecheckLabel,    \* the wave review labels a Fixed finding `qa-recheck`
  RReopenFix,       \* a reproduction that fails opens the fix task again
  RFixTask,         \* the triage gives each finding one fix task
  RReQa,            \* the triage adds a re-QA task after `rejected`
  RReplace,         \* the re-QA task replaces the rejected one in `blocked_by`
  RKeepOpen,        \* a blocking QA issue stays open on `rejected`
  RCloseRejected,        \* the Coordinator closes it after a later passing verdict
  RRejectedFinding, \* a `rejected` verdict has a finding
  RQaBlocked,       \* a QA task starts when the tasks that it tests are merged
  REpicExit,        \* the PM answer removes `needs-replan` from the epic
  RNoHumanTriage,   \* a triage adds no human task to a wave that agents started
  RDemoAll,         \* the demo `blocked_by` names each task of the wave
  RDemoTriage,      \* a triage adds its task to the demo `blocked_by`
  RTrim,            \* the wave review trims the demo and commits the graph
  RTransitive,      \* "blocked by a stopped task" includes a chain of blockers
  RCheckpoint,      \* the Coordinator syncs a wave review only after the PM approves
  RResubmit,        \* after a refusal, the Coordinator revises the plan and asks again
  RClosureTasks,    \* epic closure rule 1: each task is done or dropped
  RClosureVerdict,  \* epic closure rule 2: each QA task has a verdict
  RWaivedCounts,    \* in rules 2 and 3, a waived QA task stands for a passing one
  RClosureRejected, \* epic closure rule 3: a passing QA task follows `rejected`
  RClosureFindings  \* epic closure rule 4: each finding is closed

CONSTANTS
  TVerdict,    \* --ready: a QA blocker also needs a passing verdict label
  TLiveHuman   \* --ready: an open human task blocks the agent tasks

VARIABLES
  issue,     \* GitHub: none | open | closed | dropped, for each task
  stop,      \* GitHub: no | impediment | replan, the stop label of each task
  who,       \* GitHub: the assignees of each task
  qa,        \* GitHub: none | open | taken | labelled | closed | dropped, each QA task
  verdict,   \* GitHub: none | accepted | findings | rejected
  finding,   \* GitHub: none | open | recheck | closed, the finding of a QA task
  epic,      \* GitHub: open | replan | closed
  blk,       \* graph file: the tasks in the `blocked_by` of each task
  known,     \* graph file: the tasks that the last plan commit has
  merged,    \* the tasks that merged one time or more
  late,      \* the tasks that a triage added while the demo task was in work
  gone,      \* graph file: the dropped tasks that a plan commit removed
  gate,      \* graph file: the QA task in the `blocked_by` of each Gated task, or 0
  needy,     \* the tasks whose `needs` check fails now
  pc, job,   \* each implementer: idle | picked | claimed | working | ended, and its task
  qaPc,      \* the QA task that the QA agent does, or 0
  planStep, tri,   \* the Coordinator: its step, and the QA task of the triage in progress
  handoff,   \* the Coordinator reported `agent_ready: true` for the active wave
  answered,  \* the PM answered the `needs-replan` of the epic
  stops, fails, refuses,
  waivedF,   \* the findings that the PM waived
  unfixed,   \* the findings whose reproduction failed since the last fix merge
  reviewed,  \* one wave review is complete
  trimmed,   \* a wave review trimmed the demo task
  bad        \* the safety rules that a step broke

vars == <<issue, stop, who, qa, verdict, finding, epic, blk, known, merged, late, gone,
          gate, needy, pc,
          job, qaPc, planStep, tri, handoff, answered, stops, fails, refuses, waivedF, unfixed,
          reviewed, trimmed, bad>>

Rounds == 1..(MaxRejects + 1)
Fix(r) == CASE r = 1 -> "f1" [] r = 2 -> "f2" [] OTHER -> "f3"
Fixes == {Fix(r) : r \in Rounds}
Demo == "demo"
Task == First \cup Gated \cup Human \cup Fixes \cup (IF HasDemo THEN {Demo} ELSE {})
IsHuman(t) == t \in Human \/ (HumanFix /\ t = Fix(1))
Verifies(r) == IF r = 1 THEN First ELSE {Fix(r - 1)}

Init ==
  /\ issue = [t \in Task |-> IF t \in Fixes THEN "none" ELSE "open"]
  /\ stop = [t \in Task |-> "no"]
  /\ who = [t \in Task |-> {}]
  /\ qa = [r \in Rounds |-> IF r = 1 THEN "open" ELSE "none"]
  /\ verdict = [r \in Rounds |-> "none"]
  /\ finding = [r \in Rounds |-> "none"]
  /\ epic = "open"
  /\ blk = [t \in Task |->
        IF t = Demo /\ RDemoAll THEN First \cup Gated \cup Human ELSE {}]
  /\ known = Task \ Fixes
  /\ merged = {}
  /\ late = {}
  /\ gone = {}
  /\ gate = 1
  /\ needy = Unmet
  /\ pc = [i \in Impl |-> "idle"]
  /\ job = [i \in Impl |-> "none"]
  /\ qaPc = 0
  /\ planStep = "idle"
  /\ tri = 0
  /\ handoff = FALSE
  /\ answered = FALSE
  /\ stops = 0
  /\ fails = 0
  /\ refuses = 0
  /\ waivedF = {}
  /\ unfixed = {}
  /\ reviewed = FALSE
  /\ trimmed = FALSE
  /\ bad = {}

----------------------------------------------------------------------------
\* What an executor reads

\* The login that GitHub shows for implementer i
Me(i) == IF OneAccount THEN 0 ELSE i
QaPass(r) == verdict[r] \in {"accepted", "findings"}
\* A waiver of the PM stands for a passing verdict
Settled(r) == QaPass(r) \/ (RWaivedCounts /\ qa[r] = "dropped")
LastQa == CHOOSE r \in Rounds :
  qa[r] # "none" /\ \A s \in Rounds : qa[s] # "none" => s <= r
Blocking(r) == Gated # {} /\ gate = r
\* A rejection is answered when a later QA task of its chain is settled, or
\* when the PM waived its finding before a re-QA task existed
Answered(r) ==
  \/ \E s \in Rounds : s > r /\ Settled(s)
  \/ /\ RWaivedCounts
     /\ r \in waivedF
     /\ (r + 1) \in Rounds => qa[r + 1] = "none"
Finished(b) ==
  IF RCompleted THEN issue[b] = "closed" ELSE issue[b] \in {"closed", "dropped"}
GateOpen(t) ==
  t \in Gated /\ gate # 0 => qa[gate] = "closed" /\ (TVerdict => QaPass(gate))
BlockersOk(t) == (\A b \in blk[t] : Finished(b)) /\ GateOpen(t)
HumanOpen == \E h \in Task : IsHuman(h) /\ issue[h] = "open"
WaveOk == (RAgentReady => handoff) /\ (TLiveHuman => ~HumanOpen)
Ready(t, i) ==
  /\ issue[t] = "open"
  /\ ~IsHuman(t)
  /\ stop[t] = "no"
  /\ RBlockedBy => BlockersOk(t)
  /\ WaveOk
  /\ RClaim => who[t] \subseteq {Me(i)}
  /\ Coordinator => \A j \in Impl \ {i} : job[j] # t

\* The safety rules that the start of task t breaks, from the true state
Broken(t) ==
  (IF \E b \in blk[t] : issue[b] # "closed" THEN {"S02"} ELSE {})
  \cup (IF ~handoff \/ HumanOpen THEN {"S03"} ELSE {})
  \cup (IF t \in Gated /\ gate # 0 /\ ~QaPass(LastQa) THEN {"S04"} ELSE {})
  \cup (IF t = Demo /\ ~trimmed
           /\ \E u \in known \ (late \cup {Demo}) : issue[u] = "open"
        THEN {"S09"} ELSE {})

----------------------------------------------------------------------------
\* The implementers

Pick(i, t) ==
  /\ pc[i] = "idle"
  /\ Ready(t, i)
  /\ pc' = [pc EXCEPT ![i] = "picked"]
  /\ job' = [job EXCEPT ![i] = t]
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, blk, known, merged, late, gone, gate,
                 needy, qaPc, planStep, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

Claim(i) ==
  /\ pc[i] = "picked"
  /\ RClaim
  /\ who' = [who EXCEPT ![job[i]] = @ \cup {Me(i)}]
  /\ pc' = [pc EXCEPT ![i] = "claimed"]
  /\ UNCHANGED <<issue, stop, qa, verdict, finding, epic, blk, known, merged, late, gone, gate, needy,
                 job, qaPc, planStep, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

Leave(i) ==
  /\ who' = [who EXCEPT ![job[i]] = @ \ {Me(i)}]
  /\ pc' = [pc EXCEPT ![i] = "idle"]
  /\ job' = [job EXCEPT ![i] = "none"]

\* The implementer starts the work, or stops on a `needs` check that fails
Start(i) ==
  LET t == job[i] IN
  IF t \in needy /\ RNeeds
  THEN /\ stop' = [stop EXCEPT ![t] = "impediment"]
       /\ Leave(i)
       /\ UNCHANGED bad
  ELSE /\ pc' = [pc EXCEPT ![i] = "working"]
       /\ bad' = bad \cup Broken(t)
       /\ UNCHANGED <<stop, who, job>>

Begin(i) ==
  LET t == job[i]
      mine == IF RClaim THEN pc[i] = "claimed" ELSE pc[i] = "picked"
      rivals == who[t] \ {Me(i)}
  IN
  /\ mine
  /\ IF rivals # {}
     THEN \* a tie: the lower number keeps the task, and the other leaves
          /\ \E r \in rivals : r < i
          /\ Leave(i)
          /\ UNCHANGED <<stop, bad>>
     ELSE IF RRecheck /\ ~Ready(t, i)
          THEN Leave(i) /\ UNCHANGED <<stop, bad>>
          ELSE Start(i)
  /\ UNCHANGED <<issue, qa, verdict, finding, epic, blk, known, merged, late, gone, gate, needy, qaPc,
                 planStep, tri, handoff, answered, stops, fails, reviewed, trimmed, unfixed, refuses, waivedF>>

Replan(i) ==
  /\ pc[i] = "working"
  /\ stops < MaxStops
  /\ stops' = stops + 1
  /\ stop' = [stop EXCEPT ![job[i]] = "replan"]
  /\ Leave(i)
  /\ UNCHANGED <<issue, qa, verdict, finding, epic, blk, known, merged, late, gone, gate, needy, qaPc,
                 planStep, tri, handoff, answered, fails, reviewed, trimmed, bad, unfixed, refuses, waivedF>>

Merge(i) ==
  LET t == job[i]
      fixed == {r \in Rounds : t = Fix(r) /\ finding[r] \in {"open", "recheck"}}
  IN
  /\ pc[i] = "working"
  /\ issue' = IF issue[t] = "dropped" THEN issue
            ELSE [issue EXCEPT ![t] = "closed"]
  /\ Leave(i)
  /\ finding' = IF RFixKeeps THEN finding
                ELSE [r \in Rounds |-> IF r \in fixed THEN "closed" ELSE finding[r]]
  \* S02: a task never merges before each blocker merged one time
  /\ bad' = bad
       \cup (IF ~RFixKeeps /\ fixed # {} THEN {"S05"} ELSE {})
       \cup (IF issue[t] # "dropped" /\ blk[t] \ (merged \cup late) # {}
             THEN {"S02"} ELSE {})
  /\ unfixed' = {r \in unfixed : t # Fix(r)}
  /\ merged' = merged \cup {t}
  /\ UNCHANGED <<refuses, waivedF, stop, qa, verdict, epic, blk, known, late, gone, gate, needy, qaPc, planStep, tri,
                 handoff, answered, stops, fails, reviewed, trimmed>>

\* The session of an implementer ends while it has a task. GitHub keeps its
\* claim, and the session does not return
SessionEnds(i) ==
  /\ i \in Mortal
  /\ pc[i] \in {"claimed", "working"}
  /\ pc' = [pc EXCEPT ![i] = "ended"]
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, blk, known, merged, late, gone, gate,
                 needy, job, qaPc, planStep, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

----------------------------------------------------------------------------
\* The Coordinator

\* T10: the Coordinator releases the task of a session that ended, and a
\* different implementer can take it. Without RReleaseEnded, the Coordinator
\* also releases the task of a session that still has it
Release(i) ==
  /\ RRelease
  /\ \/ pc[i] = "ended" /\ job[i] # "none"
     \/ ~RReleaseEnded /\ pc[i] \in {"claimed", "working"} /\ Me(i) \in who[job[i]]
  /\ who' = [who EXCEPT ![job[i]] = @ \ {Me(i)}]
  /\ job' = [job EXCEPT ![i] = IF pc[i] = "ended" THEN "none" ELSE @]
  /\ UNCHANGED <<issue, stop, qa, verdict, finding, epic, blk, known, merged, late, gone, gate,
                 needy, pc, qaPc, planStep, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

----------------------------------------------------------------------------
\* The PM

PmHuman(h) ==
  /\ IsHuman(h)
  /\ issue[h] = "open"
  /\ stop[h] = "no"
  /\ BlockersOk(h)
  /\ issue' = [issue EXCEPT ![h] = "closed"]
  /\ merged' = merged \cup {h}
  /\ UNCHANGED <<stop, who, qa, verdict, finding, epic, blk, known, late, gone, gate, needy, pc,
                 job, qaPc, planStep, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

\* The PM or the Coordinator resolves the cause of a stop label, then removes it
ClearStop(t) ==
  /\ RClearStop
  /\ stop[t] # "no"
  /\ stop' = [stop EXCEPT ![t] = "no"]
  /\ needy' = needy \ {t}
  /\ UNCHANGED <<issue, who, qa, verdict, finding, epic, blk, known, merged, late, gone, gate, pc, job,
                 qaPc, planStep, tri, handoff, answered, stops, fails, reviewed,
                 trimmed, bad, unfixed, refuses, waivedF>>

PmApprove ==
  /\ planStep = "checkpoint"
  /\ planStep' = "approved"
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, blk, known, merged, late, gone, gate,
                 needy, pc, job, qaPc, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

\* The PM refuses the checkpoint: the Coordinator revises the plan and shows it again
PmRefuse ==
  /\ planStep = "checkpoint"
  /\ refuses < MaxRefuse
  /\ refuses' = refuses + 1
  /\ planStep' = "refused"
  /\ UNCHANGED <<waivedF, issue, stop, who, qa, verdict, finding, epic, blk, known,
                 merged, late, gone, gate, needy, pc, job, qaPc, tri, handoff,
                 answered, stops, fails, unfixed, reviewed, trimmed, bad>>

Resubmit ==
  /\ RResubmit
  /\ planStep = "refused"
  /\ planStep' = "checkpoint"
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, blk, known,
                 merged, late, gone, gate, needy, pc, job, qaPc, tri, handoff,
                 answered, stops, fails, refuses, waivedF, unfixed, reviewed, trimmed, bad>>

PmEpicAnswer ==
  /\ REpicExit
  /\ epic = "replan"
  /\ epic' = "open"
  /\ answered' = TRUE
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, blk, known, merged, late, gone, gate, needy,
                 pc, job, qaPc, planStep, tri, handoff, stops, fails, reviewed,
                 trimmed, bad, unfixed, refuses, waivedF>>

----------------------------------------------------------------------------
\* The QA agent

QaTake(r) ==
  /\ qaPc = 0
  /\ qa[r] = "open"
  /\ RQaBlocked => \A t \in Verifies(r) \ gone : Finished(t)
  /\ WaveOk
  /\ qa' = [qa EXCEPT ![r] = "taken"]
  /\ qaPc' = r
  /\ bad' = bad
       \cup (IF \E t \in Verifies(r) \ gone : issue[t] # "closed"
             THEN {"S02"} ELSE {})
       \cup (IF ~handoff \/ HumanOpen THEN {"S03"} ELSE {})
  /\ UNCHANGED <<issue, stop, who, verdict, finding, epic, blk, known, merged, late, gone, gate, needy,
                 pc, job, planStep, tri, handoff, answered, stops, fails, reviewed,
                 trimmed, unfixed, refuses, waivedF>>

QaVerdict(r, v) ==
  /\ qaPc = r
  /\ qa[r] = "taken"
  /\ v = "rejected" =>
       Cardinality({s \in Rounds : verdict[s] = "rejected"}) < MaxRejects
  /\ v = "findings" => Findings /\ r = 1
  /\ verdict' = [verdict EXCEPT ![r] = v]
  /\ finding' = [finding EXCEPT ![r] =
       IF v = "findings" \/ (v = "rejected" /\ RRejectedFinding)
       THEN "open" ELSE "none"]
  /\ qa' = [qa EXCEPT ![r] = "labelled"]
  /\ UNCHANGED <<issue, stop, who, epic, blk, known, merged, late, gone, gate, needy, pc, job, qaPc, planStep,
                 tri, handoff, answered, stops, fails, reviewed, trimmed, bad, unfixed, refuses, waivedF>>

QaClose(r) ==
  /\ qaPc = r
  /\ qa[r] = "labelled"
  /\ qaPc' = 0
  /\ qa' = IF RKeepOpen /\ Blocking(r) /\ verdict[r] = "rejected"
           THEN qa ELSE [qa EXCEPT ![r] = "closed"]
  /\ UNCHANGED <<issue, stop, who, verdict, finding, epic, blk, known, merged, late, gone, gate, needy,
                 pc, job, planStep, tri, handoff, answered, stops, fails, reviewed,
                 trimmed, bad, unfixed, refuses, waivedF>>

\* The QA agent runs the reproduction in a QA session, or after `qa-recheck`
CanRecheck(r) ==
  /\ issue[Fix(r)] = "closed"
  /\ \/ finding[r] = "recheck"
     \/ finding[r] = "open" /\ qaPc # 0

RecheckPass(r) ==
  /\ CanRecheck(r)
  /\ r \notin unfixed
  /\ finding' = [finding EXCEPT ![r] = "closed"]
  /\ UNCHANGED <<issue, stop, who, qa, verdict, epic, blk, known, merged, late, gone, gate, needy, pc,
                 job, qaPc, planStep, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

RecheckFail(r) ==
  /\ CanRecheck(r)
  /\ fails < MaxFails
  /\ fails' = fails + 1
  /\ unfixed' = unfixed \cup {r}
  /\ finding' = [finding EXCEPT ![r] = "open"]
  /\ issue' = IF RReopenFix THEN [issue EXCEPT ![Fix(r)] = "open"] ELSE issue
  /\ UNCHANGED <<refuses, waivedF, stop, who, qa, verdict, epic, blk, known, merged, late, gone, gate, needy, pc, job,
                 qaPc, planStep, tri, handoff, answered, stops, reviewed, trimmed,
                 bad>>

----------------------------------------------------------------------------
\* The Coordinator

Done ==
  /\ epic = "closed"
  /\ planStep = "idle"
  /\ \A r \in Rounds : qa[r] \in {"none", "closed", "dropped"}

Handoff ==
  /\ planStep = "idle"
  /\ ~handoff
  /\ ~Done
  /\ ~HumanOpen
  /\ handoff' = TRUE
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, blk, known, merged, late, gone, gate,
                 needy, pc, job, qaPc, planStep, tri, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

TwoRejects(r) == r > 1 /\ verdict[r] = "rejected" /\ verdict[r - 1] = "rejected"
NoTask(r) == finding[r] = "open" /\ issue[Fix(r)] = "none"

\* After two `rejected` verdicts in sequence, the Coordinator stops and asks the PM
EpicReplan(r) ==
  /\ planStep = "idle"
  /\ NoTask(r)
  /\ TwoRejects(r)
  /\ ~answered
  /\ epic = "open"
  /\ epic' = "replan"
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, blk, known, merged, late, gone, gate, needy,
                 pc, job, qaPc, planStep, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

\* Procedure C, the sync: the fix task and the re-QA task are on GitHub
TriageSync(r) ==
  /\ planStep = "idle"
  /\ RFixTask
  /\ NoTask(r)
  /\ TwoRejects(r) => answered
  /\ RNoHumanTriage /\ IsHuman(Fix(r)) => ~handoff
  /\ issue' = [issue EXCEPT ![Fix(r)] = "open"]
  /\ qa' = IF verdict[r] = "rejected" /\ RReQa
           THEN [qa EXCEPT ![r + 1] = "open"] ELSE qa
  /\ planStep' = "triage"
  /\ tri' = r
  /\ UNCHANGED <<stop, who, verdict, finding, epic, blk, known, merged, late, gone, gate, needy, pc,
                 job, qaPc, handoff, answered, stops, fails, reviewed,
                 trimmed, bad, unfixed, refuses, waivedF>>

\* Procedure C, the commit: the graph file has the new blockers
TriageCommit ==
  /\ planStep = "triage"
  /\ LET open == HasDemo /\ issue[Demo] = "open"
         inWork == \E i \in Impl : pc[i] = "working" /\ job[i] = Demo
     IN
       /\ blk' = IF RDemoTriage /\ open
                 THEN [blk EXCEPT ![Demo] = @ \cup {Fix(tri)}] ELSE blk
       \* A demo that is in work does not show the new task
       /\ late' = IF open /\ inWork THEN late \cup {Fix(tri)} ELSE late
  /\ known' = known \cup {Fix(tri)}
  /\ gate' = IF RReplace /\ gate = tri /\ (tri + 1) \in Rounds
                  /\ qa[tri + 1] # "none"
             THEN tri + 1 ELSE gate
  /\ planStep' = "idle"
  /\ tri' = 0
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, merged, gone, needy, pc,
                 job, qaPc, handoff, answered, stops, fails, reviewed,
                 trimmed, bad, unfixed, refuses, waivedF>>

\* The Coordinator drops a task: the sync, then the commit
DropSync(t) ==
  /\ planStep = "idle"
  /\ t \in Droppable
  /\ issue[t] = "open"
  /\ RDropFree => who[t] = {}
  /\ issue' = [issue EXCEPT ![t] = "dropped"]
  /\ stop' = [stop EXCEPT ![t] = "no"]
  /\ planStep' = "drop"
  /\ UNCHANGED <<who, qa, verdict, finding, epic, blk, known, merged, late, gone, gate, needy, pc, job,
                 qaPc, tri, handoff, answered, stops, fails, reviewed,
                 trimmed, bad, unfixed, refuses, waivedF>>

DropCommit ==
  /\ planStep = "drop"
  /\ blk' = IF RDropCleans
            THEN [t \in Task |-> {b \in blk[t] : issue[b] # "dropped"}]
            ELSE blk
  \* The commit also removes the task from each `verifies`
  /\ gone' = IF RDropCleans
             THEN {t \in Task : issue[t] = "dropped"} ELSE gone
  /\ planStep' = "idle"
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, known, merged, late, gate, needy,
                 pc, job, qaPc, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

\* The PM waives a QA task: the Coordinator drops it and removes it from `blocked_by`
Waive(r) ==
  /\ Waivable
  /\ planStep = "idle"
  /\ qa[r] = "open"
  /\ qa' = [qa EXCEPT ![r] = "dropped"]
  /\ gate' = IF RDropCleans /\ gate = r THEN 0 ELSE gate
  /\ UNCHANGED <<issue, stop, who, verdict, finding, epic, blk, known, merged, late, gone, needy,
                 pc, job, qaPc, planStep, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

\* The PM waives a finding: the Coordinator closes its issue as not planned. With no
\* re-QA task yet, the waiver also answers the rejection, and the gate opens
WaiveFinding(r) ==
  /\ Waivable
  /\ planStep = "idle"
  /\ finding[r] \in {"open", "recheck"}
  /\ finding' = [finding EXCEPT ![r] = "closed"]
  /\ waivedF' = waivedF \cup {r}
  /\ gate' = IF RDropCleans /\ gate = r /\ verdict[r] = "rejected"
                  /\ ((r + 1) \in Rounds => qa[r + 1] = "none")
             THEN 0 ELSE gate
  /\ UNCHANGED <<issue, stop, who, qa, verdict, epic, blk, known, merged,
                 late, gone, needy, pc, job, qaPc, planStep, tri, handoff, answered,
                 stops, fails, refuses, unfixed, reviewed, trimmed, bad>>

CloseRejected(r) ==
  /\ RCloseRejected
  /\ qa[r] = "labelled"
  /\ qaPc # r
  /\ verdict[r] = "rejected"
  /\ Answered(r)
  /\ qa' = [qa EXCEPT ![r] = "closed"]
  /\ UNCHANGED <<issue, stop, who, verdict, finding, epic, blk, known, merged, late, gone, gate, needy,
                 pc, job, qaPc, planStep, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

\* The open tasks that cannot continue: stopped by a label, blocked by a QA
\* task, or blocked by such a task
Stuck0 == {t \in Task : issue[t] = "open"
             /\ (stop[t] # "no" \/ (t \in Gated /\ ~GateOpen(t)))}
Grow(S) == S \cup {t \in Task : issue[t] = "open" /\ blk[t] \cap S # {}}
Direct == Stuck0 \cup {t \in Task : issue[t] = "open"
            /\ \E b \in blk[t] : issue[b] = "open" /\ stop[b] # "no"}
Stuck == IF RTransitive THEN Grow(Grow(Grow(Stuck0))) ELSE Direct
Trigger == \A t \in Task : issue[t] = "open" => t \in Stuck

ReviewStart ==
  /\ planStep = "idle"
  /\ handoff
  /\ ~Done
  /\ Trigger
  /\ planStep' = "review"
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, blk, known, merged, late, gone, gate,
                 needy, pc, job, qaPc, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

\* Procedure B step 3: the demo task is never carried
ReviewTrim ==
  /\ planStep = "review"
  /\ planStep' = "demowait"
  /\ IF RTrim /\ HasDemo /\ issue[Demo] = "open"
     THEN /\ blk' = [blk EXCEPT ![Demo] = {b \in @ : issue[b] # "open"}]
          /\ trimmed' = TRUE
     ELSE UNCHANGED <<blk, trimmed>>
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, known, merged, late, gone, gate, needy,
                 pc, job, qaPc, tri, handoff, answered, stops, fails,
                 reviewed, bad, unfixed, refuses, waivedF>>

ReviewAsk ==
  /\ planStep = "demowait"
  /\ HasDemo => issue[Demo] # "open"
  /\ planStep' = "checkpoint"
  /\ UNCHANGED <<issue, stop, who, qa, verdict, finding, epic, blk, known, merged, late, gone, gate,
                 needy, pc, job, qaPc, tri, handoff, answered, stops, fails,
                 reviewed, trimmed, bad, unfixed, refuses, waivedF>>

Closure ==
  /\ RClosureTasks => \A t \in Task : issue[t] # "open"
  /\ RClosureVerdict => \A r \in Rounds :
       qa[r] \notin (IF RWaivedCounts THEN {"none", "dropped"} ELSE {"none"})
         => verdict[r] # "none"
  /\ RClosureRejected => \A r \in Rounds : verdict[r] = "rejected" => Answered(r)
  /\ RClosureFindings => \A r \in Rounds : finding[r] \in {"none", "closed"}

\* Procedure B steps 7 to 20: the wave review gives each open finding its
\* task in the next wave, then the sync and the commit close the wave
ReviewSync ==
  LET fixed == {r \in Rounds : finding[r] = "open" /\ issue[Fix(r)] = "closed"}
      asks == {r \in Rounds : NoTask(r) /\ TwoRejects(r) /\ ~answered}
      new == {r \in Rounds : RFixTask /\ NoTask(r) /\ r \notin asks}
      again == {r \in new : verdict[r] = "rejected" /\ RReQa}
  IN
  /\ planStep = "approved" \/ (planStep = "checkpoint" /\ ~RCheckpoint)
  /\ finding' = [r \in Rounds |->
       IF r \in fixed
       THEN (IF RRecheckLabel THEN "recheck" ELSE "closed")
       ELSE finding[r]]
  /\ bad' = bad
       \cup (IF planStep = "checkpoint" THEN {"S15"} ELSE {})
       \cup (IF fixed # {} /\ ~RRecheckLabel THEN {"S05"} ELSE {})
  /\ issue' = [t \in Task |->
       IF \E r \in new : t = Fix(r) THEN "open" ELSE issue[t]]
  /\ known' = known \cup {Fix(r) : r \in new}
  /\ qa' = [r \in Rounds |-> IF (r - 1) \in again THEN "open" ELSE qa[r]]
  /\ gate' = IF RReplace /\ gate \in again THEN gate + 1 ELSE gate
  /\ epic' = IF epic = "open" /\ asks # {} THEN "replan"
             ELSE IF epic = "open" /\ Closure THEN "closed" ELSE epic
  /\ handoff' = FALSE
  /\ reviewed' = TRUE
  /\ planStep' = "idle"
  /\ UNCHANGED <<stop, who, verdict, blk, merged, late, gone, needy, pc, job, qaPc, tri,
                 answered, stops, fails, trimmed, unfixed, refuses, waivedF>>

----------------------------------------------------------------------------

Finish == Done /\ UNCHANGED vars

Implementer(i) ==
  \/ \E t \in Task : Pick(i, t)
  \/ Claim(i) \/ Begin(i) \/ Replan(i) \/ Merge(i) \/ SessionEnds(i)

QaAgent ==
  \E r \in Rounds :
    \/ QaTake(r) \/ QaClose(r) \/ RecheckPass(r) \/ RecheckFail(r)
    \/ \E v \in {"accepted", "findings", "rejected"} : QaVerdict(r, v)

Pm == PmApprove \/ PmRefuse \/ PmEpicAnswer \/ \E t \in Task : PmHuman(t) \/ ClearStop(t)

PlanChange ==
  \/ Handoff \/ TriageCommit \/ DropCommit
  \/ ReviewStart \/ ReviewTrim \/ ReviewAsk \/ ReviewSync \/ Resubmit
  \/ \E r \in Rounds : EpicReplan(r) \/ TriageSync(r) \/ CloseRejected(r)
                        \/ Waive(r) \/ WaiveFinding(r)
  \/ \E t \in Task : DropSync(t)

Next ==
  \/ \E i \in Impl : Implementer(i) \/ Release(i)
  \/ QaAgent \/ Pm \/ PlanChange \/ Finish

\* Each actor continues to act, but the session of an implementer of Mortal
\* can end. A step that can fail a bounded number of times is not fair: only
\* the step that makes progress is
Fair ==
  /\ \A i \in Impl :
       /\ WF_vars(\E t \in Task : Pick(i, t))
       /\ WF_vars(Claim(i)) /\ WF_vars(Begin(i)) /\ WF_vars(Merge(i))
       /\ WF_vars(Release(i))
  /\ WF_vars(PmApprove) /\ WF_vars(PmEpicAnswer)
  /\ \A t \in Task : WF_vars(PmHuman(t)) /\ WF_vars(ClearStop(t))
  /\ WF_vars(Handoff) /\ WF_vars(TriageCommit) /\ WF_vars(DropCommit)
  /\ WF_vars(ReviewStart) /\ WF_vars(ReviewTrim) /\ WF_vars(ReviewAsk)
  /\ WF_vars(ReviewSync) /\ WF_vars(Resubmit)
  /\ \A r \in Rounds :
       /\ WF_vars(EpicReplan(r)) /\ WF_vars(TriageSync(r))
       /\ WF_vars(CloseRejected(r))
       \* A QA task waits for each hand-off, so its start needs strong fairness:
       \* the Coordinator can close a wave that has only QA tasks left, again and again
       /\ QaActs => /\ SF_vars(QaTake(r)) /\ WF_vars(QaClose(r))
                    /\ WF_vars(RecheckPass(r))
                    /\ WF_vars(\E v \in {"accepted", "findings", "rejected"} :
                                 QaVerdict(r, v))

Spec == Init /\ [][Next]_vars /\ Fair

----------------------------------------------------------------------------
\* Safety

\* S01: two executors never work on one task at the same time
OneExecutor ==
  \A i, j \in Impl :
    pc[i] = "working" /\ pc[j] = "working" /\ job[i] = job[j] => i = j
\* S02: a task never starts while one of its blockers is open
StartsAfterBlockers == "S02" \notin bad
\* S03: an agent never starts a task of a wave that is not ready for agents
StartsInReadyWave == "S03" \notin bad
\* S04: a task never starts before the QA task that it waits for passes
StartsAfterVerdict == "S04" \notin bad
\* S05: a finding closes only after its reproduction passes
FindingClosesOnProof == "S05" \notin bad
\* S06: an epic never closes against the epic closure rule
EpicClosesClean ==
  epic = "closed" =>
    /\ \A t \in Task : issue[t] # "open"
    /\ \A r \in Rounds : qa[r] \notin {"none", "dropped"} => verdict[r] # "none"
    /\ \A r \in Rounds : verdict[r] = "rejected" =>
         \/ \E s \in Rounds : s > r /\ (QaPass(s) \/ qa[s] = "dropped")
         \/ r \in waivedF
    /\ \A r \in Rounds : finding[r] \in {"none", "closed"}
\* S09: the demo task never starts before each task of the committed plan is
\* merged. A task that a triage adds after the demo started is not in it
DemoShowsMergedWork == "S09" \notin bad
\* S12: a `rejected` verdict always has a finding
RejectedHasFinding == \A r \in Rounds : verdict[r] = "rejected" => finding[r] # "none"
\* S14: nobody works on a task that the plan dropped
NoWorkOnDroppedTask ==
  \A i \in Impl : pc[i] = "working" => issue[job[i]] # "dropped"
\* S13: nobody works on a task whose `needs` check fails
WorkHasItsNeeds == \A i \in Impl : pc[i] = "working" => job[i] \notin needy
\* S15: a wave never closes before the PM approves its checkpoint
PmApprovesTheReview == "S15" \notin bad

\* Liveness

\* V01 to V07: the work ends. Each task is done or dropped, each finding and
\* each issue is closed, each stop label is removed and the epic is closed
Ends == <>Done
\* A QA task never gates the wave review, and the demo never waits for QA
ReviewNeedsNoQa == <>reviewed
=============================================================================
