# Rolling-wave-planning: state machines checked with TLC

The report of the work that hardened `rolling-wave-planning` from 4.1.0 to 4.2.0. [leads.md](leads.md) is the register of the state machines and of the leads, written before the models.

## Result

| What | Result |
|---|---|
| Models | 3 TLA+ modules in `authoring/andy/rolling-wave-planning/scripts/tests/model/`: `Wave.tla`, `Lifecycle.tla`, `Sync.tla` |
| Scenarios | 11 configs. In each one, TLC holds the invariants and the liveness properties that the config names, with fairness, and finds no deadlock. The largest has 62,659 states |
| Rules | 43 rules of the prose are constants of the models |
| Mutations | 55. 49 break the invariant or the property that they name. 6 break nothing, and each one gives its reason |
| Real traces | 599 issue steps of 522 issues, and 252 plan steps of 75 trunk commits, in 5 repositories. 36 steps rejected, each one classified. One repository gives 59 % of the issues, so no rule comes from the traces: each rule change comes from a model or from the text |
| `plan_graph.py` | 13 new checks on a wave file and 11 on the waves folder, `--ready`, 14 regression fixtures. On the 53 real wave files: 19 pass and 34 have no brief, as before |
| Reviews | Sol 6.1 on the first version: approved in round 3. Then Astra 6.2 and Neon 4 on the pull request, three rounds each, next to pull request 1335, which a different agent wrote for the same goal. Neon approved in round 3. Astra ended with changes: its last five findings are corrected, and no reviewer read those corrections |
| Repository check | `just check --only rolling-wave-models`, 19 s on this machine. It runs only when the package or the TLC pins change |

Bounds of the models: at most 2 implementers, 1 QA agent, 4 tasks and the demo task, 3 QA tasks, 5 waves, 1 `needs-replan` stop, 2 `rejected` verdicts, 1 failed reproduction, 2 stops of a Product Owner session. The time between a read of GitHub and the action that follows is the step between `Pick` and `Begin`, and the step between a sync and its plan commit.

## Outcome of each lead

Each lead has one outcome:

- **Verifier:** TLC broke a rule. The trace is in [Mutations](#mutations), by its rule name
- **Source:** the reading found the defect, and no model has it
- **Question:** the PM had to decide. [Decisions of the PM](#decisions-of-the-pm) has each answer
- **Dismissed:** the line that blocks the lead is given

A lead that no model has is never counted as verified: its outcome says "not in a model".

| Lead | Outcome | Evidence | Change |
|---|---|---|---|
| L01 last wave | Verifier | `Lifecycle` without `RLastWave` breaks `NoLostTask` in 5 steps | Procedure B step 9, RWP_25, Wave table |
| L02 status in two places | Source, not in a model | — | `--hitl` compares the wave table and the wave files. It finds the status column by its content, so the table can be in the language of the PM |
| L03 one `active`, one `planned` | Source, and real traces | 3 trunk commits with two `active` waves, 2 with two `planned` waves | `--hitl` fails on them |
| L04 insert and drop | Verifier | `Lifecycle` without `RPromote` breaks `NextIsPlanned` | Wave table row W2 |
| L05 `agent_ready` of a wave that is not active | Source | `plan_graph.py:655` at 4.1.0 | Only the `active` wave can be ready |
| L06 human task opens again after the hand-off | Source, not in a model | — | `--ready` reads the human tasks from the live issue states |
| L07 `--hitl` skips the human-waits rule | Dismissed | SKILL.md:303: the hand-off runs the graph script first, and that script has the rule | None |
| L08 triage adds a human task | Verifier | `Wave.humanfix` without `RNoHumanTriage` breaks `StartsInReadyWave` in 12 steps | Procedure C step 1, row T1 |
| L09 two implementers, one task | Verifier | `Wave.parallel` without `RClaim` breaks `OneExecutor` in 6 steps | Signal 7, section Ready |
| L10 stale read | Verifier | `Wave.gate` without `RRecheck` breaks `StartsInReadyWave` in 19 steps | Section Ready |
| L11 stop labels have no exit | Verifier, and real traces | Without `RClearStop`, `Ends` breaks. 14 real stop labels were all removed by hand | Row T5, Procedure C |
| L12 "blocked by a stopped task" | Verifier | `Wave.noqa` without `RTransitive` breaks `ReviewNeedsNoQa` | Wording of the Procedure B trigger |
| L13 demo task stopped while the review waits | Verifier | `Wave.needs` without `RClearStop`: nothing more happens after 10 steps | Row T5 |
| L14 `done` before its blocker | Source, and real traces | 66 real starts before the blocker closed, in 4 repositories, are stacks that merged in order. 1 task merged 30 minutes before its blocker | Graph check, stack rule in Ready |
| L15 two rules for a rejected blocking QA task | Verifier | Without `RReplace`, nothing breaks while `RPoCloses` holds. With `--ready` (`TVerdict`), `Ends` breaks | Both rules stay. The graph check refuses a task that waits for a `rejected` QA task |
| L16 task names a `rejected` QA task | Source | — | Graph check |
| L17 sync before the plan commit | Verifier | `Wave.drop` without `RCompleted` breaks `StartsAfterBlockers` in 6 steps | Ready condition 2, `stateReason` in `--ready` |
| L18 `rejected` with no finding | Verifier | Without `RRejectedFinding`, `RejectedHasFinding` and `Ends` break | Verdict definition, QA task step 9 |
| L19 state of a rejected blocking QA task | Source | — | Rows Q3 and Q4 |
| L20 verdict format | Source | 7 real spellings of a verdict | The script reads the first word of the verdict |
| L21 two QA agents | Not in a model: 1 QA agent | The finding of L09 applies to an assignee of one shared login | Decision of the PM: the Coordinator is an actor, and it gives each task to one executor |
| L22 stop between the verdict label and the close | Source, and real traces | 15 real QA issues closed with no verdict label, 2 labelled after the close | QA task: interruption rule, read-back in step 15 |
| L23 epic `needs-replan` has no exit | Verifier, and real traces | `Wave.tworejects` without `REpicExit` breaks `Ends`. 3 real epic labels were removed by hand | Finding rule 6, row E4 |
| L24 carry of a task behind a QA task | Dismissed | SKILL.md:249: step 3 gives each task one state | None |
| L25 two actors close an epic | Source, and real traces. Not in a model | 5 real epics opened again. 4 closed while 8 of their QA tasks had no verdict label | Rows E2 and E5. `minestrone` `sop/cook-closing.md:33` is unchanged |
| L26 fix task opens again after its wave closed | Verifier for the reopening only. The model does not count waves | `Wave.findings` holds `Ends` with `RReopenFix` | Row T9 applies in the `active` wave only. For a `done` wave, row F7 keeps the task closed and sends the finding to a triage, as pull request 1335 does |
| L27 recheck after `accepted-with-findings` | Dismissed | `Wave.findings` holds `Ends`: the wave review labels the finding, then the QA agent closes it | None |
| L28 a fix PR closes its finding | Verifier | Without `RFixKeeps`, `FindingClosesOnProof` breaks. No real finding of 38 was closed by a commit | None |
| L29 finding that the PM will not fix | Decision of the PM, then verifier | `Wave.waive` holds each rule with a finding that the PM waives | Row F8: the PO closes the finding as not planned on a waiver |
| L30 demo `blocked_by` | Verifier | Without `RDemoAll`, `DemoShowsMergedWork` breaks in 6 steps | Graph check |
| L31 triage after the demo started | Verifier, residual | The first form of S09 broke in the baseline of `Wave.findings`: the demo started between the sync and the commit of a triage | S09 is about the committed plan. Row D2 says so |
| L32 carried task without copy | Verifier | `Lifecycle` without `RCarryCopy` breaks `NoLostTask` | Graph check |
| L33 `todo` in a `done` wave | Verifier | `Lifecycle` without `RCarry` breaks `NoTodoInClosedWave` | Graph check |
| L34 state of a blocker from its carried line | Source | `plan_graph.py:739` at 4.1.0 | The script takes the copy that is not carried |
| L35 wave files in a subfolder | Dismissed | SKILL.md §Files defines one flat `waves/` folder | None: the script reads that folder |
| L36 one ID in two wave files | Source, and real traces | One plan PR gave the IDs of 2 dropped waves to other waves | Graph check |
| L37 lookup reads 500 issues | Verifier | `Sync` without `RSearchAll` breaks `OneIssue` in 7 steps. One real repository has 562 issues. No real ID has two issues | Sync rule 4 |
| L38 lost update of an issue body | Verifier | `Sync` without `RBodyIsBrief` breaks `SyncKeepsExecutionState` in 13 steps. 3 of 234 real task issues have a checked box | Signal 8, sync ownership |
| L39 mapping row joins two labels | Source | github-sync.md:34 at 4.1.0 | Two rows |
| L40 `1-ready-for-agent` is not "ready" | Dismissed | github-sync.md:27 says that an open blocker does not prevent the label | `--ready` gives the answer |
| L41 deferred issue has no mark | Source | — | Procedure C: a comment marks the deferral |
| L42 the checkpoint waits for the PM | Verifier, from pull request 1335 | `Wave.humanfix` without `RResubmit` breaks `Ends`: a refused checkpoint had no next step | Procedure B step 18, Wave section |
| L43 task that no QA task tests | Not in a model | A graph check gives false errors on fix tasks, human tasks and the demo task | None: RWP_14 holds the rule |
| L44 who edits `plan/` | Not in a model | All agents use one GitHub login, so the traces cannot tell | — |

Leads that the models and the traces added:

| Lead | Outcome | Evidence | Change |
|---|---|---|---|
| L45 a QA waiver against the epic closure rule | Verifier, and real traces | The baseline of `Wave.waive` broke `Ends`: a waived re-QA task left a `rejected` QA task without a passing one. 6 real QA issues closed as not planned | Closure conditions 2 and 3, rows Q5 and Q6 |
| L46 drop of a task that an executor has | Verifier | `Wave.drop` without `RDropFree` breaks `NoWorkOnDroppedTask` in 6 steps | Row T7 |
| L47 trimmed demo task is not committed | Verifier, and real traces | `Wave.noqa` without `RTrim`: nothing more happens. One real demo issue closed while the graph file of the default branch named 3 open blockers | Procedure B step 3, row D3 |
| L48 one GitHub login for all agents | Verifier | `Wave.parallel` with `OneAccount` breaks `OneExecutor` in 8 steps, with the claim | Section Ready: a coordinator, or one login for each executor |
| L49 a second run on a rejected QA issue | Decision of the PM: the rule stays | 5 real QA issues changed verdict in place. One has a decision | The QA task section says that a verdict never changes |

Leads from the reviews of the pull request, and from pull request 1335:

| Lead | Outcome | Evidence | Change |
|---|---|---|---|
| L50 a QA task starts before the hand-off | Verifier | The first `QaTake` had no wave guard: TLC started a QA task with `handoff` false. The guard needs strong fairness for the QA start | `QaTake` has the wave guard, Ready condition 4 names the QA task |
| L51 a triage adds a task to a QA task in work | Source, from pull request 1335. Not in a model | The `verifies` of a QA task is a constant of `Wave.tla` | Procedure C step 3, QA task section, graph check |
| L52 two Product Owner sessions | Source, from pull request 1335. Not in a model | `Wave.tla` has one Product Owner | Procedure C, row Y4 |
| L53 the lower login starts while a later login works | Source | The text of the tie-break was weaker than `Begin` of `Wave.tla`. A copy of the model with the text broke `OneExecutor` | Section Ready: start only as the only assignee |
| L54 the re-QA task of a rejection | Source | "A later QA task" let a QA task that tests no fix task close the epic | Closure condition 3 and the QA task section define the re-QA task by its `verifies`. No file check: see below |
| L57 the first hand-off | Source | `--hitl` refused a plan at the checkpoint of Procedure A, where each wave is `proposed` | The rule "one `active` wave" starts when a wave is `active` or `done` |
| L55 a file check for a liveness rule | Source | A check "each `rejected` QA task has a re-QA task" refused three legal plans: the trim commit of a wave review, the wait for the PM after two rejections, and a waiver | Removed. RWP_17 holds the rule at the triage |
| L56 `--ready` and a carried task | Source | A task that the wave review carried was `ready` in the old wave | `--ready` answers `blocked` with the receiving wave |

## Mutations

Each row removes the rules of column 2 from one scenario. `Initial` is the start state. A trace that ends with ↺ repeats for ever, and one that ends with ∎ stops with work left: the two break a liveness property.

| Scenario | Rules removed | Guards added | Breaks | Steps | Trace, or the reason when nothing breaks |
|---|---|---|---|---|---|
| `Wave.gate` | RBlockedBy | — | StartsAfterBlockers | 6 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin |
| `Wave.drop` | RCompleted | — | StartsAfterBlockers | 6 | 1. Initial → 2. Handoff → 3. DropSync → 4. DropCommit → 5. DropSync → 6. QaTake |
| `Wave.gate` | RAgentReady | — | StartsInReadyWave | 4 | 1. Initial → 2. Pick → 3. Claim → 4. Begin |
| `Wave.needs` | RNeeds | — | WorkHasItsNeeds | 5 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin |
| `Wave.parallel` | RClaim | — | OneExecutor | 6 | 1. Initial → 2. Handoff → 3. Pick → 4. Begin → 5. Pick → 6. Begin |
| `Wave.gate` | RRecheck | — | StartsInReadyWave | 19 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Replan → 8. ReviewStart → 9. ReviewTrim → 10. Pick → 11. Pick → 12. Claim → 13. Begin → 14. Merge → 15. Claim → 16. ReviewAsk → 17. PmApprove → 18. ReviewSync → 19. Begin |
| `Wave.gate` | RQaBlocked | — | StartsAfterBlockers | 4 | 1. Initial → 2. PmHuman → 3. Handoff → 4. QaTake |
| `Wave.parallel` | — | OneAccount | OneExecutor | 8 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Pick → 7. Claim → 8. Begin |
| `Wave.parallel` | RClaim | OneAccount + Coordinator | nothing | 0 | a coordinator gives each task to one executor, so the executors need no claim on GitHub |
| `Wave.gate` | RClearStop | — | Ends | 21 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Replan → 8. ReviewStart → 9. ReviewTrim → 10. Pick → 11. Claim → 12. Begin → 13. Merge → 14. ReviewAsk → 15. PmApprove → 16. ReviewSync → 17. Handoff → 18. ReviewStart → 19. ReviewTrim → 20. ReviewAsk → 21. PmApprove ↺ back to step 15 |
| `Wave.needs` | RClearStop | — | Ends | 10 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. ReviewStart → 7. ReviewTrim → 8. Pick → 9. Claim → 10. Begin ∎ nothing more happens |
| `Wave.drop` | RDropCleans | — | Ends | 6 | 1. Initial → 2. DropSync → 3. DropCommit → 4. Handoff → 5. DropSync → 6. DropCommit ∎ nothing more happens |
| `Wave.waive` | RDropCleans | — | Ends | 22 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Waive → 8. Merge → 9. ReviewStart → 10. ReviewTrim → 11. Pick → 12. Claim → 13. Begin → 14. Merge → 15. ReviewAsk → 16. PmApprove → 17. ReviewSync → 18. Handoff → 19. ReviewStart → 20. ReviewTrim → 21. ReviewAsk → 22. PmApprove ↺ back to step 16 |
| `Wave.drop` | RDropFree | — | NoWorkOnDroppedTask | 6 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. DropSync |
| `Wave.waive` | RWaivedCounts | — | Ends | 26 | 1. Initial → 2. Waive → 3. PmHuman → 4. Handoff → 5. Pick → 6. Claim → 7. Begin → 8. Merge → 9. Pick → 10. Claim → 11. Begin → 12. Merge → 13. Pick → 14. Claim → 15. Begin → 16. Merge → 17. ReviewStart → 18. ReviewTrim → 19. ReviewAsk → 20. PmApprove → 21. ReviewSync → 22. Handoff → 23. ReviewStart → 24. ReviewTrim → 25. ReviewAsk → 26. PmApprove ↺ back to step 20 |
| `Wave.findings` | RFixKeeps | — | FindingClosesOnProof | 13 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. QaTake → 8. QaVerdict → 9. TriageSync → 10. Pick → 11. Claim → 12. Begin → 13. Merge |
| `Wave.findings` | RRecheckLabel | — | FindingClosesOnProof | 23 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. Pick → 8. Claim → 9. Begin → 10. Merge → 11. QaTake → 12. QaVerdict → 13. TriageSync → 14. Pick → 15. Claim → 16. Begin → 17. Merge → 18. TriageCommit → 19. ReviewStart → 20. ReviewTrim → 21. ReviewAsk → 22. PmApprove → 23. ReviewSync |
| `Wave.findings` | RReopenFix | — | Ends | 30 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. QaTake → 8. Pick → 9. QaVerdict → 10. TriageSync → 11. Claim → 12. Begin → 13. Pick → 14. Merge → 15. Claim → 16. TriageCommit → 17. Begin → 18. Merge → 19. ReviewStart → 20. RecheckFail → 21. QaClose → 22. ReviewTrim → 23. ReviewAsk → 24. PmApprove → 25. ReviewSync → 26. Handoff → 27. ReviewStart → 28. ReviewTrim → 29. ReviewAsk → 30. PmApprove ↺ back to step 24 |
| `Wave.gate` | RFixTask | — | Ends | 34 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Pick → 6. Claim → 7. Begin → 8. Claim → 9. Replan → 10. ReviewStart → 11. ReviewTrim → 12. Pick → 13. ClearStop → 14. Begin → 15. Merge → 16. Claim → 17. QaTake → 18. Begin → 19. Merge → 20. QaVerdict → 21. QaClose → 22. ReviewAsk → 23. PmApprove → 24. ReviewSync → 25. Handoff → 26. ReviewStart → 27. ReviewTrim → 28. ReviewAsk → 29. PmApprove → 30. ReviewSync → 31. Handoff → 32. ReviewStart → 33. ReviewTrim → 34. ReviewAsk ↺ back to step 28 |
| `Wave.gate` | RReQa | — | Ends | 31 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Merge → 8. QaTake → 9. QaVerdict → 10. QaClose → 11. TriageSync → 12. TriageCommit → 13. Pick → 14. Claim → 15. Begin → 16. Merge → 17. ReviewStart → 18. ReviewTrim → 19. Pick → 20. Claim → 21. Begin → 22. Merge → 23. ReviewAsk → 24. PmApprove → 25. ReviewSync → 26. RecheckPass → 27. Handoff → 28. ReviewStart → 29. ReviewTrim → 30. ReviewAsk → 31. PmApprove ↺ back to step 25 |
| `Wave.gate` | RKeepOpen | — | StartsAfterVerdict | 13 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Merge → 8. QaTake → 9. QaVerdict → 10. QaClose → 11. Pick → 12. Claim → 13. Begin |
| `Wave.gate` | RPoCloses | — | Ends | 43 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Merge → 8. QaTake → 9. QaVerdict → 10. QaClose → 11. TriageSync → 12. Pick → 13. Claim → 14. Begin → 15. TriageCommit → 16. Replan → 17. ReviewStart → 18. ReviewTrim → 19. ClearStop → 20. Pick → 21. Claim → 22. Begin → 23. Pick → 24. Merge → 25. QaTake → 26. QaVerdict → 27. RecheckPass → 28. QaClose → 29. Claim → 30. Pick → 31. Claim → 32. Begin → 33. Begin → 34. Merge → 35. Merge → 36. ReviewAsk → 37. PmApprove → 38. ReviewSync → 39. Handoff → 40. ReviewStart → 41. ReviewTrim → 42. ReviewAsk → 43. PmApprove ↺ back to step 37 |
| `Wave.gate` | RRejectedFinding | — | RejectedHasFinding | 9 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Merge → 8. QaTake → 9. QaVerdict |
| `Wave.gate` | RRejectedFinding | — | Ends | 29 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Pick → 6. Claim → 7. Begin → 8. Replan → 9. Claim → 10. ClearStop → 11. Begin → 12. Merge → 13. QaTake → 14. QaVerdict → 15. QaClose → 16. ReviewStart → 17. ReviewTrim → 18. Pick → 19. Claim → 20. Begin → 21. Merge → 22. ReviewAsk → 23. PmApprove → 24. ReviewSync → 25. Handoff → 26. ReviewStart → 27. ReviewTrim → 28. ReviewAsk → 29. PmApprove ↺ back to step 23 |
| `Wave.tworejects` | REpicExit | — | Ends | 33 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. QaTake → 8. QaVerdict → 9. QaClose → 10. TriageSync → 11. Pick → 12. TriageCommit → 13. Claim → 14. Begin → 15. Merge → 16. Pick → 17. QaTake → 18. QaVerdict → 19. QaClose → 20. Claim → 21. Begin → 22. Merge → 23. ReviewStart → 24. ReviewTrim → 25. ReviewAsk → 26. PmApprove → 27. ReviewSync → 28. RecheckPass → 29. Handoff → 30. ReviewStart → 31. ReviewTrim → 32. ReviewAsk → 33. PmApprove ↺ back to step 27 |
| `Wave.humanfix` | RNoHumanTriage | — | StartsInReadyWave | 12 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. Pick → 8. Claim → 9. QaTake → 10. QaVerdict → 11. TriageSync → 12. Begin |
| `Wave.gate` | RDemoAll | — | DemoShowsMergedWork | 6 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin |
| `Wave.findings` | RDemoTriage | — | DemoShowsMergedWork | 13 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. Pick → 8. Claim → 9. QaTake → 10. QaVerdict → 11. TriageSync → 12. TriageCommit → 13. Begin |
| `Wave.noqa` | RTrim | — | ReviewNeedsNoQa | 11 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Merge → 8. QaTake → 9. ReviewStart → 10. QaVerdict → 11. ReviewTrim ∎ nothing more happens |
| `Wave.noqa` | RTransitive | — | ReviewNeedsNoQa | 24 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Pick → 6. Claim → 7. Begin → 8. Replan → 9. Claim → 10. ClearStop → 11. Begin → 12. Merge → 13. QaTake → 14. QaVerdict → 15. TriageSync → 16. TriageCommit → 17. Pick → 18. Claim → 19. Begin → 20. QaClose → 21. Merge → 22. QaTake → 23. RecheckPass → 24. QaVerdict ∎ nothing more happens |
| `Wave.gate` | RCheckpoint | — | PmApprovesTheReview | 15 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Replan → 8. ReviewStart → 9. ReviewTrim → 10. Pick → 11. Claim → 12. Begin → 13. Merge → 14. ReviewAsk → 15. ReviewSync |
| `Wave.humanfix` | RResubmit | — | Ends | 17 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. Pick → 8. Claim → 9. Begin → 10. Merge → 11. ReviewStart → 12. QaTake → 13. ReviewTrim → 14. QaVerdict → 15. ReviewAsk → 16. QaClose → 17. PmRefuse ∎ nothing more happens |
| `Wave.gate` | RClosureTasks | — | EpicClosesClean | 18 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Claim → 6. Begin → 7. Merge → 8. QaTake → 9. QaVerdict → 10. ReviewStart → 11. ReviewTrim → 12. Pick → 13. Claim → 14. Begin → 15. Merge → 16. ReviewAsk → 17. PmApprove → 18. ReviewSync |
| `Wave.parallel` | RClosureVerdict | — | EpicClosesClean | 19 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. Pick → 8. Claim → 9. Begin → 10. Merge → 11. Pick → 12. Claim → 13. Begin → 14. Merge → 15. ReviewStart → 16. ReviewTrim → 17. ReviewAsk → 18. PmApprove → 19. ReviewSync |
| `Wave.findings` | RClosureFindings | — | EpicClosesClean | 17 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. Pick → 8. Claim → 9. Begin → 10. Merge → 11. QaTake → 12. QaVerdict → 13. ReviewStart → 14. ReviewTrim → 15. ReviewAsk → 16. PmApprove → 17. ReviewSync |
| `Wave.gate` | RReplace | — | nothing | 0 | RPoCloses closes the rejected QA issue after the re-QA task passes, so the old blocker opens the gate at the correct time |
| `Wave.gate` | RReplace + RPoCloses | — | Ends | 39 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Pick → 6. Claim → 7. Begin → 8. Replan → 9. Claim → 10. ClearStop → 11. Begin → 12. Merge → 13. QaTake → 14. QaVerdict → 15. QaClose → 16. TriageSync → 17. Pick → 18. Claim → 19. TriageCommit → 20. Begin → 21. Merge → 22. QaTake → 23. RecheckPass → 24. QaVerdict → 25. ReviewStart → 26. QaClose → 27. ReviewTrim → 28. Pick → 29. Claim → 30. Begin → 31. Merge → 32. ReviewAsk → 33. PmApprove → 34. ReviewSync → 35. Handoff → 36. ReviewStart → 37. ReviewTrim → 38. ReviewAsk → 39. PmApprove ↺ back to step 33 |
| `Wave.gate` | RReplace | TVerdict | Ends | 39 | 1. Initial → 2. PmHuman → 3. Handoff → 4. Pick → 5. Pick → 6. Claim → 7. Begin → 8. Replan → 9. Claim → 10. ClearStop → 11. Begin → 12. Merge → 13. QaTake → 14. QaVerdict → 15. QaClose → 16. ReviewStart → 17. ReviewTrim → 18. Pick → 19. Claim → 20. Begin → 21. Merge → 22. ReviewAsk → 23. PmApprove → 24. ReviewSync → 25. Handoff → 26. Pick → 27. Claim → 28. Begin → 29. Merge → 30. QaTake → 31. RecheckPass → 32. QaVerdict → 33. QaClose → 34. PoCloseRejected → 35. ReviewStart → 36. ReviewTrim → 37. ReviewAsk → 38. PmApprove → 39. ReviewSync ↺ back to step 33 |
| `Wave.tworejects` | RClosureRejected | — | nothing | 0 | closure rules 2 and 4 imply rule 3 when each `rejected` verdict has a finding and a re-QA task |
| `Wave.tworejects` | RClosureRejected + RReQa | — | EpicClosesClean | 24 | 1. Initial → 2. Handoff → 3. Pick → 4. Claim → 5. Begin → 6. Merge → 7. Pick → 8. Claim → 9. Begin → 10. Merge → 11. QaTake → 12. QaVerdict → 13. TriageSync → 14. Pick → 15. Claim → 16. Begin → 17. Merge → 18. RecheckPass → 19. TriageCommit → 20. ReviewStart → 21. ReviewTrim → 22. ReviewAsk → 23. PmApprove → 24. ReviewSync |
| `Wave.gate` | RKeepOpen | TVerdict | nothing | 0 | --ready reads the verdict label of a QA blocker, so a closed `rejected` QA issue does not open the gate |
| `Wave.humanfix` | RNoHumanTriage | TLiveHuman | nothing | 0 | --ready blocks each agent task while a human task of the wave is open |
| `Lifecycle` | ROrder | — | TableOrder | 3 | 1. Initial → 2. StartReview → 3. Close |
| `Lifecycle` | RPromote | — | NextIsPlanned | 3 | 1. Initial → 2. StartReview → 3. Close |
| `Lifecycle` | RCarry | — | NoTodoInClosedWave | 3 | 1. Initial → 2. StartReview → 3. Close |
| `Lifecycle` | RCarryCopy | — | NoLostTask | 3 | 1. Initial → 2. StartReview → 3. Close |
| `Lifecycle` | RLastWave | — | NoLostTask | 5 | 1. Initial → 2. StartReview → 3. Drop → 4. Drop → 5. Close |
| `Sync` | RLookup + RNumberFirst | — | OneIssue | 6 | 1. Initial → 2. Lookup → 3. Create → 4. Stop → 5. Lookup → 6. Create |
| `Sync` | RLookup | — | OneIssue | 6 | 1. Initial → 2. Lookup → 3. Create → 4. Stop → 5. Lookup → 6. Create |
| `Sync` | RSearchAll | — | OneIssue | 7 | 1. Initial → 2. Lookup → 3. Create → 4. Age → 5. Stop → 6. Lookup → 7. Create |
| `Sync` | RNumberFirst | — | nothing | 0 | RLookup with RSearchAll always finds the issue by its title prefix |
| `Sync` | RNumberFirst + RSearchAll | — | OneIssue | 7 | 1. Initial → 2. Lookup → 3. Create → 4. Age → 5. Stop → 6. Lookup → 7. Create |
| `Sync` | RWriteNumber | — | NumberIsCommitted | 7 | 1. Initial → 2. Lookup → 3. Create → 4. WriteNumber → 5. ReadBody → 6. WriteBody → 7. Commit |
| `Sync` | RCommitAfter | — | NumberIsCommitted | 7 | 1. Initial → 2. Lookup → 3. Create → 4. WriteNumber → 5. ReadBody → 6. WriteBody → 7. Commit |
| `Sync` | RBodyIsBrief | — | SyncKeepsExecutionState | 13 | 1. Initial → 2. Lookup → 3. Create → 4. WriteNumber → 5. ReadBody → 6. WriteBody → 7. Commit → 8. EditBrief → 9. Lookup → 10. WriteNumber → 11. ReadBody → 12. Tick → 13. WriteBody |

Six mutations break nothing. The length of a liveness trace depends on the search order of TLC, so a second run can give a different length:

- `RReplace` and `RClosureRejected` are redundant while a second rule holds, and the double mutation below each one breaks a property. Both rules stay: the first keeps the graph file true, and the second catches a missing re-QA task
- `RNumberFirst` is redundant with a lookup that reads all the issues. It stays, because it needs no search
- `RClaim` is not necessary with a coordinator
- Two rows show that a guard of `--ready` holds a safety rule when an agent breaks the prose rule

Not a rule of the models: the choice to stop after two `rejected` verdicts is a bound, and the content of a `needs-replan` stop is an event.

## Real traces

Read-only sources, in the 5 repositories of the PM that have a rolling-wave plan: `gh issue list` and the timeline of each issue of the plan, and the trunk commits that change `plan/waves`. Four are private, so this report gives them a letter. The replay projects each TLC state graph on what GitHub shows of one entity. A real step passes only when the same step is in that projection.

| Repository | Issues replayed | Trunk commits |
|---|---|---|
| A | 310 | 43 |
| B | 134 | 26 |
| C | 25 | 3 |
| D | 28 | 2 |
| E | 25 | 1 |

All 270 task steps, 46 finding steps and 209 brief steps pass. The rejected steps:

| Count | Step that the model refuses | Class | What it shows |
|---|---|---|---|
| 5 | Epic: closed → open | Skill bug | A different actor closed the epic by a different rule. Row E5 is new |
| 15 | QA task: open → closed with no verdict label | Agent deviation | The QA agent did not set the label |
| 6 | QA task: a verdict label set or changed after the close | Agent deviation | The order of QA task steps 14 and 15 |
| 5 | QA task: a verdict removed or replaced on an open issue | Agent deviation | A second run on the same QA task, not a re-QA task (L49) |
| 2 | Wave: `dropped` → `active` or `proposed` | Agent deviation | One plan PR renumbered the waves |
| 2 | Wave: `planned` → `proposed` | Agent deviation | A wave inserted during a wave took the `planned` place |
| 1 | Wave: `active` → `planned` | Agent deviation | An inserted wave took the `active` place |

Steps that the first models refused and that the skill permits were model errors. The models now have them:

| Count | Step | Correction of the model |
|---|---|---|
| 20 | Task: `todo` → `dropped` with no stop label | The Product Owner drops any open task (`DropSync`) |
| 6 | QA task: open → closed as not planned | The PM waives a QA task (`Waive`) |

Rules that need two issues, on the 282 edges of the real graph files:

| Rule | Result |
|---|---|
| S02, start | 66 tasks in 4 repositories started before their blocker closed, and merged after it: one executor builds one stack. The 4.1.0 text did not permit it: skill bug |
| S02, merge | 1 task closed 30 minutes before its blocker: agent deviation. 3 edges of one trimmed demo task: L47 |
| S04 | 1 task started 23 minutes before its QA task passed: agent deviation |
| S05 | No finding of 38 was closed by a commit |
| S06 | 4 epics closed while 8 of their QA tasks had no verdict label, and 1 with an open finding: L25 |
| S07 | 5 trunk commits had two `active` or two `planned` waves |
| S10 | No ID has two issues |
| S12 | Not verifiable: 12 of 38 findings do not have the title `Finding (E04-QA1): …` |
| V05 | 14 stop labels, all removed |

Limits of the replay: the edges come from the graph files of today, not of the day of the work. All agents use one GitHub login, so no check can name an actor.

## The hardened script on the real wave files

`plan_graph.py --dry-run` on the 53 wave files of the 5 repositories:

| Result | Files | Why |
|---|---|---|
| Pass | 19 | — |
| "has no brief" | 34 | `proposed` and `planned` waves, waves older than the graph block, and 4 files in a subfolder. The answer is the same as at 4.1.0 |

`plan_graph.py --hitl` passes on the 5 waves folders, and on a sixth plan that waits at the first checkpoint. Each graph file gets the keys `status`, `tbd`, `issues` and `unread`, so `--check` asks for a new write of each graph file one time.

The script reads the flat `waves/` folder that SKILL.md defines. One plan keeps 4 dropped waves in a subfolder: the script does not read them, as before.

## Charts

The statechart skill drew each chart from a TLC run. The sources are in [charts/](charts/): one `.cfg` scenario and one `.ts` view for each chart.

### Wave

```mermaid
---
title: "Wave"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: open
    lg1: end
  }
  class lg0 blue
  class lg1 tan
  s0: Proposed
  s1: Dropped
  s2: Planned
  s3: Active
  s4: Done
  [*] --> s0
  s0 --> s1: the wave review drops it
  s0 --> s2: the wave review plans it [it is next after the active wave]
  s0 --> s3: the wave review starts it [no planned wave is before it]
  s2 --> s1: the wave review drops it
  s2 --> s3: the wave review starts it [the wave before it is done]
  s3 --> s4: the wave review closes it [the PM approved]
  class s0 blue
  class s1 tan
  class s2 blue
  class s3 blue
  class s4 tan
```

### Task

```mermaid
---
title: "Task"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: open
    lg1: stopped
    lg2: end
  }
  class lg0 blue
  class lg1 orange
  class lg2 tan
  s0: Todo
  s1: Todo, an executor has it
  s2: Stopped: 0-impediment
  s3: In work
  s4: Done
  s5: Stopped: needs-replan
  [*] --> s0
  s0 --> s1: an executor takes the task [it is ready]
  s1 --> s2: a needs check fails
  s2 --> s0: who resolves the cause removes the label
  s1 --> s3: the executor starts the work [still ready, needs pass]
  s3 --> s4: the PR merges
  s3 --> s5: the work needs a change to the plan
  s5 --> s0: who resolves the cause removes the label
  s1 --> s0: the executor leaves the task [not ready any more]
  class s0 blue
  class s1 blue
  class s2 orange
  class s3 blue
  class s4 tan
  class s5 orange
```

```mermaid
---
title: "Task"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: open
    lg1: end
  }
  class lg0 blue
  class lg1 tan
  s0: Todo
  s1: Dropped
  s2: Todo, an executor has it
  s3: In work
  s4: Done
  [*] --> s0
  s0 --> s1: the PO drops the task [no executor has it]
  s0 --> s2: an executor takes the task [it is ready]
  s2 --> s3: the executor starts the work [still ready, needs pass]
  s3 --> s4: the PR merges
  class s0 blue
  class s1 tan
  class s2 blue
  class s3 blue
  class s4 tan
```

### QA task

```mermaid
---
title: "QA task and re-QA task"
---
stateDiagram-v2
  direction LR
  state "At the same time" as all {
    state "QA task" as r0 {
      s0: Todo
      s1: In work
      s2: Verdict accepted, issue open
      s3: Verdict rejected, issue open
      s4: Done: accepted
      s5: Done: rejected
      [*] --> s0
      s0 --> s1: the QA agent takes it [the tasks that it tests are merged]
      s1 --> s2: the QA agent sets the label of the verdict accepted
      s1 --> s3: the QA agent sets the label of the verdict rejected
      s2 --> s4: the QA agent closes the issue
      s3 --> s5: the QA agent closes the issue
    }
    --
    state "Re-QA task" as r1 {
      s6: Not planned
      s7: Todo
      s8: In work
      s9: Verdict accepted, issue open
      s10: Done: accepted
      [*] --> s6
      s6 --> s7: the PO adds the re-QA task [the verdict is rejected]
      s7 --> s8: the QA agent takes it [the tasks that it tests are merged]
      s8 --> s9: the QA agent sets the label of the verdict accepted
      s9 --> s10: the QA agent closes the issue
    }
  }
```

The PM waives a QA task:

```mermaid
---
title: "QA task and re-QA task"
---
stateDiagram-v2
  s0: Todo
  s1: Dropped: waived by the PM
  s2: In work
  s3: Verdict accepted, issue open
  s4: Verdict findings, issue open
  s5: Done: accepted
  s6: Done: findings
  [*] --> s0
  s0 --> s1: the PM waives it
  s0 --> s2: the QA agent takes it [the tasks that it tests are merged]
  s2 --> s3: the QA agent sets the label of the verdict accepted
  s2 --> s4: the QA agent sets the label of the verdict findings
  s3 --> s5: the QA agent closes the issue
  s4 --> s6: the QA agent closes the issue
```

### Finding

```mermaid
---
title: "Finding"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: open
    lg1: end
  }
  class lg0 blue
  class lg1 tan
  s0: No finding
  s1: Open, no fix task
  s2: Open, fix task todo
  s3: Open, fix task merged
  s4: Closed
  s5: Open, label qa-recheck
  [*] --> s0
  s0 --> s1: the QA agent files it
  s1 --> s2: the PO adds the fix task
  s2 --> s3: the fix PR merges
  s3 --> s4: the reproduction passes: the QA agent closes it
  s3 --> s2: the reproduction fails: the fix task opens again
  s3 --> s5: the wave review finds it Fixed
  s5 --> s4: the reproduction passes: the QA agent closes it
  s5 --> s2: the reproduction fails: the fix task opens again
  class s0 blue
  class s1 blue
  class s2 blue
  class s3 blue
  class s4 tan
  class s5 blue
```

The PM waives a finding:

```mermaid
---
title: "Finding"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: open
    lg1: end
  }
  class lg0 blue
  class lg1 tan
  s0: No finding
  s1: Open, no fix task
  s2: Closed
  s3: Open, fix task todo
  s4: Open, fix task merged
  s5: Open, label qa-recheck
  [*] --> s0
  s0 --> s1: the QA agent files it
  s1 --> s2: the PM waives it: the PO closes it as not planned
  s1 --> s3: the PO adds the fix task
  s3 --> s2: the PM waives it: the PO closes it as not planned
  s3 --> s4: the fix PR merges
  s4 --> s2: the reproduction passes: the QA agent closes it or the PM waives it: the PO closes it as not planned
  s4 --> s5: the wave review finds it Fixed
  s5 --> s2: the PM waives it: the PO closes it as not planned or the reproduction passes: the QA agent closes it
  class s0 blue
  class s1 blue
  class s2 tan
  class s3 blue
  class s4 blue
  class s5 blue
```

### Epic

```mermaid
---
title: "Epic"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: open
    lg1: end
  }
  class lg0 blue
  class lg1 tan
  s0: Open: a task is open
  s1: Open: a QA task has no verdict
  s2: Open: the closure rule is true
  s3: Open: rejected, no passing QA task after it
  s4: Closed
  s5: Open: a finding is open
  [*] --> s0
  s0 --> s1: a task merges
  s1 --> s2: the QA agent gives the verdict accepted
  s1 --> s3: the QA agent gives the verdict rejected
  s3 --> s0: the PO adds the fix task and the re-QA task
  s2 --> s4: the PO closes it at the sync of a wave review
  s1 --> s5: the QA agent gives the verdict accepted
  s5 --> s2: the QA agent closes the finding
  class s0 blue
  class s1 blue
  class s2 blue
  class s3 blue
  class s4 tan
  class s5 blue
```

### Sync

```mermaid
---
title: "Sync of one task"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: ok
  }
  class lg0 blue
  s0: No issue
  s1: Issue on GitHub, number not in the wave file
  s2: Number in the wave file, not committed
  s3: Synced
  s4: The brief changed
  [*] --> s0
  s0 --> s1: the PO creates the issue [the lookup found none]
  s1 --> s2: the PO writes the number in the heading
  s2 --> s1: the PO session stops, and a new checkout has no number
  s2 --> s3: the PO commits the plan
  s3 --> s4: the brief changes
  s4 --> s3: the PO writes the issue body again
  class s0 blue
  class s1 blue
  class s2 blue
  class s3 blue
  class s4 blue
```

### Four findings of the verifier

Two implementers share one GitHub login (L48):

```mermaid
---
title: "Two implementers and two tasks"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: Breaks OneExecutor
    lg1: Path to the OneExecutor bug
  }
  class lg0 breaks
  class lg1 bugPath
  s0: Task a: open. Task b: open
  s1: Task a: open, wanted by 1 implementer. Task b: open
  s2: Task a: implementer 1 works on it. Task b: open
  s3: Task a: implementers 1 and 2 work on it. Task b: open
  [*] --> s0
  s0 --> s0: the PO hands off the wave
  s0 --> s1: an implementer reads that a task is ready
  s1 --> s1: an implementer assigns the issue to the shared login
  s1 --> s2: an implementer reads the issue again and starts
  s2 --> s2: an implementer reads that a task is ready or an implementer assigns the issue to the shared login
  s2 --> s3: an implementer reads the issue again and starts
  classDef breaks fill:#ffecee,stroke:#e72e3b,stroke-width:2.5px,color:#cd2834
  class s0 bugPath
  class s1 bugPath
  class s2 bugPath
  class s3 breaks
  class s3 bugPath
```

Nobody removes a stop label (L11):

```mermaid
---
title: "Task"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: open
    lg1: stopped
    lg2: Path to the Ends bug
    lg3: Repeats forever, so Ends breaks
  }
  class lg0 blue
  class lg1 orange
  class lg2 bugPath
  class lg3 repeats
  s0: Todo
  s1: Todo, an executor has it
  s2: Stopped: 0-impediment
  [*] --> s0
  s0 --> s0: the PO hands off the wave or an executor reads that the task is ready
  s0 --> s1: an executor takes the task [it is ready]
  s1 --> s2: a needs check fails
  s2 --> s2: a wave review starts or the wave review continues or the PO asks the PM to approve the wave review or the PM approves the wave review or the wave review closes the wave, and the task is carried or the PO hands off the wave
  class s0 blue
  class s0 bugPath
  class s1 blue
  class s1 bugPath
  class s2 orange
  class s2 bugPath
  class s2 repeats
```

The lookup reads only the most recent issues (L37):

```mermaid
---
title: "Sync of one task"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: ok
    lg1: bad
    lg2: Breaks OneIssue
    lg3: Path to the BodyFollowsBrief or OneIssue bug
    lg4: Repeats forever, so BodyFollowsBrief breaks
  }
  class lg0 blue
  class lg1 pink
  class lg2 breaks
  class lg3 bugPath
  class lg4 repeats
  s0: No issue
  s1: Issue on GitHub, number not in the wave file
  s2: Number in the wave file, not committed
  s3: Synced
  s4: Two issues for one ID
  s5: The brief changed
  [*] --> s0
  s0 --> s0: the lookup finds no issue
  s0 --> s1: the PO creates the issue [the lookup found none]
  s1 --> s1: other issues arrive or the PO session stops or the lookup finds the issue or the lookup finds no issue
  s1 --> s2: the PO writes the number in the heading
  s2 --> s1: the PO session stops, and a new checkout has no number
  s2 --> s3: the PO commits the plan
  s1 --> s4: the PO creates the issue [the lookup found none]
  s3 --> s5: the brief changes
  s4 --> s4: the PO writes the number in the heading or the PO reads the issue body or the PO writes the issue body again or the PO commits the plan or the brief changes or the lookup finds the issue
  s5 --> s3: the PO writes the issue body again
  classDef breaks fill:#ffecee,stroke:#e72e3b,stroke-width:2.5px,color:#cd2834
  class s0 blue
  class s0 bugPath
  class s1 blue
  class s1 bugPath
  class s2 blue
  class s3 blue
  class s4 pink
  class s4 breaks
  class s4 bugPath
  class s4 repeats
  class s5 blue
```

The last wave review has no rule (L01):

```mermaid
---
title: "The last wave review"
---
stateDiagram-v2
  state "Legend" as legend {
    lg0: Breaks NoLostTask
    lg1: Path to the NoLostTask or ProjectEnds bug
    lg2: Repeats forever, so ProjectEnds breaks
  }
  class lg0 breaks
  class lg1 bugPath
  class lg2 repeats
  s0: More than one wave is open: the active wave has the task
  s1: More than one wave is open: the task is finished
  s2: More than one wave is open: the active wave has the task, in review
  s3: More than one wave is open: the task is finished, in review
  s4: The last wave is open: the active wave has the task, in review
  s5: The last wave is open: the active wave has the task
  s6: The last wave is open: the task is finished
  s7: No open wave: no wave file has the task
  s8: The last wave is open: the task is finished, in review
  s9: No open wave: the task is finished
  [*] --> s0
  s0 --> s1: the task is finished
  s0 --> s2: the wave review starts
  s1 --> s3: the wave review starts
  s2 --> s3: the task is finished
  s2 --> s2: the wave review drops a later wave or the wave review inserts a wave
  s2 --> s0: the wave review closes the wave
  s3 --> s1: the wave review closes the wave
  s2 --> s4: the wave review drops a later wave
  s2 --> s5: the wave review closes the wave
  s3 --> s6: the wave review closes the wave
  s3 --> s8: the wave review drops a later wave
  s4 --> s7: the wave review closes the wave
  s4 --> s8: the task is finished
  s4 --> s2: the wave review adds a wave at the end or the wave review inserts a wave
  s5 --> s6: the task is finished
  s5 --> s4: the wave review starts
  s6 --> s8: the wave review starts
  s8 --> s9: the wave review closes the wave
  s8 --> s3: the wave review adds a wave at the end or the wave review inserts a wave
  classDef breaks fill:#ffecee,stroke:#e72e3b,stroke-width:2.5px,color:#cd2834
  class s0 bugPath
  class s2 bugPath
  class s4 bugPath
  class s7 breaks
  class s7 bugPath
  class s7 repeats
```

## Decisions of the PM

The PM answered the questions that this work left open:

| Subject | Decision |
|---|---|
| Who closes an epic (L25) | Only the Product Owner, at the wave review. A different pull request changes the route that closes epics by a different rule |
| A second run on a rejected QA task (L49) | The rule stays: a rejection gets a re-QA task with a new ID, and a verdict never changes |
| One executor for each task (L09, L21, L48) | The Coordinator is an actor of the skill: the session that starts the implementer and QA sessions, or the PM. No claim comment |
| A finding that the PM does not want to fix (L29) | The PM can waive it. The Product Owner logs the decision and closes the finding as not planned |
| The line `Re-QA of: <ID>` of pull request 1335 (L54) | Not taken: the format of a brief stays the same |
| A heading that names an issue of a different repository | A plan uses the issues of its own repository. `--ready` says which heading it cannot read. A plan that needs more than one repository says so explicitly, and that is new work |

## Run it again

```bash
just check --only rolling-wave-models
just check --only rolling-wave-planning
```

To draw a chart again, with the statechart skill, from the `charts/` folder:

```bash
<statechart skill>/scripts/statechart ../../../../../authoring/andy/rolling-wave-planning/scripts/tests/model/Wave.tla \
  --config task.cfg --view task.ts --out <new folder>
```
