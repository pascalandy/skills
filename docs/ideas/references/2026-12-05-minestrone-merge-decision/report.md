# Minestrone merge decision: phase B model and counterexamples

Phase B for the batch merge decision of the `minestrone` route of `brigade-mode`: the intended rules, one TLA+ spec, TLC runs, seeded bugs and the counterexamples of the route as written. Phase C turns the counterexamples into failing tests and fixes the prose. [leads.md](leads.md) holds the lead ledger.

Three kinds of evidence stay apart below. **Source** means I read it in the prose. **Model-checked** means TLC reported it on `MergeDecision.tla`. **Run against the real thing**: nothing in this phase. No minestrone run was driven or replayed.

## Scope and SHA

| What | Value |
|---|---|
| Start SHA | `37fc20112c403833e4660ae35281d8e34367d684`, `origin/main` after `git fetch origin`. It matches the brief, so the inventory's citations needed no shift |
| Branch | `brigade-minestrone-merge-decision` |
| Machine | One batch from `authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:7` (freeze) to `⛳ Batch delivered` or `⏹️ Batch stopped` (`authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:36`) |
| Actors | One Cook that can crash once, the Head Chef, Pascal, a trunk that another Cook or somebody outside the run moves, and the message queues between Cook and Head Chef |
| Out of scope | Which batch, QA item, demo batch or Product Owner task launches: the wave-cycle machine of the other worker |
| Files | `authoring/andy/brigade-mode/scripts/tests/model/MergeDecision.tla`, 19 `MergeDecision.<scenario>.cfg`, `MergeDecision.mutations.toml`, `MergeDecision.tlc/` |

All paths below are repository-relative. `minestrone.md` is `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md` and `sop/` is `authoring/andy/brigade-mode/playbooks/minestrone/sop/` only in the trace tables, where the full path would not fit. Every line number is at the start SHA.

## Intended rules

Rules 1 to 12 restate section 6.2 of the phase A inventory. I reread each citation at the start SHA. The model rule is the TLA+ name.

