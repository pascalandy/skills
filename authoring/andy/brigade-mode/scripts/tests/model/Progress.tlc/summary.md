# Progress: TLC runs

Written by `check_models.py` with `BRIGADE_MODELS_RECORD=1`. A broken run stops at its first error, so its state count is partial. Each `.out` file holds the full TLC output of a counterexample, a seeded bug or a run whose verdict differs from what it expects.

| Run | Kind | Expects | Verdict | Distinct states | Depth |
|---|---|---|---|---|---|
| `Progress.race` | holds | nothing | nothing | 173870 | 32 |
| `Progress.recovery` | holds | nothing | nothing | 37 | 8 |
| `recovery-RCompareOnWake-Converges` | mutation | a property | a property | 32 | partial |
| `recovery-RSkipEqual-RenamesStop` | mutation | a property | a property | 34 | partial |
| `race-RReadback-Converges` | mutation | a property | a property | 55411 | partial |
| `race-RFull-ProjectionMatchesProof` | mutation | ProjectionMatchesProof | ProjectionMatchesProof | 105 | 4 |
| `race-RSignoff-ProjectionMatchesProof` | mutation | ProjectionMatchesProof | ProjectionMatchesProof | 67 | 4 |
| `race-RPublished-ProjectionMatchesProof` | mutation | ProjectionMatchesProof | ProjectionMatchesProof | 58 | 4 |
| `race-RIntegration-ProjectionMatchesProof` | mutation | ProjectionMatchesProof | ProjectionMatchesProof | 56 | 4 |
| `race-RCurrent-ProjectionMatchesProof` | mutation | ProjectionMatchesProof | ProjectionMatchesProof | 361 | 6 |
| `race-RTasks-ProjectionMatchesProof` | mutation | ProjectionMatchesProof | ProjectionMatchesProof | 362 | 6 |
| `race-ROpenEpic-ProjectionMatchesProof` | mutation | ProjectionMatchesProof | ProjectionMatchesProof | 169 | 5 |
| `NotRecoveryCut` | reach | NotRecoveryCut | NotRecoveryCut | 2816 | 11 |
| `NotResumed` | reach | NotResumed | NotResumed | 4 | 3 |
| `NotReorderedDuplicate` | reach | NotReorderedDuplicate | NotReorderedDuplicate | 9264 | 13 |
| `NotAddedWork` | reach | NotAddedWork | NotAddedWork | 9362 | 13 |
| `NotReproved` | reach | NotReproved | NotReproved | 57961 | 17 |
| `NotLateOverwrite` | reach | NotLateOverwrite | NotLateOverwrite | 42841 | 16 |
| `NotRepaired` | reach | NotRepaired | NotRepaired | 128736 | 20 |
