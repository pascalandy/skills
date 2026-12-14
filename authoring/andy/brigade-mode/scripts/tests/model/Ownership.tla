------------------------------- MODULE Ownership -------------------------------
EXTENDS Naturals, Sequences, FiniteSets

\* One closing slot, Cook A and Epic Check B. The old row stays on disk.
\* old abstracts its replacement fields: current, pending with key K, or
\* replaced by B. rows counts appended successor rows, including duplicates.
\* Each watch command takes the lock and replaces the file in one step.
\* A crash loses the Head Chef's observation, never a completed file write.
\*
\* External assumptions: settlement really stops A, reports identify their
\* sender truthfully, and T3 creates one thread per request key. A timeout
\* leaves the original request in flight. Distinct keys can create distinct
\* threads even when both requests name the same successor role. B waits
\* for binding before reporting. No power loss, Stop order or second handoff.
\*
\* Historical paths below are relative to authoring/andy/brigade-mode at
\* e6bc6d0e802c7b744e854b9195258abf25c0d301. HC = playbooks/nachos/sop/head-chef.md.
\* HC:72-74,175-177 prescribe settlement, replacement and ignoring stale
\* reports. The historical replay changes just the guard of set.
CONSTANTS
  RSender,
  RStopped,
  RSameKey,
  RBindOnce,
  RFreshReceipt,
  RResume

VARIABLES old, rows, liveA, pc, calls, applied, timeout, crash, mail, receipt
vars == <<old, rows, liveA, pc, calls, applied, timeout, crash, mail, receipt>>
Actors == {"A", "B"}
Threads == {calls[i] : i \in applied}
Writable == IF old = "current" THEN "A" ELSE IF rows = 1 THEN "B" ELSE "-"

Init ==
  /\ old = "current" /\ rows = 0 /\ liveA = TRUE
  /\ pc = "check" /\ calls = <<>> /\ applied = {}
  /\ timeout = FALSE /\ crash = "none"
  /\ mail = [a \in Actors |-> 2]
  /\ receipt = [a \in Actors |-> "-"]

Settle ==
  /\ liveA /\ liveA' = FALSE
  /\ UNCHANGED <<old, rows, pc, calls, applied, timeout, crash, mail, receipt>>

\* handoff --owner A --attempt K. A pending row has no current writer.
Handoff ==
  /\ pc = "check" /\ old = "current" /\ (~RStopped \/ ~liveA)
  /\ old' = "K"
  /\ UNCHANGED <<rows, liveA, pc, calls, applied, timeout, crash, mail, receipt>>

\* Reconciliation can see no thread while an earlier call is in flight.
\* A retry consumes the same durable key. At most two requests can arrive.
Launch ==
  /\ pc = "check" /\ old = "K" /\ Threads = {} /\ Len(calls) < 2
  /\ calls' = Append(calls, IF RSameKey \/ calls = <<>> THEN old ELSE "fresh")
  /\ pc' = "waiting"
  /\ UNCHANGED <<old, rows, liveA, applied, timeout, crash, mail, receipt>>

Timeout ==
  /\ pc = "waiting" /\ Threads = {} /\ Len(calls) = 1
  /\ timeout' = TRUE /\ pc' = "check"
  /\ UNCHANGED <<old, rows, liveA, calls, applied, crash, mail, receipt>>

\* T3 can commit either request first, even during a crash or after bind.
Apply ==
  /\ \E i \in (DOMAIN calls) \ applied : applied' = applied \cup {i}
  /\ UNCHANGED <<old, rows, liveA, pc, calls, timeout, crash, mail, receipt>>

Reconcile ==
  /\ pc \in {"check", "waiting"} /\ old = "K" /\ old \in Threads
  /\ pc' = "found"
  /\ UNCHANGED <<old, rows, liveA, calls, applied, timeout, crash, mail, receipt>>