| # | Kind | Rule in domain words | Model rule | Source |
|---|---|---|---|---|
| 1 | Safety | A batch never merges under full-stop | `NoMergeUnderFullStop` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:126`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:8` |
| 2 | Safety | A batch never merges while a hard stop is open that Pascal has neither answered nor authorized in advance within the diff's scope | `NoMergeOpenHardStop` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:170`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:53` |
| 3 | Safety | What merges was reviewed, or its doubt settled by the Head Chef, and tested on its own heads | `MergesWhatWasReviewed` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:148`, `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:157-159` |
| 4 | Safety | A Head Chef `🔀 Merge` covers only the heads it saw | `DecisionCoversItsHeads` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:96`, `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:100` |
| 5 | Safety | After the Cook reads Stop, no merge command starts unless one already runs. The Head Chef sends no `🔀 Merge` after it reads Stop | `StopVoidsUnusedApproval`, `NoMergeDecisionAfterStop` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:159`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-run.md:104`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:179` |
| 6 | Safety | No deploy runs twice | `DeploysOnce` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:243` |
| 7 | Safety | Only Pascal drops a batch | `OnlyPascalDrops` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:104` |
| 8 | Liveness | Every `🍽️ Batch ready` the Head Chef reads gets a decision or a line for Pascal | `ReadyGetsAnswer` | `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:53`, `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:80` |
| 9 | Liveness | A hard stop the cards will hit is asked at Align, so the merge does not wait on an absent Pascal | `BatchEnds` in `MergeDecision.away` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:177`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:10` |
| 10 | Liveness | Under full-stop, a batch reaches ready even with an open hard stop that only the merge would cross | `BatchEnds` in `MergeDecision.fullstop` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:126` |
| 11 | Liveness | A merge that fails twice reaches Pascal as a fault | `FaultReachesPascal` | `authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:24`, `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:179` |
| 12 | Liveness and safety | Every batch ends delivered or stopped, and the Head Chef counts it once | `BatchEnds`, `CountedOnce` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:85`, `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:101` |
| 13 | Safety, added | No merge command starts while a trunk commit since the base touches the PR's files. Added because the inventory listed M-L4 without a rule for it | `MergesOnCheckedTrunk` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:148`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:12` |
| 14 | Safety, added | The Head Chef's record of a Cook's phase never stays on a phase report while the Cook went back to work without telling it. Added because the Watchdog's long-batch alert reads that record | `FixIsReported` | `authoring/andy/brigade-mode/playbooks/minestrone/sop/watchdog.md:43`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/watchdog.md:82` |
| 15 | Safety, added | The final outcome matches GitHub and the deploy. Added so that the rule "finish a release already running" has something to break | `OutcomeTellsTruth` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:67` |
| 16 | Safety, added | Without Pascal's "full stop", a delivered batch has merged. Seed `3a7084ff` as a rule on the end state | `FullSendUnlessAsked` | `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:24` |

### Product decisions Q-M1 and Q-M2

Each option is a constant, `QM1` and `QM2`. The Cook follows them only when the fix constant `FDecided` is TRUE. As written, the prose lets the Cook read either way, so `FDecided` is FALSE in the scenario that models it. Each option asserts its own rule:

| Rule | Asserted by | Meaning |
|---|---|---|
| `StopVoidsUnusedApproval` | The prose, `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:159` | No first merge command after the Cook reads Stop |
| `AnnouncedMergeRuns` | Q-M1 (a) | Stop never drops a merge already announced with `🔀 Batch merging` |
| `StackLandsWhole` | Q-M2 (a) | Stop never leaves a plain stack half landed |
| `NoLandAfterStop` | Q-M2 (b) | No PR lands after the Cook reads Stop |

Model-checked, with `FDecided`, a two-PR plain stack and Stop allowed:

| Options | Scenario | `StopVoidsUnusedApproval` | `AnnouncedMergeRuns` | `StackLandsWhole` | `NoLandAfterStop` |
|---|---|---|---|---|---|
| Q-M1 (b), Q-M2 (a): defaults | `MergeDecision.stop.qmdefault` | holds | broken | holds | broken |
| Q-M1 (a), Q-M2 (a) | `MergeDecision.stop.qm1a` | broken | holds | holds | broken |
| Q-M1 (b), Q-M2 (b) | `MergeDecision.stop.qm2b` | holds | broken | broken | holds |

Each option breaks the rule of the other option, as expected. The deciding difference is the first column. Q-M1 (a) breaks a rule the prose states today, so choosing it means rewording `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:159`. Q-M2 (b) breaks only the rule of Q-M2 (a). The other 15 rules hold under every option.

## The spec

`MergeDecision.tla` models one Cook with nine phases: at the gate, served (🍽️), announced (🔀 sent, before the first merge command), landing, deploying, in Fix, fault (⏸️), closing (🧹) and done. The Head Chef reads Cook reports and decides `🔀 Merge`, `⏳ Rework`, `🍽️ Hold` or asks Pascal. Pascal answers, cuts or says Stop. Messages wait in two queues, one for each direction. A message can stay queued, be read late or arrive a second time (`Redeliver`). With `Reorder` TRUE, a receiver can read a newer message before an older one. A message counts only when its receiver reads it. The environment adds watch findings, merge failures, one Cook crash between deploy and record, and one trunk commit that touches the PR's files. Each stated rule is a constant `R<Name>`, 21 in all, TRUE in every scenario. Each fix that the prose lacks is a constant `F<Name>`, FALSE unless a run names it. Every action and guard cites its line in a comment.

The model leaves out:

- Deploy classes: one deploy, which succeeds
- The release step and `Cards merged`
- A required check that stays unconfirmed: only a review doubt goes to the Head Chef
- The trunk check before each later PR of a plain stack
- A watch finding while the stack lands (M-L6) and a `⏹️ Cut` (M-L9)
- A Head Chef crash. It rebuilds `watch.toml` from its thread history (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:46`), so a crash adds only a repeated decision, which `Redeliver` covers
- A Cook replacement as a separate actor: the crash covers its retry risk
- A second batch as a full Cook: it appears only as the trunk commit of `TrunkMoves`

Bounds: at most 2 PRs, 3 versions of shipped behavior (`MaxSubj = 2`, 1 in the reach run), 1 watch finding, 2 reworks, 1 hold, 2 repeated deliveries, 2 merge failures, 1 crash and 1 trunk commit. A longer chain of Fix rounds, a third PR or a second Stop is not explored.

## TLC results

TLC 2.19 (`tla2tools` 1.7.4) on Java Temurin 25, the pins of the statechart skill, one worker. Fairness: weak fairness on every Cook action, on every Head Chef action, and on the reading of each message. Pascal's answers have weak fairness only when `PascalHere` is TRUE. Findings, failures, crashes, Stop and trunk commits have no fairness: they may or may not happen. Each scenario run checks deadlock. Each rule was also checked alone, with deadlock checking off, to give its own verdict. A liveness rule here always ran with its fairness, so no rule is "not checked" for lack of it.

