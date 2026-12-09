---------------------------- MODULE MergeDecision ----------------------------
(***************************************************************************)
(* The merge decision of one batch of the nachos route of brigade-mode,    *)
(* from the merge gate (cook-closing step 1) to `Batch delivered` or       *)
(* `Batch stopped`.                                                        *)
(*                                                                         *)
(* Actors: one Cook (it can crash once and restart), the Head Chef (HC),   *)
(* Pascal, and the environment: watch findings, merge failures, a commit   *)
(* that another Cook or somebody outside the run lands on trunk. Messages  *)
(* between the Cook and the HC wait in two queues, `toHc` and `toCk`: a    *)
(* message can stay queued and arrive late, it can arrive again            *)
(* (`Redeliver`), and with Reorder it can overtake an older one. A message *)
(* counts only when its receiver reads it (NA/nachos.md:89-91).            *)
(*                                                                         *)
(* Each constant that starts with R is one rule that the prose states.     *)
(* TRUE applies it. A mutation sets it FALSE, and an invariant or a        *)
(* property must then break. The mutations of RFreezeNumbers,              *)
(* RWithdrawAfterMerging, RStopVoidsAnnounced and RLandWholeStack are the  *)
(* route as it was written before they were added.                         *)
(*                                                                         *)
(* Paths: NA/ = authoring/andy/brigade-mode/playbooks/nachos/              *)
(*                                                                         *)
(* Not modeled: deploy classes (one deploy, which works); the release;     *)
(* QA items and `Cards merged`; a check that stays unconfirmed (only a     *)
(* review doubt goes to the HC); the trunk check before each later PR of a *)
(* plain stack; a watch finding while the stack lands; HC crash (the HC    *)
(* rebuilds `watch.toml` from its thread history, NA/sop/head-chef.md:46,  *)
(* so a crash adds only a repeated decision, which `Redeliver` covers).    *)
(***************************************************************************)
EXTENDS Integers, Sequences, FiniteSets

