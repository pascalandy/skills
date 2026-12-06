# Wave cycle at the Head Chef: state bugs of the minestrone route, found and removed

Phase B modeled the machine and found the counterexamples (launch attempt `minestrone-sm-B1-1`). Phase C replayed them as failing checks, fixed the route and checked the same spec on the fixed route (`minestrone-sm-C1-1`). Written for Pascal, and for the next agent who edits the route and needs the check to refuse a defect that comes back.

## Scope and SHAs

The machine is the Head Chef's enforcement of a rolling-wave plan in the `minestrone` route of `brigade-mode`. It decides which batch, QA item, demo batch and Product Owner task may start, from which registry state, and when a wave ends.

- Route as written: `37fc20112c403833e4660ae35281d8e34367d684`, `origin/main` when phase B started
- Phase B model: `7d3a7346afcbbda3fc42dda29aad2adb0fef80b8`
- Red run: `c1f3fb41` before the stack, `5f483ab1` after it, the spec with every phase C rule FALSE
- Route fix: `da09e071`, `dd752827` and `e91d4dcd`, which were `6427a581` and `8cbf58f7` before the first rebase, then the fixes of review round 1. Citations of the route below are `path:line` at the head of the branch, under `authoring/andy/brigade-mode/playbooks/minestrone/`
- Branch `brigade-minestrone-wave-cycle`, rebased on `f4c7b5036f08c1c6e4ad9575b94d7392253ba149`, the head of `brigade-minestrone-merge-decision` (PR 1338) on `origin/main` `e1227a1accc58398c307997261096871aa1b691a`. Of the files under `brigade-mode` and `rolling-wave-planning`, main changed only `sop/qa.md`, which no citation or anchor names by line. No route line that this report or the spec cites moved, and none of them is a line PR 1338 rewrote

Three kinds of evidence stay separate. **src** means read from source. **mc** means model-checked by TLC. **run** means run against the real thing: a real plan, real issues or a real registry.

## What changed in the route

Each change removes a state or a stored value where it could. The prose diff on PR 1338's head is 19 lines changed in 4 files.

| Counterexample | Route change | Rule constant |
|---|---|---|
| C1 demo before a triage task | The `WNN-DEMO` batch stores no dependencies (`sop/head-chef.md:8`). Launch runs `plan_graph.py --ready` on a graph written from `plan/` at `origin/HEAD`, and, once `--ready` names only blockers in another repository, checks each with `gh issue view` (`sop/head-chef.md:15`). It runs the check while no Product Owner task runs and launches the batch before it starts one. A trimmed demo keeps its own launch (`sop/head-chef.md:15`). The Head Chef runs this one script of rolling-wave-planning and does not load the skill (`sop/head-chef.md:8`) | `RDemoFromPlan`, `RDemoNoPo` |
| C2, C3 carried QA task run twice | A QA task keeps one slot `qa-<q>` for the run, also when a wave review carries it (`sop/head-chef.md:65`) | `ROneQaSlot` |
| C4 lost QA taskId write | "Before a retry, check whether a launch already created the QA agent", as for a Cook and a Product Owner (`sop/head-chef.md:72`) | `RQaRetryCheck` |
| C5 lost pending finding | `[[forProductOwner]]` in `watch.toml` holds each finding, Cook report or answer that waits for a Product Owner task (`sop/head-chef.md:3`). The rebuild restores it (`sop/head-chef.md:46`). Launch messages give it as `Inputs` (`sop/head-chef.md:155`) | `RKeepFindings` |
| C6 false QA failure | The first failure also asks the Head Chef to confirm the agent stopped acting, one clause in a sentence C4 already changed (`sop/head-chef.md:72`) | `RQaConfirmStop` |
| C7, Q-W2 (a) | No wave review under full-stop. The run closes after the first wave (`sop/head-chef.md:114`, `diagram.md:177`). The full-stop branch of the trimmed demo request goes, since it can no longer run (`sop/product-owner.md:12`) | `RFullStopNoReview` |
| Q-W1 (b) | While a wave review is due, new work goes in its `Inputs` (`sop/head-chef.md:115`). The QA handoff and the wave feedback send their work under that row (`sop/head-chef.md:78`, `sop/head-chef.md:105`). The Product Owner runs Procedure C on it inside the wave review (`sop/product-owner.md:22`) | `RFindingJoinsReview` |

