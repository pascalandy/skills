------------------------------ MODULE Lifecycle ------------------------------
(***************************************************************************)
(* The statuses of the waves of one plan, and the carry of one task that   *)
(* is not finished.                                                        *)
(*                                                                         *)
(* The waves are the rows 1..Rows of the wave table, in table order. A row *)
(* that is `absent` is a wave that the Product Owner can still create: a   *)
(* row of Insertable is an inserted wave such as W01B, and the last row is *)
(* a wave added at the end. Only the Product Owner acts, at a wave review. *)
(*                                                                         *)
(* Each constant that starts with R is one rule of the skill. A mutation   *)
(* sets one rule to FALSE, and an invariant or a property must then break. *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

CONSTANTS
  Rows,        \* the number of rows of the wave table
  Insertable,  \* the rows that are free for an inserted wave
  MaxCarries,  \* how many wave reviews can carry the task
  ROrder,      \* waves execute in the row order of the wave table
  RPromote,    \* the wave after the new active wave becomes `planned`
  RCarry,      \* a task that is not finished becomes `carried→WNN`
  RCarryCopy,  \* the receiving wave file lists each carried task
  RLastWave    \* the last wave review adds a wave for the work that remains

VARIABLES
  status,   \* absent | proposed | planned | active | done | dropped, each row
  loc,      \* the row whose wave file has the task as `todo`, or 0
  ended,    \* the task is done or dropped
  carries,
  review    \* TRUE while the Product Owner does a wave review

vars == <<status, loc, ended, carries, review>>

Wave == 1..Rows
Later(a) == {w \in Wave : w > a /\ status[w] \in {"proposed", "planned"}}
Min(S) == CHOOSE w \in S : \A x \in S : w <= x
Active == {w \in Wave : status[w] = "active"}
After(a) == IF Later(a) = {} THEN 0 ELSE Min(Later(a))

Init ==
  /\ status = [w \in Wave |->
       IF w = 1 THEN "active"
       ELSE IF w \in Insertable \/ w = Rows THEN "absent"
       ELSE IF w = Min((Wave \ Insertable) \ {1}) THEN "planned"
       ELSE "proposed"]
  /\ loc = 1
  /\ ended = FALSE
  /\ carries = 0
  /\ review = FALSE

\* Procedure B starts: its trigger is true for the active wave
StartReview ==
  /\ ~review
  /\ Active # {}
  /\ review' = TRUE
  /\ UNCHANGED <<status, loc, ended, carries>>

\* An implementer finishes the task, or the Product Owner drops it
Finish ==
  /\ ~ended
  /\ loc \in Active
  /\ ended' = TRUE
  /\ loc' = 0
  /\ UNCHANGED <<status, carries, review>>

\* Bucket (b): insert a wave that must come first
Insert(w) ==
  /\ review
  /\ w \in Insertable
  /\ status[w] = "absent"
  /\ \E a \in Active : w > a
  /\ status' = [status EXCEPT ![w] = "proposed"]
  /\ UNCHANGED <<loc, ended, carries, review>>

\* Bucket (c): add a wave at the end
AddEnd ==
  /\ review
  /\ status[Rows] = "absent"
  /\ status' = [status EXCEPT ![Rows] = "proposed"]
  /\ UNCHANGED <<loc, ended, carries, review>>

\* Bucket (d): drop a later wave. The last row stays: a plan can always get
\* one more wave, and the table of the model cannot
Drop(w) ==
  /\ review
  /\ w < Rows
  /\ status[w] \in {"proposed", "planned"}
  /\ status' = [status EXCEPT ![w] = "dropped"]
  /\ UNCHANGED <<loc, ended, carries, review>>

\* Steps 3, 5 and 9: carry the task, close the wave, set the next waves
Close ==
  /\ review
  /\ \E a \in Active :
       LET remains == loc = a /\ ~ended
           \* the last wave review adds a wave when work remains
           grown == IF RLastWave /\ remains /\ Later(a) = {}
                       /\ status[Rows] = "absent"
                    THEN [status EXCEPT ![Rows] = "proposed"] ELSE status
           later == {w \in Wave : w > a /\ grown[w] \in {"proposed", "planned"}}
           next == IF later = {} THEN 0
                   ELSE IF ROrder THEN Min(later)
                   ELSE CHOOSE w \in later : \A x \in later : x <= w
           rest == later \ {next}
           plan == IF rest = {} \/ ~RPromote THEN 0 ELSE Min(rest)
       IN
       /\ remains => carries < MaxCarries
       /\ status' = [w \in Wave |->
            IF w = a THEN "done"
            ELSE IF w = next THEN "active"
            ELSE IF w = plan THEN "planned"
            ELSE grown[w]]
       /\ loc' = IF remains /\ RCarry
                 THEN (IF RCarryCopy THEN next ELSE 0)
                 ELSE loc
       /\ carries' = IF remains THEN carries + 1 ELSE carries
  /\ review' = FALSE
  /\ UNCHANGED ended

Ended == Active = {} /\ ~review
Stay == Ended /\ UNCHANGED vars

Next ==
  \/ StartReview \/ Finish \/ AddEnd \/ Close \/ Stay
  \/ \E w \in Wave : Insert(w) \/ Drop(w)

Spec ==
  /\ Init /\ [][Next]_vars
  /\ WF_vars(StartReview) /\ WF_vars(Close) /\ WF_vars(Finish)

----------------------------------------------------------------------------
\* S07: two waves are never `active`, and two waves are never `planned`
OneActive == Cardinality(Active) <= 1
OnePlanned == Cardinality({w \in Wave : status[w] = "planned"}) <= 1
\* Waves execute in table order: no closed wave is after the active wave
TableOrder ==
  \A a \in Active : \A w \in Wave :
    /\ w < a => status[w] \in {"absent", "done", "dropped"}
    /\ w > a => status[w] # "done"
\* The wave after the active wave is `planned`, outside a wave review
NextIsPlanned ==
  ~review => \A a \in Active : After(a) # 0 => status[After(a)] = "planned"
\* S08: a `done` wave never has a `todo` task, and a carried task has its copy
NoTodoInClosedWave == loc # 0 => status[loc] # "done"
NoLostTask == ~ended => loc # 0
\* S07: a `done` or `dropped` wave never changes status
ClosedIsFinal ==
  [][\A w \in Wave : status[w] \in {"done", "dropped"} => status'[w] = status[w]]_vars
\* V07: the project ends, with each wave `done` or `dropped` and no task left
ProjectEnds == <>(Ended /\ ended)
=============================================================================
