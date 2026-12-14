# Ownership: TLC runs

Written by `check_models.py` with `BRIGADE_MODELS_RECORD=1`. A broken run stops at its first error, so its state count is partial. Each `.out` file holds the full TLC output of a counterexample, a seeded bug or a run whose verdict differs from what it expects.

| Run | Kind | Expects | Verdict | Distinct states | Depth |
|---|---|---|---|---|---|
| `Ownership.transfer` | holds | nothing | nothing | 956 | 17 |
| `transfer-RSender-RightSender` | mutation | RightSender | RightSender | 102 | 8 |
| `transfer-RStopped-OneOwner` | mutation | OneOwner | OneOwner | 18 | 4 |
| `transfer-RSameKey-OneOwner` | mutation | OneOwner | OneOwner | 80 | 8 |
| `transfer-RBindOnce-OneCurrent` | mutation | OneCurrent | OneCurrent | 281 | 10 |
| `transfer-RFreshReceipt-RightSender` | mutation | RightSender | RightSender | 131 | 8 |
| `transfer-RResume-Finishes` | mutation | a property | a property | 296 | partial |
| `NoLateRetry` | reach | NoLateRetry | NoLateRetry | 150 | 9 |
| `NoOvertake` | reach | NoOvertake | NoOvertake | 181 | 9 |
| `NoIntentRecovery` | reach | NoIntentRecovery | NoIntentRecovery | 732 | 13 |
| `NoInFlightRecovery` | reach | NoInFlightRecovery | NoInFlightRecovery | 713 | 13 |
| `NoLaunchRecovery` | reach | NoLaunchRecovery | NoLaunchRecovery | 712 | 13 |
| `NoBindRecovery` | reach | NoBindRecovery | NoBindRecovery | 830 | 14 |