`minestrone.md` changes two rows: `🧪 QA findings` and the `QA item` row of Decisions send QA findings and the re-QA task through the `triage` row (`minestrone.md:138`). `diagram.md:156` now shows the demo launch condition. No shared file of `brigade-mode` changed, so the older routes behave as before (src).

## Intended rules

Unchanged from phase B. Safety rules must never break, liveness rules must hold in the end.

1. Safety. No Cook starts a task of a wave before a Product Owner reported that wave ready (`StartsInReadyWave`)
2. Safety. Two Product Owner tasks never change one repository's plan at once (`OnePoAtATime`)
3. Safety. The demo batch never starts before every task of its wave's committed plan merged (`DemoAfterWave`)
4. Safety. One QA task has at most one QA agent at a time (`OneQaAgent`)
5. Safety. A batch that waits on a QA item starts only after a passing verdict, of the QA task or of its re-QA task (`GateNeedsPass`)
6. Safety. An epic closes only under the closure rule of the plan (`EpicClosesClean`)
7. Safety. Nothing that needs merged code starts without it (`NeedsMergedCode`)
8. Safety. A deferred card is cut from its Cook, and nothing that tests it starts (`DeferredStaysCut`)
9. Liveness. Each wave review starts once every batch of the wave is final (`ReviewStarts`)
10. Timing invariant. A QA item is registered when its cards merge (`QaStartsOnMerge`)
11. Safety and liveness. No finding is lost, and each reaches a Product Owner (`NoFindingLost`, `FindingsReachPo`)
12. PM items. Not modeled (lead W-L12)
13. Liveness. The run ends with the final report (`Ends`)
14. A. Safety. A wave review starts only when its wave is final and no QA agent of it acts (`ReviewSeesFinalWave`)
15. B. Safety. No task gets a second Cook (`OneCookPerTask`)
16. C. Safety. Nothing starts after Stop (`NothingStartsAfterStop`)
17. D. Safety. Once a Product Owner task took the finding of a rejected verdict, the plan holds the re-QA task (`RejectionGetsReQa`). Checked in `gate` and `reqa`, the scenarios where QA can reject
18. E. Safety. Under full-stop, the final report comes after the first wave was aligned and each of its batches is final, with no wave review and its QA item stopped (`FullStopClosesAfterWave1`). Checked in `fullstop` and `fullstopDemo`

## The spec

`authoring/andy/brigade-mode/scripts/tests/model/WaveCycle.tla`. The universe is phase B's: wave 1 with tasks `a`, `b` and demo `d`, fix task `c`, wave 2 with task `e`, QA task `q` that verifies `a` and gates `b`. Each rule of the route is a constant `R<Name>`, TRUE in every scenario. Phase C added seven rule constants (table above) and removed the five `Fix` constants and the `QW1` and `QW2` options. Review round 1 added `RDemoNoPo`. Each action cites its line of the fixed route.

Model changes besides the rules (mc):

