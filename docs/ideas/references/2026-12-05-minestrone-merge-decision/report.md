# Minestrone merge decision: model, counterexamples and fix

The batch merge decision of the `minestrone` route of `brigade-mode`, from a Cook's merge gate to `⛳ Batch delivered` or `⏹️ Batch stopped`. Phase B modeled it in TLA+ and found counterexamples of the route as written. Phase C fixed the prose, reran the same spec on the fixed route and wired the check into `just check`. [leads.md](leads.md) holds the lead ledger.

Three kinds of evidence stay apart below:

- **Source**: read in the prose
- **Model-checked**: TLC reported it on `MergeDecision.tla`
- **Run against the real thing**: nothing. No surface of the fix reads a run's files, so no minestrone run was driven, replayed or read

## Scope and SHA

| What | Value |
|---|---|
| Start SHA | `37fc20112c403833e4660ae35281d8e34367d684`, `origin/main` at the start of phase B and phase C |
| Fix SHA | `e14fbe9d`, the prose fix. `9d65e8d9` holds the tests before it |
| Branch | `brigade-minestrone-merge-decision` |
| Machine | One batch from `authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:7` (freeze) to `⛳ Batch delivered` or `⏹️ Batch stopped` (`authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:36`) |
| Actors | One Cook that can crash once, the Head Chef, Pascal, a trunk that another Cook or somebody outside the run moves, and the message queues between Cook and Head Chef |
| Out of scope | Which batch, QA item, demo batch or Product Owner task launches: the wave-cycle machine |
| Files | `authoring/andy/brigade-mode/scripts/tests/model/`: `MergeDecision.tla`, 15 `MergeDecision.<scenario>.cfg`, `MergeDecision.mutations.toml`, `MergeDecision.tlc/`, and the shared runner `check_models.py` |

`minestrone.md` is `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md` and `sop/` is `authoring/andy/brigade-mode/playbooks/minestrone/sop/` in the tables below. The fix changed lines in place: every line number of the start SHA still holds.

## What changed in the route

One mechanism closes M-L1 and M-L8: a freeze number. Each freeze takes the next number, even on unchanged heads. Every readiness message and every decision carries it. The Cook acts only on a decision for its current freeze. The Head Chef keeps each Cook's latest freeze and treats a withdrawal as final for it. A message for an older freeze changes nothing, whatever order it arrives in.

| Line | Before | After | Lead |
|---|---|---|---|
| `minestrone.md:68` | 🔀 after the merge rule authorizes frozen heads or Head Chef sends `🔀 Merge`, through release | Adds "for their freeze" and "a Stop read before the first merge command ends it with no merge" | M-L1, M-L2 |
| `minestrone.md:96` | `🔀 Merge` settles the doubted gate "for frozen heads" | "for the heads of its freeze" | M-L1 |
| `minestrone.md:100` | `Readiness withdrawn` "withdraws a pending merge decision" | "withdraws its freeze and any merge decision for it" | M-L8 |
| `minestrone.md:102` | Stop closes remaining work "after an active merge finishes" | "once a stack whose first PR landed has landed" | M-L3 |
| `minestrone.md:159` | "Stop voids unused approval." | Adds ": approval that no merge command used yet." | M-L2 |
| `minestrone.md:264` | Detail names "the frozen heads it covers" | "the freeze number and frozen heads it covers" | M-L1 |
| `minestrone.md:268` | A Cook lists its PRs and heads in ready or merging, "and again after a restack" | Defines the freeze number, which each freeze takes even on unchanged heads, puts it in ready, merging and withdrawal, and has `🔀 Merge`, `⏳ Rework` and `🍽️ Hold` repeat it | M-L1, M-L8 |
| `minestrone.md:277` | `🍽️ Batch ready · Cook <b>.1 <id4>` | `🍽️ Batch ready · freeze <n> · Cook <b>.1 <id4>` | M-L1 |
| `sop/cook-closing.md:8` | Waits for Head Chef's decision | Adds "A decision for another freeze is stale: record it and keep waiting." | M-L1 |
| `sop/cook-closing.md:12` | "After a rebase, return to step 2 with the new heads" | Sends `Readiness withdrawn` for the announced freeze first | M-L7 |
| `sop/cook-closing.md:24` | "Report partial outcome and withdrawn readiness" | "Report partial outcome"; Fix step 1 now sends the withdrawal | M-L7 |
| `sop/cook-run.md:85` | "If `🍽️ Batch ready` was sent, send `Readiness withdrawn`." | "If you sent `🍽️ Batch ready` or `🔀 Batch merging` for the current freeze, send `Readiness withdrawn` for it." | M-L7 |
| `sop/cook-run.md:104` | "Finish a merge or release already running" | Finishes a running merge command or release, lands the rest of a stack whose first PR landed unless a merge fails, and runs no announced merge whose first command has not run | M-L2, M-L3, M-L12 |
| `sop/head-chef.md:52` | Records each Cook's received phase | Also its freeze number. A report for an older freeze, or a ready or merging report for a withdrawn one, is stale | M-L8 |
| `sop/head-chef.md:53` | Sends `🔀 Merge`, `⏳ Rework` or `🍽️ Hold` | Adds "for its freeze" | M-L1 |

