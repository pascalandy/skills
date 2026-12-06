# Wave cycle at the Head Chef: model-checked state bugs of the minestrone route

Phase B, machine 1, launch attempt `minestrone-sm-B1-1`. Written for Pascal and for the phase C worker.

## Scope and SHA

The machine is the Head Chef's enforcement of a rolling-wave plan in the `minestrone` route of `brigade-mode`. It decides which batch, QA item, demo batch and Product Owner task may start, from which registry state, and when a wave ends.

- Start SHA: `37fc20112c403833e4660ae35281d8e34367d684`, which is `origin/main` after `git fetch` and the SHA of the phase A inventory
- Branch `brigade-minestrone-wave-cycle`, worktree `/home/pascal/projects/.worktrees/skills-brigade-minestrone-wave-cycle`
- Every citation is `path:line` at that SHA
- The plan-level rules that PR 1336 checked are assumptions of the environment, each cited to `authoring/andy/rolling-wave-planning/references/state-machines.md`
- The merge decision of a batch is one atomic step: it merges, ends ready under full-stop, or is cut or stopped

Three kinds of evidence stay separate. **src** means read from source. **mc** means model-checked by TLC. **run** means run against the real route. Nothing in this report is **run**: no code executes the minestrone protocol today.

## Intended rules

Each rule is written in domain words. "Safety" means it must never happen. "Liveness" means it must happen in the end. The spec name follows each rule.

1. Safety. No Cook starts a task of a wave before a Product Owner reported that wave ready (`StartsInReadyWave`). Source: `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:130`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:8`
2. Safety. Two Product Owner tasks never change one repository's plan at the same time (`OnePoAtATime`). Source: `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:109`, `authoring/andy/rolling-wave-planning/SKILL.md:360`
3. Safety. The demo batch never starts before every task of its wave's committed plan merged, including a task a triage added while the demo waited (`DemoAfterWave`). Source: `authoring/andy/rolling-wave-planning/references/state-machines.md:49`, `:197-198`
4. Safety. One QA task has at most one QA agent at a time (`OneQaAgent`). Source: `authoring/andy/rolling-wave-planning/references/state-machines.md:41`, `:96`, `:147`
5. Safety. In a wave plan, a batch that waits on a QA item starts only after a passing verdict (`GateNeedsPass`). Source: `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:138`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:77`
6. Safety. An epic of a wave plan closes only when its tasks merged, its QA task has a passing verdict and its findings are closed (`EpicClosesClean`). Source: `authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:33`, `authoring/andy/rolling-wave-planning/references/state-machines.md:174-186`
7. Safety. Under full-stop, nothing that needs merged code starts (`NeedsMergedCode`). Source: `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:15`, `:65`
8. Safety. A card that a triage deferred is cut from its Cook, and no QA item that tests it starts (`DeferredStaysCut`). Source: `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:117-121`
9. Liveness. Each wave review starts once every batch of the wave is final, whatever happened to the demo (`ReviewStarts`). Source: `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:114`, `:121`
10. Liveness, checked as a timing invariant. A QA item is registered when its cards merge, while their batch is still deploying or closing (`QaStartsOnMerge`). Source: `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:65`
11. Safety and liveness. Every finding and discovery reaches a Product Owner triage or the wave review's inputs, and a registry rebuild loses none (`NoFindingLost`, `FindingsReachPo`). After Stop, a pending finding goes to the final report instead. Source: `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:46`, `:78`, `:115`, `:179`
12. Liveness. Each PM item that blocks the next wave gets Pascal's answer or stays on his list. Not modeled: the Head Chef relays PM items and gates no launch on them (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:137`)
13. Liveness. The run ends with the Head Chef's final report (`Ends`). Source: `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:183-186`

I added three rules that section 6.1 of the inventory lacks:

- A. Safety. A wave review starts only when every batch of its wave is final and no QA agent of the wave still acts (`ReviewSeesFinalWave`). Why: the inputs of a wave review are the outcome of each batch and the verdict of each QA item (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:155`). A verdict that arrives after the review started has no reader
- B. Safety. No task gets a second Cook while an earlier Cook's PR for it is in work, open or merged (`OneCookPerTask`). Why: lead W-L4 shows the full-stop path that breaks it, and no rule of section 6.1 names the harm
- C. Safety. After Pascal's Stop, nothing new starts (`NothingStartsAfterStop`). Why: `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:179` states it, and the model must show that Stop does not race a launch

## The spec

`authoring/andy/brigade-mode/scripts/tests/model/WaveCycle.tla` models wave 1 with tasks `a` and `b` and the demo task `d`, a fix task `c` that a triage or a wave review can add, and wave 2 with the task `e` plus whatever the wave review carries. The QA task `q` verifies `a`. It can gate batch `b`, and it has one slot for each wave. The actors are the Head Chef, one Cook for each batch with up to four Cooks at once, QA agents, Product Owner tasks, and Pascal. The environment holds one lost Head Chef write, one false QA failure, one link outage and one Stop. Each rule the prose states is a constant `R<Name>`, `TRUE` in every scenario. Each `Fix<Name>` constant is a candidate fix that the prose does not state, `FALSE` except in the `fixed` scenario. Every action and guard cites its line in a comment.

What the spec does not model:

- Batches of more than one card. A deferred card inside a batch that still delivers is out of scope
- More than two waves, more than one epic, more than one QA task, and re-QA tasks. The `gate` scenario lets the QA agent reject, and its deadlock comes from the missing re-QA task, not from the route
- Product Owner failure and its one relaunch, Cook and Product Owner replacement, and batch split (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:148`, `:161-173`)
- Batches that must run in series, and `max-parallel`
- PM items (rule 12), the Watchdog, the wave-end feedback round, the GUI reservation, the evidence handshake and the record Cook
- The merge decision itself, which belongs to machine 2
- A late `Cards merged` notice. The Head Chef's reaction folds into the Cook's merge step
- A missing trigger for a carried QA item (lead W-L11). The model lets the Head Chef register a QA item on any of its steps

## TLC results per scenario

TLC 1.7.4 and Java temurin-25 came from the statechart pins through mise. Each scenario ran once per rule with `-workers 1`: each invariant alone with deadlock checking off, each property alone with weak fairness, and once with no rule and deadlock checking on. Weak fairness covers every Head Chef step, every Cook step, QA done, Product Owner done and link restore. Environment choices have no fairness: a discovery, a link outage, a lost write, a registry rebuild, a QA failure and Stop.

Distinct states and depth come from the deadlock run, which explores the whole state graph.

| Scenario | What it adds to `base` | Distinct states | Depth | Rules that break |
|---|---|---|---|---|
| `base` | Full-send, gate on `b`, findings, deferral, Q-W1 (b) | 12,397 | 39 | 3, 4, 6 |
| `nodefer` | No deferral | 2,467 | 33 | 3 |
| `carry` | QA link can go down, no gate, no deferral | 39,117 | 40 | 3, 4, 6 |
| `crash` | One lost Head Chef write | 10,872 | 34 | 3, 4, 11 |
| `timeout` | One QA attempt looks failed while it acts | 3,315 | 32 | 3, 4 |
| `stop` | Pascal can say Stop | 5,591 | 34 | 3 |
| `gate` | QA can reject; liveness not checked | 897 | 16 | 3, deadlock (missing re-QA task) |
| `fullstop` | Full-stop, Q-W2 (a) | 124 | 15 | none |
| `fullstopDemo` | Full-stop, Q-W2 (a), no gate | 420 | 17 | none |
| `fullstopB` | Full-stop, Q-W2 (b), the prose as written | 798 | 27 | B |
| `qw1a` | Q-W1 (a) | 11,775 | 39 | 3, 4, 6 |
| `qw1c` | Q-W1 (c) | 12,505 | 39 | 3, 4, 6 |
| `qw1any` | Q-W1 unordered, the prose as written | 12,505 | 39 | 3, 4, 6 |
| `fixed` | Every candidate fix, flaky link, lost write, false QA failure | 81,411 | 41 | none |

Rule verdicts for the current route under full-send, with every stated rule on:

| Rule | Verdict | Where it breaks |
|---|---|---|
| 1 `StartsInReadyWave` | holds | |
| 2 `OnePoAtATime` | holds | |
| 3 `DemoAfterWave` | broken | every full-send scenario except `fixed` |
| 4 `OneQaAgent` | broken | `base`, `carry`, `crash`, `timeout`, `qw1*` |
| 5 `GateNeedsPass` | holds | |
| 6 `EpicClosesClean` | broken | `base`, `carry`, `qw1*` |
| 7 `NeedsMergedCode` | holds | |
| 8 `DeferredStaysCut` | holds | |
| 9 `ReviewStarts` | holds with fairness | |
| 10 `QaStartsOnMerge` | holds | |
| 11 `NoFindingLost` | broken | `crash` |
| 11 `FindingsReachPo` | holds with fairness | |
| 12 PM items | not checked | not modeled |
| 13 `Ends` | holds with fairness | |
| A `ReviewSeesFinalWave` | holds | |
| B `OneCookPerTask` | holds under full-send, broken under full-stop Q-W2 (b) | `fullstopB` |
| C `NothingStartsAfterStop` | holds | |

The full matrix, one row for each TLC run, is `authoring/andy/brigade-mode/scripts/tests/model/WaveCycle.tlc/summary.md`.

### The open product decisions

Q-W1, a finding while a wave review is due:

| Option | Rules that hold | Rules that break | Distinct states |
|---|---|---|---|
| (a) triage first | 1, 2, 5, 7 to 11, 13, A to C | 3, 4, 6, from causes Q-W1 does not touch | 11,775 |
| (b) default, finding joins the wave review | same | same | 12,397 |
| (c) wave review first | same | same | 12,505 |
| prose, no order | same | same | 12,505 |

No rule separates the options (mc). Rule 2 holds under each one because the one-task-at-a-time rule orders the two tasks whatever the choice. The choice is about cost and latency. Under (b), one Product Owner task handles both, and the fix task goes to the next wave. Under (a), the fix task can join the active wave and delay its review.

Q-W2, full-stop with a wave plan:

| Option | Rules that hold | Rules that break |
|---|---|---|
| (a) default, report after the first wave's batches are final | every modeled rule | none |
| (b) the prose as written, review unmerged work | every rule except B | B `OneCookPerTask` |

Under (b), the wave review carries every task, because a task is done only when its PR merged (`authoring/andy/rolling-wave-planning/references/state-machines.md:127`). The next Align then gives each carried task a second Cook while the first Cook's PR stays open. A second problem sits at the plan level and is not modeled: a wave becomes `done` only when its demo task is done (`authoring/andy/rolling-wave-planning/references/state-machines.md:108`), and under full-stop the Product Owner stops the demo request (`authoring/andy/brigade-mode/playbooks/minestrone/sop/product-owner.md:12`). I recommend (a).

## Seeded bugs from git history

Each seed switches off the rule that the fix added, in a scenario where that rule holds with every rule on. TLC reports the defect that the fix describes (mc). I read the route text at each parent with `git show <parent>:<path>` (src).

| Fix SHA | Parent SHA | Rule off | Scenario | TLC reports | Trace |
|---|---|---|---|---|---|
| `37fc20112c403833e4660ae35281d8e34367d684` | `e9a87b5b4fc5c5127ae2a0a28caa8ec9845d5d65` | `RPoClosesEpic` | `nodefer` | `EpicClosesClean` violated, 11 states | `WaveCycle.tlc/mutations/nodefer-RPoClosesEpic-EpicClosesClean.out` |
| `9a09581a39c112e2fd2fb1fb58f24b5d8251f30f` | `319c726a35926e897220ad53268b5f6f01f57172` | `RDemoStop` | `base` | `ReviewStarts` violated, 13 states then stuttering | `WaveCycle.tlc/mutations/base-RDemoStop-ReviewStarts.out` |
| `53a5feca9006a348de3bbf832472c04150a132e5` | `862cb310281207e3240d4938e2be3e710b49c229` | `RQaOnMerge` | `base` | `QaStartsOnMerge` violated, 6 states | `WaveCycle.tlc/mutations/base-RQaOnMerge-QaStartsOnMerge.out` |
| `6cb19af909dda16cd20813bc6ca5dfac28a8c09b` | `89a5de124cd0d78e98494194296bfbce3c982485` | `RFullStopLaunch` | `fullstopDemo` | `NeedsMergedCode` violated, 9 states | `WaveCycle.tlc/mutations/fullstopDemo-RFullStopLaunch-NeedsMergedCode.out` |