CONSTANTS
  NPR,                \* PRs in the stack
  Native,             \* TRUE: one `gh stack merge` lands the whole stack
  PascalSaidFullStop, \* Pascal said "full stop" in the invocation or at Align
  HardStop,           \* "none", "cards" (the batch's own cards hit it) or
                      \* "mergeOnly" (only the merge crosses it, e.g. a public deploy)
  KnownAtAlign,       \* TRUE: Align knew the hard stop and drafted an advance authorization
  PascalHere,         \* TRUE: Pascal answers during the run (weak fairness)
  CanStop,            \* TRUE: Pascal can say Stop once
  CanCut,             \* TRUE: Pascal can answer an ask with a cut
  InitDoubt,          \* TRUE: loop 2 can have ended without APPROVE before the gate
  MaxFinding,         \* watch findings that send the frozen Cook to Fix
  MaxRework,          \* `Rework` decisions of the HC
  MaxHold,            \* `Hold` decisions of the HC
  MaxDup,             \* messages delivered a second time
  MaxFail,            \* merge commands that fail
  MaxSubj,            \* highest version of shipped behavior
  CanCrash,           \* TRUE: the Cook can crash between its deploy and its record of it
  TrunkMoves,         \* "never", "beforeMerge" (a trunk commit touches the
                      \* PR's files while the Cook waits) or "anytime"
  Reorder,            \* TRUE: a receiver can read a newer message before an older one
  LoseFinal           \* TRUE: the Cook's last run can end, e.g. on an app restart,
                      \* after its closing steps and before its final report

CONSTANTS
  RDefaultSend,          \* the default delivery mode is full-send (NA/nachos.md:24)
  RFullStopNoMerge,      \* under full-stop the batch ends ready, unmerged (NA/nachos.md:126, NA/sop/cook-closing.md:8)
  RDefer,                \* under full-stop a merge-only hard stop is deferred (NA/nachos.md:126, NA/sop/head-chef.md:56)
  RAdvance,              \* Align asks in advance for a hard stop the cards will hit (NA/nachos.md:177, NA/sop/head-chef.md:10)
  RAdvScope,             \* an advance authorization holds only while the diff stays in its scope (NA/nachos.md:170)
  RHardStopGate,         \* the Cook merges alone only when no hard stop is open (NA/sop/cook-closing.md:8)
  RHcWaitsPascal,        \* the HC sends `Merge` only once Pascal or an advance authorization clears the hard stop (NA/sop/head-chef.md:56)
  RDropNeedsPascal,      \* the HC relays `Drop` only after Pascal cuts (NA/nachos.md:104, NA/sop/head-chef.md:56)
  RWithdrawAsk,          \* on lost readiness the HC withdraws its Pascal ask (NA/sop/head-chef.md:59)
  RHeldAsks,             \* a held batch becomes an ask for Pascal (NA/nachos.md:80, NA/nachos.md:180)
  RReapprove,            \* Fix reruns the loops a behavior change needs (NA/sop/cook-run.md:87, NA/nachos.md:157)
  RRecheck,              \* new heads get their checks again (NA/sop/cook-run.md:86, NA/sop/cook-closing.md:11, NA/nachos.md:159)
  RTrunkCheck,           \* right before the merge command, fetch trunk and apply the trunk rule (NA/sop/cook-closing.md:12)
  RWithdrawOnFix,        \* Fix sends `Readiness withdrawn` if `Batch ready` was sent (NA/sop/cook-run.md:85)
  RWithdrawAfterMerging, \* ... and also if `Batch merging` was sent, a failed merge included (NA/sop/cook-run.md:85)
  RFreezeNumbers,        \* readiness messages and decisions carry the freeze number; each side acts only on the latest freeze (NA/nachos.md:268, NA/sop/cook-closing.md:8, NA/sop/head-chef.md:55)
  RFaultTwice,           \* a merge that fails twice is a fault for Pascal (NA/sop/cook-closing.md:24, NA/nachos.md:179)
  RCheckBeforeRetry,     \* before a retry, check whether the merge or deploy already ran (NA/nachos.md:243)
  RCountSlots,           \* the HC counts delivered batches, not messages (NA/nachos.md:85, NA/sop/head-chef.md:57)
  RStopClears,           \* on Stop the HC clears merge items and voids advance authorization (NA/sop/head-chef.md:182, NA/nachos.md:170)
  RStopCook,             \* on Stop the Cook closes its remaining work (NA/sop/cook-run.md:102-106, NA/nachos.md:102)
  RFinishRunning,        \* on Stop the Cook finishes a release already running (NA/sop/cook-run.md:104)
  RStopVoidsAnnounced,   \* Q-M1 (b): Stop before the first merge command means no merge (NA/sop/cook-run.md:104, NA/nachos.md:159)
  RLandWholeStack,       \* Q-M2 (a): Stop after the first PR landed lands the rest of the stack (NA/sop/cook-run.md:104, NA/nachos.md:159)
  RStopEndsLanding,      \* after Stop, a failed merge ends the landing: Closing, not Fix (NA/sop/cook-run.md:104)
  RReconcile             \* the HC records a closed Cook whose final report is lost (NA/sop/head-chef.md:49)

None == -1
Subj == 0..MaxSubj
\* Each Fix or rebase freezes the stack again under the next freeze number,
\* even on unchanged heads (NA/nachos.md:268): ck.head is that number
Freezes == 0..(MaxFinding + MaxRework + MaxFail + 1)
CookKinds == {"ready", "withdrawn", "merging", "merged", "fault", "delivered", "stopped"}
HcKinds == {"merge", "rework", "hold", "drop", "stop"}
\* A message: its kind, the freeze it speaks for and the shipped behavior
\* on that freeze's heads
Msg(k, h, s) == [k |-> k, h |-> h, s |-> s]
AllMsgs == {Msg(k, h, s) : k \in CookKinds \cup HcKinds, h \in Freezes, s \in Subj}
Range(q) == {q[i] : i \in DOMAIN q}
Drop1(q, i) == [j \in 1..(Len(q) - 1) |-> IF j < i THEN q[j] ELSE q[j + 1]]
\* FIFO reads the oldest message; Reorder reads any
Readable(q) == IF Reorder THEN DOMAIN q ELSE (IF q = <<>> THEN {} ELSE {1})

\* NA/nachos.md:24: full-send unless Pascal says "full stop"
Mode == IF PascalSaidFullStop THEN "stop" ELSE IF RDefaultSend THEN "send" ELSE "stop"
\* What the Cook does once merging is authorized (NA/sop/cook-closing.md:8)
MergesNow == Mode = "send" \/ ~RFullStopNoMerge

VARIABLES
  ck,   \* the Cook: its phase, heads, beliefs and messages sent
  w,    \* the world: GitHub, the trunk, the loops' real verdicts, budgets
  hc,   \* the Head Chef and Pascal
  toHc, \* messages from the Cook to the HC, oldest first
  toCk, \* messages from the HC to the Cook, oldest first
  sent, \* every message ever sent, for a second delivery
  bad   \* the safety rules that a step broke

vars == <<ck, w, hc, toHc, toCk, sent, bad>>

Init ==
  /\ \E ok \in (IF InitDoubt THEN {{}, {0}} ELSE {{0}}) :
       /\ ck = [ph |-> "gate",       \* gate served announced landing deploying fix fault closing done
                head |-> 0,          \* version of the frozen heads
                subj |-> 0,          \* version of shipped behavior on those heads
                ok |-> ok,           \* subjects the Cook believes approved
                tst |-> {0},         \* heads the Cook believes tested
                ready |-> FALSE,     \* `Batch ready` sent and not withdrawn
                merging |-> FALSE,   \* `Batch merging` sent and not withdrawn
                dec |-> None,        \* subject named by the `Merge` the Cook acted on
                trunkOk |-> FALSE,   \* the trunk check ran since the last step
                stop |-> FALSE,      \* the Cook read Stop
                stopAt |-> "none",   \* the Cook's phase when it read Stop
                stopFails |-> 0,     \* failed merge commands when the Cook read Stop
                readyFS |-> FALSE,   \* a ready full-stop batch
                recorded |-> FALSE,  \* the Cook recorded the deploy result
                crashed |-> FALSE,
                outcome |-> "none"]
       /\ w = [gh |-> 0,             \* PRs of the stack merged on GitHub
               deploys |-> 0,        \* deploy runs
               reviewed |-> ok,      \* subjects that the loops really approved
               tested |-> {0},       \* heads whose checks really ran
               settled |-> {},       \* subjects for which the HC sent `Merge`
               trunk |-> "clean",    \* "touched": a trunk commit since the base touches the PR's files
               otherDone |-> FALSE,
               fails |-> 0, findings |-> 0, reworks |-> 0, holds |-> 0, dups |-> 0,
               inScope |-> TRUE]     \* the diff stays within the advance authorization
  /\ hc = [phase |-> "cooking",      \* last Cook phase the HC read: cooking served merging merged final
           gen |-> None,             \* latest freeze number read
           gone |-> FALSE,           \* that freeze was withdrawn
           decided |-> TRUE,         \* the last `Batch ready` read has a decision
           ask |-> None,             \* subject of the open ask to Pascal
           askH |-> None,            \* heads of the open ask to Pascal
           held |-> FALSE, heldSubj |-> None, heldH |-> None,
           count |-> 0,              \* the HC's delivered count for this batch
           final |-> FALSE,          \* the HC recorded a final outcome
           stopSaid |-> FALSE, stopRelayed |-> FALSE,
           answered |-> FALSE,       \* Pascal's answer cleared the hard stop
           adv |-> RAdvance /\ KnownAtAlign /\ HardStop # "none",
           cut |-> FALSE,            \* Pascal cut the batch
           fault |-> FALSE]          \* the HC holds a merge fault for Pascal
  /\ toHc = <<>>
  /\ toCk = <<>>
  /\ sent = {}
  /\ bad = {}

\* A Cook step: `inq` is what remains of the Cook's queue, M what it sends
CkPost(inq, M) == /\ toCk' = inq
                  /\ toHc' = toHc \o M
                  /\ sent' = sent \cup Range(M)
\* A HC or Pascal step: `inq` is what remains of the HC's queue
HcPost(inq, M) == /\ toHc' = inq
                  /\ toCk' = toCk \o M
                  /\ sent' = sent \cup Range(M)
Quiet == UNCHANGED <<toHc, toCk, sent>>

----------------------------------------------------------------------------
\* Hard stops (NA/nachos.md:126, NA/nachos.md:163-170)

TrueDeferred == Mode = "stop" /\ HardStop = "mergeOnly"
\* NA/nachos.md:126: deferred, it "blocks neither readiness nor Merge"
RouteDeferred == RDefer /\ TrueDeferred
\* NA/nachos.md:170: an advance authorization clears it while the diff stays in scope
AdvCovers == hc.adv /\ (w.inScope \/ ~RAdvScope)
RouteHsOpen == HardStop # "none" /\ ~RouteDeferred /\ ~hc.answered /\ ~AdvCovers
\* The truth that S2 checks: the hard stop is cleared only in scope
HsOpenTruth == HardStop # "none" /\ ~TrueDeferred /\ ~hc.answered
                  /\ ~(hc.adv /\ w.inScope)

----------------------------------------------------------------------------
\* The Cook

\* NA/sop/cook-closing.md:8: every gate's purpose is met and no hard stop is open
GatePass == /\ ck.subj \in ck.ok
            /\ ck.head \in ck.tst
            /\ ~(RHardStopGate /\ RouteHsOpen)

\* NA/sop/cook-closing.md:7-8: freeze, check, apply the gates. Pass under
\* full-send: show the merging status and send `Batch merging`; under
\* full-stop: Closing. Otherwise: send `Batch ready` and wait
\* (NA/nachos.md:95). Both carry the freeze number (NA/nachos.md:268).
CookGate ==
  /\ ck.ph = "gate"
  /\ IF GatePass
     THEN IF MergesNow
          THEN /\ ck' = [ck EXCEPT !.ph = "announced", !.merging = TRUE, !.trunkOk = FALSE]
               /\ CkPost(toCk, <<Msg("merging", ck.head, ck.subj)>>)
          ELSE /\ ck' = [ck EXCEPT !.ph = "closing", !.readyFS = TRUE]
               /\ Quiet
     ELSE /\ ck' = [ck EXCEPT !.ph = "served", !.ready = TRUE]
          /\ CkPost(toCk, <<Msg("ready", ck.head, ck.subj)>>)
  /\ UNCHANGED <<w, hc, bad>>

\* NA/sop/cook-run.md:85: "If you sent Batch ready or Batch merging for the
\* current freeze, send Readiness withdrawn for it". A failed merge
\* enters Fix after `Batch merging` (NA/sop/cook-closing.md:24).
\* S9 breaks when the HC last heard a phase report and the Cook enters Fix
\* without telling it.
EnterFix(inq) ==
  LET tell == \/ RWithdrawOnFix /\ ck.ready
              \/ RWithdrawAfterMerging /\ ck.merging
      owed == ck.ready \/ ck.merging
  IN /\ ck' = [ck EXCEPT !.ph = "fix", !.ready = FALSE,
                 !.merging = ck.merging /\ ~tell, !.dec = None, !.trunkOk = FALSE]
     /\ CkPost(inq, IF tell THEN <<Msg("withdrawn", ck.head, ck.subj)>> ELSE <<>>)
     /\ bad' = IF owed /\ ~tell THEN bad \cup {"S9"} ELSE bad

\* NA/sop/cook-closing.md:27: "While frozen, a watch finding enters Fix"
Finding ==
  /\ ck.ph \in {"gate", "served", "announced"}
  /\ ~ck.stop
  /\ w.findings < MaxFinding
  /\ w' = [w EXCEPT !.findings = @ + 1]
  /\ EnterFix(toCk)
  /\ UNCHANGED hc

\* New heads after Fix or a rebase. A behavior change needs the loops again
\* (NA/nachos.md:157, NA/sop/cook-run.md:87); a restack with the same
\* tree keeps approval (NA/nachos.md:159); each new head needs its checks
\* (NA/nachos.md:159, NA/sop/cook-run.md:86, NA/sop/cook-closing.md:11).
Changes == IF ck.subj < MaxSubj THEN BOOLEAN ELSE {FALSE}
NewSubj(change) == IF change THEN ck.subj + 1 ELSE ck.subj
CkNew(change, approve) ==
  [ck EXCEPT !.ph = "gate", !.head = ck.head + 1, !.subj = NewSubj(change),
     !.ok = IF change /\ (approve \/ ~RReapprove) THEN @ \cup {NewSubj(change)} ELSE @,
     !.tst = @ \cup {ck.head + 1}, !.dec = None, !.trunkOk = FALSE]
WNew(change, approve) ==
  [w EXCEPT !.reviewed = IF change /\ approve /\ RReapprove THEN @ \cup {NewSubj(change)} ELSE @,
     !.tested = IF RRecheck THEN @ \cup {ck.head + 1} ELSE @]

\* NA/sop/cook-run.md:85-87: fix, rerun checks, rerun the loops, back to the gate
CookFixDone ==
  /\ ck.ph = "fix"
  /\ \E change \in Changes, approve \in BOOLEAN,
        scope \in (IF KnownAtAlign /\ HardStop # "none" THEN {w.inScope, FALSE} ELSE {w.inScope}) :
       /\ ck' = CkNew(change, approve)
       /\ w' = [WNew(change, approve) EXCEPT !.inScope = IF change THEN scope ELSE @]
  /\ UNCHANGED <<hc, bad>>
  /\ Quiet

\* NA/sop/cook-closing.md:12: "Right before the merge command ... fetch trunk
\* and apply the trunk rule. After a rebase, send Readiness withdrawn for the
\* announced freeze and return to step 2 with the new heads"
CookTrunkCheck ==
  /\ ck.ph = "announced"
  /\ RTrunkCheck
  /\ ~ck.trunkOk
  /\ IF w.trunk = "touched"
     THEN \E change \in Changes, approve \in BOOLEAN :
            /\ ck' = [CkNew(change, approve) EXCEPT !.ready = FALSE,
                        !.merging = ~RWithdrawAfterMerging]
            /\ w' = [WNew(change, approve) EXCEPT !.trunk = "clean"]
            /\ CkPost(toCk, IF RWithdrawAfterMerging
                            THEN <<Msg("withdrawn", ck.head, ck.subj)>> ELSE <<>>)
            /\ bad' = IF RWithdrawAfterMerging THEN bad ELSE bad \cup {"S9"}
     ELSE /\ ck' = [ck EXCEPT !.trunkOk = TRUE]
          /\ UNCHANGED <<w, bad>>
          /\ Quiet
  /\ UNCHANGED hc

\* NA/sop/cook-closing.md:13: the merge command. A native stack lands at once;
\* a plain stack lands bottom to top, one command for each PR. Each step that
\* breaks a safety rule adds it to `bad`.
CookStartLand ==
  /\ ck.ph = "announced"
  /\ RTrunkCheck => ck.trunkOk
  /\ LET g2 == IF Native THEN NPR ELSE w.gh + 1
         errs == (IF HsOpenTruth THEN {"S2"} ELSE {})
                 \cup (IF ~(ck.head \in w.tested
                            /\ (ck.subj \in w.reviewed \/ ck.subj \in w.settled))
                       THEN {"S3"} ELSE {})
                 \cup (IF ck.stop /\ ck.stopAt \notin {"landing", "deploying"}
                       THEN {"S5"} ELSE {})
                 \cup (IF w.trunk = "touched" THEN {"S8"} ELSE {})
     IN /\ w' = [w EXCEPT !.gh = g2]
        /\ ck' = [ck EXCEPT !.ph = IF g2 = NPR THEN "deploying" ELSE "landing",
                    !.trunkOk = FALSE]
        /\ bad' = bad \cup errs
  /\ UNCHANGED hc
  /\ Quiet

