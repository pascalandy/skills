# WaveCycle: TLC runs

Written by `check_models.py` with `BRIGADE_MODELS_RECORD=1`. A broken run stops at its first error, so its state count is partial. Each `.out` file holds the full TLC output of a counterexample, a seeded bug or a run whose verdict differs from what it expects.

| Run | Kind | Expects | Verdict | Distinct states | Depth |
|---|---|---|---|---|---|
| `WaveCycle.base` | holds | nothing | nothing | 9629 | 38 |
| `WaveCycle.carry` | holds | nothing | nothing | 20061 | 38 |
| `WaveCycle.crash` | holds | nothing | nothing | 11371 | 35 |
| `WaveCycle.faults` | holds | nothing | nothing | 99954 | 41 |
| `WaveCycle.fullstop` | holds | nothing | nothing | 122 | 15 |
| `WaveCycle.fullstopDemo` | holds | nothing | nothing | 415 | 17 |
| `WaveCycle.gate` | holds | nothing | nothing | 4345 | 35 |
| `WaveCycle.nodefer` | holds | nothing | nothing | 3287 | 34 |
| `WaveCycle.refused` | holds | nothing | nothing | 9629 | 38 |
| `WaveCycle.reqa` | holds | nothing | nothing | 11993 | 37 |
| `WaveCycle.stop` | holds | nothing | nothing | 7003 | 35 |
| `WaveCycle.timeout` | holds | nothing | nothing | 3287 | 34 |
| `base-RReadyWave-StartsInReadyWave` | mutation | StartsInReadyWave | StartsInReadyWave | 8 | 3 |
| `base-ROnePo-OnePoAtATime` | mutation | OnePoAtATime | OnePoAtATime | 199 | 11 |
| `crash-RRetryCheck-OnePoAtATime` | mutation | OnePoAtATime | OnePoAtATime | 7 | 4 |
| `base-RDemoFromPlan-DemoAfterWave` | mutation | DemoAfterWave | DemoAfterWave | 762 | 15 |
| `base-RDemoNoPo-DemoAfterWave` | mutation | DemoAfterWave | DemoAfterWave | 709 | 14 |
| `base-RDemoStop-ReviewStarts` | mutation | a property | a property | 2910 | partial |
| `base-RTrimRelaunch-Ends` | mutation | a property | a property | 2116 | partial |
| `base-RQaOnMerge-QaStartsOnMerge` | mutation | QaStartsOnMerge | QaStartsOnMerge | 10 | 6 |
| `gate-RQaPassGate-GateNeedsPass` | mutation | GateNeedsPass | GateNeedsPass | 49 | 9 |
| `base-ROneQaSlot-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 3626 | 20 |
| `carry-ROneQaSlot-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 9354 | 20 |
| `base-ROneQaSlot-EpicClosesClean` | mutation | EpicClosesClean | EpicClosesClean | 12126 | 30 |
| `crash-RQaRetryCheck-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 77 | 9 |
| `timeout-RQaConfirmStop-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 50 | 9 |
| `crash-RKeepFindings-NoFindingLost` | mutation | NoFindingLost | NoFindingLost | 28 | 7 |
| `base-RFindingJoinsReview-nothing` | mutation | nothing | nothing | 9651 | 38 |
| `nodefer-RPoClosesEpic-EpicClosesClean` | mutation | EpicClosesClean | EpicClosesClean | 138 | 11 |
| `fullstopDemo-RFullStopLaunch+RDemoFromPlan-NeedsMergedCode` | mutation | NeedsMergedCode | NeedsMergedCode | 57 | 9 |
| `fullstop-RFullStopQa-Ends` | mutation | a property | a property | 82 | partial |
| `fullstop-RFullStopQa+RQaOnMerge-NeedsMergedCode` | mutation | NeedsMergedCode | NeedsMergedCode | 28 | 8 |
| `fullstop-RFullStopNoReview-OneCookPerTask` | mutation | OneCookPerTask | OneCookPerTask | 111 | 12 |
| `base-RDeferCut-DeferredStaysCut` | mutation | DeferredStaysCut | DeferredStaysCut | 28 | 8 |
| `base-RDeferNoQa-DeferredStaysCut` | mutation | DeferredStaysCut | DeferredStaysCut | 104 | 10 |
| `base-RDeferStopWaiters-ReviewStarts` | mutation | a property | a property | 2898 | partial |
| `base-RReviewGate-ReviewSeesFinalWave` | mutation | ReviewSeesFinalWave | ReviewSeesFinalWave | 8 | 5 |
| `stop-RStopNoLaunch-NothingStartsAfterStop` | mutation | NothingStartsAfterStop | NothingStartsAfterStop | 7 | 3 |
| `stop-RStopMarks-Ends` | mutation | a property | a property | 3104 | partial |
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
| `NotTrimRun` | reach | NotTrimRun | NotTrimRun | 516 | 13 |
| `NotTrimDone` | reach | NotTrimDone | NotTrimDone | 783 | 14 |
| `NotQaQueued` | reach | NotQaQueued | NotQaQueued | 10 | 6 |
| `NotQaRun` | reach | NotQaRun | NotQaRun | 15 | 7 |
| `NotQaDone` | reach | NotQaDone | NotQaDone | 23 | 8 |
| `NotQaStopped` | reach | NotQaStopped | NotQaStopped | 19 | 7 |
| `NotQa2Run` | reach | NotQa2Run | NotQa2Run | 3065 | 19 |
| `NotReQaPass` | reach | NotReQaPass | NotReQaPass | 432 | 13 |
| `NotHandoffRuns` | reach | NotHandoffRuns | NotHandoffRuns | 2 | 2 |
| `NotTriageRuns` | reach | NotTriageRuns | NotTriageRuns | 16 | 7 |
| `NotReviewRuns` | reach | NotReviewRuns | NotReviewRuns | 188 | 11 |
| `NotPoPending` | reach | NotPoPending | NotPoPending | 2 | 2 |
| `NotPoLost` | reach | NotPoLost | NotPoLost | 4 | 3 |
| `NotQaLost` | reach | NotQaLost | NotQaLost | 40 | 8 |
| `NotDeferred` | reach | NotDeferred | NotDeferred | 28 | 8 |
| `NotCutPending` | reach | NotCutPending | NotCutPending | 28 | 8 |
| `NotFindings` | reach | NotFindings | NotFindings | 11 | 6 |
| `NotEpicClosed` | reach | NotEpicClosed | NotEpicClosed | 2074 | 18 |
| `NotWave2Active` | reach | NotWave2Active | NotWave2Active | 1124 | 15 |
| `NotWave2Aligned` | reach | NotWave2Aligned | NotWave2Aligned | 1542 | 16 |
| `NotProjectDone` | reach | NotProjectDone | NotProjectDone | 5230 | 24 |
| `NotStopped` | reach | NotStopped | NotStopped | 3 | 2 |
| `NotClosed` | reach | NotClosed | NotClosed | 6477 | 26 |
| `NotLinkDown` | reach | NotLinkDown | NotLinkDown | 3 | 2 |
| `NotOpenPr` | reach | NotOpenPr | NotOpenPr | 12 | 6 |
| `NotDeferredMerged` | reach | NotDeferredMerged | NotDeferredMerged | 54 | 9 |