`MergeDecision.tlc/summary.json` holds all 392 runs. Distinct states are TLC's count for the run that checks every rule. A broken scenario stops at its first error, so its count is partial. The `rule-*` run of a holding rule explores the whole graph: `MergeDecision.reorderask` has 2,860 states.

| Scenario | What it adds | Distinct states | Depth | Verdict |
|---|---|---|---|---|
| `send` | Full-send, 2 PRs, doubt, 2 reworks, 1 hold, trunk moves while the Cook waits | 3,293 | 32 | All 17 rules hold |
| `hardstop` | A hard stop that appears in the run, Pascal answers or cuts | 50 | 14 | All hold |
| `advance` | A hard stop known at Align, a rework can leave its scope | 157 | 19 | All hold |
| `away` | Seed scenario: hard stop known at Align, Pascal away | 38 | 13 | All hold |
| `fullstop` | Seed scenario: full-stop, merge-only hard stop, Pascal away | 36 | 11 | All hold |
| `faults` | The merge command fails twice | 358 | 28 | All hold |
| `deploy` | The Cook crashes after its deploy | 25 | 11 | All hold |
| `dup` | Any message arrives up to twice | 924 | 17 | All hold |
| `stop` | Stop, with `FDecided` at the defaults | 216 | 16 | All hold |
| `stopfast` | Stop, one PR, no doubt, with `FDecided` | 83 | 13 | All hold |
| `stop.qmdefault`, `stop.qm1a`, `stop.qm2b` | Decision runs, table above | 37, 72, 37 | 5, 7, 5 | See the decision table |
| `stale` | Route as written: 1 watch finding while frozen | 12 | 3 | Broken: `DecisionCoversItsHeads`, `MergesWhatWasReviewed`, `FixIsReported` |
| `stopwritten` | Route as written: Stop, Q-M1 and Q-M2 left to the Cook | 75 | 7 | Broken: `StopVoidsUnusedApproval`, `StackLandsWhole` |
| `race` | Route as written: a trunk commit can land after the trunk check | 17 | 5 | Broken: `MergesOnCheckedTrunk` |
| `reorder` | As `send` with `Reorder` | 126 | 10 | Broken: `BatchEnds` (deadlock) |
| `reorderask` | Hard stop, 1 finding, `Reorder`, plus `FMergeNamesHeads` to keep M-L1 out | 342 | 9 | Broken: `BatchEnds` (deadlock) |

Each holding scenario checks the 14 safety rules of the table above (rules 1 to 7 and 13 to 16, with `StackLandsWhole` for the Q-M2 default) and the 3 liveness properties. In every holding scenario, each of them holds. In the finding scenarios, the rules not listed as broken hold.

### Mutations

Each mutation sets rules FALSE on a holding scenario and names what TLC must report. All 21 report what they name. A liveness mutation reports "Temporal properties were violated".

| # | Scenario | Rule off | Breaks | Distinct states |
|---|---|---|---|---|
| 1 | `away` | `RAdvance` | `BatchEnds` (seed `5d1e7bcd`) | 6 |
| 2 | `fullstop` | `RDefer` | `BatchEnds` (seed `6cb19af9`) | 6 |
| 3 | `send` | `RDefaultSend` | `FullSendUnlessAsked` (seed `3a7084ff`) | 11 |
| 4 | `hardstop` | `RHcWaitsPascal` | `NoMergeOpenHardStop` (synthetic safety seed) | 25 |
| 5 | `fullstop` | `RFullStopNoMerge` | `NoMergeUnderFullStop` | 11 |
| 6 | `advance` | `RAdvScope` | `NoMergeOpenHardStop` | 52 |
| 7 | `hardstop` | `RHardStopGate` | `NoMergeOpenHardStop` | 10 |
| 8 | `send` | `RDropNeedsPascal` | `OnlyPascalDrops` | 10 |
| 9 | `hardstop` | `RWithdrawAsk` | nothing: no withdrawal reaches the Head Chef while its ask is open there, and a stale answer is the M-L1 path | 50 |
| 10 | `send` | `RHeldAsks` | `ReadyGetsAnswer` | 1,749 |
| 11 | `send` | `RReapprove` | `MergesWhatWasReviewed` | 84 |
| 12 | `send` | `RRecheck` | `MergesWhatWasReviewed` | 95 |
| 13 | `send` | `RTrunkCheck` | `MergesOnCheckedTrunk` | 23 |
| 14 | `send` | `RWithdrawOnFix` | `FixIsReported` | 16 |
| 15 | `faults` | `RWithdrawOnFail` | `FixIsReported` | 6 |
| 16 | `faults` | `RFaultTwice` | `FaultReachesPascal` | 554 |
| 17 | `deploy` | `RCheckBeforeRetry` | `DeploysOnce` | 12 |
| 18 | `dup` | `RCountSlots` | `CountedOnce` | 733 |
| 19 | `stop` | `RStopClears` | `NoMergeDecisionAfterStop` | 29 |
| 20 | `stopfast` | `RStopCook` | `StopVoidsUnusedApproval` | 40 |
| 21 | `stop` | `RFinishRunning` | `OutcomeTellsTruth` | 136 |