\* NA/sop/cook-closing.md:24: a failed merge goes to Fix with the landed PRs
\* kept; the second failure is a fault for the HC and Pascal. After Stop, a
\* failed merge ends the landing: Closing (NA/sop/cook-run.md:104)
CookMergeFails ==
  /\ \/ ck.ph = "announced" /\ (RTrunkCheck => ck.trunkOk)
     \/ ck.ph = "landing"
  /\ w.fails < MaxFail
  /\ w' = [w EXCEPT !.fails = @ + 1]
  /\ IF ck.stop /\ RStopEndsLanding
     THEN /\ ck' = [ck EXCEPT !.ph = "closing", !.trunkOk = FALSE]
          /\ Quiet
          /\ UNCHANGED bad
     ELSE IF RFaultTwice /\ w.fails + 1 >= 2
     THEN /\ ck' = [ck EXCEPT !.ph = "fault", !.ready = FALSE, !.merging = FALSE,
                      !.trunkOk = FALSE]
          /\ CkPost(toCk, <<Msg("fault", ck.head, ck.subj)>>)
          /\ UNCHANGED bad
     ELSE EnterFix(toCk)
  /\ UNCHANGED hc

\* NA/sop/cook-closing.md:13: "a plain stack bottom to top ... merging it at
\* its frozen head"
CookLandNext ==
  /\ ck.ph = "landing"
  /\ w' = [w EXCEPT !.gh = @ + 1]
  /\ ck' = [ck EXCEPT !.ph = IF w.gh + 1 = NPR THEN "deploying" ELSE "landing"]
  /\ UNCHANGED <<hc, bad>>
  /\ Quiet