Pascal's decisions of 2026-12-05 are rules of the route now:

- Q-M1 (b): a Stop read after `🔀 Batch merging` and before the first merge command means no merge. Only a merge command already running counts as running
- Q-M2 (a): a Stop in the middle of a plain stack lands the rest of the approved stack

Only minestrone changed. No shared file of the skill changed: `SKILL.md`, `references/` and `scripts/replay/` are as they were, so every older route behaves as before. The message prefixes that `scripts/replay/t3.py` matches, such as `🍽️ Batch ready`, still open each message.

## No executable surface

Phase B proposed a pre-merge script for M-L1: does this decision cover these heads. It does not earn its place:

- The freeze number makes the Cook compare one small integer from the decision with its own, not a list of SHAs
- The tree comparison of `minestrone.md:159` decides whether loop approval carries across a restack. The fix does not touch it, and a decision never carries across freezes
- A script that wraps `git rev-parse <top>^{tree}` and two base SHAs is a pass-through. It needs the script-conventions CLI block and tests for one comparison
- An independent design read on GPT-6.2 Sol, briefed with the code and not with this conclusion, recommended prose only for the same reasons

For M-L7 and M-L8, phase B proposed a Watchdog checker of title and slot combinations. The fix makes those combinations unreachable instead, so no checker was added.

Every counterexample therefore stays model-checked only. Without a surface, the brief's stateful property-based tests have nothing to drive, and none were written. No surface reads `watch.toml` or `wake.toml`, so nothing ran against the 43 files of past runs that phase B found.

## Rules

Each rule the prose states is a constant `R<Name>` of `MergeDecision.tla`, `TRUE` in every scenario. 25 rules. Each cites its `path:line` in the spec. The rules phase C added:

| Rule | Prose | Replaces |
|---|---|---|
| `RFreezeNumbers` | `minestrone.md:268`, `sop/cook-closing.md:8`, `sop/head-chef.md:52` | `FMergeNamesHeads` of phase B, which named heads and did not close M-L8 |
| `RWithdrawAfterMerging` | `sop/cook-run.md:85`, `sop/cook-closing.md:12` | `FWithdrawAfterMerging`, and `RWithdrawOnFail`: the failed-merge path enters Fix after `🔀 Batch merging`, so the new sentence covers it |
| `RStopVoidsAnnounced` | `sop/cook-run.md:104`, `minestrone.md:159` | `FDecided` with `QM1 = "b"` |
| `RLandWholeStack` | `sop/cook-run.md:104` | `FDecided` with `QM2 = "a"` |
| `RStopEndsLanding` | `sop/cook-run.md:104` | Nothing: M-L12 is new in phase C |

The safety rules, as invariants: `NoMergeUnderFullStop`, `NoMergeOpenHardStop`, `MergesWhatWasReviewed`, `DecisionCoversItsHeads`, `StopVoidsUnusedApproval`, `NoMergeDecisionAfterStop`, `DeploysOnce`, `OnlyPascalDrops`, `MergesOnCheckedTrunk`, `FixIsReported`, `CountedOnce`, `OutcomeTellsTruth`, `FullSendUnlessAsked` and `StackLandsWhole`. The liveness rules, as properties: `BatchEnds`, `ReadyGetsAnswer` and `FaultReachesPascal`. Phase B's `AnnouncedMergeRuns` and `NoLandAfterStop` asserted the options Pascal did not choose. They are gone; the mutations of `RStopVoidsAnnounced` and `RLandWholeStack` run those options.

