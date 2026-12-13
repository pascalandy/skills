# WaveCycle: TLC runs

Written by `check_models.py` with `BRIGADE_MODELS_RECORD=1`. A broken run stops at its first error, so its state count is partial. Each `.out` file holds the full TLC output of a counterexample, a seeded bug or a run whose verdict differs from what it expects.

| Run | Kind | Expects | Verdict | Distinct states | Depth |
|---|---|---|---|---|---|
| `WaveCycle.base` | holds | nothing | nothing | 10843 | 39 |
| `WaveCycle.carry` | holds | nothing | nothing | 23445 | 38 |
| `WaveCycle.crash` | holds | nothing | nothing | 14003 | 37 |
| `WaveCycle.faults` | holds | nothing | nothing | 112830 | 42 |
| `WaveCycle.gate` | holds | nothing | nothing | 5265 | 36 |
| `WaveCycle.nodefer` | holds | nothing | nothing | 4029 | 36 |
| `WaveCycle.refused` | holds | nothing | nothing | 10843 | 39 |
| `WaveCycle.reqa` | holds | nothing | nothing | 13403 | 36 |
| `WaveCycle.stop` | holds | nothing | nothing | 8745 | 37 |
| `WaveCycle.timeout` | holds | nothing | nothing | 4029 | 36 |
| `base-RReadyWave-StartsInReadyWave` | mutation | StartsInReadyWave | StartsInReadyWave | 8 | 3 |
| `base-ROnePlan-OnePlanAtATime` | mutation | OnePlanAtATime | OnePlanAtATime | 199 | 11 |
| `crash-RRetryCheck-OnePlanAtATime` | mutation | OnePlanAtATime | OnePlanAtATime | 7 | 4 |
| `base-RDemoFromPlan-DemoAfterWave` | mutation | DemoAfterWave | DemoAfterWave | 771 | 15 |
| `base-RDemoNoPlanChange-DemoAfterWave` | mutation | DemoAfterWave | DemoAfterWave | 713 | 14 |
| `base-RDemoStop-ReviewStarts` | mutation | a property | a property | 3187 | partial |
| `base-RTrimRelaunch-Ends` | mutation | a property | a property | 2216 | partial |
| `base-RQaOnMerge-QaStartsOnMerge` | mutation | QaStartsOnMerge | QaStartsOnMerge | 10 | 6 |
| `gate-RQaPassGate-GateNeedsPass` | mutation | GateNeedsPass | GateNeedsPass | 49 | 9 |
| `base-ROneQaSlot-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 3754 | 20 |
| `carry-ROneQaSlot-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 9517 | 20 |
| `base-ROneQaSlot-EpicClosesClean` | mutation | EpicClosesClean | EpicClosesClean | 8862 | 26 |
| `crash-RQaRetryCheck-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 77 | 9 |
| `timeout-RQaConfirmStop-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 50 | 9 |
| `crash-RKeepFindings-NoFindingLost` | mutation | NoFindingLost | NoFindingLost | 28 | 7 |
| `base-RFindingJoinsReview-nothing` | mutation | nothing | nothing | 10903 | 39 |
| `nodefer-RVerifiedClosure-EpicClosesClean` | mutation | EpicClosesClean | EpicClosesClean | 323 | 13 |
| `base-RDeferCut-DeferredStaysCut` | mutation | DeferredStaysCut | DeferredStaysCut | 28 | 8 |
| `base-RDeferNoQa-DeferredStaysCut` | mutation | DeferredStaysCut | DeferredStaysCut | 104 | 10 |
| `base-RDeferStopWaiters-ReviewStarts` | mutation | a property | a property | 5680 | partial |
| `base-RReviewGate-ReviewSeesFinalWave` | mutation | ReviewSeesFinalWave | ReviewSeesFinalWave | 8 | 5 |
| `stop-RStopNoLaunch-NothingStartsAfterStop` | mutation | NothingStartsAfterStop | NothingStartsAfterStop | 7 | 3 |
| `stop-RStopMarks-Ends` | mutation | a property | a property | 4464 | partial |
| `refused-RQaFinalReport-QaRunsOnce` | mutation | QaRunsOnce | QaRunsOnce | 24 | 8 |
| `NotBatchQueued` | reach | NotBatchQueued | NotBatchQueued | 6 | 4 |
| `NotBatchRun` | reach | NotBatchRun | NotBatchRun | 8 | 5 |
| `NotBatchMerged` | reach | NotBatchMerged | NotBatchMerged | 10 | 6 |
| `NotBatchDelivered` | reach | NotBatchDelivered | NotBatchDelivered | 14 | 7 |
| `NotBatchStopped` | reach | NotBatchStopped | NotBatchStopped | 28 | 8 |
| `NotDemoRun` | reach | NotDemoRun | NotDemoRun | 248 | 12 |
| `NotDemoStopped` | reach | NotDemoStopped | NotDemoStopped | 104 | 10 |
| `NotDemoChecked` | reach | NotDemoChecked | NotDemoChecked | 145 | 11 |
| `NotTrimAsked` | reach | NotTrimAsked | NotTrimAsked | 323 | 12 |
| `NotTrimRun` | reach | NotTrimRun | NotTrimRun | 517 | 13 |
| `NotTrimDone` | reach | NotTrimDone | NotTrimDone | 787 | 14 |
| `NotQaQueued` | reach | NotQaQueued | NotQaQueued | 10 | 6 |
| `NotQaRun` | reach | NotQaRun | NotQaRun | 15 | 7 |
| `NotQaDone` | reach | NotQaDone | NotQaDone | 23 | 8 |
| `NotQaStopped` | reach | NotQaStopped | NotQaStopped | 29 | 7 |
| `NotQa2Run` | reach | NotQa2Run | NotQa2Run | 3152 | 19 |
| `NotReQaPass` | reach | NotReQaPass | NotReQaPass | 433 | 13 |
| `NotHandoffRuns` | reach | NotHandoffRuns | NotHandoffRuns | 2 | 2 |
| `NotTriageRuns` | reach | NotTriageRuns | NotTriageRuns | 16 | 7 |
| `NotReviewRuns` | reach | NotReviewRuns | NotReviewRuns | 188 | 11 |
| `NotPlanPending` | reach | NotPlanPending | NotPlanPending | 2 | 2 |
| `NotPlanLost` | reach | NotPlanLost | NotPlanLost | 4 | 3 |
| `NotQaLost` | reach | NotQaLost | NotQaLost | 40 | 8 |
| `NotDeferred` | reach | NotDeferred | NotDeferred | 28 | 8 |
| `NotCutPending` | reach | NotCutPending | NotCutPending | 28 | 8 |
| `NotFindings` | reach | NotFindings | NotFindings | 11 | 6 |
| `NotEpicClosed` | reach | NotEpicClosed | NotEpicClosed | 369 | 13 |
| `NotWave2Active` | reach | NotWave2Active | NotWave2Active | 1134 | 15 |
| `NotWave2Aligned` | reach | NotWave2Aligned | NotWave2Aligned | 1562 | 16 |
| `NotProjectDone` | reach | NotProjectDone | NotProjectDone | 5543 | 24 |
| `NotStopped` | reach | NotStopped | NotStopped | 3 | 2 |
| `NotClosed` | reach | NotClosed | NotClosed | 7694 | 27 |
| `NotLinkDown` | reach | NotLinkDown | NotLinkDown | 3 | 2 |
| `NotDeferredMerged` | reach | NotDeferredMerged | NotDeferredMerged | 54 | 9 |