\* NA/sop/cook-closing.md:13: "run its required deploy once". After a crash,
\* the Cook runs it again unless it checks first (NA/nachos.md:243)
CookDeploy ==
  /\ ck.ph = "deploying"
  /\ \/ w.deploys = 0
     \/ ck.crashed /\ ~ck.recorded /\ ~RCheckBeforeRetry /\ w.deploys = 1
  /\ w' = [w EXCEPT !.deploys = @ + 1]
  /\ UNCHANGED <<ck, hc, bad>>
  /\ Quiet

CookCrash ==
  /\ CanCrash
  /\ ~ck.crashed
  /\ ck.ph = "deploying"
  /\ w.deploys >= 1
  /\ ~ck.recorded
  /\ ck' = [ck EXCEPT !.crashed = TRUE]
  /\ UNCHANGED <<w, hc, bad>>
  /\ Quiet

\* NA/sop/cook-closing.md:15, NA/sop/cook-closing.md:25: classify the deploy
\* from its output, then send `Batch merged`
CookRecord ==
  /\ ck.ph = "deploying"
  /\ w.deploys >= 1
  /\ ~ck.recorded
  /\ ~ck.crashed \/ RCheckBeforeRetry \/ w.deploys >= 2
  /\ ck' = [ck EXCEPT !.ph = "closing", !.recorded = TRUE]
  /\ CkPost(toCk, <<Msg("merged", ck.head, ck.subj)>>)
  /\ UNCHANGED <<w, hc, bad>>