- `QaRuns(w)` now reads the QA item that the plan holds in wave `w`, whatever slot runs it. Phase B read the slot registered in wave `w`. A carried QA task running from its wave-1 slot would otherwise not hold the wave-2 review. The as-written verdicts do not change: the red run breaks the same rules phase B reported
- The re-QA task `r` (`rq`): after a rejection, the Product Owner task that takes the finding adds it, batch `b` waits on its passing verdict, and it passes once `c` merged. Its slot is not modeled. This ends the deadlock of phase B's `gate` scenario, so `gate` now checks liveness too. With no gate, a rejection can come once every batch is final, and then the wave review takes it as an input and adds the re-QA task (`sop/head-chef.md:115`, `minestrone.md:138`). Scenario `reqa` reaches that path: with the review's re-QA line replaced by `rq' = rq`, TLC breaks `RejectionGetsReQa` in `reqa`, 3,789 states, depth 18; with the triage's re-QA line replaced the same way, it breaks the rule in `gate`, 89 states (mc). Only the anchor on the re-QA sentence of `minestrone.md:138` keeps the prose. A Product Owner task adds `r` only when no finding waits at its end. A rejection that came while it ran waits for the next triage, which adds `r`, so `b` stays queued meanwhile. The same holds when the task took the rejection and a Cook's report came before it ended: `r` comes one triage later. A probe property, `[](verdict = "fail" /\ qaFound => <>(rq # "none" \/ stopped))`, holds in `reqa` and `gate` (mc), but is not part of the check. Review loop 3 found that a triage started by a Cook's report added `r` for a rejection it never received
- `Close` also waits until a QA item whose card is delivered is registered, reported or stopped (`sop/head-chef.md:183`). Review loop 3 found that a full-stop run could close before its QA item was marked stopped, and that no check pinned the first wave: with `aligned >= 1` of `Close` weakened to `aligned >= 0`, TLC now breaks `FullStopClosesAfterWave1` in `fullstop` at depth 2, and with `Quiet` taking queued batches under full-stop, in `fullstopDemo` at depth 6 (mc)
- The demo batch reads its blockers as `PlanBlockers(w)`, every task of its wave in the plan, finished when the issue closed as completed, which is what `--ready` reads. Without `RDemoFromPlan`, Align stores them as phase B modeled
- The demo check and its launch are two steps, with the demo slot `checked` between them, and the Head Chef starts no Product Owner task in between. Without `RDemoNoPo`, a triage that runs during the check adds a blocker before the launch, and TLC breaks `DemoAfterWave` in `base`, 709 states, depth 14. Review round 1 found this race

Not modeled: phase B's list (batches of several cards, more than two waves, Product Owner failure, replacement and split, series batches and `max-parallel`, PM items, the Watchdog, the feedback round, the GUI reservation, the evidence handshake, the record Cook, the merge decision, a late `Cards merged`, W-L11). Also not modeled: a blocker in another repository, a graph file the Product Owner has not yet written, and the re-QA task's own slot.

## TLC on the fixed route

TLC 1.7.4 and Java temurin-25 from the statechart pins through mise, `-workers 1`. Weak fairness on every Head Chef step, Cook step, QA done, Product Owner done, re-QA done and link restore. No fairness on a discovery, a link outage, a lost write, a rebuild, a QA failure or Stop. Each scenario ran once with every rule and deadlock checking on, as the shared check runs it, and, in phase C before the stack, once per rule. Every rule holds in every scenario (mc).

| Scenario | What it adds to `base` | Distinct states | Depth |
|---|---|---|---|
| `base` | Full-send, gate on `b`, findings, deferral | 9,629 | 38 |
| `nodefer` | No deferral | 3,287 | 34 |
| `carry` | QA link can go down, no gate, no deferral | 20,061 | 38 |
| `crash` | One lost Head Chef write | 11,371 | 35 |
| `timeout` | One QA attempt looks failed while it acts | 3,287 | 34 |
| `stop` | Pascal can say Stop | 7,003 | 35 |
| `gate` | QA can reject, re-QA task | 4,345 | 35 |
| `reqa` | QA can reject, no gate, no deferral: a wave review can take the rejection | 11,993 | 37 |
| `fullstop` | Full-stop | 122 | 15 |
| `fullstopDemo` | Full-stop, no gate | 415 | 17 |
| `faults` | Flaky link, lost write and false QA failure at once | 99,954 | 41 |

Phase B's `fullstopB`, `qw1a`, `qw1c` and `qw1any` scenarios are gone. The options Pascal did not choose are mutations or were dropped (see the comparison). Phase B's `fixed` became `faults`.