Each `[[anchor]]` of `MergeDecision.mutations.toml` quotes the prose of a new rule. The check fails when an edit removes that text from its file. A model alone cannot see the prose, so the anchors are what makes `just check` refuse an edit that brings a defect back.

## TLC results

TLC 2.19 (`tla2tools` 1.7.4) on Java Temurin 25, the pins of the statechart skill, one worker. Fairness: weak fairness on every Cook action, on every Head Chef action, and on the reading of each message. Pascal's answers have weak fairness only when `PascalHere` is TRUE. Findings, failures, crashes, Stop and trunk commits have no fairness. Each scenario checks deadlock, the 14 invariants and the 3 properties. `MergeDecision.tlc/summary.md` lists every run with its verdict and distinct states.

| Scenario | Bounds beyond the base (2 PRs, plain stack, full-send, no hard stop) | Distinct states | Verdict |
|---|---|---|---|
| `send` | Loop 2 may end without APPROVE, 2 reworks, 1 hold, trunk moves while the Cook waits | 4,318 | Every rule holds |
| `hardstop` | A hard stop that appears in the run, Pascal answers or cuts, 1 rework | 50 | Every rule holds |
| `advance` | A hard stop known at Align, a rework can leave its scope | 157 | Every rule holds |
| `away` | Hard stop known at Align, Pascal away | 38 | Every rule holds |
| `fullstop` | Full-stop, merge-only hard stop, Pascal away, 1 rework | 36 | Every rule holds |
| `faults` | No doubt, the merge command fails twice | 404 | Every rule holds |
| `deploy` | 1 PR, the Cook crashes after its deploy | 25 | Every rule holds |
| `dup` | Any message arrives up to twice | 924 | Every rule holds |
| `stop` | Stop, 2 merge failures | 4,526 | Every rule holds |
| `stopfast` | 1 PR, no doubt, Stop | 83 | Every rule holds |
| `stale` | 1 PR, 1 watch finding while frozen | 412 | Every rule holds |
| `reorder` | As `send` with 1 rework, 1 hold, and a receiver that reads any queued message first | 495 | Every rule holds |
| `reorderask` | 1 PR, hard stop in the run, 1 finding, 1 repeated delivery, reordering | 27,103 | Every rule holds |
| `reach` | Most of the environment at once: hard stop, Stop, cut, finding, rework, hold, failure, crash, trunk move | 541,395 | Every rule holds. The longest run, about 3 minutes, so only the recording checks it |
| `race` | 1 PR, a trunk commit can land between the trunk check and the merge command | 17 at the error | Open: `MergesOnCheckedTrunk` breaks (M-L4) |

Bounds shared by every scenario: at most 3 versions of shipped behavior (2 in `reach`), 1 crash and 1 trunk commit. A third PR, a native stack, a second Stop or a longer chain of Fix rounds is not explored.

### Rule by rule, as written against fixed

Same spec, same bounds, with three widenings in phase C: `stop` gained 2 merge failures, `reorderask` gained 1 repeated delivery, and `reach` became a scenario with every rule. `reach` moves trunk only while the Cook waits, so M-L4 stays in `race` alone.

| Rule | Route as written | Fixed route |
|---|---|---|
| `MergesWhatWasReviewed` | Broken in `stale` (M-L1) | Holds |
| `DecisionCoversItsHeads` | Broken in `stale` (M-L1) | Holds |
| `FixIsReported` | Broken in `stale` and `send` (M-L7) | Holds |
| `StopVoidsUnusedApproval` | Broken in `stopwritten` (M-L2) | Holds |
| `StackLandsWhole` | Broken in `stopwritten` (M-L3) | Holds |
| `BatchEnds` | Broken in `reorder` and `reorderask` (M-L8), and after a failed merge past Stop (M-L12, found in phase C) | Holds |
| `MergesOnCheckedTrunk` | Broken in `race` (M-L4) | Still broken in `race`: open |
| The other 10 rules | Hold | Hold |

No rule is broken by the fix.

An Astra review after phase C tightened three rules. `DecisionCoversItsHeads` compares freeze numbers, not shipped behavior, so a `🔀 Merge` for an older freeze with the same behavior breaks it too. `StackLandsWhole` reads the outcome: a Stop read while the stack lands breaks it when the batch ends with part of the stack landed and no merge failed after that Stop. `FaultReachesPascal` covers a second failure before Stop, since after Stop a failed merge ends the landing (`sop/cook-run.md:104`).