\* NA/sop/cook-closing.md:36, NA/nachos.md:67: delivered for a merged and
\* released batch or a ready full-stop batch, else stopped
CookClose ==
  /\ ck.ph = "closing"
  /\ LET o == IF (w.gh = NPR /\ ck.recorded) \/ ck.readyFS THEN "delivered" ELSE "stopped"
     IN /\ ck' = [ck EXCEPT !.ph = "done", !.outcome = o]
        /\ CkPost(toCk, <<Msg(o, ck.head, ck.subj)>>)
  /\ UNCHANGED <<w, hc, bad>>

\* Environment: the last run of a Cook whose batch was delivered ends after
\* its closing steps and before it sends `Batch delivered`, so the report
\* never leaves
CookLoseFinal ==
  /\ LoseFinal
  /\ ck.ph = "closing"
  /\ (w.gh = NPR /\ ck.recorded) \/ ck.readyFS
  /\ ck' = [ck EXCEPT !.ph = "done", !.outcome = "delivered"]
  /\ UNCHANGED <<w, hc, bad>>
  /\ Quiet

\* NA/sop/head-chef.md:49: to reconcile a delivered Cook whose last run ended
\* without its final report, the HC checks its thread and GitHub, then records
\* and counts that `Batch delivered` as for a received report. Without
\* RReconcile, it waits for a report that never comes.
HcReconcile ==
  /\ RReconcile
  /\ ck.ph = "done"
  /\ ck.outcome = "delivered"
  /\ ~hc.final
  /\ \A i \in DOMAIN toHc : toHc[i].k \notin {"delivered", "stopped"}
  /\ hc' = [hc EXCEPT !.phase = "final", !.final = TRUE,
              !.count = 1]
  /\ UNCHANGED <<ck, w, bad>>
  /\ Quiet

\* NA/nachos.md:179: Pascal repairs the fault, the Cook fixes the cause
FaultResolved ==
  /\ PascalHere
  /\ ck.ph = "fault"
  /\ hc.fault
  /\ ck' = [ck EXCEPT !.ph = "fix"]
  /\ UNCHANGED <<w, hc, bad>>
  /\ Quiet

\* NA/sop/cook-closing.md:8: "On Merge, record decision and frozen heads in
\* Detail, then under full-send send Batch merging before step 3; under
\* full-stop go to Closing". Without RFreezeNumbers the Cook binds a `Merge` to
\* its own frozen heads, whatever ready it answered.
OnMerge(m, inq) ==
  /\ IF MergesNow
     THEN /\ ck' = [ck EXCEPT !.ph = "announced", !.dec = m.s, !.merging = TRUE,
                      !.trunkOk = FALSE]
          /\ CkPost(inq, <<Msg("merging", ck.head, ck.subj)>>)
     ELSE /\ ck' = [ck EXCEPT !.ph = "closing", !.dec = m.s, !.readyFS = TRUE]
          /\ CkPost(inq, <<>>)
  \* S4: a decision covers only the freeze it answers (NA/sop/cook-closing.md:8)
  /\ bad' = IF m.h # ck.head THEN bad \cup {"S4"} ELSE bad
  /\ UNCHANGED <<w, hc>>

\* NA/sop/cook-run.md:102-106 and NA/nachos.md:102: on Stop, finish a
\* running merge command or release and the rest of a stack whose first PR
\* landed, then Closing; an announced merge whose first command has not run
\* does not run (NA/sop/cook-run.md:104, NA/nachos.md:159). Without RStopVoidsAnnounced and RLandWholeStack, the
\* Cook may read an announced merge (Q-M1) or a plain stack in the middle
\* (Q-M2) either way.
StopOptions ==
  CASE ck.ph \in {"gate", "served", "fix", "fault"} ->
         IF RStopCook THEN {"halt"} ELSE {"go"}
    [] ck.ph = "announced" ->
         IF ~RStopCook THEN {"go"}
         ELSE IF RStopVoidsAnnounced THEN {"halt"} ELSE {"go", "halt"}
    [] ck.ph = "landing" ->
         IF ~RStopCook THEN {"go"}
         ELSE IF RLandWholeStack THEN {"go"} ELSE {"go", "halt"}
    [] ck.ph = "deploying" -> IF RFinishRunning THEN {"go"} ELSE {"halt"}
    [] OTHER -> {"go"}

OnStop(inq) ==
  /\ \E o \in StopOptions :
       /\ ck' = [ck EXCEPT !.stop = TRUE, !.stopAt = ck.ph, !.stopFails = w.fails,
                   !.ph = IF o = "halt" THEN "closing" ELSE @]
  /\ CkPost(inq, <<>>)
  /\ UNCHANGED <<w, hc, bad>>

\* NA/sop/cook-closing.md:8: "A decision for another freeze is stale"
ForMe(m) == RFreezeNumbers => m.h = ck.head