## Seeded bugs

A tool worker ran `git log -S` on 16 merge and approval strings (`Readiness withdrawn`, `withdraws a pending merge decision`, `Stop voids unused approval`, `Finish a merge or release already running`, `for frozen heads`, `🔀 Merge`, `Batch merging`, `Right before the merge command`, `merge fails twice`, `advance authorization` and 6 more) over `authoring/andy/brigade-mode` and `authoring/andy-devtools`, plus `git log --grep=merge`. Each commit it kept either adds a policy, copies a route, or fixes waiting. None describes a merge that should not have happened. The inventory's claim holds: history has no safety fix of this machine. Mutation 4 is the synthetic safety seed, labelled `seed = "synthetic"` in `MergeDecision.mutations.toml`.

| Fix SHA | Parent SHA | What the parent text lacked | Rule switched off | What TLC reports |
|---|---|---|---|---|
| `5d1e7bcdf7f6e21e81e5f3679f2c419980a8a2cc` | `51c7506f18b15d4d41e6cc8db15eccfa02bb57fc` | In escargot, Align drafted no advance authorization for a gate exception the cards would hit. The fix body: "licence-touching merges waited about 3 h for Pascal while he was away" | `RAdvance` in `away` | The Cook sends `🍽️ Batch ready`, the Head Chef asks Pascal, Pascal never answers. The trace ends in stuttering at state 4: `BatchEnds` fails, which matches the 3 h wait |
| `6cb19af909dda16cd20813bc6ca5dfac28a8c09b` | `89a5de124cd0d78e98494194296bfbce3c982485` | The parent has no full-stop mode. The defect lived between review rounds of PR #1207, whose sub-commit says "Sol's review found a full-stop batch blocked on open cards and merge-only hard stops". The fix added "counting none that Decisions defers under full-stop" to cook-closing step 2 | `RDefer` in `fullstop` | The full-stop Cook counts the merge-only hard stop as open, sends `🍽️ Batch ready`, the Head Chef asks Pascal, who is away. Stuttering at state 4: `BatchEnds` fails |
| `3a7084ffdd4911216428678e424e0d16ae8fbb93` | `c5c52e0a412a8e708e95c9ba3cf73896e73cd658` | The parent's Align said "Set delivery mode from Pascal's words, else full-stop". The fix body: "the tasks that need merged code never started" | `RDefaultSend` in `send` | With no "full stop" from Pascal, the Cook ends ready and unmerged and reports `⛳ Batch delivered` at state 3: `FullSendUnlessAsked` breaks. A batch that waits on merged code is the wave cycle, so this seed is a configuration of the model, not a missing guard |
| none (synthetic) | none | The Head Chef sends `🔀 Merge` while a hard stop is open | `RHcWaitsPascal` in `hardstop` | `🍽️ Batch ready`, `🔀 Merge`, `🔀 Batch merging`, trunk check, merge command at state 6: `NoMergeOpenHardStop` breaks |

## Reachability

Each non-initial state has an invariant that says it is never reached. TLC violated all 20, so each state is reachable. Seventeen ran on `MergeDecision.reach`, which turns on most of the environment at once. `ReachFault` and `ReachHcFault` ran on `MergeDecision.faults`, because a fault needs two failures. `ReachFullStopReady` ran on `MergeDecision.fullstop`.