- `37fc2011`, a safety seed. At `e9a87b5b`, `cook-closing.md` Closing step 1 tells the Cook to "Close an Epic with proof only when every child is closed". In the trace, the QA agent passes `q` with a finding. Cooks `a` and `b` merge, and the Cook of `b` closes the epic at Closing while the finding is open. The commit body names the same defect: "an Epic no longer closes before its QA and opens again"
- `9a09581a`, a liveness seed. In the trace, a triage defers `b`, and its queued batch stops. The demo batch waits on `b` forever, so the wave review never starts. The parent `319c726a` has no `WNN-DEMO` batch at all: the defect lived between commits of PR 1328, which says "Fix S2 by unblocking wave review when WNN-DEMO waits on unfinished tasks"
- `53a5feca`, a delay. At the parent, involtini `head-chef.md` QA step 1 reads "Once every batch a QA item tests is delivered, register slot `qa-<q>`". In the trace, the Cook of `a` merges, and its batch is still closing while the QA item is unregistered. The timing invariant catches it. A liveness property would not, because the QA item starts in the end
- `6cb19af9`, a safety seed. At the parent, gravlax `head-chef.md` Launch lacks "do not launch a batch that needs its merged code". In the trace, Cooks `a` and `b` end ready with open PRs, and the demo batch launches on that unmerged code

Every rule of the spec has a mutation in `authoring/andy/brigade-mode/scripts/tests/model/WaveCycle.mutations.toml`: 18 mutations of the 17 `R` rules, and 5 for the candidate fixes. Each one breaks what it names. No mutation breaks nothing.

## Reachability

`run_models.py` checks 33 negated state predicates (`Not<State>` in the spec), each in the scenario its `REACH` table names. TLC violates each one, so each non-initial state is reachable (mc). The states are each batch phase, the stopped and running demo, each trimmed-demo phase, each QA slot phase, each running Product Owner kind, a pending threadId write, each lost write, a deferral, a Cut in flight, a pending finding, a closed epic, wave 2 aligned and active, the project complete, Stop, Close, a link outage, an open full-stop PR, and a deferred card that merged before its Cut. The outputs are in `WaveCycle.tlc/reach/`.

## Counterexamples of the current route

Each trace is TLC's shortest one for its rule, written in domain words. Before calling each one a finding, I reread the cited prose and looked for a sentence that forbids a step.

### C1. The demo batch starts before a task a triage added (W-L1, rule 3)

Trace, `WaveCycle.tlc/base/DemoAfterWave.out`, 15 states:

1. The Head Chef runs a hand-off, because no `📋 Plan ready` names a wave (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:8`, `:113`)
2. The Product Owner sends `📋 Plan ready` for wave 1, and the Head Chef records it (`authoring/andy/brigade-mode/playbooks/minestrone/sop/product-owner.md:47`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:142`)
3. Align registers batches `a` and `b` and the `WNN-DEMO` batch, whose stored dependencies are `a` and `b` (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:8`, `:3`)
4. Cook `a` launches, merges and sends `Cards merged`. The Head Chef registers `qa-q` (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:15`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:21`, `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:65`)
5. Batch `a` delivers. The QA agent launches and passes with one finding (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:72-78`)
6. The finding starts a triage (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:78`, `:115`)
7. The triage adds fix task `c` to wave 1 and to the demo task's `blocked_by` (`authoring/andy/rolling-wave-planning/references/state-machines.md:198`). The Head Chef puts `c` in a batch (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:146`). No line updates the dependencies stored in the queued demo slot
8. Batch `b` launches on the passing verdict, merges and delivers (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:77`)
9. The demo batch launches, because its stored dependencies `a` and `b` are delivered (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:15`). Task `c` is still open

Observable: a thread `🧑‍🍳 Cook <b>.1 <id4> 🍳` for the `WNN-DEMO` batch starts while the issue of `c` is open. `plan_graph.py --ready` answers `blocked` for the demo task. The demo videos relayed to Pascal leave out `c`.

