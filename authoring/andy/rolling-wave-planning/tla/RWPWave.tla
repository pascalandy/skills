---------------------------- MODULE RWPWave ----------------------------
(* The wave lifecycle and the Product Owner procedures of
   references/state-machines.md: Procedure B (wave review), Procedure C
   (triage) as a session that reads the active wave and then writes it, and
   the hand-off. N waves, three tasks that triage can create.             *)
EXTENDS Naturals, FiniteSets

CONSTANTS N
ASSUME N \in Nat /\ N >= 2

Waves == 1..N
Tasks == {"a", "b", "c"}

VARIABLES
    wave,     \* the status of each wave
    task,     \* "none" (not created), "todo", "done"
    home,     \* the wave file that holds each task
    human,    \* TRUE for a human task
    started,  \* agents started the active wave (agent_ready was true)
    bStage,   \* the step of Procedure B: idle, states, checkpoint, activate
    cSnap     \* 0, or the wave that a running triage session read

vars == <<wave, task, home, human, started, bStage, cSnap>>

Active    == {w \in Waves : wave[w] = "active"}
Cur       == CHOOSE w \in Active : TRUE
NextW(w)  == IF w < N THEN w + 1 ELSE 0
InWave(w) == {t \in Tasks : home[t] = w /\ task[t] # "none"}
Ready(w)  == \A t \in InWave(w) : human[t] => task[t] = "done"

Init ==
    /\ wave = [w \in Waves |-> IF w = 1 THEN "active"
                               ELSE IF w = 2 THEN "planned" ELSE "proposed"]
    /\ task = [t \in Tasks |-> IF t = "a" THEN "todo" ELSE "none"]
    /\ home = [t \in Tasks |-> 1]
    /\ human = [t \in Tasks |-> FALSE]
    /\ started = FALSE
    /\ bStage = "idle"
    /\ cSnap = 0

\* Hand off a wave: agents start when agent_ready is true
StartAgents ==
    /\ Active # {} /\ bStage = "idle" /\ ~started /\ Ready(Cur)
    /\ started' = TRUE
    /\ UNCHANGED <<wave, task, home, human, bStage, cSnap>>

DoAgent(t) ==
    /\ started /\ task[t] = "todo" /\ ~human[t] /\ wave[home[t]] = "active"
    /\ task' = [task EXCEPT ![t] = "done"]
    /\ UNCHANGED <<wave, home, human, started, bStage, cSnap>>

DoHuman(t) ==
    /\ task[t] = "todo" /\ human[t] /\ wave[home[t]] = "active"
    /\ task' = [task EXCEPT ![t] = "done"]
    /\ UNCHANGED <<wave, home, human, started, bStage, cSnap>>

\* Procedure C reads the active wave. One procedure runs at a time.
CRead ==
    /\ cSnap = 0 /\ Active # {} /\ bStage = "idle"
    /\ cSnap' = Cur
    /\ UNCHANGED <<wave, task, home, human, started, bStage>>

\* Procedure C adds an agent task to the wave that it read
CWrite(t) ==
    /\ cSnap # 0 /\ task[t] = "none"
    /\ task' = [task EXCEPT ![t] = "todo"]
    /\ home' = [home EXCEPT ![t] = cSnap]
    /\ cSnap' = 0
    /\ UNCHANGED <<wave, human, started, bStage>>

\* Procedure C sends a human task to the next wave, never to the active wave
CWriteHumanNext(t) ==
    /\ cSnap # 0 /\ task[t] = "none" /\ NextW(cSnap) # 0
    /\ task' = [task EXCEPT ![t] = "todo"]
    /\ home' = [home EXCEPT ![t] = NextW(cSnap)]
    /\ human' = [human EXCEPT ![t] = TRUE]
    /\ cSnap' = 0
    /\ UNCHANGED <<wave, started, bStage>>

\* Procedure C ends with nothing to add, or defers the issue to the review
CEnd ==
    /\ cSnap # 0 /\ cSnap' = 0
    /\ UNCHANGED <<wave, task, home, human, started, bStage>>

\* Procedure B starts when no other procedure runs
BStart ==
    /\ bStage = "idle" /\ Active # {} /\ started /\ cSnap = 0
    /\ bStage' = "states"
    /\ UNCHANGED <<wave, task, home, human, started, cSnap>>

\* B.3: carry each open task to the receiving wave (ID rule 5). In the last
\* wave, the Product Owner adds a wave at the end (bucket c); the model does
\* not, so B waits for the tasks of the last wave.
BStates ==
    /\ bStage = "states"
    /\ NextW(Cur) = 0 => \A t \in InWave(Cur) : task[t] = "done"
    /\ home' = [t \in Tasks |->
                  IF home[t] = Cur /\ task[t] = "todo" THEN NextW(Cur) ELSE home[t]]
    /\ bStage' = "checkpoint"
    /\ UNCHANGED <<wave, task, human, started, cSnap>>

\* B.18: the PM approves, or refuses and the Product Owner revises the plan
BApprove ==
    /\ bStage = "checkpoint" /\ bStage' = "activate"
    /\ UNCHANGED <<wave, task, home, human, started, cSnap>>

BRefuse ==
    /\ bStage = "checkpoint" /\ bStage' = "states"
    /\ UNCHANGED <<wave, task, home, human, started, cSnap>>

\* B.5 and B.9: close the wave, activate the next, plan the one after it.
\* After the last wave, no wave becomes active.
BActivate ==
    /\ bStage = "activate"
    /\ LET c == Cur
           n == NextW(c)
       IN wave' = [w \in Waves |->
                    IF w = c THEN "done"
                    ELSE IF w = n THEN "active"
                    ELSE IF n # 0 /\ w = NextW(n) THEN "planned"
                    ELSE wave[w]]
    /\ bStage' = "idle" /\ started' = FALSE
    /\ UNCHANGED <<task, home, human, cSnap>>

Finished == \A w \in Waves : wave[w] = "done"
Terminal == Finished /\ cSnap = 0 /\ UNCHANGED vars

Next ==
    \/ StartAgents \/ CRead \/ CEnd \/ BStart \/ BStates \/ BApprove \/ BRefuse
    \/ BActivate \/ Terminal
    \/ \E t \in Tasks : DoAgent(t) \/ DoHuman(t) \/ CWrite(t) \/ CWriteHumanNext(t)

Spec == Init /\ [][Next]_vars

\* Agents, humans and the Product Owner keep working. When the Product Owner
\* asks again and again, the PM approves at some point (strong fairness).
FairSpec ==
    /\ Spec
    /\ WF_vars(StartAgents) /\ WF_vars(BStates) /\ WF_vars(BActivate) /\ WF_vars(CEnd)
    /\ \A t \in Tasks : WF_vars(DoAgent(t)) /\ WF_vars(DoHuman(t))
    /\ SF_vars(BStart) /\ SF_vars(BApprove)

----------------------------------------------------------------------------
\* Rules

\* INV_02: one wave is active, or none when each wave is done
OneActive == Cardinality(Active) <= 1 /\ (Active = {} => Finished)

\* INV_04: an open task is in a wave that agents can still reach
NoOrphanTask == \A t \in Tasks : task[t] = "todo" => wave[home[t]] # "done"

\* INV_10: agents work only in a wave whose agent_ready is true
ReadyWhileStarted == (started /\ Active # {}) => Ready(Cur)

\* The project reaches its end
Progress == <>Finished
============================================================================
