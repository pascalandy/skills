------------------------------ MODULE Lifecycle ------------------------------
(***************************************************************************)
(* The statuses of the waves of one plan, and the carry of one task that   *)
(* is not finished.                                                        *)
(*                                                                         *)
(* The waves are the rows 1..Rows of the wave table, in table order. A row *)
(* that is `absent` is a wave that the Product Owner can still create: a   *)
(* row of Insertable is an inserted wave such as W01B, and the last row is *)
(* a wave added at the end. The Product Owner can plan ahead at any time. *)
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
  RPrepare,    \* finish planning before activation
  RCarry,      \* a task that is not finished becomes `carried→WNN`
  RCarryCopy,  \* the receiving wave file lists each carried task
  RLastWave    \* the last wave review adds a wave for the work that remains

VARIABLES
  status,   \* absent | draft | ready | implemented | dropped, each queue row
  current,  \* the active row, or 0
  loc,      \* the row whose wave file has the task as `todo`, or 0
  ended,    \* the task is done or dropped
  carries,
  review    \* TRUE while the Product Owner does a wave review

vars == <<status, current, loc, ended, carries, review>>

Wave == 1..Rows
Later(a) == {w \in Wave : w > a /\ status[w] \in {"draft", "ready"}}
Min(S) == CHOOSE w \in S : \A x \in S : w <= x
Active == {current} \cap Wave

Init ==
  /\ status = [w \in Wave |->
       IF w = 1 THEN "ready"
       ELSE IF w \in Insertable \/ w = Rows THEN "absent"
       ELSE "draft"]
  /\ current = 1
  /\ loc = 1
  /\ ended = FALSE
  /\ carries = 0
  /\ review = FALSE

\* The PM can request a full plan for any future wave.
Prepare(w) ==
  /\ status[w] = "draft"
  /\ status' = [status EXCEPT ![w] = "ready"]
  /\ UNCHANGED <<current, loc, ended, carries, review>>

\* Procedure B starts: its trigger is true for the active wave
StartReview ==
  /\ ~review
  /\ Active # {}
  /\ review' = TRUE
  /\ UNCHANGED <<status, current, loc, ended, carries>>

\* An implementer finishes the task, or the Product Owner drops it
Finish ==
  /\ ~ended
  /\ loc \in Active
  /\ ended' = TRUE
  /\ loc' = 0
  /\ UNCHANGED <<status, current, carries, review>>

\* Bucket (b): insert a wave that must come first
Insert(w) ==
  /\ review
  /\ w \in Insertable
  /\ status[w] = "absent"
  /\ \E a \in Active : w > a
  /\ status' = [status EXCEPT ![w] = "draft"]
  /\ UNCHANGED <<current, loc, ended, carries, review>>

\* Bucket (c): add a wave at the end
AddEnd ==
  /\ review
  /\ status[Rows] = "absent"
  /\ status' = [status EXCEPT ![Rows] = "draft"]
  /\ UNCHANGED <<current, loc, ended, carries, review>>

\* Bucket (d): drop a later wave. The last row stays: a plan can always get
\* one more wave, and the table of the model cannot
Drop(w) ==
  /\ review
  /\ w < Rows
  /\ w > current
  /\ status[w] \in {"draft", "ready"}
  /\ status' = [status EXCEPT ![w] = "dropped"]
  /\ UNCHANGED <<current, loc, ended, carries, review>>

\* Steps 3, 5 and 9: carry the task, close the wave, set the next waves
Close ==
  /\ review
  /\ \E a \in Active :
       LET remains == loc = a /\ ~ended
           \* the last wave review adds a wave when work remains
           grown == IF RLastWave /\ remains /\ Later(a) = {}
                       /\ status[Rows] = "absent"
                    THEN [status EXCEPT ![Rows] = "draft"] ELSE status
           later == {w \in Wave : w > a /\ grown[w] \in {"draft", "ready"}}
           next == IF later = {} THEN 0
                   ELSE IF ROrder THEN Min(later)
                   ELSE CHOOSE w \in later : \A x \in later : x <= w
       IN
       /\ current' = next
       /\ remains => carries < MaxCarries
       /\ status' = [w \in Wave |->
            IF w = a THEN "implemented"
            ELSE IF w = next /\ RPrepare THEN "ready"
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
  \/ \E w \in Wave : Insert(w) \/ Drop(w) \/ Prepare(w)

Spec ==
  /\ Init /\ [][Next]_vars
  /\ WF_vars(StartReview) /\ WF_vars(Close) /\ WF_vars(Finish)

----------------------------------------------------------------------------
\* S07: activation selects one prepared row.
ActiveIsReady == \A w \in Active : status[w] = "ready"
\* Waves execute in table order: no closed wave is after the active wave
TableOrder ==
  \A a \in Active : \A w \in Wave :
    /\ w < a => status[w] \in {"absent", "implemented", "dropped"}
    /\ w > a => status[w] # "implemented"
\* S08: an `implemented` wave never has a `todo` task, and a carried task has its copy
NoTodoInClosedWave == loc # 0 => status[loc] # "implemented"
NoLostTask == ~ended => loc # 0
\* S07: an `implemented` or `dropped` wave never changes status
ClosedIsFinal ==
  [][\A w \in Wave : status[w] \in {"implemented", "dropped"} => status'[w] = status[w]]_vars
\* V07: the project ends, with each wave `implemented` or `dropped` and no task left
ProjectEnds == <>(Ended /\ ended)
=============================================================================
