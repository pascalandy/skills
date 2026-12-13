----------------------------- MODULE WaveCycle -----------------------------
(***************************************************************************)
(* The wave cycle of the nachos route at the Head Chef: which batch,       *)
(* QA item, demo batch and plan operation may start, from which        *)
(* registry state, and when a wave ends.                                   *)
(*                                                                         *)
(* The spec models the route as its prose is written after phase C.        *)
(* Citations use these prefixes:                                           *)
(*   NA/  authoring/andy/brigade-mode/playbooks/nachos/                    *)
(*   HC/  NA/sop/head-chef.md                                              *)
(*   PL/  NA/sop/planning.md                                          *)
(*   CC/  NA/sop/cook-closing.md                                           *)
(*   SM/  authoring/andy/rolling-wave-planning/references/state-machines.md*)
(*                                                                         *)
(* Each rule the prose states is a constant R<Name>, TRUE in every         *)
(* scenario. A mutation sets rules FALSE. The rules marked "phase C" did   *)
(* not exist at 37fc20112c403833e4660ae35281d8e34367d684: with them FALSE, *)
(* the spec is the route as written there, and TLC finds its counter-      *)
(* examples. Q-W1 is Pascal's decision of 2026-12-05.                      *)
(*                                                                         *)
(* Universe. Wave 1 holds the tasks a and b and the demo task d. A triage  *)
(* can add the fix task c to the active wave. Wave 2 holds the task e when *)
(* WithE, plus what a wave review carries or adds. The QA task q verifies  *)
(* a. One card per batch: the batch of task t in wave w is <<t, w>>.       *)
(* After a rejected verdict, the plan operation that takes its         *)
(* finding, a triage or a due wave review (HC/:118), adds the re-QA        *)
(* task r, which verifies c; b then waits on r (NA/nachos.md:138).         *)
(* The plan-level rules of rolling-wave-planning are assumptions of the    *)
(* environment, each cited to SM/.                                         *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS
  \* --- Environment -----------------------------------------------------
  Gate,       \* batch b waits on the QA item q, NA/nachos.md:138
  Findings,   \* a Cook's report or a QA finding can arrive, HC/:118
  Defer,      \* a triage can defer a card to the wave review, HC/:120
  Verdicts,   \* the verdicts a QA agent can give
  WithE,      \* wave 2 holds the new task e
  Flaky,      \* the agent link of the QA machine can go down once, HC/:72
  Crash,      \* the Head Chef can lose one turn between a write and its effect
  FalseFail,  \* a QA attempt can look failed while it keeps acting
  StopEv,     \* Pascal can say Stop, HC/:182
  Refused,    \* T3 can refuse the QA agent's send, so its report is its task result
  \* --- Rules the prose states (TRUE in every scenario) -----------------
  RReadyWave,        \* HC/:8, NA/nachos.md:130
  ROnePlan,            \* HC/:112
  RRetryCheck,       \* HC/:133
  RDemoStop,         \* HC/:8, HC/:117, HC/:124 (fix 9a09581a)
  RTrimRelaunch,     \* HC/:139
  RQaOnMerge,        \* HC/:68 (fix 53a5feca)
  RQaPassGate,       \* HC/:80, NA/nachos.md:138
  RVerifiedClosure,     \* CC/:33 (fix 37fc2011)
  RDeferCut,         \* HC/:122
  RDeferNoQa,        \* HC/:123
  RDeferStopWaiters, \* HC/:124
  RReviewGate,       \* HC/:117
  RStopNoLaunch,     \* HC/:182
  RStopMarks,        \* HC/:182
  \* --- Rules phase C added (FALSE gives the route at 37fc2011) ---------
  RDemoFromPlan,       \* C1, HC/:8, HC/:15: the demo batch asks plan_graph.py --ready
  RDemoNoPlanChange,           \* C1, HC/:15: the demo check runs while no plan operation runs, launch before the next one
  ROneQaSlot,          \* C2, C3, HC/:68: one qa-<q> slot for each QA task, kept when carried
  RQaRetryCheck,       \* C4, HC/:75: before a QA retry, check for an earlier launch
  RQaConfirmStop,      \* C6, HC/:75: before a fresh QA agent, confirm the old one stopped
  RKeepFindings,       \* C5, HC/:3, HC/:46: [[planInputs]] survives a rebuild
  RFindingJoinsReview, \* Q-W1 (b), HC/:118, HC/:158, PL/:22: the work joins the review inputs
  \* --- Rule of the nachos route ------------------------------------------
  RQaFinalReport       \* #1254, HC/:75, NA/sop/qa.md:24: a task result that ends with the report is `🧪 QA done`

Tasks == {"a", "b", "c", "d", "e"}
Impl  == {"a", "b", "c", "e"}          \* implementation tasks, not the demo
Epic  == {"a", "b", "c"}               \* the one epic of wave 1
W     == {1, 2}
Keys  == Tasks \X W
Kinds == {"handoff", "review", "triage"}
Launched == {"run", "merged", "delivered"}
FinalB   == {"none", "delivered", "stopped"}

VARIABLES
  ready,     \* the latest published wave verified by Head Chef, 0 = none
  active,    \* the active wave of the plan; 3 = no wave left (SM/:134)
  aligned,   \* the last wave the Head Chef aligned (HC/:148)
  rv,        \* the last wave whose wave review started
  wv,        \* wave of each task in the committed plan, 0 = not in the plan
  ts,        \* GitHub state of each card: "todo" or "merged"
  deferred,  \* cards a triage deferred, recorded by the Head Chef (HC/:122)
  cutPend,   \* cards whose `⏹️ Cut` is sent and not yet received
  bs,        \* batch slot state in watch.toml and Cook phase; "checked": the
             \* demo check answered ready and the batch is not yet launched (HC/:15)
  deps,      \* dependencies stored in a batch slot at Align (only without RDemoFromPlan)
  qw,        \* the wave that holds the QA task q (SM/:174)
  verdict,   \* verdict of q: "none" or one of Verdicts (SM/:178, never changes)
  rq,        \* re-QA task r: "none", "todo" (in the plan) or "pass" (SM/:176)
  qs,        \* qa-<q> slot registered in each wave: "none", "queued", "run", "done",
             \* "stopped". With ROneQaSlot, at most one wave holds a slot
  qAgents,   \* QA agents acting for each slot
  qPend,     \* QA launched, taskId not yet written in the slot
  qLost,     \* the Head Chef lost the write of a QA launch
  findings,  \* findings and discoveries waiting for planning (HC/:3 with RKeepFindings)
  lost,      \* findings lost by a registry rebuild
  plan,        \* running plan operations of each kind
  planPend,    \* plan operation whose registry entry is not yet confirmed
  planLost,    \* Head Chef lost the registry write for a plan operation
  planIn,      \* findings handed to the running plan operation
  epic,      \* "open" or "closed"
  reopened,  \* the epic opened again after it closed (SM/:216)
  trim,      \* trimmed demo batch: "none", "asked", "run", "done", "stopped"
  stopped,   \* Pascal said Stop
  closed,    \* the Head Chef sent its final report
  crashes, fails, downs, linkUp, discovered, qaFound,
  early,     \* a demo batch started before every task of its wave merged
  badCode,   \* something that needs merged code started without it
  badReview, \* a wave review started before its wave was final
  badStop    \* something started after Stop

vars == <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps, qw,
          verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan, planPend,
          planLost, planIn, epic, reopened, trim, stopped, closed, crashes, fails,
          downs, linkUp, discovered, qaFound, early, badCode, badReview,
          badStop>>

PlanRunning == plan["handoff"] + plan["review"] + plan["triage"]
Delivered(x) == \E v \in W : bs[<<x, v>>] = "delivered"
OtherFinal(w) == \A t \in Tasks \ {"d"} : bs[<<t, w>>] \in FinalB
AllFinal(w) == OtherFinal(w) /\ bs[<<"d", w>>] \in FinalB
\* "no QA item of that wave runs" (HC/:117): a queued slot does not run. The
\* QA item of wave w is q when the plan holds q in w, whatever slot runs it.
QaRuns(w) == qw = w /\ \E s \in W : qs[s] = "run" \/ qAgents[s] > 0
\* A passing verdict for the QA gate of b: q's own, or its re-QA task's
GatePass == verdict \in Verdicts \ {"fail"} \/ rq = "pass"
\* The blockers of the demo task in the committed plan: every task of its
\* wave (SM/:225 D2, refused by `plan_graph.py` when one is missing)
PlanBlockers(w) == {x \in Impl : wv[x] = w}
\* What the launch check of a batch reads. With RDemoFromPlan, the demo batch
\* asks `plan_graph.py --ready`, which answers from the issue states: a
\* blocker is finished when its issue closed as completed, i.e. it merged.
\* Without it, the Head Chef reads the dependencies it stored at Align.
Blockers(k) == IF RDemoFromPlan /\ k[1] = "d" THEN PlanBlockers(k[2]) ELSE deps[k]
DepsDone(k) == IF RDemoFromPlan /\ k[1] = "d"
               THEN \A x \in PlanBlockers(k[2]) : ts[x] = "merged"
               ELSE \A x \in deps[k] : Delivered(x)
\* "launch no further batch or plan operation" after Stop (HC/:182)
CanLaunch == ~closed /\ (RStopNoLaunch => ~stopped)
\* "Run one plan operation at a time for each repository" (HC/:112).
\* HC/:15 a checked demo batch launches before the Head Chef starts a plan operation.
CanStartPlan == CanLaunch /\ (ROnePlan => PlanRunning = 0)
              /\ \A k \in Keys : bs[k] # "checked"
\* "Each batch of the active wave is final ... and no QA item of that wave runs" (HC/:117)
ReviewDue == active <= 2 /\ aligned = active /\ rv < active
             /\ AllFinal(active) /\ ~QaRuns(active)
\* A QA slot that the Head Chef may still register (HC/:68, HC/:123). With
\* ROneQaSlot, the slot is keyed by the QA task: a carried QA task keeps the
\* slot it has, and the next Align registers none.
QaOpen(s) == qw = s /\ aligned >= s /\ qs[s] = "none"
             /\ (ROneQaSlot => \A v \in W : qs[v] = "none")
             /\ (RDeferNoQa => "a" \notin deferred)
\* The QA registration the Head Chef makes when the tested card merged
RegAll == [s \in W |-> IF QaOpen(s) /\ CanLaunch THEN "queued" ELSE qs[s]]

Init ==
  /\ ready = 0 /\ active = 1 /\ aligned = 0 /\ rv = 0
  /\ wv = [t \in Tasks |-> IF t \in {"a", "b", "d"} THEN 1
                           ELSE IF t = "e" /\ WithE THEN 2 ELSE 0]
  /\ ts = [t \in Tasks |-> "todo"]
  /\ deferred = {} /\ cutPend = {}
  /\ bs = [k \in Keys |-> "none"]
  /\ deps = [k \in Keys |-> {}]
  /\ qw = 1 /\ verdict = "none" /\ rq = "none"
  /\ qs = [s \in W |-> "none"] /\ qAgents = [s \in W |-> 0]
  /\ qPend = [s \in W |-> FALSE] /\ qLost = [s \in W |-> FALSE]
  /\ findings = 0 /\ lost = 0
  /\ plan = [k \in Kinds |-> 0] /\ planPend = "none" /\ planLost = FALSE /\ planIn = 0
  /\ epic = "open" /\ reopened = FALSE /\ trim = "none"
  /\ stopped = FALSE /\ closed = FALSE
  /\ crashes = 0 /\ fails = 0 /\ downs = 0 /\ linkUp = TRUE
  /\ discovered = FALSE /\ qaFound = FALSE
  /\ early = FALSE /\ badCode = FALSE /\ badReview = FALSE /\ badStop = FALSE

(***************************************************************************)
(* plan operations at the Head Chef                                    *)
(***************************************************************************)

\* Reserve the plan operation before recording it in the registry.
StartPlan(kind) ==
  /\ plan' = [plan EXCEPT ![kind] = @ + 1]
  /\ planPend' = kind
  /\ badStop' = (badStop \/ stopped)

\* Align requires a verified, published plan.
\* HC/:116 hand-off: "Align needs a wave that agents can start"
StartHandoff ==
  /\ ready = 0 /\ aligned = 0 /\ plan["handoff"] = 0 /\ CanStartPlan
  /\ StartPlan("handoff")
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, planLost,
                 planIn, epic, reopened, trim, stopped, closed, crashes, fails,
                 downs, linkUp, discovered, qaFound, early, badCode, badReview>>

\* Confirm the plan operation in the registry.
WritePlan ==
  /\ planPend # "none" /\ ~planLost
  /\ planPend' = "none"
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* Environment: Head Chef loses its turn after starting plan work but before recording it.
LosePlanWrite ==
  /\ Crash /\ crashes = 0 /\ planPend # "none" /\ ~planLost
  /\ planLost' = TRUE /\ crashes' = 1
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planPend, planIn, epic, reopened, trim, stopped, closed, fails,
                 downs, linkUp, discovered, qaFound, early, badCode, badReview,
                 badStop>>

\* Reconcile an interrupted plan change before retrying.
RetryPlan ==
  /\ planLost /\ ~closed
  /\ plan' = IF RRetryCheck \/ stopped THEN plan
           ELSE [plan EXCEPT ![planPend] = @ + 1]
  /\ planLost' = FALSE /\ planPend' = "none"
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, planIn,
                 epic, reopened, trim, stopped, closed, crashes, fails, downs,
                 linkUp, discovered, qaFound, early, badCode, badReview, badStop>>

\* Head Chef records the published revision after verifying readiness.
PlanHandoffDone ==
  /\ plan["handoff"] > 0 /\ ~stopped
  /\ plan' = [plan EXCEPT !["handoff"] = @ - 1]
  /\ ready' = IF ready < 1 THEN 1 ELSE ready
  /\ UNCHANGED <<active, aligned, rv, wv, ts, deferred, cutPend, bs, deps, qw,
                 verdict, rq, qs, qAgents, qPend, qLost, findings, lost, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* Stop the active plan change.
PlanStopped(kind) ==
  /\ stopped /\ plan[kind] > 0
  /\ plan' = [plan EXCEPT ![kind] = @ - 1]
  /\ planIn' = 0
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, planPend,
                 planLost, epic, reopened, trim, stopped, closed, crashes, fails,
                 downs, linkUp, discovered, qaFound, early, badCode, badReview,
                 badStop>>

\* HC/:118 triage: "A QA finding, a Cook's report or Pascal brings work that
\* the plan did not include". Q-W1 (b): while a wave review is due, the
\* work waits for that wave review's inputs instead.
TriagePolicy == RFindingJoinsReview => ~ReviewDue

StartTriage ==
  /\ findings > 0 /\ CanStartPlan /\ TriagePolicy
  /\ StartPlan("triage")
  /\ planIn' = findings /\ findings' = 0
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, lost, planLost, epic,
                 reopened, trim, stopped, closed, crashes, fails, downs, linkUp,
                 discovered, qaFound, early, badCode, badReview>>

\* The triage adds the fix task c to the active wave (SM/:149 T1, SM/:189 F2).
\* SM/:225 D2: the plan adds c to a todo demo task's blocked_by.
\* HC/:149 "Put each new task in a batch under Launch". Nothing updates a
\* stored copy of the demo's dependencies: with RDemoFromPlan there is none,
\* without it the queued WNN-DEMO slot goes stale (lead W-L1).
\* SM/:216 E5: a closed epic that gains a task opens again.
TriageAddsFix ==
  /\ wv["c"] = 0 /\ active <= 2
  /\ wv' = [wv EXCEPT !["c"] = active]
  /\ bs' = IF aligned >= active THEN [bs EXCEPT ![<<"c", active>>] = "queued"] ELSE bs
  /\ epic' = "open"
  /\ reopened' = (reopened \/ epic = "closed")
  /\ UNCHANGED <<deps, deferred, cutPend>>

\* HC/:120-124: the triage defers card x to the wave review
TriageDefers(x) ==
  /\ Defer /\ x \in {"a", "b"} /\ wv[x] = active /\ active <= 2
  /\ ts[x] = "todo" /\ x \notin deferred
  /\ bs[<<x, active>>] \in {"queued", "run"}
  /\ deferred' = deferred \cup {x}
  \* HC/:122 "Send the Cook of that card `⏹️ Cut <card>`"
  /\ cutPend' = IF RDeferCut /\ bs[<<x, active>>] = "run" THEN cutPend \cup {x} ELSE cutPend
  \* HC/:124 "Mark as stopped ... each queued batch that waits only on the card or on that QA item"
  /\ bs' = [k \in Keys |->
             IF k = <<x, active>> /\ bs[k] = "queued" THEN "stopped"
             ELSE IF RDeferStopWaiters /\ x = "a" /\ Gate /\ k = <<"b", active>>
                     /\ bs[k] = "queued" THEN "stopped"
             ELSE bs[k]]
  /\ UNCHANGED <<wv, deps, epic, reopened>>

PlanTriageDone ==
  /\ plan["triage"] > 0 /\ ~stopped
  /\ plan' = [plan EXCEPT !["triage"] = @ - 1]
  /\ planIn' = 0
  /\ \/ TriageAddsFix
     \/ \E x \in {"a", "b"} : TriageDefers(x)
     \/ (wv["c"] # 0 \/ active > 2) /\ UNCHANGED <<wv, bs, deps, epic, reopened, deferred, cutPend>>
  \* NA/nachos.md:138 "After `rejected`, Head Chef also adds the re-QA task".
  \* A rejection that came while this task ran still waits in findings. When
  \* any finding waits at its end, the next triage adds r; b stays queued
  /\ rq' = IF verdict = "fail" /\ rq = "none" /\ findings = 0 THEN "todo" ELSE rq
  /\ UNCHANGED <<ready, active, aligned, rv, ts, qw, verdict, qs, qAgents, qPend,
                 qLost, findings, lost, planPend, planLost, trim, stopped, closed,
                 crashes, fails, downs, linkUp, discovered, qaFound, early,
                 badCode, badReview, badStop>>

\* HC/:117 wave review. HC/:158 "Inputs: for a wave review, the outcome and
\* the PRs of each batch, and the verdict ... of each QA item". Q-W1 (b): the
\* pending findings join the inputs.
StartReview ==
  /\ active <= 2 /\ aligned = active /\ rv < active /\ CanStartPlan
  /\ RReviewGate => (AllFinal(active) /\ ~QaRuns(active))
  /\ StartPlan("review")
  /\ rv' = active
  /\ badReview' = (badReview \/ ~(AllFinal(active) /\ ~QaRuns(active)))
  /\ planIn' = IF RFindingJoinsReview THEN findings ELSE 0
  /\ findings' = IF RFindingJoinsReview THEN 0 ELSE findings
  /\ UNCHANGED <<ready, active, aligned, wv, ts, deferred, cutPend, bs, deps, qw,
                 verdict, rq, qs, qAgents, qPend, qLost, lost, planLost, epic,
                 reopened, trim, stopped, closed, crashes, fails, downs, linkUp,
                 discovered, qaFound, early, badCode>>

\* Head Chef requests a trimmed demo from a Cook.
PlanAskTrim ==
  /\ plan["review"] > 0 /\ active = 1 /\ trim = "none"
  /\ bs[<<"d", 1>>] = "stopped" /\ ~stopped
  /\ trim' = "asked"
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planPend, planLost, planIn, epic, reopened, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* HC/:139 "launch a new Cook batch for it ... blocked by no unfinished task"
LaunchTrim ==
  /\ trim = "asked" /\ RTrimRelaunch /\ CanLaunch
  /\ trim' = "run"
  /\ badStop' = (badStop \/ stopped)
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planPend, planLost, planIn, epic, reopened, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview>>

\* The trimmed demo Cook delivers, or stops after Stop (HC/:139)
TrimEnds ==
  /\ trim = "run"
  /\ trim' = IF stopped THEN "stopped" ELSE "done"
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planPend, planLost, planIn, epic, reopened, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* Head Chef completes the wave review. Plan-level
\* assumptions: unfinished tasks are carried (SM/:156 T8), a QA task without
\* verdict is carried (SM/:174 Q7), the demo is never carried (SM/:226 D3),
\* findings in the inputs get a fix task (SM/:189 F2), Epic Check handles closure separately.
\* The next wave becomes active
\* (SM/:134 W3), and with no work left the project is complete (SM/:139).
\* Head Chef waits for delivery or a stopped trimmed demo.
PlanReviewDone ==
  /\ plan["review"] > 0 /\ ~stopped
  /\ ~(active = 1 /\ bs[<<"d", 1>>] = "stopped"
       /\ trim \notin {"done", "stopped"})
  /\ LET w == active
         carried == {x \in Impl : wv[x] = w /\ ts[x] # "merged"}
         qCarry == qw = w /\ verdict = "none"
         fixIn == planIn > 0 /\ wv["c"] = 0
         wv2 == [x \in Tasks |-> IF w = 1 /\ x \in carried THEN 2
                                 ELSE IF w = 1 /\ x = "c" /\ fixIn THEN 2
                                 ELSE wv[x]]
         qw2 == IF w = 1 /\ qCarry THEN 2 ELSE qw
         more == w = 1 /\ ((\E x \in Tasks : wv2[x] = 2) \/ qw2 = 2)
     IN /\ wv' = wv2
        /\ qw' = qw2
        /\ active' = IF more THEN 2 ELSE 3
        /\ ready' = IF more THEN 2 ELSE ready
        /\ epic' = IF fixIn THEN "open" ELSE epic
        /\ reopened' = (reopened \/ (fixIn /\ epic = "closed"))
  /\ plan' = [plan EXCEPT !["review"] = @ - 1]
  /\ planIn' = 0
  /\ deferred' = {}
  \* NA/nachos.md:138 "After `rejected`, Head Chef also adds the re-QA task":
  \* a rejection that came while the review was due is in its Inputs (HC/:118)
  /\ rq' = IF verdict = "fail" /\ rq = "none" /\ planIn > 0 /\ findings = 0
           THEN "todo" ELSE rq
  /\ UNCHANGED <<aligned, rv, ts, cutPend, bs, deps, verdict, qs, qAgents, qPend,
                 qLost, findings, lost, planPend, planLost, trim, stopped,
                 closed, crashes, fails, downs, linkUp, discovered, qaFound,
                 early, badCode, badReview, badStop>>

(***************************************************************************)
(* Align and Launch of batches                                             *)
(***************************************************************************)

\* HC/:148 "After a hand-off or a wave review, do Align steps 2 to 5 on the
\* ready wave". HC/:8: the tasks of the wave are the cards; WNN-DEMO goes in
\* its own batch "with no stored dependencies". NA/nachos.md:130
\* "Head Chef launches only a verified ready wave".
Align(w) ==
  /\ aligned = w - 1 /\ CanLaunch
  /\ IF RReadyWave THEN ready >= w ELSE \E t \in Tasks : wv[t] = w
  /\ aligned' = w
  /\ bs' = [k \in Keys |-> IF k[2] = w /\ wv[k[1]] = w /\ ts[k[1]] # "merged"
                          THEN "queued" ELSE bs[k]]
  \* As written at 37fc2011, HC/:3 stores the dependencies of each batch and
  \* the demo batch "waits on every task of the wave" as Align sees it
  /\ deps' = [k \in Keys |-> IF ~RDemoFromPlan /\ k = <<"d", w>> /\ wv["d"] = w
                            THEN PlanBlockers(w) ELSE deps[k]]
  /\ UNCHANGED <<ready, active, rv, wv, ts, deferred, cutPend, qw, verdict, rq, qs,
                 qAgents, qPend, qLost, findings, lost, plan, planPend, planLost, planIn,
                 epic, reopened, trim, stopped, closed, crashes, fails, downs,
                 linkUp, discovered, qaFound, early, badCode, badReview, badStop>>

\* HC/:15 "Wait for dependencies to be delivered." "When the cards of a batch
\* wait on a QA item, wait until the QA item row of Decisions releases the
\* batch." HC/:80 "In a wave plan, they launch only on a passing verdict".
\* HC/:15 "Launch a `WNN-DEMO` batch only when
\* `plan_graph.py --ready` answers `ready` for its task": with RDemoFromPlan,
\* the demo batch launches from CheckDemo below. HC/:20 launch.
Launch(k) ==
  LET t == k[1] IN
  /\ bs[k] = IF RDemoFromPlan /\ t = "d" THEN "checked" ELSE "queued"
  /\ CanLaunch
  /\ (RDemoFromPlan /\ t = "d") \/ DepsDone(k)
  /\ (t = "b" /\ Gate) => (IF RQaPassGate THEN GatePass ELSE verdict # "none")
  /\ bs' = [bs EXCEPT ![k] = "run"]
  /\ early' = (early \/ (t = "d" /\ \E x \in Impl : wv[x] = k[2] /\ ts[x] # "merged"))
  /\ badCode' = (badCode \/ (\E x \in Blockers(k) : ts[x] # "merged")
                 \/ (t = "b" /\ Gate /\ ts["a"] # "merged"))
  /\ badStop' = (badStop \/ stopped)
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, deps, qw,
                 verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, badReview>>

\* HC/:15 "Run that check while no plan operation runs, and launch the
\* batch before you start one". The check and the launch are two steps: without RDemoNoPlanChange, a
\* triage that runs during the check can add a blocker before the launch.
CheckDemo(k) ==
  /\ RDemoFromPlan /\ k[1] = "d" /\ bs[k] = "queued" /\ CanLaunch
  /\ DepsDone(k)
  /\ RDemoNoPlanChange => PlanRunning = 0
  /\ bs' = [bs EXCEPT ![k] = "checked"]
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, deps, qw,
                 verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* HC/:8 and HC/:117 "mark any queued WNN-DEMO blocked only by unfinished
\* tasks stopped first"; HC/:124 the same after a deferral
DemoStop(w) ==
  /\ RDemoStop /\ bs[<<"d", w>>] = "queued" /\ OtherFinal(w)
  /\ ~DepsDone(<<"d", w>>)
  /\ bs' = [bs EXCEPT ![<<"d", w>>] = "stopped"]
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, deps, qw,
                 verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

(***************************************************************************)
(* Cooks (environment). The merge decision is one atomic step: it merges, *)
(* or the batch is cut or stopped.                                         *)
(***************************************************************************)

\* CC/:21 `Cards merged`, then HC/:68 "Check this on each `Cards merged`
\* notice; a batch still deploying or closing does not delay it". The Head
\* Chef's reaction to the notice is folded into the step. A merge already
\* running finishes even when a `⏹️ Cut` is in flight (NA/sop/cook-run.md:104).
CookMerge(k) ==
  /\ bs[k] = "run"
  /\ ts' = [ts EXCEPT ![k[1]] = "merged"]
  /\ bs' = [bs EXCEPT ![k] = "merged"]
  /\ qs' = IF RQaOnMerge /\ k[1] = "a" THEN RegAll ELSE qs
  /\ UNCHANGED <<ready, active, aligned, rv, wv, deferred, cutPend, deps, qw,
                 verdict, rq, qAgents, qPend, qLost, findings, lost, plan, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* E2 is independent of batch delivery. GatePass represents a published verdict.
\* This model abstracts Full, record PR evidence and finding rechecks as
\* prerequisites of delivery, publication and the completed fix respectively.
Eligible == GatePass
            /\ \A x \in Epic : wv[x] # 0 => ts[x] = "merged"
            /\ (qaFound => ts["c"] = "merged")

EpicCheck ==
  /\ ~closed /\ ~stopped /\ epic = "open"
  /\ \A x \in Epic : wv[x] # 0 => Delivered(x)
  /\ RVerifiedClosure => Eligible
  /\ epic' = "closed"
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planPend, planLost, planIn, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

CookDeliver(k) ==
  /\ bs[k] = "merged"
  /\ bs' = [bs EXCEPT ![k] = "delivered"]
  /\ UNCHANGED epic
  /\ qs' = IF ~RQaOnMerge /\ k[1] = "a" THEN RegAll ELSE qs
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, deps, qw,
                 verdict, rq, qAgents, qPend, qLost, findings, lost, plan, planPend,
                 planLost, planIn, reopened, trim, stopped, closed, crashes, fails,
                 downs, linkUp, discovered, qaFound, early, badCode, badReview,
                 badStop>>

\* NA/sop/cook-run.md:91 the Cook receives `⏹️ Cut <card>`; its one card is
\* cut, so the batch ends ⏹️
CookCut(k) ==
  /\ k[1] \in cutPend /\ bs[k] = "run"
  /\ bs' = [bs EXCEPT ![k] = "stopped"]
  /\ cutPend' = cutPend \ {k[1]}
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, deps, qw, verdict, rq,
                 qs, qAgents, qPend, qLost, findings, lost, plan, planPend, planLost,
                 planIn, epic, reopened, trim, stopped, closed, crashes, fails,
                 downs, linkUp, discovered, qaFound, early, badCode, badReview,
                 badStop>>

\* A late `⏹️ Cut` reaches a Cook that already left the card
CutLate(x) ==
  /\ x \in cutPend /\ \A v \in W : bs[<<x, v>>] # "run"
  /\ cutPend' = cutPend \ {x}
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, bs, deps, qw,
                 verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* NA/sop/cook-run.md:104 Stop; a merge already running finishes (merged
\* batches still deliver)
CookStop(k) ==
  /\ stopped /\ bs[k] = "run"
  /\ bs' = [bs EXCEPT ![k] = "stopped"]
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, deps, qw,
                 verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* Environment: a Cook reports work the plan did not include (HC/:81, HC/:118)
Discover ==
  /\ Findings /\ ~discovered /\ \E k \in Keys : bs[k] = "run"
  /\ discovered' = TRUE /\ findings' = findings + 1
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, lost, plan, planPend, planLost,
                 planIn, epic, reopened, trim, stopped, closed, crashes, fails,
                 downs, linkUp, qaFound, early, badCode, badReview, badStop>>

(***************************************************************************)
(* QA items                                                                *)
(***************************************************************************)

\* HC/:68 register qa-<q> once every card it tests is merged. Without
\* RQaOnMerge, the parent rule of 53a5feca: once every batch it tests is delivered.
CardsOk == IF RQaOnMerge THEN ts["a"] = "merged" ELSE Delivered("a")

Register(s) ==
  /\ QaOpen(s) /\ CanLaunch /\ CardsOk
  /\ qs' = [qs EXCEPT ![s] = "queued"]
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qAgents, qPend, qLost, findings, lost, plan, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* HC/:72 GUI QA needs the agent link `reachable`; HC/:75 delegate_task.
\* RQaRetryCheck: "Before a retry, check whether a launch already created the
\* QA agent", as for a Cook.
\* Without it, the retry after a lost taskId write starts a second agent.
LaunchQa(s) ==
  /\ qs[s] = "queued" /\ CanLaunch /\ (Flaky => linkUp)
  /\ qs' = [qs EXCEPT ![s] = "run"]
  /\ IF qLost[s] /\ RQaRetryCheck
       THEN UNCHANGED <<qAgents, qPend, rq>>
       ELSE /\ qAgents' = [qAgents EXCEPT ![s] = @ + 1]
            /\ qPend' = [qPend EXCEPT ![s] = TRUE]
  /\ qLost' = [qLost EXCEPT ![s] = FALSE]
  /\ badCode' = (badCode \/ ts["a"] # "merged")
  /\ badStop' = (badStop \/ stopped)
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, findings, lost, plan, planPend, planLost, planIn, epic,
                 reopened, trim, stopped, closed, crashes, fails, downs, linkUp,
                 discovered, qaFound, early, badReview>>

\* HC/:75 "Done when the slot holds its taskId"
WriteQa(s) ==
  /\ qPend[s]
  /\ qPend' = [qPend EXCEPT ![s] = FALSE]
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qLost, findings, lost, plan, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

\* Environment: the Head Chef turn ends between delegate_task and the taskId
\* write; the next turn sees a slot that is not launched
LoseQaWrite(s) ==
  /\ Crash /\ crashes = 0 /\ qPend[s]
  /\ qs' = [qs EXCEPT ![s] = "queued"]
  /\ qLost' = [qLost EXCEPT ![s] = TRUE]
  /\ qPend' = [qPend EXCEPT ![s] = FALSE]
  /\ crashes' = 1
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qAgents, findings, lost, plan, planPend, planLost, planIn,
                 epic, reopened, trim, stopped, closed, fails, downs, linkUp,
                 discovered, qaFound, early, badCode, badReview, badStop>>

\* The Head Chef records a QA report as `🧪 QA done`. A verdict never changes
\* (SM/:178). A `rejected` verdict has a finding (SM/:53 S12). In a wave plan,
\* each finding goes to triage (HC/:81).
QaAccept(s) ==
  /\ qAgents[s] > 0
  /\ qAgents' = [qAgents EXCEPT ![s] = @ - 1]
  /\ qPend' = [qPend EXCEPT ![s] = FALSE]
  /\ qs' = IF stopped THEN qs ELSE [qs EXCEPT ![s] = "done"]
  /\ \E v \in (IF verdict = "none" THEN Verdicts ELSE {verdict}) :
       /\ verdict' = v
       /\ \E f \in (IF Findings /\ ~qaFound THEN {v = "fail", TRUE} ELSE {FALSE}) :
            /\ qaFound' = (qaFound \/ f)
            /\ findings' = IF f THEN findings + 1 ELSE findings
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, qLost, lost, plan, planPend, planLost, planIn, epic, reopened, trim,
                 stopped, closed, crashes, fails, downs, linkUp, discovered,
                 early, badCode, badReview, badStop, rq>>

\* A QA agent sends `🧪 QA done` (NA/sop/qa.md), unless T3 refuses that send
QaDone(s) == ~Refused /\ QaAccept(s)

\* T3 refuses the QA agent's `🧪 QA done`, e.g. from a QA machine whose T3
\* does not know the Head Chef's machine, so the report is the final message
\* of its task (NA/sop/qa.md:24). RQaFinalReport: the Head Chef takes that
\* result as `🧪 QA done` (HC/:75). Without it, the result reads as a stop
\* without `🧪 QA done`, and a fresh agent runs the QA again.
QaReportOnly(s) ==
  /\ Refused /\ qAgents[s] > 0 /\ qs[s] = "run" /\ ~stopped
  /\ IF RQaFinalReport
       THEN QaAccept(s)
       ELSE /\ fails = 0
            /\ qAgents' = [qAgents EXCEPT ![s] = @ - 1]
            /\ qPend' = [qPend EXCEPT ![s] = FALSE]
            /\ qs' = [qs EXCEPT ![s] = "queued"]
            /\ fails' = 1
            /\ verdict' \in (IF verdict = "none" THEN Verdicts ELSE {verdict})
            /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs,
                           deps, qw, rq, qLost, findings, lost, plan, planPend, planLost,
                           planIn, epic, reopened, trim, stopped, closed, crashes,
                           downs, linkUp, discovered, qaFound, early, badCode,
                           badReview, badStop>>

\* HC/:75 "If QA fails or stops without `🧪 QA done`, and no Stop
\* came, start a fresh one once"
QaFail(s) ==
  /\ fails = 0 /\ qAgents[s] > 0 /\ qs[s] = "run" /\ ~stopped
  /\ qAgents' = [qAgents EXCEPT ![s] = @ - 1]
  /\ qPend' = [qPend EXCEPT ![s] = FALSE]
  /\ qs' = [qs EXCEPT ![s] = "queued"]
  /\ fails' = 1
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qLost, findings, lost, plan, planPend, planLost, planIn,
                 epic, reopened, trim, stopped, closed, crashes, downs, linkUp,
                 discovered, qaFound, early, badCode, badReview, badStop>>

\* Environment: the attempt looks failed (a timeout, a failed task status)
\* while the agent keeps acting. RQaConfirmStop: the Head Chef confirms that
\* an agent stopped acting before it starts a fresh one, so it sees that this
\* one still acts. Without it, only the second failure asks (lead W-L5).
QaFalseFail(s) ==
  /\ FalseFail /\ ~RQaConfirmStop
  /\ fails = 0 /\ qAgents[s] > 0 /\ qs[s] = "run" /\ ~stopped
  /\ qs' = [qs EXCEPT ![s] = "queued"]
  /\ fails' = 1
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qAgents, qPend, qLost, findings, lost, plan, planPend,
                 planLost, planIn, epic, reopened, trim, stopped, closed, crashes,
                 downs, linkUp, discovered, qaFound, early, badCode, badReview,
                 badStop>>

\* NA/nachos.md:138: the re-QA task r verifies the fix task c (SM/:176),
\* and batch b waits on it. Its slot follows the
\* same steps as q's and is not modeled again: it passes once c merged.
ReQaDone ==
  /\ rq = "todo" /\ ts["c"] = "merged" /\ CanLaunch
  /\ rq' = "pass"
  /\ badStop' = (badStop \/ stopped)
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planPend, planLost, planIn, epic, reopened, trim, stopped, closed,
                 crashes, fails, downs, linkUp, discovered, qaFound, early,
                 badCode, badReview>>

LinkDown ==
  /\ Flaky /\ downs = 0 /\ linkUp
  /\ linkUp' = FALSE /\ downs' = 1
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planPend, planLost, planIn, epic, reopened, trim, stopped, closed,
                 crashes, fails, discovered, qaFound, early, badCode, badReview,
                 badStop>>

\* Pascal restores the agent link (HC/:72)
LinkUp ==
  /\ ~linkUp
  /\ linkUp' = TRUE
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planPend, planLost, planIn, epic, reopened, trim, stopped, closed,
                 crashes, fails, downs, discovered, qaFound, early, badCode,
                 badReview, badStop>>

(***************************************************************************)
(* Head Chef rebuild, Stop and Close                                       *)
(***************************************************************************)

\* HC/:46 "Rebuild a missing or unreadable `watch.toml` from your thread
\* history. Include all registered slots". RKeepFindings: watch.toml holds
\* the pending findings (HC/:3) and the rebuild restores them. Without it, a
\* pending triage has no slot or field and is lost (lead W-L3).
Rebuild ==
  /\ Crash /\ crashes = 0 /\ findings > 0
  /\ findings' = IF RKeepFindings THEN findings ELSE 0
  /\ lost' = lost + (findings - findings')
  /\ crashes' = 1
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, plan, planPend, planLost, planIn,
                 epic, reopened, trim, stopped, closed, fails, downs, linkUp,
                 discovered, qaFound, early, badCode, badReview, badStop>>

\* HC/:182 On Pascal's Stop: "Cancel each active QA agent with task_cancel.
\* Mark unlaunched batches, queued QA items and queued QA fixes stopped"
Stop ==
  /\ StopEv /\ ~stopped /\ ~closed
  /\ stopped' = TRUE
  /\ bs' = IF RStopMarks THEN [k \in Keys |-> IF bs[k] \in {"queued", "checked"} THEN "stopped" ELSE bs[k]]
           ELSE bs
  /\ qs' = [s \in W |-> IF qs[s] = "run" \/ (RStopMarks /\ qs[s] = "queued")
                        THEN "stopped" ELSE qs[s]]
  /\ qAgents' = [s \in W |-> 0]
  /\ qPend' = [s \in W |-> FALSE]
  /\ trim' = IF trim = "asked" THEN "stopped" ELSE trim
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, deps, qw,
                 verdict, rq, qLost, findings, lost, plan, planPend, planLost, planIn, epic,
                 reopened, closed, crashes, fails, downs, linkUp, discovered,
                 qaFound, early, badCode, badReview, badStop>>

\* HC/:186 Close "once each launched Cook is final and
\* settled, every queued batch ran, was cut or stopped, and every QA item and
\* QA fix reported or was stopped".
Quiet ==
  /\ PlanRunning = 0 /\ ~planLost /\ planPend = "none"
  /\ \A k \in Keys : bs[k] \in FinalB
  /\ \A s \in W : qAgents[s] = 0 /\ ~qPend[s] /\ qs[s] \in {"none", "done", "stopped"}
  \* Without Stop, a QA item whose card is delivered is registered, so it
  \* reported or stopped. After Stop, an unregistered QA item never starts
  /\ (~stopped /\ (\E s \in W : qw = s /\ aligned >= s) /\ Delivered("a"))
       => \E s \in W : qs[s] # "none"
  /\ trim \notin {"asked", "run"} /\ cutPend = {}

Close ==
  /\ ~closed /\ Quiet /\ (stopped \/ findings = 0)
  /\ \/ stopped
     \/ active = 3
  /\ ~stopped /\ Eligible /\ (\A x \in Epic : wv[x] # 0 => Delivered(x)) => epic = "closed"
  /\ closed' = TRUE
  /\ UNCHANGED <<ready, active, aligned, rv, wv, ts, deferred, cutPend, bs, deps,
                 qw, verdict, rq, qs, qAgents, qPend, qLost, findings, lost, plan,
                 planPend, planLost, planIn, epic, reopened, trim, stopped, crashes,
                 fails, downs, linkUp, discovered, qaFound, early, badCode,
                 badReview, badStop>>

Done == closed /\ UNCHANGED vars

Next ==
  \/ StartHandoff \/ WritePlan \/ LosePlanWrite \/ RetryPlan \/ PlanHandoffDone
  \/ \E x \in Kinds : PlanStopped(x)
  \/ StartTriage \/ PlanTriageDone \/ StartReview \/ PlanAskTrim \/ LaunchTrim
  \/ TrimEnds \/ PlanReviewDone \/ EpicCheck
  \/ \E w \in W : Align(w) \/ DemoStop(w)
  \/ \E k \in Keys : CheckDemo(k) \/ Launch(k) \/ CookMerge(k) \/ CookDeliver(k) \/ CookCut(k) \/ CookStop(k)
  \/ \E x \in Tasks : CutLate(x)
  \/ Discover
  \/ \E s \in W : Register(s) \/ LaunchQa(s) \/ WriteQa(s)
                  \/ LoseQaWrite(s) \/ QaDone(s) \/ QaFail(s) \/ QaFalseFail(s)
                  \/ QaReportOnly(s)
  \/ ReQaDone \/ LinkDown \/ LinkUp \/ Rebuild \/ Stop \/ Close \/ Done

\* Every actor keeps acting: weak fairness on each step that is not an
\* environment choice. No fairness on Discover, LinkDown, the lost writes,
\* Rebuild, QaFail, QaFalseFail and Stop.
Fairness ==
  /\ WF_vars(StartHandoff) /\ WF_vars(WritePlan) /\ WF_vars(RetryPlan)
  /\ WF_vars(PlanHandoffDone) /\ \A x \in Kinds : WF_vars(PlanStopped(x))
  /\ WF_vars(StartTriage) /\ WF_vars(PlanTriageDone) /\ WF_vars(StartReview)
  /\ WF_vars(PlanAskTrim) /\ WF_vars(LaunchTrim) /\ WF_vars(TrimEnds)
  /\ WF_vars(PlanReviewDone) /\ WF_vars(EpicCheck)
  /\ \A w \in W : WF_vars(Align(w)) /\ WF_vars(DemoStop(w))
  /\ \A k \in Keys : /\ WF_vars(CheckDemo(k)) /\ WF_vars(Launch(k))
                     /\ WF_vars(CookMerge(k)) /\ WF_vars(CookDeliver(k))
                     /\ WF_vars(CookCut(k))
                     /\ WF_vars(CookStop(k))
  /\ \A x \in Tasks : WF_vars(CutLate(x))
  /\ \A s \in W : /\ WF_vars(Register(s))
                  /\ WF_vars(LaunchQa(s)) /\ WF_vars(WriteQa(s)) /\ WF_vars(QaDone(s))
                  /\ WF_vars(QaReportOnly(s))
  /\ WF_vars(ReQaDone) /\ WF_vars(LinkUp) /\ WF_vars(Close)

Spec == Init /\ [][Next]_vars /\ Fairness

(***************************************************************************)
(* Intended rules (report section "Intended rules")                        *)
(***************************************************************************)

\* Rule 1: no Cook starts a task of a wave before Head Chef verified readiness
StartsInReadyWave == \A k \in Keys : bs[k] \in Launched => ready >= k[2]
\* Rule 2: two plan operations never change one repository's plan at once
OnePlanAtATime == PlanRunning <= 1
\* Rule 3: the demo batch never starts before each task of its wave's committed plan merged
DemoAfterWave == ~early
\* Rule 4: one QA task has at most one QA agent at a time
OneQaAgent == qAgents[1] + qAgents[2] <= 1
\* Rule 5: a batch that waits on a QA item starts only after a passing verdict
\* of that QA item, or of its re-QA task after a rejection
GateNeedsPass == Gate => \A w \in W : bs[<<"b", w>>] \in Launched => GatePass
\* Rule 6: an epic of a wave plan is closed only under its closure rule
\* (SM/:201-206): each task done, each QA task with a passing verdict, each
\* finding closed. A finding of q closes only after its fix task c merged (SM/:190-192).
EpicClosesClean == epic = "closed" =>
                     /\ GatePass
                     /\ \A x \in Epic : wv[x] # 0 => ts[x] = "merged"
                     /\ (qaFound => ts["c"] = "merged")
\* Rule 7: nothing that needs merged code starts without it
NeedsMergedCode == ~badCode
\* Rule 8: a deferred card is cut from its Cook and nothing that tests it starts
DeferredStaysCut ==
  \A x \in deferred :
    /\ \A v \in W : bs[<<x, v>>] = "run" => x \in cutPend
    /\ x = "a" => \A s \in W : qs[s] # "run" /\ qAgents[s] = 0
\* Rule 10 (timing, as an invariant): while the batch that holds the tested
\* card is still deploying or closing after its merge, the QA item is registered
QaStartsOnMerge ==
  \A s \in W : ~(/\ QaOpen(s) /\ ~stopped /\ ~closed
                 /\ ts["a"] = "merged" /\ \E v \in W : bs[<<"a", v>>] = "merged")
\* #1254: a QA item whose agent gave a verdict never runs again
QaRunsOnce == \A s \in W : qs[s] = "queued" => verdict = "none"
\* Rule 11 (safety half): no finding is lost when the Head Chef rebuilds
NoFindingLost == lost = 0
\* Added rule A: a wave review starts only when every batch of its wave is
\* final and no QA agent of the wave still acts
ReviewSeesFinalWave == ~badReview
\* Added rule B: no task gets a second Cook while an earlier Cook's PR for it
\* is open, merged or in work
OneCookPerTask ==
  \A x \in Impl : Cardinality({v \in W : bs[<<x, v>>] \in Launched}) <= 1
\* Added rule C: after Pascal's Stop, nothing new starts (HC/:182)
NothingStartsAfterStop == ~badStop
\* Added rule D: once a plan operation took the finding of a rejected
\* verdict, a triage or a due wave review, the plan holds the re-QA task,
\* unless Stop came first (NA/nachos.md:138, HC/:118)
RejectionGetsReQa ==
  (verdict = "fail" /\ qaFound /\ findings = 0 /\ PlanRunning = 0 /\ ~stopped)
    => rq # "none"
\* Rule 9: each wave review starts once every batch of the wave is final,
\* whatever happened to the demo
ReviewStarts == <>(rv >= 1 \/ stopped)
\* Rule 11 (liveness half): every pending finding reaches planning
\* After Stop, no plan operation starts (HC/:182): a pending finding then
\* goes to the final report, and its finding issue stays on GitHub (HC/:83)
FindingsReachPlan == [](findings > 0 => <>(findings = 0 \/ stopped))
\* Rule 13: the run ends with the Head Chef's final report
Ends == <>closed

(***************************************************************************)
(* Reachability: TLC must violate each NotX in the scenario the runner names *)
(***************************************************************************)
NotBatchQueued    == ~(\E k \in Keys : bs[k] = "queued")
NotBatchRun       == ~(\E k \in Keys : bs[k] = "run")
NotBatchMerged    == ~(\E k \in Keys : bs[k] = "merged")
NotBatchDelivered == ~(\E k \in Keys : bs[k] = "delivered")
NotBatchStopped   == ~(\E k \in Keys \ {<<"d", 1>>} : bs[k] = "stopped")
NotDemoRun        == ~(bs[<<"d", 1>>] = "run")
NotDemoStopped    == ~(bs[<<"d", 1>>] = "stopped")
NotDemoChecked    == ~(bs[<<"d", 1>>] = "checked")
NotTrimAsked      == ~(trim = "asked")
NotTrimRun        == ~(trim = "run")
NotTrimDone       == ~(trim = "done")
NotQaQueued       == ~(qs[1] = "queued")
NotQaRun          == ~(qs[1] = "run")
NotQaDone         == ~(qs[1] = "done")
NotQaStopped      == ~(\E s \in W : qs[s] = "stopped")
NotQa2Run         == ~(qs[2] = "run")
NotHandoffRuns    == ~(plan["handoff"] > 0)
NotTriageRuns     == ~(plan["triage"] > 0)
NotReviewRuns     == ~(plan["review"] > 0)
NotPlanPending      == ~(planPend # "none")
NotPlanLost         == ~planLost
NotQaLost         == ~(\E s \in W : qLost[s])
NotDeferred       == deferred = {}
NotCutPending     == cutPend = {}
NotFindings       == findings = 0
NotEpicClosed     == epic = "open"
NotWave2Active    == ~(active = 2)
NotWave2Aligned   == ~(aligned = 2)
NotProjectDone    == ~(active = 3)
NotStopped        == ~stopped
NotClosed         == ~closed
NotLinkDown       == linkUp
NotReQaPass       == rq # "pass"
\* A deferred card merges before its Cut lands (lead W-L7)
NotDeferredMerged == ~(\E x \in deferred : ts[x] = "merged")
=============================================================================