The shared runner records one row per TLC run in `authoring/andy/brigade-mode/scripts/tests/model/WaveCycle.tlc/summary.md`, with the full output of each counterexample and each seed beside it.

## Rule-by-rule comparison

Same spec, same bounds, phase C rules FALSE (red, `c1f3fb41`) against TRUE (green, `8cbf58f7`) (mc).

| Rule | As written | Fixed | Result |
|---|---|---|---|
| 1 `StartsInReadyWave` | holds | holds | unchanged |
| 2 `OnePoAtATime` | holds | holds | unchanged |
| 3 `DemoAfterWave` | broken in 9 of 10 scenarios | holds | fixed |
| 4 `OneQaAgent` | broken in `base`, `carry`, `crash`, `timeout`, `faults` | holds | fixed |
| 5 `GateNeedsPass` | holds | holds | unchanged |
| 6 `EpicClosesClean` | broken in `base`, `carry`, `faults` | holds | fixed |
| 7 `NeedsMergedCode` | holds | holds | unchanged |
| 8 `DeferredStaysCut` | holds | holds | unchanged |
| 9 `ReviewStarts` | holds | holds | unchanged |
| 10 `QaStartsOnMerge` | holds | holds | unchanged |
| 11 `NoFindingLost` | broken in `crash`, `faults` | holds | fixed |
| 11 `FindingsReachPo` | holds | holds | unchanged |
| 13 `Ends` | holds | holds | unchanged |
| A `ReviewSeesFinalWave` | holds | holds | unchanged |
| B `OneCookPerTask` | broken in `fullstop`, `fullstopDemo` | holds | fixed |
| C `NothingStartsAfterStop` | holds | holds | unchanged |

No rule is broken by the fix. One rule became redundant in the model: with `RDemoFromPlan`, the demo batch waits for closed issues, which full-stop never gives, so `RFullStopLaunch` alone no longer guards it. In the route, the full-stop launch rule still guards every other batch that needs merged code, which the model does not represent. The seed of `6cb19af9` therefore switches off both rules.

Q-W1: the mutation that removes `RFindingJoinsReview` breaks no rule, 9,651 distinct states (mc). That matches phase B: the options differ in cost, not in safety. TLC proves nothing about this rule: only its anchors keep its sentences in the route. Options (a) and (c) are not in the spec any more.

## Counterexamples: red before, green after

Each counterexample is a mutation of `WaveCycle.mutations.toml` with a `finding` line: the scenario with its phase C rule FALSE breaks the rule it names. At `c1f3fb41` the scenario itself breaks it. At `8cbf58f7` the scenario holds and the mutation still breaks it. On the stack, `check_models.py` runs each mutation and fails unless TLC reports that rule, which is the red half (mc). Its trace is `WaveCycle.tlc/<scenario>-<rule off>-<rule broken>.out`.

| ID | Mutation | Red at `c1f3fb41`, scenario | Green at `8cbf58f7`, scenario | Mutation at `8cbf58f7` |
|---|---|---|---|---|
| C1 | `base`, `RDemoFromPlan` off | `DemoAfterWave` broken, 761 states | holds | breaks `DemoAfterWave`, 762 states, depth 15 |
| C2 | `base`, `ROneQaSlot` off | `OneQaAgent` broken, 2,446 states | holds | breaks `OneQaAgent`, 3,628 states |
| C2 | `carry`, `ROneQaSlot` off | `OneQaAgent` broken, 5,429 states | holds | breaks `OneQaAgent`, 8,204 states |
| C3 | `base`, `ROneQaSlot` off | `EpicClosesClean` broken, 10,581 states | holds | breaks `EpicClosesClean`, 11,774 states |
| C4 | `crash`, `RQaRetryCheck` off | `OneQaAgent` broken, 79 states | holds | breaks `OneQaAgent`, 77 states |
| C5 | `crash`, `RKeepFindings` off | `NoFindingLost` broken, 28 states | holds | breaks `NoFindingLost`, 28 states |
| C6 | `timeout`, `RQaConfirmStop` off | `OneQaAgent` broken, 50 states | holds | breaks `OneQaAgent`, 50 states |
| C7 | `fullstop`, `RFullStopNoReview` off | `OneCookPerTask` broken, 111 states | holds | breaks `OneCookPerTask`, 111 states |

