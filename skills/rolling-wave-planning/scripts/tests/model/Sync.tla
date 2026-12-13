-------------------------------- MODULE Sync --------------------------------
(***************************************************************************)
(* The sync of one task between the wave file and its GitHub issue.        *)
(*                                                                         *)
(* The Coordinator creates the issue, writes its number in the wave *)
(* file and commits. Later the brief changes, and the Coordinator writes the issue  *)
(* body again. A Coordinator session can stop at each step, and a new session       *)
(* starts the sync again. An executor works on the issue at the same time. *)
(*                                                                         *)
(* Each constant that starts with R is one rule of the skill. A mutation   *)
(* sets one rule to FALSE, and an invariant or a property must then break. *)
(***************************************************************************)
EXTENDS Naturals

CONSTANTS
  BigRepo,       \* TRUE: the repository gets more issues than one list call reads
  MaxStops,      \* how many times a Coordinator session can stop in the middle
  RLookup,       \* find the title prefix before you create an issue
  RNumberFirst,  \* a heading that has an issue number names the issue to update
  RSearchAll,    \* the lookup reads all the issues, not the most recent ones
  RWriteNumber,  \* write the issue number in the wave file
  RCommitAfter,  \* commit after the sync, so that the commit has the numbers
  RBodyIsBrief   \* only the Coordinator writes an issue body: an executor does not edit it

VARIABLES
  issues,     \* GitHub: how many issues have the title prefix of the task
  recent,     \* GitHub: the first issue is in the range of one list call
  ghBody,     \* GitHub: the version of the brief in the issue body
  ticked,     \* GitHub: an executor checked a subtask box in the issue body
  heading,    \* wave file on disk: the heading has the issue number
  committed,  \* the plan commit has the issue number
  brief,      \* wave file: the version of the brief
  planStep,         \* start | found | missing | created | numbered | read | written | done
  saw,        \* what the Coordinator read in the issue body before it writes it again
  stops,
  lost        \* a sync removed a check that an executor made

vars == <<issues, recent, ghBody, ticked, heading, committed, brief, planStep, saw,
          stops, lost>>

Init ==
  /\ issues = 0
  /\ recent = TRUE
  /\ ghBody = 1
  /\ ticked = FALSE
  /\ heading = FALSE
  /\ committed = FALSE
  /\ brief = 1
  /\ planStep = "start"
  /\ saw = FALSE
  /\ stops = 0
  /\ lost = FALSE

\* Sync rule 4: find the issue before you create it
Lookup ==
  /\ planStep = "start"
  /\ LET byNumber == RNumberFirst /\ heading
         byTitle == RLookup /\ issues > 0 /\ (recent \/ RSearchAll)
     IN planStep' = IF byNumber \/ byTitle THEN "found" ELSE "missing"
  /\ UNCHANGED <<issues, recent, ghBody, ticked, heading, committed, brief,
                 saw, stops, lost>>

Create ==
  /\ planStep = "missing"
  /\ issues' = issues + 1
  /\ ghBody' = brief
  /\ planStep' = "created"
  /\ UNCHANGED <<recent, ticked, heading, committed, brief, saw, stops, lost>>

\* Sync rule 3: the heading gets `→ #NN`
WriteNumber ==
  /\ planStep \in {"created", "found"}
  /\ heading' = (heading \/ RWriteNumber)
  /\ planStep' = "numbered"
  /\ UNCHANGED <<issues, recent, ghBody, ticked, committed, brief, saw, stops,
                 lost>>

\* Sync rule 2: the issue body is the brief. The Coordinator reads the body first
ReadBody ==
  /\ planStep = "numbered"
  /\ saw' = ticked
  /\ planStep' = "read"
  /\ UNCHANGED <<issues, recent, ghBody, ticked, heading, committed, brief,
                 stops, lost>>

WriteBody ==
  /\ planStep = "read"
  /\ ghBody' = brief
  /\ ticked' = IF brief = ghBody THEN ticked ELSE saw
  /\ lost' = (lost \/ (brief # ghBody /\ ticked /\ ~saw))
  /\ planStep' = "written"
  /\ UNCHANGED <<issues, recent, heading, committed, brief, saw, stops>>

Commit ==
  /\ planStep = "written"
  /\ committed' = (heading /\ RCommitAfter)
  /\ planStep' = "done"
  /\ UNCHANGED <<issues, recent, ghBody, ticked, heading, brief, saw, stops,
                 lost>>

\* A Coordinator session stops. A new session can start in a new checkout, which has
\* only what the last commit has
Stop(fresh) ==
  /\ planStep \notin {"start", "done"}
  /\ stops < MaxStops
  /\ stops' = stops + 1
  /\ planStep' = "start"
  /\ heading' = IF fresh THEN committed ELSE heading
  /\ UNCHANGED <<issues, recent, ghBody, ticked, committed, brief, saw, lost>>

\* The brief changes: the Coordinator must write the issue body again
EditBrief ==
  /\ planStep = "done"
  /\ brief = 1
  /\ brief' = 2
  /\ planStep' = "start"
  /\ UNCHANGED <<issues, recent, ghBody, ticked, heading, committed, saw,
                 stops, lost>>

\* An executor checks a subtask box in the issue body
Tick ==
  /\ ~RBodyIsBrief
  /\ issues > 0
  /\ ~ticked
  /\ ticked' = TRUE
  /\ UNCHANGED <<issues, recent, ghBody, heading, committed, brief, planStep, saw,
                 stops, lost>>

\* Other issues arrive, and the first issue leaves the range of one list call
Age ==
  /\ BigRepo
  /\ recent
  /\ issues > 0
  /\ recent' = FALSE
  /\ UNCHANGED <<issues, ghBody, ticked, heading, committed, brief, planStep, saw,
                 stops, lost>>

Synced == planStep = "done" /\ brief = 2
Stay == Synced /\ UNCHANGED vars

Next ==
  \/ Lookup \/ Create \/ WriteNumber \/ ReadBody \/ WriteBody \/ Commit
  \/ EditBrief \/ Tick \/ Age \/ Stay
  \/ \E fresh \in BOOLEAN : Stop(fresh)

Spec ==
  /\ Init /\ [][Next]_vars
  /\ WF_vars(Lookup) /\ WF_vars(Create) /\ WF_vars(WriteNumber)
  /\ WF_vars(ReadBody) /\ WF_vars(WriteBody) /\ WF_vars(Commit)
  /\ WF_vars(EditBrief)

----------------------------------------------------------------------------
\* S10: one ID never names two issues
OneIssue == issues <= 1
\* S11: a sync never removes execution state that GitHub owns
SyncKeepsExecutionState == ~lost
\* A sync that is complete leaves the issue number in the plan commit
NumberIsCommitted == planStep = "done" => committed
\* The definition wins: in the end the issue body is the brief
BodyFollowsBrief == <>(Synced /\ ghBody = brief /\ issues = 1)
=============================================================================