## Mutations

Each mutation sets rules FALSE on a holding scenario and names what TLC must report. All 30 report what they name; one breaks nothing and says why. Each rule has a mutation.

| Kind | Mutations |
|---|---|
| Seeds from git history | `away` without `RAdvance` breaks `BatchEnds` (`5d1e7bcd`). `fullstop` without `RDefer` breaks `BatchEnds` (`6cb19af9`). `send` without `RDefaultSend` breaks `FullSendUnlessAsked` (`3a7084ff`) |
| Synthetic safety seed | `hardstop` without `RHcWaitsPascal` breaks `NoMergeOpenHardStop`. History holds no safety fix of this machine |
| Counterexamples as written | 9, by lead below |
| Every other rule | 17, as phase B, with `RWithdrawOnFail` replaced by `faults` without `RWithdrawAfterMerging`. One of them breaks nothing, below |
| Breaks nothing | `reorderask` without `RWithdrawAsk`: the ask left open names the withdrawn freeze, so Pascal's answer becomes a `🔀 Merge` the Cook ignores. The withdrawal notice spares Pascal an obsolete question, and no rule tracks his time |

## Seeded bugs

| Fix SHA | Parent SHA | What the parent text lacked | Rule switched off | Caught by TLC | Caught by the suite |
|---|---|---|---|---|---|
| `5d1e7bcdf7f6e21e81e5f3679f2c419980a8a2cc` | `51c7506f18b15d4d41e6cc8db15eccfa02bb57fc` | Align drafted no advance authorization for a gate exception the cards would hit | `RAdvance` in `away` | `BatchEnds` fails: the Head Chef asks an absent Pascal | `away-RAdvance-BatchEnds` |
| `6cb19af909dda16cd20813bc6ca5dfac28a8c09b` | `89a5de124cd0d78e98494194296bfbce3c982485` | Full-stop counted a merge-only hard stop as open | `RDefer` in `fullstop` | `BatchEnds` fails | `fullstop-RDefer-BatchEnds` |
| `3a7084ffdd4911216428678e424e0d16ae8fbb93` | `c5c52e0a412a8e708e95c9ba3cf73896e73cd658` | The default delivery mode was full-stop | `RDefaultSend` in `send` | `FullSendUnlessAsked` breaks | `send-RDefaultSend-FullSendUnlessAsked` |
| none (synthetic) | none | The Head Chef sends `🔀 Merge` while a hard stop is open | `RHcWaitsPascal` in `hardstop` | `NoMergeOpenHardStop` breaks | `hardstop-RHcWaitsPascal-NoMergeOpenHardStop` |

The suite is `check_models.py`, so "caught by TLC" and "caught by the suite" are the same run. `MergeDecision.tlc/` keeps the full trace of each seed.

## Counterexamples, red and green

For a model trace, the red test is the scenario with the rule of the fix switched off. It breaks the rule it names before and after the prose fix, because it replays the route as written. The prose fix is red-green in the anchor test: `test_the_prose_of_each_anchored_rule_is_still_there` failed before the fix and passes after it. `MergeDecision.tlc/<mutation>.out` holds each full trace.

| Lead | Red test, route as written | Green test, fixed route |
|---|---|---|
| M-L1, a `🔀 Merge` for an older ready merges heads nobody decided | `stale-RFreezeNumbers-MergesWhatWasReviewed`, `stale-RFreezeNumbers-DecisionCoversItsHeads` | `stale` holds |
| M-L7, Fix or a rebase after `🔀 Batch merging` leaves the Head Chef on 🔀 | `stale-RWithdrawAfterMerging-FixIsReported`, `faults-RWithdrawAfterMerging-FixIsReported`, `send-RWithdrawAfterMerging-FixIsReported` | `stale`, `faults` and `send` hold |
| M-L2, Stop after `🔀 Batch merging` still merges | `stop-RStopVoidsAnnounced-StopVoidsUnusedApproval` | `stop` holds |
| M-L3, Stop leaves a plain stack half landed | `stop-RLandWholeStack-StackLandsWhole` | `stop` holds |
| M-L8, a reordered withdrawal erases a newer ready | `reorder-RFreezeNumbers-BatchEnds`, `reorderask-RFreezeNumbers-BatchEnds` | `reorder` and `reorderask` hold |
| M-L12, a merge that fails after Stop sends the Cook to a ready nobody answers | `stop-RStopEndsLanding-BatchEnds` | `stop` holds |
| M-L4, a trunk commit between the trunk check and the merge command | `race-open-MergesOnCheckedTrunk` | None: open |