C1 also has an executable test, because the fixed route calls a script at Launch. `authoring/andy/brigade-mode/scripts/tests/test_demo_ready.py` drives `plan_graph.py` the way the Head Chef does: it writes the graph of the wave file in a copy of `plan/`, then pipes the issue list into `--ready`. Three tests:

- The C1 plan. `E01-T01` and `E01-T02` merged, the QA task passed with a finding, and its triage added `E01-T03`. Every blocker that Align saw is closed, and `--ready` answers `blocked` with "waits for E01-T03 (#103)". It answers `ready` once `E01-T03` closes
- A blocker in another repository, as in a real plan (see "Run against real plans"). While `E01-T02` is open, `--ready` names both blockers, so the Head Chef waits. Once `E01-T02` closes, it names only the blocker in another repository, which the route sends to `gh issue view`
- A Hypothesis stateful test. Its rules are `TriageAddsFix` and `CookMerge` of the spec, and its invariant is `DemoAfterWave` with its converse: the demo is ready exactly when every task of the wave closed. 20 examples of up to 6 steps

These tests pass at `c1f3fb41` too. The script answered correctly before the fix, and the route did not call it. The red half of C1 is the model, as phase B predicted. C2 to C7 have no executable surface (see below), so they stay model-checked only.

## Seeded bugs from git history

Each seed puts back the defect that a past fix removed. TLC catches each one at `8cbf58f7`, and the check catches each one as a mutation (mc). Traces are in `WaveCycle.tlc/`.

| Fix SHA | Parent SHA | Rules off | Scenario | TLC reports |
|---|---|---|---|---|
| `37fc20112c403833e4660ae35281d8e34367d684` | `e9a87b5b4fc5c5127ae2a0a28caa8ec9845d5d65` | `RPoClosesEpic` | `nodefer` | `EpicClosesClean` violated, 138 states |
| `9a09581a39c112e2fd2fb1fb58f24b5d8251f30f` | `319c726a35926e897220ad53268b5f6f01f57172` | `RDemoStop` | `base` | `ReviewStarts` violated |
| `53a5feca9006a348de3bbf832472c04150a132e5` | `862cb310281207e3240d4938e2be3e710b49c229` | `RQaOnMerge` | `base` | `QaStartsOnMerge` violated, 10 states |
| `6cb19af909dda16cd20813bc6ca5dfac28a8c09b` | `89a5de124cd0d78e98494194296bfbce3c982485` | `RFullStopLaunch`, `RDemoFromPlan` | `fullstopDemo` | `NeedsMergedCode` violated, 57 states |

Every rule constant has a mutation: 27 mutations in all, and each gives what it names. 35 reachability checks, one per non-initial state, each reached (mc). 20 anchors quote the route sentences the rules model.

## Executable surface

- C1: `plan_graph.py --ready` of rolling-wave-planning, the surface that PR 1336 built. The Head Chef runs it at Launch before each `WNN-DEMO` batch. It replaces a stored dependency list that went stale. It is not new code
- C2 to C6: none. Keying the slot by the QA task removes the duplicate state, and the other three are one sentence each. Phase B proposed a `watch.toml` checker. The real registries argue against it: the Head Chefs stored QA slots in at least three shapes, `[[slots]]` entries named `qa-<q>` (3 files), `[qa.qa-<n>]` tables (1 file) and `[[qa]]` entries (1 run, 2 copies). A checker would parse a format the route does not fix (run, key and slot names only)
- C7: none. It is one sentence of the route

No property-based test covers C2 to C7, since there is no surface to drive.

## Run against real plans and registries

Read-only, on 2026-12-06 (run). The Head Chef's new launch check ran on the active wave of two repositories that use wave plans, with their issues from `gh issue list`:

- `pascalandy/mixtape`, `W11-backlog-and-checks`, and `pascalandy/andy-conseils-core`, `W02E-contenu-prive`. Both committed graph files predate PR 1336: `--ready` refuses them, "not a current graph file (KeyError: 'issues')". This is why the route writes the graph from a copy of `plan/` instead of reading the committed graph file
- On a graph written from `plan/` at `origin/HEAD`, both answer. `W11-DEMO` and `W02E-DEMO` are `closed completed`, as those demos ran
- `W02E-DEMO` waits on `E20-T01`, whose issue is `#24 (pascalandy/andy-conseils-website)`. `--ready` answers it `blocked`, "the script reads only `→ #57`". Had the demo been open, the Head Chef would never have launched it. This is why the route checks such a blocker with `gh issue view`

No surface reads `watch.toml`, so no check ran against a real registry. The registries confirm C5 (run, key names only): `[discoveries]` in `/home/pascal/.cache/brigade-5611/head-chef/watch.toml`, `[[queuedQaFindings]]` in `/home/pascal/.local/state/brigade-0541/head-chef/watch.toml`, and `[[pending]]` in `/home/pascal/.cache/brigade-3bfc/head-chef/watch.toml`. Three Head Chefs gave pending work a home the route never named.

## Check and reproduction

The spec, its configs and its mutations live in `authoring/andy/brigade-mode/scripts/tests/model/`. The shared runner `check_models.py` of PR 1338 runs them with no change: each scenario, each mutation, each reachability check and each anchor, a quoted sentence of the fixed route that must stay. The row `brigade-minestrone-models` of `scripts/check.py` also runs `authoring/andy/brigade-mode/scripts/tests/test_demo_ready.py`, with `hypothesis==6.135.0`. One command reproduces both machines:

```sh
just check --only brigade-minestrone-models
```

Measured once each on 2026-12-06, on a 20-core machine, with `time` (run). The row's own pytest command, `-n auto`, took 25.8 s of wall clock at `04b60121` with `MergeDecision` alone, 67 tests. With the wave-cycle files and `test_demo_ready.py` it took 63.1 s, 144 tests, and CPU time went from 3 min 10 s to 9 min 57 s. `just check --only brigade-minestrone-models` took 73.2 s, with uv setup included. On the head rebased on PR 1338's final head, it took 60.1 s before the fixes of review round 1 and 65.6 s after them, measured once each. The row runs only when a change touches `brigade-mode`, `plan_graph.py`, the statechart pins or `scripts/check.py`, so other changes do not pay for it. The heavy `MergeDecision.reach` scenario stays outside the row.

`BRIGADE_MODELS_RECORD=1` rewrites `WaveCycle.tlc/` beside the spec: `summary.md` and the full output of each counterexample and each seed, 13 files. The compile step copies the model folder into `skills/brigade-mode/`, as it does for `MergeDecision.tlc/`. Phase B committed 618 raw outputs and phase C's scratch runner wrote a 495-line matrix with 170 per-rule runs into this folder. Both are gone, since the runner regenerates what it checks.

## What was not modeled, not swept and not run

- Not modeled: the items under "The spec", leads W-L11 to W-L16 and W-L18, rule 12
- Not swept: the Watchdog SOP beyond `sop/watchdog.md:25`, the QA SOP beyond the lines cited, the record Cook path, and Procedure B and C of rolling-wave-planning in full
- Not run: no minestrone run used the fixed route. No T3 delegate ran. C6 still rests on T3 behavior nobody confirmed: a delegate that looks failed while it keeps acting
- Model-checked only: C2 to C7. No executable surface drives them, so no test outside TLC replays them
- Not modeled: a blocker in another repository. `test_demo_ready.py` checks only what `--ready` answers, and nothing runs `gh issue view`
- Not run: the per-rule sweep of phase C (170 runs) on the stacked head; the shared runner checks each scenario with every rule on and each mutation
