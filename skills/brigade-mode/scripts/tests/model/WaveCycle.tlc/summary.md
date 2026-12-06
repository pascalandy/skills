# WaveCycle: TLC runs

Written by `check_models.py` with `BRIGADE_MODELS_RECORD=1`. A broken run stops at its first error, so its state count is partial. Each `.out` file holds the full TLC output of a counterexample, a seeded bug or a run whose verdict differs from what it expects.

| Run | Kind | Expects | Verdict | Distinct states | Depth |
|---|---|---|---|---|---|
| `WaveCycle.base` | holds | nothing | nothing | 9245 | 38 |
| `WaveCycle.carry` | holds | nothing | nothing | 18909 | 37 |
| `WaveCycle.crash` | holds | nothing | nothing | 10699 | 34 |
| `WaveCycle.faults` | holds | nothing | nothing | 95922 | 41 |
| `WaveCycle.fullstop` | holds | nothing | nothing | 124 | 15 |
| `WaveCycle.fullstopDemo` | holds | nothing | nothing | 420 | 17 |
| `WaveCycle.gate` | holds | nothing | nothing | 4073 | 34 |
| `WaveCycle.nodefer` | holds | nothing | nothing | 3095 | 33 |
| `WaveCycle.stop` | holds | nothing | nothing | 6811 | 34 |
| `WaveCycle.timeout` | holds | nothing | nothing | 3095 | 33 |
| `base-RReadyWave-StartsInReadyWave` | mutation | StartsInReadyWave | StartsInReadyWave | 8 | 3 |
| `base-ROnePo-OnePoAtATime` | mutation | OnePoAtATime | OnePoAtATime | 199 | 11 |
| `crash-RRetryCheck-OnePoAtATime` | mutation | OnePoAtATime | OnePoAtATime | 7 | 4 |
| `base-RDemoFromPlan-DemoAfterWave` | mutation | DemoAfterWave | DemoAfterWave | 762 | 15 |
| `base-RDemoStop-ReviewStarts` | mutation | a property | a property | 1553 | partial |
| `base-RTrimRelaunch-Ends` | mutation | a property | a property | 1619 | partial |
| `base-RQaOnMerge-QaStartsOnMerge` | mutation | QaStartsOnMerge | QaStartsOnMerge | 10 | 6 |
| `gate-RQaPassGate-GateNeedsPass` | mutation | GateNeedsPass | GateNeedsPass | 49 | 9 |
| `base-ROneQaSlot-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 3628 | 20 |
| `carry-ROneQaSlot-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 8204 | 19 |
| `base-ROneQaSlot-EpicClosesClean` | mutation | EpicClosesClean | EpicClosesClean | 11774 | 30 |
| `crash-RQaRetryCheck-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 77 | 9 |
| `timeout-RQaConfirmStop-OneQaAgent` | mutation | OneQaAgent | OneQaAgent | 50 | 9 |
| `crash-RKeepFindings-NoFindingLost` | mutation | NoFindingLost | NoFindingLost | 28 | 7 |
| `base-RFindingJoinsReview-nothing` | mutation | nothing | nothing | 9267 | 38 |
| `nodefer-RPoClosesEpic-EpicClosesClean` | mutation | EpicClosesClean | EpicClosesClean | 138 | 11 |
| `fullstopDemo-RFullStopLaunch+RDemoFromPlan-NeedsMergedCode` | mutation | NeedsMergedCode | NeedsMergedCode | 57 | 9 |
| `fullstop-RFullStopQa-Ends` | mutation | a property | a property | 84 | partial |
| `fullstop-RFullStopQa+RQaOnMerge-NeedsMergedCode` | mutation | NeedsMergedCode | NeedsMergedCode | 28 | 8 |
| `fullstop-RFullStopNoReview-OneCookPerTask` | mutation | OneCookPerTask | OneCookPerTask | 111 | 12 |
| `base-RDeferCut-DeferredStaysCut` | mutation | DeferredStaysCut | DeferredStaysCut | 28 | 8 |
| `base-RDeferNoQa-DeferredStaysCut` | mutation | DeferredStaysCut | DeferredStaysCut | 104 | 10 |
| `base-RDeferStopWaiters-ReviewStarts` | mutation | a property | a property | 2361 | partial |
| `base-RReviewGate-ReviewSeesFinalWave` | mutation | ReviewSeesFinalWave | ReviewSeesFinalWave | 8 | 5 |
| `stop-RStopNoLaunch-NothingStartsAfterStop` | mutation | NothingStartsAfterStop | NothingStartsAfterStop | 7 | 3 |
| `stop-RStopMarks-Ends` | mutation | a property | a property | 3238 | partial |
| `NotBatchQueued` | reach | NotBatchQueued | NotBatchQueued | 6 | 4 |
| `NotBatchRun` | reach | NotBatchRun | NotBatchRun | 8 | 5 |
| `NotBatchMerged` | reach | NotBatchMerged | NotBatchMerged | 10 | 6 |
| `NotBatchDelivered` | reach | NotBatchDelivered | NotBatchDelivered | 14 | 7 |
| `NotBatchStopped` | reach | NotBatchStopped | NotBatchStopped | 28 | 8 |
| `NotDemoRun` | reach | NotDemoRun | NotDemoRun | 145 | 11 |
| `NotDemoStopped` | reach | NotDemoStopped | NotDemoStopped | 104 | 10 |
| `NotTrimAsked` | reach | NotTrimAsked | NotTrimAsked | 324 | 12 |
| `NotTrimRun` | reach | NotTrimRun | NotTrimRun | 524 | 13 |
| `NotTrimDone` | reach | NotTrimDone | NotTrimDone | 809 | 14 |
| `NotQaQueued` | reach | NotQaQueued | NotQaQueued | 10 | 6 |
| `NotQaRun` | reach | NotQaRun | NotQaRun | 15 | 7 |
| `NotQaDone` | reach | NotQaDone | NotQaDone | 23 | 8 |
| `NotQaStopped` | reach | NotQaStopped | NotQaStopped | 19 | 7 |
| `NotQa2Run` | reach | NotQa2Run | NotQa2Run | 3129 | 19 |
| `NotReQaPass` | reach | NotReQaPass | NotReQaPass | 444 | 13 |
| `NotHandoffRuns` | reach | NotHandoffRuns | NotHandoffRuns | 2 | 2 |
| `NotTriageRuns` | reach | NotTriageRuns | NotTriageRuns | 16 | 7 |
| `NotReviewRuns` | reach | NotReviewRuns | NotReviewRuns | 188 | 11 |
| `NotPoPending` | reach | NotPoPending | NotPoPending | 2 | 2 |
| `NotPoLost` | reach | NotPoLost | NotPoLost | 4 | 3 |
| `NotQaLost` | reach | NotQaLost | NotQaLost | 40 | 8 |
| `NotDeferred` | reach | NotDeferred | NotDeferred | 28 | 8 |
| `NotCutPending` | reach | NotCutPending | NotCutPending | 28 | 8 |
| `NotFindings` | reach | NotFindings | NotFindings | 11 | 6 |
| `NotEpicClosed` | reach | NotEpicClosed | NotEpicClosed | 1680 | 17 |
| `NotWave2Active` | reach | NotWave2Active | NotWave2Active | 1178 | 15 |
| `NotWave2Aligned` | reach | NotWave2Aligned | NotWave2Aligned | 1629 | 16 |
| `NotProjectDone` | reach | NotProjectDone | NotProjectDone | 4546 | 23 |
| `NotStopped` | reach | NotStopped | NotStopped | 3 | 2 |
| `NotClosed` | reach | NotClosed | NotClosed | 5629 | 25 |
| `NotLinkDown` | reach | NotLinkDown | NotLinkDown | 3 | 2 |
| `NotOpenPr` | reach | NotOpenPr | NotOpenPr | 12 | 6 |
| `NotDeferredMerged` | reach | NotDeferredMerged | NotDeferredMerged | 54 | 9 |