The states are the Cook phases served, announced, landing, deploying, fix, fault and closing, plus done as delivered and done as stopped. The Head Chef phases are served, merging, merged and final. The other checks cover an open ask to Pascal, a hold, a fault with the Head Chef, Stop read by the Cook, a rebase after a trunk commit, a Cook crash and a ready full-stop batch. No state was unreachable.

## Counterexamples of the route as written

Each trace is TLC's shortest, in domain words. I reread every cited line to find a sentence that forbids a step, and found none. The column `Line` cites the step that allows the move.

### M-L1: a stale `🔀 Merge` merges heads nobody decided

Model-checked in `MergeDecision.stale`: `DecisionCoversItsHeads` breaks at state 7 and `MergesWhatWasReviewed` at state 9. No repeated or reordered message is needed, only one that arrives late.

| # | Step | Line |
|---|---|---|
| 1 | Loop 2 ended without APPROVE. The Cook freezes and sends `🍽️ Batch ready` for heads H0 | `sop/cook-closing.md:8`, `minestrone.md:95` |
| 2 | A watch finding arrives while frozen. The Cook enters Fix and sends `Readiness withdrawn` | `sop/cook-closing.md:27`, `sop/cook-run.md:85` |
| 3 | The fix changes shipped behavior. New heads H1, checks rerun, loop 2 again ends without APPROVE | `sop/cook-run.md:86-87`, `minestrone.md:157` |
| 4 | The Cook sends `🍽️ Batch ready` for H1 and waits on 🍽️ | `sop/cook-closing.md:8` |
| 5 | The Head Chef reads its oldest report, the ready for H0, settles the doubt and sends `🔀 Merge`. It has not read the withdrawal yet | `sop/head-chef.md:53` |
| 6 | The Cook reads `🔀 Merge`. The message names no heads, so the Cook records the decision against its frozen heads H1, shows 🔀 and sends `🔀 Batch merging` | `minestrone.md:96`, `sop/cook-closing.md:8` |
| 7 | The trunk check passes and the Cook merges H1 | `sop/cook-closing.md:12-13` |

Refutation tried: `minestrone.md:100` says a withdrawal "withdraws a pending merge decision", but the Cook cannot tell which ready a head-less `🔀 Merge` answers. `minestrone.md:157` says approval "covers each `🔀 Merge`" until behavior changes, but no line makes the Cook compare the decision's heads with its own. `minestrone.md:268` puts heads in `🍽️ Batch ready`, not in `🔀 Merge`.

Observable: GitHub shows the PR `MERGED` at H1. The Cook's Detail records a merge decision against H1, while the Head Chef's Detail gives its reasons for H0. The Head Chef thread receives `🔀 Batch merging` before it has decided the ready for H1. Its later decision on that ready reaches a Cook that already merged. Pascal then gets the merge notice.

### M-L7: Fix after `🔀 Batch merging` leaves the Head Chef on 🔀

Model-checked in `MergeDecision.stale`: `FixIsReported` breaks at state 3.

| # | Step | Line |
|---|---|---|
| 1 | Loop 2 approved, every gate passes. The Cook shows 🔀 and sends `🔀 Batch merging` | `sop/cook-closing.md:8` |
| 2 | Before the merge command, still frozen, a watch finding arrives. The Cook enters Fix and shows 🍳. It sends nothing, because it never sent `🍽️ Batch ready` | `sop/cook-closing.md:27`, `sop/cook-run.md:85` |

The failed-merge path does report withdrawn readiness (`sop/cook-closing.md:24`). The finding path and the rebase path of `sop/cook-closing.md:12` do not. Refutation tried: `sop/cook-closing.md:27` says Fix "withdraws readiness", but `sop/cook-run.md:85` sends the withdrawal only "If 🍽️ Batch ready was sent".

Observable: the `watch.toml` slot keeps `lastReceivedPhase = "🔀"` (`sop/watchdog.md:43`) while the Cook title shows 🍳. The Watchdog reset `progressSince` at `🔀 Batch merging` (`sop/watchdog.md:25`) and counts long batches only for 🍳 or ⏸️ slots (`sop/watchdog.md:82`), so a long Fix sends no long-batch alert. The consequence is low: the Head Chef's status replies read T3 (`sop/head-chef.md:177`).

### M-L2: Stop after `🔀 Batch merging` can still merge

Model-checked in `MergeDecision.stopwritten`: `StopVoidsUnusedApproval` breaks at state 7. This is product decision Q-M1.