\* bind --attempt K --thread B. Replay after a lost acknowledgement must
\* recognize the existing binding before appending a successor.
\* RFreshReceipt is a protocol obligation. Copying A's entire record can
\* credit B with a report from A even if set later rejects stale senders.
Bind ==
  /\ pc = "found" /\ old \in {"K", "B"}
  /\ rows' = IF RBindOnce /\ old = "B" THEN rows ELSE rows + 1
  /\ receipt' = IF old = "K" /\ ~RFreshReceipt
                THEN [receipt EXCEPT !["B"] = receipt["A"]] ELSE receipt
  /\ old' = "B" /\ pc' = "done"
  /\ UNCHANGED <<liveA, calls, applied, timeout, crash, mail>>

Crash ==
  /\ crash = "none" /\ old # "current"
  /\ crash' = CASE old = "B" -> "bound"
                 [] Threads # {} -> "launched"
                 [] calls # <<>> -> "inFlight"
                 [] OTHER -> "intent"
  /\ pc' = "down"
  /\ UNCHANGED <<old, rows, liveA, calls, applied, timeout, mail, receipt>>

Recover ==
  /\ pc = "down" /\ RResume
  /\ pc' = IF old = "B" THEN "found" ELSE "check"
  /\ UNCHANGED <<old, rows, liveA, calls, applied, timeout, crash, mail, receipt>>

\* scripts/watch.py:524-530 selected the slot's sole unreplaced record.
\* set_fields:672-677 re-read it under lock. edit:557-558,574-580 wrote
\* reportReceived=true without a sender check. Track who first flipped
\* each bit. A delayed copy may outlive both handoff and B's own report.
Deliver(a) ==
  /\ pc # "down" /\ mail[a] > 0 /\ (a = "A" \/ old = "B")
  /\ mail' = [mail EXCEPT ![a] = @ - 1]
  /\ receipt' = IF Writable \in Actors /\ (~RSender \/ a = Writable)
                THEN [receipt EXCEPT ![Writable] = IF @ = "-" THEN a ELSE @]
                ELSE receipt
  /\ UNCHANGED <<old, rows, liveA, pc, calls, applied, timeout, crash>>

Receive == \E a \in Actors : Deliver(a)
Advance == Handoff \/ Launch \/ Reconcile \/ Bind
Done == pc = "done" /\ applied = DOMAIN calls /\ \A a \in Actors : mail[a] = 0
Next == Settle \/ Advance \/ Timeout \/ Apply \/ Crash \/ Recover \/ Receive
        \/ (Done /\ UNCHANGED vars)

\* Weak fairness assumes eventual settlement, completion of each of the
\* bounded requests, recovery, Head Chef progress and delivery. Neither
\* a crash nor a timeout is required. Every non-stuttering step is bounded.
Spec == Init /\ [][Next]_vars
        /\ WF_vars(Settle) /\ WF_vars(Apply) /\ WF_vars(Recover)
        /\ WF_vars(Advance) /\ WF_vars(Receive)

RightSender == \A a \in Actors : receipt[a] \in {"-", a}
OneOwner == Cardinality(Threads) + (IF liveA THEN 1 ELSE 0) <= 1
OneCurrent == rows + (IF old = "B" THEN 0 ELSE 1) = 1
BoundToLaunch == rows > 0 => old = "B" /\ "K" \in Threads
Finishes == <>[](Done /\ receipt["B"] = "B")

\* check_models.py asks TLC to falsify each of these separately.
NoLateRetry == ~(timeout /\ applied = {2} /\ old = "B")
NoOvertake == ~(mail["B"] = 0 /\ mail["A"] = 2 /\ receipt["B"] = "B")
NoIntentRecovery == ~(crash = "intent" /\ Done)
NoInFlightRecovery == ~(crash = "inFlight" /\ Done)
NoLaunchRecovery == ~(crash = "launched" /\ Done)
NoBindRecovery == ~(crash = "bound" /\ Done)
=============================================================================