M-L8 needed more than names. A first fix named the heads in each message and the Head Chef ignored a withdrawal for other heads. TLC broke `BatchEnds` on `reorderask` in 8 states: the Head Chef read the ready for the new heads, then the ready for the old heads, which replaced the Pascal ask, then the old withdrawal, which cleared it. Heads have no order. A freeze number has one, and the Head Chef that keeps the latest freeze ignores the older ready.

M-L12 is new. TLC found it when `reach` first ran with every rule: after Stop, the second PR of a plain stack fails to merge, the Cook enters Fix, freezes new heads and sends `🍽️ Batch ready`, and the Head Chef, which clears merge items after Stop (`sop/head-chef.md:179`), never answers. `RStopEndsLanding` sends the Cook to Closing instead.

M-L4 stays open, as the launch message allowed. It needs a commit from outside the run (`minestrone.md:238`) or a batch whose real diff left its Align file list. Only a repository setting closes it, such as a required up-to-date branch or a merge queue, and the run changes no repository setting. No sentence of the route closes the window between a fetch and a merge command. `[[open]]` keeps its trace and fails once something closes it.

The red and green runs:

- Red, at `9d65e8d9`, the commit before the prose fix: `just check --only brigade-minestrone-models` gave `2 failed, 65 passed, 1 skipped in 39.62s`. The failures were the anchor test, `playbooks/minestrone/minestrone.md no longer says what RFreezeNumbers models`, and the summary test, before the first recording
- Green, at `e14fbe9d`, after the prose fix: the same command exits 0 in 25 to 27 seconds, every test passing

## Reachability

Each non-initial state has an invariant that says it is never reached, and TLC violates all 20. Seventeen run on `reach`, `ReachFault` and `ReachHcFault` on `faults`, and `ReachFullStopReady` on `fullstop`. The states: the Cook phases served, announced, landing, deploying, fix, fault and closing, done as delivered and done as stopped. The Head Chef phases served, merging, merged and final. An open ask, a hold, a fault with the Head Chef, Stop read by the Cook, a rebase after a trunk commit, a Cook crash and a ready full-stop batch.

## Check

`just check --only brigade-minestrone-models` reproduces every scenario, mutation, reachable state, open counterexample and anchor. The row in `scripts/check.py` runs `check_models.py` with pytest and reads the statechart pins, as `rolling-wave-models` does. It took 27 to 40 seconds on a 20-thread machine. The recording took 3 minutes 6 seconds, most of it `reach`.

`BRIGADE_MODELS_RECORD=1 just check --only brigade-minestrone-models` also rewrites `MergeDecision.tlc/`: `summary.md`, and the full TLC output of each counterexample and seed. It runs `reach` too.

The runner checks every `<Model>.<scenario>.cfg` and every `<Model>.mutations.toml` of the folder, so the wave-cycle models plug in with no change to it. It copies the TLC and Java code of `authoring/andy/rolling-wave-planning/scripts/tests/model/check_models.py` instead of importing it. Each skill compiles and installs alone, so a cross-skill import would tie `brigade-mode` to a file of `rolling-wave-planning`.

Phase B committed 422 files, mostly raw TLC output. Phase C keeps `summary.md` and the traces of the 9 counterexample mutations, the 4 seeds and the open M-L4. The compile step copies the model folder into `skills/brigade-mode/`, as it does for `rolling-wave-planning`.

## Not modeled, not swept, not run

- Not run: no minestrone run was driven, replayed or read. Every counterexample is model-checked only
- Not modeled: leads M-L5, M-L6, M-L9 and M-L10. Deploy classes, the release, `Cards merged`, a required check that stays unconfirmed, the trunk check before each later PR of a plain stack, a watch finding while a stack lands, a Head Chef crash, a Cook replacement as its own actor, a second batch as a full Cook
- Not swept: a native stack (`Native = TRUE`), a third PR, a second Stop, a longer Fix chain. History before `894016af` (#1055). `minestrone.md`'s `diagram.md` and `docs/` as evidence
- Not checked by `just check`: `reach` with every rule, about 3 minutes. The recording checks it
- The Watchdog, the wave cycle and the QA item stay outside this machine