| # | Step | Line |
|---|---|---|
| 1 | Every gate passes. The Cook shows 🔀 and sends `🔀 Batch merging` | `sop/cook-closing.md:8` |
| 2 | Step 3 starts: the worktree check, then the trunk check passes | `sop/cook-closing.md:10-12` |
| 3 | Pascal says Stop. The Head Chef relays `⏹️ Stop` | `sop/head-chef.md:179` |
| 4 | The Cook reads Stop. 🔀 means "Cook merges its stack" and Stop step 1 finishes "a merge or release already running", so it may go on | `minestrone.md:57`, `minestrone.md:102`, `sop/cook-run.md:104` |
| 5 | The first merge command runs after Stop, on an approval that Stop voided | `sop/cook-closing.md:13`, `minestrone.md:159` |

Observable: GitHub shows a merge time later than the Head Chef's Stop relay. The Head Chef records `Batch merged`, and the final report lists the PR as merged.

### M-L3: Stop in the middle of a plain stack can leave it half landed

Model-checked in `MergeDecision.stopwritten`: `StackLandsWhole` breaks at state 7. This is product decision Q-M2.

| # | Step | Line |
|---|---|---|
| 1 | Every gate passes, `🔀 Batch merging` sent, trunk check passes | `sop/cook-closing.md:8-12` |
| 2 | The bottom PR of a two-PR plain stack lands | `sop/cook-closing.md:13` |
| 3 | Pascal says Stop, the Head Chef relays it | `sop/head-chef.md:179` |
| 4 | The Cook reads Stop between two merge commands. None runs at that moment, so it may go to Closing | `sop/cook-run.md:104` |

Observable: GitHub shows the bottom PR `MERGED` and the top PR open. The Cook sends `⏹️ Batch stopped` with a partial range (`minestrone.md:287`). Loop 2 approved the whole stack as one subject (`sop/cook-run.md:36`), not the bottom half.

### M-L4: a trunk commit between the trunk check and the merge command

Model-checked in `MergeDecision.race`: `MergesOnCheckedTrunk` breaks at state 5. This is a question, not a finding. Step 3 needs a commit from outside the run (`minestrone.md:238`) or a parallel batch whose real diff left Align's file list. For a parallel batch that keeps to Align's list, `minestrone.md:132` forbids a common file, and the scenarios where trunk moves only while the Cook waits hold.

| # | Step | Line |
|---|---|---|
| 1 | Every gate passes, `🔀 Batch merging` sent | `sop/cook-closing.md:8` |
| 2 | The trunk check finds no trunk commit since the base that touches the PR's files | `sop/cook-closing.md:12`, `minestrone.md:148` |
| 3 | A commit that touches those files lands on trunk | `minestrone.md:238` |
| 4 | The merge command merges the frozen head on a trunk it did not check | `sop/cook-closing.md:13` |

Observable: on GitHub, between the PR's base and its merge commit, trunk holds a commit that changes one of the PR's files, and the Cook's Detail records no rebase.

### M-L8: a reordered withdrawal erases a newer ready

Model-checked in `MergeDecision.reorder` and `MergeDecision.reorderask`: `BatchEnds` fails, TLC reports a deadlock. This is a question: it needs T3 to deliver the later of two queued Cook messages first. The route's own instruction to promote one queued run to steer allows that (`minestrone.md:91`). The `reorderask` trace uses only cited lines:

| # | Step | Line |
|---|---|---|
| 1 | Loop 2 ended without APPROVE and a hard stop appeared in the run. The Cook sends `🍽️ Batch ready` for H0 | `sop/cook-closing.md:8` |
| 2 | A watch finding: Fix, `Readiness withdrawn` | `sop/cook-closing.md:27`, `sop/cook-run.md:85` |
| 3 | The Head Chef reads the ready for H0, sends Pascal a `🙋` line and waits | `sop/head-chef.md:53` |
| 4 | The fix changes behavior. The Cook sends `🍽️ Batch ready` for H1 | `sop/cook-closing.md:8` |
| 5 | The Head Chef reads the ready for H1 before the older withdrawal and replaces its ask | `minestrone.md:91`, `sop/head-chef.md:53` |
| 6 | The Head Chef reads the withdrawal, withdraws the Pascal ask and records 🍳 | `sop/head-chef.md:56`, `minestrone.md:100` |
| 7 | Nothing moves. A Cook on 🍽️ is live, never stalled, so no Watchdog wake comes | `sop/watchdog.md:51`, `sop/watchdog.md:53` |