CookRecv(i) ==
  /\ i \in Readable(toCk)
  /\ LET m == toCk[i]
         inq == Drop1(toCk, i)
     IN CASE m.k = "merge" /\ ck.ph = "served" /\ ForMe(m) -> OnMerge(m, inq)
          \* NA/sop/cook-closing.md:8: "Rework -> Fix"
          [] m.k = "rework" /\ ck.ph = "served" /\ ForMe(m) ->
               EnterFix(inq) /\ UNCHANGED <<w, hc>>
          \* NA/sop/cook-closing.md:8: "Drop -> Closing"
          [] m.k = "drop" /\ ck.ph \in {"gate", "served", "fix", "fault", "announced"} ->
               /\ ck' = [ck EXCEPT !.ph = "closing"]
               /\ CkPost(inq, <<>>)
               /\ UNCHANGED <<w, hc, bad>>
          [] m.k = "stop" /\ ~ck.stop -> OnStop(inq)
          \* `Hold` keeps the batch ready (NA/sop/cook-closing.md:8); a stale
          \* or repeated message changes nothing
          [] OTHER -> /\ CkPost(inq, <<>>)
                      /\ UNCHANGED <<ck, w, hc, bad>>

----------------------------------------------------------------------------
\* The Head Chef and Pascal

HcChoices ==
  {"merge"} \cup (IF w.reworks < MaxRework THEN {"rework"} ELSE {})
            \cup (IF w.holds < MaxHold THEN {"hold"} ELSE {})
            \cup (IF ~RDropNeedsPascal THEN {"drop"} ELSE {})

\* NA/sop/head-chef.md:56: on `Batch ready`, decide each doubted gate and send
\* `Merge`, `Rework` or `Hold` for its freeze; for an open hard stop, ask
\* Pascal and wait. NA/sop/head-chef.md:182: after Stop, clear open merge items.
HcOnReady(m, inq) ==
  IF hc.stopRelayed /\ RStopClears
  THEN /\ hc' = [hc EXCEPT !.phase = "served", !.gen = m.h, !.gone = FALSE, !.decided = TRUE]
       /\ HcPost(inq, <<>>)
       /\ UNCHANGED <<ck, w, bad>>
  ELSE IF RHcWaitsPascal /\ RouteHsOpen
  THEN /\ hc' = [hc EXCEPT !.phase = "served", !.gen = m.h, !.gone = FALSE, !.decided = FALSE,
                   !.held = FALSE, !.ask = m.s, !.askH = m.h]
       /\ HcPost(inq, <<>>)
       /\ UNCHANGED <<ck, w, bad>>
  ELSE \E d \in HcChoices :
       CASE d = "merge" ->
              /\ hc' = [hc EXCEPT !.phase = "served", !.gen = m.h, !.gone = FALSE, !.decided = TRUE,
                          !.held = FALSE]
              /\ w' = [w EXCEPT !.settled = @ \cup {m.s}]
              /\ HcPost(inq, <<Msg("merge", m.h, m.s)>>)
              /\ bad' = IF hc.stopRelayed THEN bad \cup {"S5h"} ELSE bad
              /\ UNCHANGED ck
         [] d = "rework" ->
              /\ hc' = [hc EXCEPT !.phase = "served", !.gen = m.h, !.gone = FALSE, !.decided = TRUE,
                          !.held = FALSE]
              /\ w' = [w EXCEPT !.reworks = @ + 1]
              /\ HcPost(inq, <<Msg("rework", m.h, m.s)>>)
              /\ UNCHANGED <<ck, bad>>
         [] d = "hold" ->
              /\ hc' = [hc EXCEPT !.phase = "served", !.gen = m.h, !.gone = FALSE, !.decided = FALSE,
                          !.held = TRUE, !.heldSubj = m.s, !.heldH = m.h]
              /\ w' = [w EXCEPT !.holds = @ + 1]
              /\ HcPost(inq, <<Msg("hold", m.h, m.s)>>)
              /\ UNCHANGED <<ck, bad>>
         [] d = "drop" ->
              /\ hc' = [hc EXCEPT !.phase = "served", !.gen = m.h, !.gone = FALSE, !.decided = TRUE,
                          !.held = FALSE]
              /\ HcPost(inq, <<Msg("drop", m.h, m.s)>>)
              /\ bad' = IF hc.cut THEN bad ELSE bad \cup {"S7"}
              /\ UNCHANGED <<ck, w>>

\* NA/sop/head-chef.md:55: the HC keeps the latest freeze number of the Cook
\* and whether it was withdrawn. A report for an older freeze, or a ready or
\* merging report for a withdrawn one, is stale.
Stale(m) ==
  /\ RFreezeNumbers
  /\ m.k \in {"ready", "withdrawn", "merging"}
  /\ \/ m.h < hc.gen
     \/ m.h = hc.gen /\ hc.gone /\ m.k # "withdrawn"

