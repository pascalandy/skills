# MergeDecision: TLC runs

Written by `check_models.py` with `BRIGADE_MODELS_RECORD=1`. A broken run stops at its first error, so its state count is partial. Each `.out` file holds the full TLC output of a counterexample, a seeded bug or a run whose verdict differs from what it expects.

| Run | Kind | Expects | Verdict | Distinct states | Depth |
|---|---|---|---|---|---|
| `MergeDecision.advance` | holds | nothing | nothing | 157 | 19 |
| `MergeDecision.away` | holds | nothing | nothing | 38 | 13 |
| `MergeDecision.deploy` | holds | nothing | nothing | 25 | 11 |
| `MergeDecision.dup` | holds | nothing | nothing | 924 | 17 |
| `MergeDecision.faults` | holds | nothing | nothing | 404 | 28 |
| `MergeDecision.fullstop` | holds | nothing | nothing | 36 | 11 |
| `MergeDecision.hardstop` | holds | nothing | nothing | 50 | 14 |
| `MergeDecision.lost` | holds | nothing | nothing | 24 | 10 |
| `MergeDecision.reach` | heavy | nothing | nothing | 541395 | 48 |
| `MergeDecision.reorder` | holds | nothing | nothing | 495 | 21 |
| `MergeDecision.reorderask` | holds | nothing | nothing | 27103 | 22 |
| `MergeDecision.send` | holds | nothing | nothing | 4318 | 33 |
| `MergeDecision.stale` | holds | nothing | nothing | 412 | 19 |
| `MergeDecision.stop` | holds | nothing | nothing | 4526 | 33 |
| `MergeDecision.stopfast` | holds | nothing | nothing | 83 | 13 |
| `away-RAdvance-BatchEnds` | mutation | a property | a property | 6 | partial |
| `fullstop-RDefer-BatchEnds` | mutation | a property | a property | 6 | partial |
| `send-RDefaultSend-FullSendUnlessAsked` | mutation | FullSendUnlessAsked | FullSendUnlessAsked | 11 | 3 |
| `hardstop-RHcWaitsPascal-NoMergeOpenHardStop` | mutation | NoMergeOpenHardStop | NoMergeOpenHardStop | 25 | 6 |
| `stale-RFreezeNumbers-MergesWhatWasReviewed` | mutation | MergesWhatWasReviewed | MergesWhatWasReviewed | 193 | 9 |
| `stale-RFreezeNumbers-DecisionCoversItsHeads` | mutation | DecisionCoversItsHeads | DecisionCoversItsHeads | 100 | 7 |
| `reorder-RFreezeNumbers-BatchEnds` | mutation | a property | a property | 672 | partial |
| `reorderask-RFreezeNumbers-BatchEnds` | mutation | a property | a property | 4422 | partial |
| `stale-RWithdrawAfterMerging-FixIsReported` | mutation | FixIsReported | FixIsReported | 12 | 3 |
| `send-RWithdrawAfterMerging-FixIsReported` | mutation | FixIsReported | FixIsReported | 23 | 4 |
| `stop-RStopVoidsAnnounced-StopVoidsUnusedApproval` | mutation | StopVoidsUnusedApproval | StopVoidsUnusedApproval | 142 | 7 |
| `stop-RLandWholeStack-StackLandsWhole` | mutation | StackLandsWhole | StackLandsWhole | 195 | 8 |
| `stop-RStopEndsLanding-BatchEnds` | mutation | a property | a property | 4915 | partial |
| `fullstop-RFullStopNoMerge-NoMergeUnderFullStop` | mutation | NoMergeUnderFullStop | NoMergeUnderFullStop | 11 | 4 |
| `advance-RAdvScope-NoMergeOpenHardStop` | mutation | NoMergeOpenHardStop | NoMergeOpenHardStop | 52 | 8 |
| `hardstop-RHardStopGate-NoMergeOpenHardStop` | mutation | NoMergeOpenHardStop | NoMergeOpenHardStop | 10 | 4 |
| `send-RDropNeedsPascal-OnlyPascalDrops` | mutation | OnlyPascalDrops | OnlyPascalDrops | 10 | 3 |
| `reorderask-RWithdrawAsk-nothing` | mutation | nothing | nothing | 27177 | 22 |
| `send-RHeldAsks-ReadyGetsAnswer` | mutation | a property | a property | 2139 | partial |
| `send-RReapprove-MergesWhatWasReviewed` | mutation | MergesWhatWasReviewed | MergesWhatWasReviewed | 86 | 7 |
| `send-RRecheck-MergesWhatWasReviewed` | mutation | MergesWhatWasReviewed | MergesWhatWasReviewed | 98 | 7 |
| `send-RTrunkCheck-MergesOnCheckedTrunk` | mutation | MergesOnCheckedTrunk | MergesOnCheckedTrunk | 23 | 4 |
| `send-RWithdrawOnFix-FixIsReported` | mutation | FixIsReported | FixIsReported | 16 | 4 |
| `faults-RWithdrawAfterMerging-FixIsReported` | mutation | FixIsReported | FixIsReported | 6 | 4 |
| `faults-RFaultTwice-FaultReachesPascal` | mutation | a property | a property | 644 | partial |
| `deploy-RCheckBeforeRetry-DeploysOnce` | mutation | DeploysOnce | DeploysOnce | 12 | 7 |
| `dup-RCountSlots-CountedOnce` | mutation | CountedOnce | CountedOnce | 733 | 13 |
| `stop-RStopClears-NoMergeDecisionAfterStop` | mutation | NoMergeDecisionAfterStop | NoMergeDecisionAfterStop | 30 | 5 |
| `stopfast-RStopCook-StopVoidsUnusedApproval` | mutation | StopVoidsUnusedApproval | StopVoidsUnusedApproval | 40 | 7 |
| `stop-RFinishRunning-OutcomeTellsTruth` | mutation | OutcomeTellsTruth | OutcomeTellsTruth | 449 | 10 |
| `lost-RReconcile-BatchEnds` | mutation | a property | a property | 19 | partial |
| `ReachServed` | reach | ReachServed | ReachServed | 3 | 2 |
| `ReachAnnounced` | reach | ReachAnnounced | ReachAnnounced | 105 | 5 |
| `ReachLanding` | reach | ReachLanding | ReachLanding | 465 | 7 |
| `ReachDeploying` | reach | ReachDeploying | ReachDeploying | 856 | 8 |
| `ReachFix` | reach | ReachFix | ReachFix | 4 | 2 |
| `ReachClosing` | reach | ReachClosing | ReachClosing | 56 | 4 |
| `ReachDelivered` | reach | ReachDelivered | ReachDelivered | 3458 | 11 |
| `ReachStopped` | reach | ReachStopped | ReachStopped | 130 | 5 |
| `ReachHcServed` | reach | ReachHcServed | ReachHcServed | 12 | 3 |
| `ReachHcMerging` | reach | ReachHcMerging | ReachHcMerging | 233 | 6 |
| `ReachHcMerged` | reach | ReachHcMerged | ReachHcMerged | 5141 | 12 |
| `ReachHcFinal` | reach | ReachHcFinal | ReachHcFinal | 270 | 6 |
| `ReachAsk` | reach | ReachAsk | ReachAsk | 12 | 3 |
| `ReachHeld` | reach | ReachHeld | ReachHeld | 1229 | 9 |
| `ReachStopRead` | reach | ReachStopRead | ReachStopRead | 56 | 4 |
| `ReachRebased` | reach | ReachRebased | ReachRebased | 473 | 7 |
| `ReachCrashed` | reach | ReachCrashed | ReachCrashed | 2282 | 10 |
| `ReachFault` | reach | ReachFault | ReachFault | 56 | 8 |
| `ReachHcFault` | reach | ReachHcFault | ReachHcFault | 133 | 12 |
| `ReachFullStopReady` | reach | ReachFullStopReady | ReachFullStopReady | 4 | 2 |
| `race-open-MergesOnCheckedTrunk` | open | MergesOnCheckedTrunk | MergesOnCheckedTrunk | 17 | 5 |