Observable: the Cook title shows 🍽️ for good. Its `watch.toml` slot shows 🍳 with no hold. The Head Chef title stays ⏳. Pascal saw a `🙋` line and then its withdrawal notice.

## What phase C can run

Nothing executes the minestrone protocol today. The merge itself runs the repository's procedure and `gh stack`, which are not route code (`authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:13`). `plan_graph.py --ready` of `rolling-wave-planning` answers plan readiness, not a merge decision, so it fits none of these.

| Counterexample | Smallest surface the route itself could call | Otherwise |
|---|---|---|
| M-L1 | A pre-merge check that the Cook runs right before the merge command (`authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:12`): it reads the heads a `🔀 Merge` names and the frozen heads, and refuses a mismatch unless the base and top tree match (`authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:159`). A test feeds it a decision for H0 and frozen heads H1: red before, green after | The model mutation `FMergeNamesHeads` |
| M-L7, M-L8 | A forbidden-combination checker that the Watchdog runs at each tick, added to the table at `authoring/andy/brigade-mode/playbooks/minestrone/sop/watchdog.md:100-108`. It compares each Cook title with its `watch.toml` slot: title 🍳 with slot 🔀 (M-L7), title 🍽️ with slot 🍳 and no ask (M-L8). `authoring/andy/brigade-mode/scripts/replay/t3.py:321-415` already parses `watch.toml` slots, and `authoring/andy/brigade-mode/scripts/replay/t3.py:63` parses titles. I did not check that parser against minestrone titles | Model-checked only |
| M-L2, M-L3 | None. The fix is a sentence that picks Q-M1 and Q-M2 | Model-checked only, through `FDecided` |
| M-L4 | None in the route. The fix is a repository setting, such as a required up-to-date branch or a merge queue | Model-checked only, through `FUpToDate` |

Real artifacts for a later replay: a read-only search found 43 files under `/home/pascal`, 25 `watch.toml` and 18 `wake.toml`, skipping `.Trash-1000`, `node_modules` and `.git`. They sit under `/home/pascal/.cache/brigade-*`, `/home/pascal/.cache.old/brigade-*`, `/home/pascal/.local/state/brigade-*`, `/home/pascal/.local/state/handoffs/brigade-294e-*` and `/home/pascal/.local/share/brigade-efc1/`, for runs `5611`, `0541`, `3bfc`, `ce71`, `1fa7`, `7f7f`, `96c3`, `efc1` and `294e`. I did not open them, so which route wrote each one is unknown. Several sit in folders named `chef-*`, a role older than minestrone.

## Reproduce

From a checkout of the branch, run the scratch runner:

```sh
uv run /home/pascal/.t3/worktrees/projects/t3-565500d9-56c56bc364a683c0/wip/minestrone-sm/MergeDecision/run_models.py <checkout>/authoring/andy/brigade-mode/scripts/tests/model --jobs 10
```

It rewrites `MergeDecision.tlc/` and `summary.json`. The configs come from `gen_configs.py` in the same scratch folder.

Without the runner, each run's exact config is in `MergeDecision.tlc/<run>.cfg`. From the model folder:

```sh
export MISE_CEILING_PATHS=$PWD
JAVA=$(mise which java --tool java@temurin-25)
JAR="$(mise where 'http:tla2tools[url=https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar,checksum=sha256:936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88]@1.7.4')/tla2tools.jar"
D=$(mktemp -d)
"$JAVA" -XX:+UseParallelGC -Djava.io.tmpdir="$D" -cp "$JAR" tlc2.TLC -workers 1 -deadlock -metadir "$D/states" -config MergeDecision.tlc/<run>.cfg MergeDecision.tla
```

Drop `-deadlock` for a run whose `deadlock_check` is `true` in `summary.json`. A `rule-*` run whose rule holds kept no files: the scenario run already shows it.

## Not modeled, not swept, not run

- Not run: no minestrone run was driven, replayed or observed. Every counterexample is model-checked only
- Not modeled: leads M-L5, M-L6, M-L9, M-L10, and the items under "The spec"
- Not swept: history before `894016af` (#1055), as in phase A. `authoring/andy/brigade-mode/playbooks/minestrone/diagram.md` and `docs/` were not used as evidence
- Not opened: the 43 `watch.toml` and `wake.toml` files
- The Watchdog, the wave cycle and the QA item stay outside this machine. They appear only where the merge decision reads them