HcRecv(i) ==
  /\ i \in Readable(toHc)
  /\ LET m == toHc[i]
         inq == Drop1(toHc, i)
     IN IF hc.final /\ m.k \notin {"delivered", "stopped"}
        THEN HcPost(inq, <<>>) /\ UNCHANGED <<ck, w, hc, bad>>
        ELSE IF Stale(m)
        THEN HcPost(inq, <<>>) /\ UNCHANGED <<ck, w, hc, bad>>
        ELSE CASE m.k = "ready" -> HcOnReady(m, inq)
               \* NA/nachos.md:100 and NA/sop/head-chef.md:59: record the
               \* return to Fix, withdraw a related Pascal ask
               [] m.k = "withdrawn" ->
                    /\ hc' = [hc EXCEPT !.phase = "cooking", !.gen = m.h, !.gone = TRUE,
                                !.decided = TRUE, !.held = FALSE,
                                !.ask = IF RWithdrawAsk THEN None ELSE @,
                                !.askH = IF RWithdrawAsk THEN None ELSE @]
                    /\ HcPost(inq, <<>>)
                    /\ UNCHANGED <<ck, w, bad>>
               \* NA/sop/head-chef.md:57: notices; NA/sop/watchdog.md:43 records
               \* the emoji the report implies
               [] m.k = "merging" ->
                    /\ hc' = [hc EXCEPT !.phase = "merging", !.gen = m.h, !.gone = FALSE]
                    /\ HcPost(inq, <<>>)
                    /\ UNCHANGED <<ck, w, bad>>
               [] m.k = "merged" ->
                    /\ hc' = [hc EXCEPT !.phase = "merged"]
                    /\ HcPost(inq, <<>>)
                    /\ UNCHANGED <<ck, w, bad>>
               \* NA/sop/cook-closing.md:24, NA/nachos.md:179: a fault for Pascal
               [] m.k = "fault" ->
                    /\ hc' = [hc EXCEPT !.fault = TRUE]
                    /\ HcPost(inq, <<>>)
                    /\ UNCHANGED <<ck, w, bad>>
               \* NA/sop/head-chef.md:57, NA/nachos.md:85: record the final
               \* outcome; only a delivered batch counts
               [] OTHER ->
                    /\ hc' = [hc EXCEPT !.phase = "final", !.final = TRUE,
                                !.count = IF RCountSlots
                                          THEN (IF m.k = "delivered" THEN 1 ELSE 0)
                                          ELSE @ + (IF m.k = "delivered" THEN 1 ELSE 0)]
                    /\ HcPost(inq, <<>>)
                    /\ UNCHANGED <<ck, w, bad>>

\* NA/nachos.md:80: a held batch adds an item once nothing else progresses
HcHeldAsks ==
  /\ hc.held
  /\ RHeldAsks
  /\ hc.ask = None
  /\ ~hc.stopRelayed
  /\ hc' = [hc EXCEPT !.held = FALSE, !.ask = hc.heldSubj, !.askH = hc.heldH]
  /\ UNCHANGED <<ck, w, bad>>
  /\ Quiet

\* NA/nachos.md:170, NA/nachos.md:186: Pascal's answer clears the hard
\* stop; a cut becomes `Drop` (NA/nachos.md:104)
PascalAnswer ==
  /\ PascalHere
  /\ hc.ask # None
  /\ ~hc.stopRelayed
  /\ \E a \in {"yes"} \cup (IF CanCut THEN {"cut"} ELSE {}) :
       IF a = "yes"
       THEN /\ hc' = [hc EXCEPT !.answered = TRUE, !.ask = None, !.askH = None,
                        !.decided = TRUE]
            /\ w' = [w EXCEPT !.settled = @ \cup {hc.ask}]
            /\ HcPost(toHc, <<Msg("merge", hc.askH, hc.ask)>>)
            /\ UNCHANGED <<ck, bad>>
       ELSE /\ hc' = [hc EXCEPT !.cut = TRUE, !.ask = None, !.askH = None,
                        !.decided = TRUE]
            /\ HcPost(toHc, <<Msg("drop", hc.askH, hc.ask)>>)
            /\ UNCHANGED <<ck, w, bad>>

PascalStop ==
  /\ CanStop
  /\ ~hc.stopSaid
  /\ hc' = [hc EXCEPT !.stopSaid = TRUE]
  /\ UNCHANGED <<ck, w, bad>>
  /\ Quiet

\* NA/sop/head-chef.md:182: clear open merge items, send Stop to the Cook.
\* NA/nachos.md:170: Stop voids an advance authorization.
HcStop ==
  /\ hc.stopSaid
  /\ ~hc.stopRelayed
  /\ hc' = [hc EXCEPT !.stopRelayed = TRUE,
              !.ask = IF RStopClears THEN None ELSE @,
              !.askH = IF RStopClears THEN None ELSE @,
              !.held = IF RStopClears THEN FALSE ELSE @,
              !.adv = IF RStopClears THEN FALSE ELSE @]
  /\ HcPost(toHc, <<Msg("stop", 0, 0)>>)
  /\ UNCHANGED <<ck, w, bad>>

----------------------------------------------------------------------------
\* The environment

\* Another Cook of the repository, whose real diff Align did not predict
\* (NA/nachos.md:132), or somebody outside the run (NA/nachos.md:238)
OtherMerges ==
  /\ TrunkMoves # "never"
  /\ ~w.otherDone
  /\ IF TrunkMoves = "beforeMerge"
     THEN ck.ph \in {"gate", "served", "fix"}
     ELSE ck.ph \in {"gate", "served", "fix", "announced"}
  /\ w' = [w EXCEPT !.trunk = "touched", !.otherDone = TRUE]
  /\ UNCHANGED <<ck, hc, bad>>
  /\ Quiet

\* A retry, a replacement or a HC rebuild delivers a message again
Redeliver(m) ==
  /\ m \in sent
  /\ w.dups < MaxDup
  /\ IF m.k \in CookKinds
     THEN /\ toHc' = Append(toHc, m) /\ UNCHANGED toCk
     ELSE /\ toCk' = Append(toCk, m) /\ UNCHANGED toHc
  /\ w' = [w EXCEPT !.dups = @ + 1]
  /\ UNCHANGED <<ck, hc, sent, bad>>

Done ==
  /\ ck.ph = "done"
  /\ hc.final
  /\ toHc = <<>>
  /\ toCk = <<>>
  /\ UNCHANGED vars

Next ==
  \/ CookGate \/ Finding \/ CookFixDone \/ CookTrunkCheck \/ CookStartLand
  \/ CookMergeFails \/ CookLandNext \/ CookDeploy \/ CookCrash
  \/ CookRecord \/ CookClose \/ CookLoseFinal \/ FaultResolved \/ HcReconcile
  \/ \E i \in DOMAIN toCk : CookRecv(i)
  \/ \E i \in DOMAIN toHc : HcRecv(i)
  \/ HcHeldAsks \/ PascalAnswer \/ PascalStop \/ HcStop
  \/ OtherMerges \/ \E m \in sent : Redeliver(m)
  \/ Done