Refutation attempt. `head-chef.md:8` says the demo batch "waits on every task of the wave", which a reader could take as the current task list. The registry stores dependencies (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:3`), and `:146` handles a changed brief only for "the Cook that holds its card", and the demo batch has no Cook yet. The Cook's `Implementer steps` may tell it to read readiness again before work (`authoring/andy/rolling-wave-planning/references/state-machines.md:97`). That would be a mitigation by another actor, and I did not confirm that the steps say it. The finding stands, with that reading named.

### C2. Two QA agents test one carried QA task (W-L2, rule 4)

Trace, `WaveCycle.tlc/base/OneQaAgent.out`, 20 states. The `carry` scenario gives a 19-state variant with no deferral and no gate.

1. Wave 1 is aligned and Cook `a` launches (steps 1 to 3 of C1)
2. A discovery starts a triage, which defers `b`. The queued batch `b` is marked stopped (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:117-121`)
3. Cook `a` merges. The Head Chef registers `qa-q` but has not launched it yet. The prose lets a turn end there: "keep the QA draft, continue independent work" when the agent link is not reachable (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:69`), or "Resolve a missing owner before launch" (`:66`)
4. Batch `a` delivers. The demo batch, blocked by `b`, is marked stopped (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:114`, `:121`)
5. The wave review starts, because each batch is final and no QA item "runs". A registered slot that has not launched does not run (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:114`)
6. The Product Owner runs the trimmed demo and ends the review. It carries `b` and `q` to wave 2, because `q` has no verdict (`authoring/andy/rolling-wave-planning/references/state-machines.md:147`)
7. Align of wave 2 takes `q` as a QA item of the wave (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:8`)
8. The Head Chef launches the old wave-1 slot `qa-q`. No line stops it after the carry, and `:54` starts "newly eligible QA items"
9. The Head Chef registers and launches the wave-2 slot, since the card of `q` merged (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:65`). Two QA agents act on `q`

Observable: two `delegate_task` QA threads for one QA task, two `🧪 QA start` notices to Pascal, and two `qa-<q>` slots in `watch.toml` with a taskId each.

Refutation attempt. No line of `head-chef.md` stops a queued QA slot on a wave review. `:123` says the wave review "carries the card, the QA item and the other stopped batches", which concerns the plan and not the slot. Stop marks queued QA items stopped (`:179`), and only on Stop. An assignee claim does not separate two agents that share one GitHub account (`authoring/andy/rolling-wave-planning/references/state-machines.md:96`, `authoring/andy/rolling-wave-planning/SKILL.md:409`). The finding stands.

### C3. A carried QA task runs twice, and its second run files a finding under a closed epic (W-L2b, rule 6)

Trace, `WaveCycle.tlc/base/EpicClosesClean.out`, 30 states. The first steps match C2 up to the carry. Then the old wave-1 slot runs `q`, which passes with no finding. Batches `b` and `e` deliver, and the wave-2 review starts. The Product Owner closes the epic under its closure rule (`authoring/andy/rolling-wave-planning/references/state-machines.md:186`). The Head Chef then registers and launches the wave-2 slot of `q`, whose agent files a finding.

Observable: two verdict reports on the issue of `q`, a `qa-finding` issue under a closed epic, and an epic that opens again (`authoring/andy/rolling-wave-planning/references/state-machines.md:189`). A verdict never changes (`:151`), so the second report contradicts the plan.

Refutation attempt. Same lines as C2. The finding stands as a second consequence of the same cause.

### C4. A lost QA taskId write leads to a second QA agent (W-L6, rule 4)

Trace, `WaveCycle.tlc/crash/OneQaAgent.out`, 9 states:

1. Wave 1 is aligned, Cook `a` launches and merges, and `qa-q` is registered (as in C1)
2. The Head Chef calls `delegate_task` for the QA agent (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:72`)
3. The Head Chef's turn ends before it writes the taskId in the slot. This is an environment step: a crash, a compaction or a failed turn
4. On its next turn the slot has no taskId, so step 1 of QA items is not done ("Done when the slot holds its taskId", `:72`). The Head Chef delegates again. A Cook launch and a Product Owner launch first check whether a launch already created the thread (`:20`, `:130`). The QA launch has no such line