\* Reading one given message, wherever it waits in its queue
CookReads(m) == \E i \in DOMAIN toCk : toCk[i] = m /\ CookRecv(i)
HcReads(m) == \E i \in DOMAIN toHc : toHc[i] = m /\ HcRecv(i)

\* The Cook and the HC keep working; each message is read in the end.
\* Pascal answers only when PascalHere. Findings, failures, crashes, Stop and
\* trunk moves may or may not happen.
Fair ==
  /\ WF_vars(CookGate) /\ WF_vars(CookFixDone) /\ WF_vars(CookTrunkCheck)
  /\ WF_vars(CookStartLand) /\ WF_vars(CookLandNext)
  /\ WF_vars(CookDeploy) /\ WF_vars(CookRecord) /\ WF_vars(CookClose)
  /\ \A m \in AllMsgs : WF_vars(CookReads(m)) /\ WF_vars(HcReads(m))
  /\ WF_vars(HcHeldAsks) /\ WF_vars(HcStop) /\ WF_vars(HcReconcile)
  /\ PascalHere => (WF_vars(PascalAnswer) /\ WF_vars(FaultResolved))

Spec == Init /\ [][Next]_vars /\ Fair

----------------------------------------------------------------------------
\* Safety

\* S1: a batch never merges under full-stop
NoMergeUnderFullStop == Mode = "stop" => w.gh = 0
\* S2: a batch never merges while a hard stop is open that Pascal has neither
\* answered nor authorized in advance within the diff's scope
NoMergeOpenHardStop == "S2" \notin bad
\* S3: what merges was reviewed (or its doubt settled by the HC) and tested
MergesWhatWasReviewed == "S3" \notin bad
\* S4: a HC `Merge` covers only the heads it saw
DecisionCoversItsHeads == "S4" \notin bad
\* S5: after the Cook reads Stop, no merge command starts unless one was
\* already running (NA/nachos.md:159 "Stop voids unused approval")
StopVoidsUnusedApproval == "S5" \notin bad
\* S5h: the HC sends no `Merge` after it read Stop
NoMergeDecisionAfterStop == "S5h" \notin bad
\* S6: no deploy runs twice
DeploysOnce == w.deploys <= 1
\* S7: only Pascal drops a batch
OnlyPascalDrops == "S7" \notin bad
\* S8: no merge command starts while a trunk commit since the base touches
\* the PR's files (NA/nachos.md:148)
MergesOnCheckedTrunk == "S8" \notin bad
\* S9 (added): the HC's record of the Cook's phase never stays on a phase
\* report while the Cook returned to Fix or rebased without telling it
FixIsReported == "S9" \notin bad
\* L12, its safety half: the HC counts a batch once
CountedOnce == hc.count <= 1
\* The final outcome matches GitHub and the deploy
OutcomeTellsTruth ==
  ck.ph = "done" =>
    ((ck.outcome = "delivered") <=> ((w.gh = NPR /\ w.deploys >= 1) \/ ck.readyFS))
\* Seed 3a7084ff: without Pascal's "full stop", a delivered batch has merged
FullSendUnlessAsked ==
  (ck.ph = "done" /\ ck.outcome = "delivered" /\ ~PascalSaidFullStop) => w.gh = NPR
\* Q-M2 (a): a Stop read while a plain stack lands lets the whole stack land,
\* unless a merge fails after that Stop (NA/sop/cook-run.md:104)
StackLandsWhole ==
  (ck.ph = "done" /\ ck.stopAt = "landing" /\ w.gh < NPR) => w.fails > ck.stopFails

\* Liveness

\* L9, L10, L12: the batch ends delivered or stopped, and the HC records it
BatchEnds == <>(ck.ph = "done" /\ hc.final)
\* L8: every `Batch ready` the HC reads gets a decision or an ask for Pascal
ReadyOpen == hc.phase = "served" /\ ~hc.decided /\ hc.ask = None
               /\ ~hc.stopRelayed /\ ~hc.final
ReadyGetsAnswer == [](ReadyOpen => <>~ReadyOpen)
\* L11: a merge that failed twice before Stop reaches Pascal as a fault; after
\* Stop, a failed merge ends the landing (NA/sop/cook-run.md:104)
FaultReachesPascal == []((w.fails >= 2 /\ ~ck.stop) => <>hc.fault)

\* Reachability: TLC must violate each of these in its scenario
ReachServed == ck.ph # "served"
ReachAnnounced == ck.ph # "announced"
ReachLanding == ck.ph # "landing"
ReachDeploying == ck.ph # "deploying"
ReachFix == ck.ph # "fix"
ReachFault == ck.ph # "fault"
ReachClosing == ck.ph # "closing"
ReachDelivered == ~(ck.ph = "done" /\ ck.outcome = "delivered")
ReachStopped == ~(ck.ph = "done" /\ ck.outcome = "stopped")
ReachHcServed == hc.phase # "served"
ReachHcMerging == hc.phase # "merging"
ReachHcMerged == hc.phase # "merged"
ReachHcFinal == hc.phase # "final"
ReachAsk == hc.ask = None
ReachHeld == ~hc.held
ReachHcFault == ~hc.fault
ReachStopRead == ~ck.stop
ReachRebased == ~(w.otherDone /\ w.trunk = "clean")
ReachCrashed == ~ck.crashed
ReachFullStopReady == ~ck.readyFS
=============================================================================