Observable: two QA threads for one slot. `watch.toml` holds the second taskId only.

Refutation attempt. `delegate_task` dedupes on a `clientRequestId`, and `head-chef.md:72` gives none for the QA launch, while the plan review does (`authoring/andy/brigade-mode/playbooks/minestrone/sop/product-owner.md:79`). The finding stands. The crash step is an environment assumption, which the brief asks the model to include.

### C5. A registry rebuild loses a pending finding (W-L3, rule 11)

Trace, `WaveCycle.tlc/crash/NoFindingLost.out`, 7 states. Wave 1 is aligned and Cook `a` runs. The Cook reports work the plan did not include, which is due for a triage (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:78`, `:115`). The Head Chef loses its context and rebuilds from `watch.toml` and its thread under `:46`. That rule restores "all registered slots", and a pending triage has no slot or field (`:3`).

Observable: no `po-<p>` triage slot ever appears for the report, and the work is in no `📋 Plan ready` `Changed` line.

Refutation attempt. The rebuild reads the thread history, which holds the Cook's message, so a careful Head Chef could recover the triage. No line asks it to. The inventory's citation of a general "rebuild from that thread" rule at `authoring/andy/brigade-mode/playbooks/minestrone/minestrone.md:264` does not hold at this SHA. The finding stands with one assumed step, the context loss. Real registries support it: two Head Chefs added keys the route never names to hold such work (see "What phase C can run").

### C6. A QA attempt that looks failed gets a fresh agent beside it (W-L5, rule 4)

Trace, `WaveCycle.tlc/timeout/OneQaAgent.out`, 9 states. The QA agent launches, then looks failed while it keeps acting. The Head Chef starts a fresh one, because "If the QA agent fails or stops without `🧪 QA done` ... start a fresh one once" (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:72`). Only the second failure asks it to "confirm that it stopped acting on the environment".

Observable: two QA threads, with the first one still writing evidence.

This one is a question, not a finding. The step "a delegate looks failed while it keeps acting" rests on T3 behavior that I did not confirm.

### C7. Under full-stop, the prose gives a carried task a second Cook (W-L4, rule B, Q-W2 (b))

Trace, `WaveCycle.tlc/fullstopB/OneCookPerTask.out`, 12 states:

1. Wave 1 is aligned under full-stop. Cook `a` ends ready with its PR open (`authoring/andy/brigade-mode/playbooks/minestrone/sop/cook-closing.md:8`)
2. The demo batch and the gated batch `b` are marked stopped (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:15`, `:65`)
3. The wave review starts, because `:114` has no full-stop exception
4. The Product Owner carries `a` and `b`, which are not done because their PRs did not merge (`authoring/andy/rolling-wave-planning/references/state-machines.md:127-129`)
5. Align of wave 2 registers `a` again, and a second Cook launches on it (`authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:145`, `:15`)

Observable: two Cook threads and two open PRs for one card.

This trace depends on Q-W2. Under the default (a), every rule holds. Step 4 also assumes the Product Owner can end a wave review whose demo task is not done (W-L17).

### Leads that TLC refuted

- W-L7. A `⏹️ Cut` can land after the Cook's merge ran, so a deferred card merges (reachable, 9 states). `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:120` still keeps the QA item from launching, and rule 8 holds
- W-L8. A lost Product Owner threadId write leads to no second Product Owner, because `:130` checks first. Rule 2 holds in `crash`
- W-L9. The order of a due triage and a due wave review changes no verdict
- W-L10. Stop during a Product Owner task, a queued QA item or an asked trimmed demo breaks no rule

## What phase C can run

No code executes the Head Chef today. `authoring/andy/brigade-mode/scripts/replay/t3.py` parses `watch.toml` but not Product Owner or QA slots. The model is the one executable check, and phase C can add a `scripts/check.py` row for it like `rolling-wave-models`. Each `Fix` constant is a candidate rule: switching it off in `fixed` breaks the rule its mutation names.

| Counterexample | Smallest surface the route itself could call | Red before the fix, green after |
|---|---|---|
| C1 demo before a triage task | The Head Chef runs `plan_graph.py --ready` (`authoring/andy/rolling-wave-planning/references/state-machines.md:78-83`) on the committed graph before it launches a `WNN-DEMO` batch, or a triage updates the stored demo dependencies (`FixDemoDeps`) | The script already answers `blocked` correctly. The red test is the model: `FixDemoDeps` off breaks `DemoAfterWave`. A prose change stays model-checked |
| C2, C3 carried QA task run twice | A registry checker over `watch.toml` that the Head Chef runs before each QA launch. It refuses a second live `qa-<q>` slot for one QA task and a queued slot of a wave whose review started (`FixStopQueuedQa`). It can reuse the parser of `authoring/andy/brigade-mode/scripts/replay/t3.py:321-415` | Red on a registry fixture with two live slots for one QA task, green once the checker refuses it |
| C4 lost QA write | The same checker refuses a QA launch while a slot of that QA task has no taskId, or the QA launch passes a `clientRequestId` (`FixQaRetryCheck`) | The `clientRequestId` half is prose and stays model-checked. The checker half tests on a fixture |
| C5 lost finding | A `watch.toml` field for pending findings that the rebuild restores (`FixKeepFindings`), checked by the same checker | Red on a fixture whose rebuild drops the field |
| C6 false QA failure | Prose only: confirm the old agent stopped before the first fresh agent (`FixQaConfirmStop`) | Stays model-checked |
| C7 full-stop with a plan | Prose only: Q-W2 (a) | Stays model-checked |

Real artifacts to replay later (src, a read-only search with `fd` under `/home/pascal` that skipped `.Trash-1000`, `node_modules` and `.git`):

- 43 files: 25 `watch.toml` and 18 `wake.toml`
- Locations: 14 under `/home/pascal/.cache/brigade-<id4>/`, 10 under `/home/pascal/.cache.old/brigade-<id4>/`, 7 under `/home/pascal/.local/state/brigade-<id4>/`, 5 under `/home/pascal/.local/state/handoffs/brigade-<id4>/`, 5 under `/home/pascal/.local/share/brigade-<id4>/`, and 2 under `/home/pascal/.local/state/brigade-evidence/`
- 8 `watch.toml` files hold a `qa-` slot. 2 hold Product Owner keys: `/home/pascal/.cache/brigade-5611/head-chef/watch.toml` (2026-12-01) and `/home/pascal/.local/state/brigade-0541/head-chef/watch.toml` (2026-12-05)
- The first one has a `[discoveries]` table. The second has `[[queuedQaFindings]]`. Both are keys that `authoring/andy/brigade-mode/playbooks/minestrone/sop/head-chef.md:3` does not name. Two Head Chefs added a home for pending work on their own, which supports C5. I read only the table names, not their content

## What was not modeled, not swept and not run

- Not modeled: the items under "The spec", leads W-L11 to W-L18 in `leads.md`, and rule 12
- Not swept: the Watchdog SOP beyond `authoring/andy/brigade-mode/playbooks/minestrone/sop/watchdog.md:25`, the QA SOP beyond the lines cited, the record Cook path, and `rolling-wave-planning` Procedure B. Its full text decides W-L17
- Not run: nothing here ran against the real route or a real T3 thread. Each counterexample is model-checked only
- Tool use: the brief asked me to delegate tool calls through `tool-call-delegation`. I ran the reads, edits and TLC runs myself, because each spec iteration needed the previous TLC trace. TLC output stayed in files, and I read bounded excerpts

## Reproduce

From a clean checkout of the branch, with mise on the PATH:

```sh
uv run /home/pascal/.t3/worktrees/projects/t3-565500d9-56c56bc364a683c0/wip/minestrone-sm/WaveCycle/run_models.py \
  <checkout>/authoring/andy/brigade-mode/scripts/tests/model
```

The runner is a scratch file outside the repository, as the brief asks. It runs every scenario rule, every mutation and every reachability check, rewrites `WaveCycle.tlc/`, and exits 0 when each mutation and each reachability check gives what it names. One full run took 2 min 22 s of wall clock with 6 parallel TLC jobs on this machine, measured once before the last two scenarios were added. The scenario configs come from `gen_cfgs.py` in the same folder.
