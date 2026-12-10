---
description: "Run batches under a Head Chef with no Chef: a Product Owner writes each wave's tasks and lists what waits on Pascal; the Head Chef maps blockers and parallel batches at Align, one Cook per batch runs Pascal's solo recipe, one PR per card in one stack, with a review loop on each high-risk PR and an epic council on the whole stack, one check pass on the stack's top head when the repository allows it, then merges and releases and closes its batch; QA items start once their cards merge, relay durable evidence to Pascal and send findings to a Product Owner triage; each wave ends with a demo of guided videos and screenshots for Pascal; the Head Chef and each Cook delegate their tool calls."
---

# CU1. Batches under one Head Chef

## Vocabulary

- **SOP**: a role's procedure in `sop/`
- **Batch**: one Cook's internal execution unit in one repository, tracked in `watch.toml`: the tasks of one epic (or a split slice when a blocker or shared file requires it). Never call a batch a "lot" in messages to Pascal; address Pascal in wave-plan terms (Wave, Epic, Task, QA, Demo)
- **Card**: unit of work within a batch
- **Blocker**: a reason a card waits for another card. Four reasons count: the card uses the other card's contract or output; its acceptance needs the other card; both cards change the same file; the plan orders their groups, e.g. waves or phases, and does not mark them independent
- **Wave map**: Head Chef's Align view of the active wave's epics, Cook execution batches, blockers with their reasons, parallel work and critical path length in cards
- **QA item**: a plan item that tests merged cards without changing code. It opens no PR and has no Cook
- **Wave plan**: a plan that follows 🧰 rolling-wave-planning. Its file `plan/01-project.md` is in the repository. Only the active wave has tasks, and a wave review writes the tasks of the next wave
- **PM item**: a point for which a wave plan waits on Pascal, such as a human task, a `tbd` item or an open question. The Product Owner lists the PM items, and only Head Chef sends them to Pascal
- **Demo task**: the task `WNN-DEMO` of a wave plan. Each active wave has one by default. It gives Pascal a demo that is easy to watch: guided videos and screenshots of what the wave changed for a user, or the reason that nothing visible changed. It tests nothing. Its Cook follows the `Demo steps` of `📋 Plan ready`. These steps come from `references/demo-task.md` of rolling-wave-planning and from the `## Demo` section of `plan/qa.md`
- **Tool worker**: a delegate that runs tool calls for its lead under 🧰 tool-call-delegation. The lead is the role that schedules those calls
- **Chain**: reviewer or tool worker reports to its lead, Cook and Product Owner to Head Chef, Head Chef to Pascal
- **Review tier**: `high` or `low` for one PR, from the rule the repository's `AGENTS.md` gives, applied to the files the PR changes. Without such a rule, every PR is high
- **Loop 1**: 🧰 review-loop on one high PR, via manic-1 and manic-2 angles. A low PR skips it
- **Loop 2**: the epic council. A seat is one reviewer that `[loop-2]` names. Each of the two seats runs 🧰 review-loop on what will merge together, whole stack or single PR, via manic-3 and manic-5 angles, and gives a score out of 10
- **Fast track**: `$brigade ; nachos ; manic-4`, or Pascal's request during a run. Cook implements only, skipping docs and both loops
- **Shipped behavior**: what a user or caller of the cards' work can observe. A comment, wording, format, docs or test-only change keeps approval when it leaves that unchanged, even if a reviewer proposed it. Text an agent executes, e.g. a prompt or a skill instruction, is behavior

## Roles

| Role | Runs as | Title | Statuses | Responsibility |
|---|---|---|---|---|
| Head Chef | Pascal's pinned thread in the brigade's T3 group | Group: `<project> <id4> <status> <wave>`; Title: `Head Chef <id4> <done>/<epics> epics` | 🟢 ⏳ ❓ ⛳ ⏹️ | Bridges needs and requirements, splits batches, creates each Cook's worktree, launches and guides Cooks, resumes coordination on escalation, relays QA evidence and the wave demo record, retains and removes Cook and QA worktrees under Coordinate. Never edits code or opens a PR, even after Close |
| Cook | Thread bound to its own worktree | `🧑‍🍳 Cook <b>.1 <id4> <status> <batch>` | 🍳 ⏸️ 🍽️ 🔀 🧹 ⛳ ⏹️ | Runs Pascal's solo recipe on every card of its batch, one PR per card in one stack, owns watches, docs and both loops, then merges and releases and closes its batch |
| Product Owner | Thread bound to its own worktree, one for each Product Owner task | `📋 Product Owner <p> <id4> <status> <wave>` | 🍳 ⏸️ 🔀 🧹 ⛳ ⏹️ | Writes and revises the wave plan, and is the only role that edits `plan/`. Hands off a wave before agents start it. Reviews a finished wave and writes the tasks of the next wave. Triages work that the plan did not include. Lists the PM items. Merges its plan PR |
| Watchdog | Head Chef's delegate | `🐕 Watchdog · Head Chef <id4>` | none | Ticks in its own thread, wakes a thread whose last turn failed, alerts Head Chef when that failure persists or a thread ends without its report |
| Reviewer | Cook's or Product Owner's delegate, one review-loop round | `👀 loop-<n> · Cook <b>.1 <id4>` or `👀 plan-review-<n> · Product Owner <p> <id4>` | none | Reviews one round of loop or plan review `<n>` under its brief |
| Tool worker | Delegate of its lead: a Head Chef or Cook | `🔧 <task> · <role and number of its lead> <id4>` | none | Runs the tool calls or the side work that its lead delegates, such as the Verify of the repository |
| QA agent | Head Chef's delegate, one per QA item | `🧪 QA <q> · Head Chef <id4>` | none | Tests the merged cards its QA item names, with no implementation context. Files its findings and delivers durable evidence with its PM report |

`<id4>` = last four characters of first Head Chef's threadId; a Head Chef that takes over the run keeps it. `<b>` numbers batches in launch order. Cook title keeps the `.1` that the Head Chefs dashboard reads; a replacement keeps it. `<n>` is `1` or `2`. `<p>` numbers Product Owner tasks in launch order. `<q>` numbers QA items in launch order. `<task>` names the side work in one word, e.g. `verify`. `<done>/<epics>` counts completed epics in the displayed wave scope. Status is always the emoji alone (never add an item label after ❓). Words in the Statuses table are a glossary; never put them in a title or group name. For multi-repo runs, the group name uses `<projects> <id4> <status> <waves>` within T3's 80-character limit; before the wave ID is known during initial hand-off, omit `<wave>`. Progress goes in `📍` lines, never in a title.

A title or group name shows computed status. It does not prove a report arrived or an external action finished. Parent's `watch.toml` records received child phases, holds and report receipts. Check T3 for a launched thread's run state and settlement. Check GitHub for PR heads, checks and merges.

Rename and group as 🧰 t3-runtime says; Head Chef reports its own rename or group failure to Pascal. While Head Chef is pinned, T3 places live Cooks and Product Owners with it in `Pinned` under Head Chef's header, so on every group status or wave change, after confirming a Cook or Product Owner settled, or after reactivating the newest settled Cook or Product Owner, Head Chef updates `group.name` on itself and on the newest currently settled top-level Cook or Product Owner in `settledThreads` (at most 2 `t3_thread_group` calls, never delegates, preserving every thread title). If pinning failed or was removed so the group sits in `Active`, also update live top-level Cooks and Product Owners. If `t3_thread_group` is unavailable or denied (e.g. Thread groups disabled), report it once, never stop, and append `<status> <project> <wave>` to Head Chef's thread title (`Head Chef <id4> <done>/<epics> epics <status> <project> <wave>`). A denied rename or group call never starts the Stop procedure: only Pascal's Stop does. A Done when that names the title or group counts that condition as met once that failure is reported; its other conditions still apply.

## Statuses

Pascal watches the brigade group header and pinned Head Chef. ❓ means Pascal has an action; all other statuses belong to the brigade. If T3 shows pinned Head Chef failed and its Watchdog stopped, that failed row also needs Pascal's attention.

Every thread computes its status from its own facts and last phases received from its children when it enters a phase and before ending a turn. A registered slot not yet launched is live. First applicable line below wins. Statuses use the set of child phases; internal slot counters in `watch.toml` count every Cook batch slot, repeated phases included, while Head Chef's title counts epics.

| Status | Meaning | Final for |
|---|---|---|
| 🟢 working | Head Chef does its own work, incl. answering a Cook and closing the run | none |
| ⏳ monitoring | Head Chef follows unfinished batches | none |
| 🍳 cooking | Cook implements, runs its loops, writes docs, proves, babysits or fixes its stack | none |
| ❓ waiting on Pascal | Head Chef waits on Pascal for an item in Asking Pascal | none |
| 🔀 merging | Cook merges its stack and releases | none |
| 🧹 closing | Cook runs retros and cleanup | none |
| 🍽️ served | Cook sent `🍽️ Batch ready`, waits for Head Chef's decision | none |
| ⏸️ paused | Cook waits on the Head Chef | none |
| ⛳ delivered | All in-scope slots and own deliverables are done | Head Chef, Cook, Product Owner |
| ⏹️ stopped | Work closed without delivery after Stop, a cut or replacement | Head Chef, Cook, Product Owner |

Cook, in priority order:

1. ⏸️ while waiting on Head Chef for an answer other than a decision on `🍽️ Batch ready`
2. Once batch stops, or its stack merged and its release is done: 🧹 until retros and cleanup are done; then ⛳ for a merged and released batch, else ⏹️
3. 🔀 after the merge rule in Decisions authorizes frozen heads or Head Chef sends `🔀 Merge` for their freeze, through release; a Stop read before the first merge command ends it with no merge
4. 🍽️ after `🍽️ Batch ready`, while waiting for Head Chef's decision
5. 🍳 otherwise

A Product Owner computes its status with the Cook rules. Its plan PR is its stack, and `📋 Plan ready` is its delivery. A Product Owner does not use 🍽️. It shows ⏸️ while it waits for Head Chef to answer its PM items or a doubt.

A delivered Cook that receives `🧪 QA findings` shows 🍳 until it sends `🧪 QA fixed`, then ⛳ again; its batch stays delivered and Head Chef's count is unchanged.

Batch without PRs: finishing Cook's own work satisfies its checks, merge and merged facts. A release is done when completed, not required or cut by Pascal.

Head Chef's 5-state machine (group status, emoji alone):

- **Open run**, in priority order:
  1. ❓ while Pascal owes an answer to an item in Asking Pascal. A held batch adds an item once no other batch or Head Chef work can progress
  2. 🟢 while doing its own work, answering a Cook or preparing Close
  3. ⏳ while any in-scope batch (including `WNN-DEMO`), Product Owner task, QA item or QA fix is unfinished, launched or not, or any launched Cook or Product Owner is not yet settled
- **Completed Close** (terminal states, superseding non-blocking unanswered items retained in `Reste pour toi`):
  4. ⛳ when every launched Cook and Product Owner is final and settled, at least one in-scope item was delivered and no Stop came
  5. ⏹️ otherwise once Close completes (after Stop or when nothing was delivered)

Head Chef keeps two separate counts:

- **Displayed epic count (`Head Chef <id4> <done>/<epics> epics`):** tracks the displayed wave scope per repository in `watch.toml` (`displayedWaves`), identifying each epic by `<repo>:<epicId>`. `<epics>` counts non-dropped in-scope epics of the displayed wave scope (`WNN-DEMO` belongs to the wave, not to an epic, and keeps the group at ⏳ until done); splitting one epic across two Cooks does not change `<epics>`. `<done>` counts those epics currently meeting conditions 1–4 of rolling-wave-planning's Epic closure rule (every task `done` or `dropped`, every non-dropped QA task with a verdict whose latest re-QA passed or was waived by Pascal, and every `qa-finding` closed). Head Chef reads that state only and never closes a GitHub epic issue, which stays Product Owner-only at wave review; if a triage adds a task or QA rejects an epic, `<done>` recomputes downward. When a wave review opens a new active wave in scope, advance that repository's displayed wave scope; when the final wave review leaves no active wave, retain the completed wave scope through Close
- **Internal delivery ledger (`watch.toml`):** counts delivered Cook batches over in-scope batch slots for Cook completion and wave-review readiness. A cut batch, or one whose cards were all cut, leaves that ledger count. A stopped thread keeps the count it had. A replaced thread leaves the tree when archived; its replacement takes the slot. Only `⛳ Batch delivered` increments the ledger count. `Batch merged` notice does not. A Product Owner task is not a batch and stays out of that count

## Messages

Use the status emoji a handoff causes. Delivery counts when parent receives the message, not when child sends it. Until receipt is confirmed, sender keeps its live status, retries and reconciles; parent never advances on an unreceived outcome.

Send an answer or relay as 🧰 t3-runtime says. Receipt counts when receiver's reply acts on it.

| Message | From → to | Effect |
|---|---|---|
| 🍽️ Batch ready | Cook → Head Chef | A real doubt or hard stop remains; Cook freezes its stack, waits for a decision |
| 🔀 Merge | Head Chef → Cook | Settles the doubted gate for the heads of its freeze under Decisions and authorizes their merge |
| 🔀 Batch merging | Cook → Head Chef | Notifies a merge the merge rule allows |
| Cards merged | Cook → Head Chef | Names the PRs that landed, before the deploy, so Head Chef can start their QA items; counts nothing |
| Batch merged, with deploy results | Cook → Head Chef | Records merge progress, without counting delivery |
| Readiness withdrawn | Cook → Head Chef | Records a return to Fix, withdraws its freeze and any merge decision for it |
| ⛳ Batch delivered or ⏹️ Batch stopped | Cook → Head Chef | Counts final batch outcome |
| ⏹️ Stop | Pascal → Head Chef → Cook | Closes remaining work once a stack whose first PR landed has landed |
| ⛳ or ⏹️ `<done>/<epics>` épics livrés | Head Chef → Pascal | Reports final run outcome across all executed waves |
| ⏳ Rework, 🍽️ Hold, ⏹️ Drop | Head Chef → Cook | Records Head Chef's decision or relays Pascal's answer; only Pascal can Drop |
| QA start | QA agent → Head Chef → Pascal | Announces the reserved GUI session under [QA items](sop/head-chef.md#qa-items) |
| 🧪 QA evidence ready | QA agent → Head Chef | Starts the authorized transfer actor that the brief names, for the durable relay copies and the run record |
| 🧪 QA evidence received | Head Chef → QA agent | Confirms the readback on the receiver side. The QA agent reports done only after it |
| 🧪 QA end | QA agent → Head Chef → Pascal | Reports a blocked or cancelled run and its available evidence. Releases the GUI reservation. The QA item stays incomplete |
| 🧪 QA done | QA agent → Head Chef → Pascal | Gives the verdict, each scenario's result, each finding's issue URL and the PM evidence report. Head Chef relays the full report inline. On a passing verdict, releases the batches that wait on the QA item, as the QA item row of Decisions says |
| 🧪 QA findings | Head Chef → record Cook | When the repository requires a committed QA record, sends the record step to the record Cook, with no finding issue URLs; the findings go to a Product Owner, as the `triage` row of [Product Owner](sop/head-chef.md#product-owner) says. Other batches keep running |
| 🧪 QA fixed | Cook → Head Chef | Reports the merged record PR; is the Cook's final message for the record; its batch outcome stays counted once |
| 📋 PM items | Product Owner → Head Chef | Gives each PM item a number and names what the item blocks. The Product Owner waits for the answers |
| 📋 PM answers | Head Chef → Product Owner | Gives the answer of Pascal to each numbered PM item |
| 📋 Plan ready or ⏹️ Plan stopped | Product Owner → Head Chef | Ends a Product Owner task. `📋 Plan ready` names the wave that agents can start, with its epics, tasks and QA tasks, its `Demo` task (`WNN-DEMO`), each task that changed, and the plan PR. `⏹️ Plan stopped` gives the reason that no plan is ready |
| `🙋 <card> : <URL>` | Cook → Head Chef | Reports a ready Pascal-owned card to Head Chef, which verifies it against the Plan and presents it to Pascal under Asking Pascal |
| ⏹️ Cut `<card>` | Head Chef → Cook | Removes scope Pascal cut |
| `🐕 Watchdog <id4>: wake` | Watchdog → watched thread | Queues a resume turn after a failed turn |
| `🐕 Watchdog <id4>: <finding>` | Watchdog → Head Chef | Reports a failed turn that a wake did not resume, or a thread that ended without its report; [Coordinate](sop/head-chef.md#coordinate) owns the response |

Cook → Head Chef and Product Owner → Head Chef use only this table, questions and a report another rule asks for, e.g. a kept folder. Record other progress in Detail.

## Decisions

When a rule's words do not fit your case, apply its purpose, decide and record the decision in your Detail. Applies to every rule of this route. Never stop to ask which rule wins. One exception: when this route and a repository rule conflict and this route does not settle it, decide as above and state the conflict and your decision as the first line of Head Chef's Align plan, or of its next message to Pascal when found later; a Cook sends it to Head Chef. An explicit instruction from Pascal overrides a rule; Head Chef writes it in the Cook's Plan.

Invoking this route is Pascal's "full send" request: it decides that a batch merges. A repository's `AGENTS.md` or docs own only the procedure, e.g. recipes, gates and commands, never that decision. Cook merges alone when every merge gate's purpose is met and no [hard stop](#hard-stops) is open; nobody asks Pascal for merge permission. Send a real doubt to Head Chef, incl. a loop ended at budget or on a dispute, or a required check that stays unconfirmed. Head Chef decides from the evidence and records its reasons and remaining risk in Detail. Its `🔀 Merge` settles the doubted gate for the frozen heads; loop's recorded end stays as it was. Only a hard stop goes to Pascal. Other questions follow Asking Pascal.

| Choice | Rule | Decides |
|---|---|---|
| Wave plan | A Product Owner does each act on the wave plan, under [Product Owner](sop/head-chef.md#product-owner): the hand-off, the wave review and the triage. When the repository holds no wave plan, the hand-off writes one; small work makes a single wave. Head Chef maps and launches only a wave that a Product Owner reported ready. Only a Product Owner and its reviewers load 🧰 rolling-wave-planning. Each other role takes its steps from its launch message or its brief | Head Chef launches, and Product Owner decides the plan |
| PM item | A Product Owner continues alone when both plan reviews approve and no open PM item blocks the wave that agents start next. This rule replaces the PM checkpoint of the wave review in rolling-wave-planning. Head Chef sends Pascal the summary of the wave review as a notice. An open PM item goes to Head Chef, which asks Pascal under [Asking Pascal](#asking-pascal). An item that blocks only a later wave comes with `📋 Plan ready` and holds nothing. Work that no open item blocks continues | Product Owner lists, and Head Chef asks |
| Parallel or serial | Give each epic one batch, so that loop 2 reads one epic. Split an epic across batches only when a blocker or a common file makes it necessary. Run two batches in parallel when no blocker connects their cards in either direction and the batches change no common file. This rule applies also to two batches of one repository. If in doubt, run them in series. Stay within `max-parallel`. A batch has one Cook, which implements its cards in Plan's order. A card blocked by a card of another batch goes to a later batch, which launches once the blocking batch is delivered | Head Chef |
| Merge | Apply [Merge gates](#merge-gates) to frozen heads, then follow [cook-closing](sop/cook-closing.md#merge-gate-and-merge) | Cook; Head Chef settles doubts |
| Release | If repository's `AGENTS.md` or release doc requires a release after a merge, release. Otherwise do not release | Head Chef, at Align |
| Docs | Put a card's doc change in that card's layer. Open a top docs PR only for docs no card owns | Cook |
| Another machine, e.g. macOS | Use 🧰 fleet from the machine of the run. For macOS, follow its Roles section for the machine and who runs the check. When the Roles section calls for a handoff, give Pascal the commit and exact check command and collect the result. Use the remote procedures below when the fleet access matrix lets you run the check. Name the machine in the report. Public repository: use fleet's `check_remote.py` receipt for the tested head and exact `--command`. Private repository: record in your Detail host, worktree, folder and tested SHA, plus borrowed checkout's `git worktree list --porcelain` and `git for-each-ref` before adding yours. Create a detached worktree at `HEAD`, fetch with `git fetch --no-tags --no-prune <repository URL> <tested SHA>` inside it, then check out that SHA there; only its `FETCH_HEAD` is written. Before your final report, remove that worktree without `--force`, then your folder under Work folders. Check both paths are gone and borrowed checkout's refs match your record. If either procedure fails, stop, keep what remains and report remaining paths to Head Chef with the reason. Leave borrowed checkouts. Optional check: explain why its absence cannot change the result | Cook |
| Pascal-owned card ready, e.g. a mockup | Align marks these cards in the Plan. When one is ready, Cook sends `🙋 <card> : <URL>` at once and keeps other work running. Head Chef checks the card against the Plan, then presents it to Pascal under [Asking Pascal](#asking-pascal) in same turn or returns the card with each mismatch | Cook sends; Head Chef checks and presents |
| QA item | When every card that a QA item tests is merged, Head Chef delegates the QA item under [QA items](sop/head-chef.md#qa-items), without waiting for the rest of a batch. A batch whose cards wait on the QA item launches only on a passing verdict. Each finding goes to a Product Owner task under the `triage` row of [Product Owner](sop/head-chef.md#product-owner), which adds its fix task. When the repository requires a committed QA record, its record PR goes to the record Cook that Head Chef named before launch. After `rejected`, that task also adds the re-QA task, and the batch waits on that task. Pascal reads the QA report on his own, so no thread waits on him for it | Head Chef |
| Work after Close | Reopen the run. Align the addition, rewrite `rules.md`, re-arm the Watchdog, launch a Cook | Head Chef |
| Anything else with a safe default, e.g. a cost trade-off | If you have the context, decide and log it. Otherwise send it one level up with your default | Lowest role that has the context |

### Merge gates

Each gate passes when its purpose holds on frozen heads; its mechanics show how.

| Gate | Purpose | Mechanics |
|---|---|---|
| Checks | The code that merges is the code that was tested | Required checks pass on every frozen head. When the repository requires no status on each layer's head and merges with merge commits, one pass on the stack's top head covers every layer below it: post the owner status there, land the layers at their frozen heads as [cook-closing](sop/cook-closing.md#merge-gate-and-merge) step 3 says, and cite the tested SHA in each PR. When that pass fails, check each layer to find the cause. `no checks reported` proves no pass. A check on another machine follows the Another machine row; never skip it because it runs elsewhere. A pass holds when trunk moves after it. Rebase and run the checks again when GitHub reports a conflict, or when a trunk commit since the head's base touches a file that the PR changes. Do the same when that commit uses a type, function or file that the PR changes. After a rebase, record `git diff --stat <base>..origin/<trunk>` in Detail |
| Proof | Each acceptance criterion has evidence a reader can check | [Proof](sop/cook-run.md#proof) puts it untruncated in the PR |
| Review | A reviewer other than the author read every change to shipped behavior | Loop 2 and loop 1 on each high PR have APPROVE under [Approval](#approval), no open `blocker` or `should`. Budget end or unresolved dispute is not approval. Fast track passes this gate on its recorded skip |
| Undo | Everything the batch does can be undone: by a revert, by an edit history, or by a restore the Cook ran once | Reverting its PRs undoes its code. A GitHub edit a card requires, e.g. an issue, label or milestone change, keeps its own edit history. Real data the batch or a job it schedules removes or rewrites has the restore proof Shared rules require; with none, it is a hard stop |
| Reach | The merge changes nothing the public sees, or Pascal authorized what it changes | Deploy to Pascal's machines is not public. Deploy to a public site or live service is a hard stop. A required release follows the Release row |
| Judgment | The remaining risk cannot change the result | Apply Pareto 90-10 to work left. Challenge your verdict with 🧰 andy-mode ; sparring. Report confidence, evidence and low-impact remainder |

### Approval

An approval holds until shipped behavior changes. A behavior change goes back through both loops, in parallel: loop 1 on each changed high PR, loop 2 on what will merge together. Rate a changed PR's tier again at its new head; a PR that became high gets loop 1. A fix for a loop 2 finding needs only the next round of loop 2, unless it made a low PR high. A fix for a loop 1 finding made after loop 1 ended needs no new loop 1 round when the loop 2 brief names the fix with its SHA and loop 2 returns an explicit verdict on it. This covers each loop's APPROVE and each `🔀 Merge`. [Loops](sop/cook-run.md#loops) gives each reviewer an immutable base SHA and head SHA.

A restack or a change moved between layers keeps approval when top tree is unchanged on the same base. Compare `git rev-parse <approved-top>^{tree} <new-top>^{tree}` and both base SHAs. Record matching base and tree IDs in Detail; approval then covers the new frozen heads. Each new head still needs its required checks. Otherwise compare shipped behavior under the rule above before another merge decision. Stop voids unused approval: approval that no merge command used yet.

### Hard stops

Ask Pascal before proceeding with:

1. Real data with no proven restore
2. A change to secrets, auth or billing
3. A deploy that reaches the public
4. Scope: cutting a card, batch or required deliverable, or leaving the agreed repositories, incl. force-pushing a branch the run did not create

Pascal's answer clears a hard stop. So does an advance authorization from Align, while the frozen stack's own diff stays within its approved scope and conditions; record that comparison in Detail. A scope change, cut or Stop voids it.

### Asking Pascal

Only these items set the group status to ❓ (emoji alone, with no extra label):

1. Align: a question the plan, issues and agreed requirements leave open, at Align or for work added during the run. Never ask Pascal a choice a Decisions row covers
2. A hard stop above. At Align, ask in advance for each one the batch's own cards will hit
3. Fact only Pascal knows that the work waits on, e.g. diagnose's one question when Align did not answer it; a fact with a safe default is decided, logged and listed in the final report's `Reste pour toi` line
4. Fault the brigade cannot repair, incl. a replacement Cook that fails again or a merge that fails twice for the same cause
5. Held batch once nothing else in the run can progress
6. Pascal-owned card ready, per Decisions
7. PM item from the list of a Product Owner, as Decisions says

Head Chef formats every question to Pascal in Canadian French via 🧰 oem's When You Need Me (load 🧰 feel-me and use its question criteria, rules, `### Décisions de l'agent`, `### N) 🙋` FMO/CMO template, options marked `🟢 recommandé`, and Mermaid diagram when linked parts depend on a question; skip its goal restatement, file freeze and per-round `2nd-pass`). Head Chef assigns one continuous public question sequence (`1, 2, 3, …`) across the run, maps each public number in `watch.toml` (`questionMap`) back to its source slot or Product Owner task and local item number (so `📋 PM answers` still replies with each Product Owner's local numbers), and presents at most 4 questions per round (blocking and highest-priority first; queue overflow for the next round while ❓ stays active). Put the `$feel-me` block last in each ❓ turn, above Detail. On a later notice while open questions have not changed, never compress them into a paragraph: add one line pointing to the open question numbers above, and repost the full `$feel-me` block only when an item is added or changes.

Pascal's reply decides the items it names (e.g. `1a, 2b`). `$feel-me`'s unanswered-question default applies only when Pascal replies to a presented round and leaves a non-exempt question from that round unnamed: that question takes its `🟢 recommandé` option, and Head Chef announces every accepted default in the next message. Silence never triggers that default, nor does a reply decide queued overflow not yet presented. All four [Hard stops](#hard-stops) above (including scope cuts), facts only Pascal knows, faults, Pascal-owned cards and human-task PM items are exempt: each stays open at ❓ (and in `Reste pour toi` if still open at Close) until Pascal answers it explicitly or an Align advance authorization clears a hard stop. A reply naming no item applies only to items open when sent: with one open item that has a `🟢 recommandé` option, `oui` accepts it; with several, `oui` accepts all stated `🟢 recommandé` options only when none is exempt. Otherwise ask in one line which item Pascal means. Keep a batch with an unanswered hard stop at 🍽️.

Before a role publishes a command block for Pascal to run that holds a guard, such as a revision check before `sudo`, it writes the block's refusal and success cases, in a file that holds only guarded blocks, and runs `uv run scripts/check_refusals.py <file>` from this skill's folder; `--help` gives the case format, where each refusal case names with `expect=` the explanation the block must print and a `privileged:` comment names each guarded command the block calls besides `sudo`, which the checker always stubs. It publishes the block only when the checker's answer has `"ok": true`.

## SOPs

Read only the SOP for your current role and step, plus each section it links to.

| SOP | Read when |
|---|---|
| [head-chef](sop/head-chef.md) | Coordinating the run, launching or replacing a Cook, or removing its worktree |
| [product-owner](sop/product-owner.md) | Handing off a wave, reviewing a finished wave, triaging work the plan did not include, or listing PM items |
| [cook-run](sop/cook-run.md) | Implementing, running a loop, documenting, proving, babysitting, fixing, a cut or Stop |
| [cook-closing](sop/cook-closing.md) | Applying the merge gate, merging, releasing or closing the batch |
| [qa](sop/qa.md) | Testing a QA item and producing its durable evidence and PM report |
| [watchdog](sop/watchdog.md) | Delegated tick: wake a failed thread, alert Head Chef |
| [manic-1](sop/manic-1.md) | Loop 1 reviewer: adversarial angle |
| [manic-2](sop/manic-2.md) | Loop 1 reviewer: blast-radius angle |
| [manic-3](sop/manic-3.md) | Loop 2 seat: docs angle |
| [manic-5](sop/manic-5.md) | Loop 2 seat: pristine angle |

## Settings

Read [config.toml](config.toml) for settings and their readers; edit the source copy when changing them.

## Process

Copy the table and check off your role's steps:

| # | Step | Owner and SOP |
|---|---|---|
| 0 | Align with the wave map and arm Watchdog. The hand-off of the Product Owner comes first | Head Chef and Pascal, `head-chef`; Product Owner, `product-owner` |
| 1 | For each card in Plan's order: diagnose first for a bug card, implement it on a new stack layer, open its PR, rate its tier, run loop 1 on a high PR until it ends; only then start next card | Cook, `cook-run` Implement and Loops |
| 2 | Docs and required release content; loop 1 on each high PR this step opens | Cook, `cook-run` Docs |
| 3 | Loop 2, the epic council, on whole stack or single PR | Cook, `cook-run` Loops |
| 4 | Prove every acceptance criterion; babysit until bots finish and required checks pass or an unconfirmed check is with Head Chef | Cook, `cook-run` Proof |
| 5 | Merge gate, merge and release | Cook, `cook-closing`; Head Chef for `🍽️ Batch ready` |
| 6 | Closing, remove Cook's worktree, then the Watchdog at run end | Cook and Head Chef, `cook-closing` and `head-chef` |

Head Chef launches the wave review when [Product Owner](sop/head-chef.md#product-owner) says that it is due. Steps 0 to 6 then start again on the wave that the Product Owner reports ready. A QA item runs outside these steps, under Head Chef. A QA record runs steps 1 to 6 on its own layer, under [QA findings](sop/cook-run.md#qa-findings).

Batch that opens no PR: its Cook does the work, skips the PR part of step 1 and steps 2 to 5, and reports that choice. Fast track skips docs and both loops: Cook implements every card, adds required release content, then goes to step 4.

## Shared rules

- Head Chef plans one stack per batch. Cards that blockers link go in one stack, unless a card needs another card's merge, release or QA result: that card goes to a later batch. An independent chain of cards goes in that stack, or in a separate batch that runs in parallel under Decisions. Cook uses 🧰 gh-stack for one PR per card. Assign each PR to `pr-assignee` with `gh pr edit <n> --add-assignee <pr-assignee>`, since T3's PR tools cannot set an assignee; 🧰 file-pr writes each description
- Cook is sole writer in its worktree and owns every restack and the merge
- Head Chef and Cook, whose threads run long, each apply 🧰 tool-call-delegation: the role schedules its tool calls, and its tool workers run them. Every other role runs its own calls. A tool worker takes the profile of that skill from the registry. It never takes the model of its lead, nor a model that Pascal named for a role. A tool worker runs its calls itself, starts no delegate and reports only to its lead. When a verdict or a Proof cites evidence, the tool worker returns that evidence verbatim, or as a file in the work folder of its lead when the evidence is long
- Reviewers, council seats and tool workers write nothing outside their machine; network reads are allowed. Their lead runs each outside write a step needs, e.g. a push or a GitHub write, and records the command in its Detail or PR body
- Threads on one machine run a repository's full gate, e.g. `just check` or `just signoff`, one at a time with `flock ~/.cache/brigade-<id4>/gate.lock <command>`. Where `flock` is missing, use the machine's lock tool. A narrow run, e.g. one test by name, needs no lock. A gate that failed under load runs again under the lock, never around it. This lock applies to every full gate a step runs, e.g. a Proof or merge signoff
- Before a reviewer probe patches an installed dependency, the reviewer asks Cook for a package copy. Cook copies it into a separate private scratch directory per reviewer, without hardlinks or symlinks to installed files. Run the probe against that copy; keep installed packages and shared package caches unchanged
- While a delegate reads your worktree directly, e.g. a Verify run needing uncommitted changes, keep its files, index and commit unchanged until completion or confirmed cancellation. Reviewers follow the checkout choice in [Loops](sop/cook-run.md#loops) and [Plan review](sop/product-owner.md#plan-review)
- Put each fix in the layer whose change added the faulty text, even when a later layer also changed its line; for text from trunk, use the layer whose change made it wrong
- Cook follows repository's `AGENTS.md` procedure first: recipes, gates and commands, never the decision to merge, which [Decisions](#decisions) owns. Solo skills [cook-run](sop/cook-run.md#solo-recipe) names, starting with 🧰 poteto-mode, fill what it leaves open. Treat issue proposals as drafts: verify each command, flag and message against the tool's source or a throwaway run before copying it. Report each false line and its fix to Head Chef
- Head Chef writes `~/.cache/brigade-<id4>/rules.md` once: the judgment rule that opens [Decisions](#decisions), these Shared rules, [Work folders](#work-folders) and Pascal's standing instructions, leaving out any rule a role's loaded skills already give, e.g. oem's signature line. Every launch message, loop brief and tool-worker brief carries `Rules: <rules.md path>`, plus the additions it inherited and its own. A delegate that tests how an agent acts without the run's context gets a separate `rules.md` with both data-safety rules and only its checkout, work-folder, deletion, repository, concurrency and GitHub limits
- A comment posted via Pascal's account does not wake the Cook's watch; Head Chef also sends it to the Cook with `t3_thread_send`
- When Pascal writes to a Cook directly, act, record the change in Detail and include it in next allowed message to Head Chef
- Keep going without Pascal within agreed repositories and their PRs and issues. The run may push, open or update PRs and issues, and force-push its own branches with `--force-with-lease`. Merge deploys under the merge rule in Decisions and retro issues in Pascal's repositories are allowed
- Before a live proof removes, rewrites or refreshes real data, or before merging a job that will, Cook takes a backup or snapshot, runs the restore path once and checks restored data. Include needed token and API budget. A scheduled job writes and verifies a backup of each item before deleting it, outside every path any scheduled job prunes. Record restore result and backup location in Detail
- Never print the text or diff of a file that can hold a secret, e.g. a shell startup file, keyring template, `.env` or credentials file, context lines included. Record only its path, status and line count; check a move with a count or a hash
- Before retrying a launch, merge, deploy or release, check in T3, GitHub or deploy output whether it already happened
- If a skill is missing, find it in https://raw.githubusercontent.com/pascalandy/skills/refs/heads/main/docs/references/remote-skills.md

### Retros

For each enabled role, run 🧰 andy-mode ; retro-skill-usage, then 🧰 andy-mode ; retro-global. Each retro files the highest-value issues, up to `retro-max-issues` per thread. Quote in the issue the lines of any log or report it relies on, with command and exit code when there is one; for a screenshot, describe what it shows. Never cite a path under `~/.cache/brigade-<id4>/`, which Close removes. Read the issue back before your final report, while the folder it quotes still exists. Done when each has issue links or a recorded no-findings result.

## Work folders

Use `~/.cache/brigade-<id4>/<thread>/` for temp files and caches, with `TMPDIR` set to its `tmp/` subfolder. `<thread>` is `head-chef`, `cook-<b>.1`, `product-owner-<p>`, `watchdog-head-chef`, `qa-<q>` or `<task>-<b>.1-<k>`, where a reviewer's `<task>` is `loop-<n>`. The delegates of a Product Owner use `<task>-po<p>-<k>`, and the `<task>` of its reviewer is `plan-review-<n>`. A lead's brief names its delegate's own folder by these patterns, never the lead's own folder. Create both folders before work. A shared daemon a command starts, such as sccache's server, keeps the `TMPDIR` it started with: start it, or run that command, with `TMPDIR` outside any folder a thread removes. Keep a Cook's work folder, briefs included, through `🍽️ Batch ready` and any Fix. Remove it before its final report, after any enabled retros: in Closing, Stop or a cut that leaves no card. Remove a reviewer's or tool worker's work folder before its final report; once that delegate has stopped, its lead removes the T3 checkout that `isolation: "worktree"` created for it, without `--force`, since a delegate cannot remove the checkout it runs in. Before it detaches, that delegate reads its checkout path and the branch T3 created for it and gives both in its report; it still removes, without `--force`, any other worktree it created. Before removal, record the branch the delegate reported; keep and report a branch you cannot tie to that delegate. After removing the worktree, delete only that run-created local `t3/` branch without escalating, with `git -C <clone> update-ref -d refs/heads/<branch> <literal nonzero isolation commit from the delegation brief>` only when the brief supplies that SHA; keep and report the branch if SHA is missing or guard fails. After the repository's Verify procedure, incl. its cleanup and quote steps in that procedure's order, and before it removes its worktree or work folder, a tool worker copies the evidence the Cook will quote, e.g. a Verify run folder with its command, tested head and exit code, plus ready-to-paste output of the repository's quote step when it has one, into `<Cook work folder>/evidence/<task>/` and reads the copy back there. Only after any required repository cleanup succeeds and the evidence copy passes readback, remove any separate temp run folders the delegate or its tools created for this run outside its work folder, e.g. a Verify run folder. Keep Cook's evidence copy and shared tool caches unchanged; keep and report any folder the repository forbids deleting. If repository's cleanup, quote, copy, readback or removal fails, stop cleanup, keep all remaining folders and report each remaining path with the failure. Cook reads that evidence there, pastes it untruncated into the PR and reads the PR back before Closing removes its own folder; if paste or readback fails, it keeps the folder and reports it. A path under the cache is not evidence. Neither is a file of the batch worktree that Git does not track, which Head Chef removes with the worktree: before a PR, an issue or a merged file cites one, the Cook copies it to a path that outlives the run, as the repository says or else as Head Chef decides, checks the copy and cites that path. A QA item writes in its run folder, which [qa](sop/qa.md) keeps outside caches and worktrees, a SHA-256 list of the evidence files its verdict cites, cites that list's path in its verdict, and delivers the list with the copies it relays. Delete as 🧰 oem says; remove a worktree with `git -C <clone> worktree remove <literal path>`. A thread removes its own folder and the folders of children it launched once they have stopped, except a folder a child reported keeping; Head Chef also removes the run's root. A folder already gone counts as removed. When a removal fails, keep that folder and its parents, and report its path to your parent, which relays it unchanged up to Head Chef. Recreate folders when resumed.

## Model selection

Head Chef selects `[cook]`, `[product-owner].agent`, `[qa].agent` and `[watchdog]` from `config.toml`. Cook selects `[loop-1].reviewer` and each seat of `[loop-2].seats`. Product Owner selects `review-1` and `review-2` of `[product-owner]`. When Pascal names a model for one role, in the invocation or at Align, that model replaces the entry of that role only.

1. Read your selection with `t3_thread_configure`, without `modelSelection`. For a Cook, choose `[cook].agent`. When Pascal asks for a Claude, Opus or DSF (DeepSeek Flash) Cook, in the invocation, at Align or during the run, choose `on-request-claude` or `on-request-dsf` instead, for the batches Pascal names or every batch, and record it with Align choices; a request during the run applies to Cooks not yet launched. `instance` names a driver, never an instance id: use the enabled provider instance whose `driverKind` is that driver in `orchestrator_capabilities`, even when a disabled instance carries the driver's name. Done when provider and model exist
2. Map `reasoning-level` to Codex `reasoningEffort`, claudeAgent `effort` or Pi `thinking`. Map `service-tier` `standard`/`fast` to Codex `serviceTier` `default`/`priority` or claudeAgent `fastMode` `false`/`true`. Send an option only when the model's catalog entry lists it. Table values override top-level defaults. A tool worker takes its model as Shared rules say. A Watchdog uses `watch-on-claude` or `watch-on-codex` from its parent's provider. Done when catalog supports each option, the seats of loop 2 sit on two providers and every Watchdog uses its parent's provider
3. Threads inherit runtime and interaction modes at launch; delegates inherit them from their lead. Keep `runtime-mode = "inherit"` all run, no mode change. Launches use `modelSelection`; delegations use `target`, renaming `instanceId` to `providerInstanceId`. Escalate an unavailable setting via the chain. Done when selection is supported

## Report

Before sending `🍽️ Batch ready`, `🔀 Batch merging` or a final outcome, each Cook posts a message in its own thread starting with `Detail · <role and id>`, e.g. `Detail · Cook 1.1 7f3a`. Name the freeze number and frozen heads it covers. Give each acceptance criterion of its cards with its evidence. Record each loop's rounds, reviewer and end, its ledger of fixed, declined and disputed findings with reasons, each merge gate's result, skipped steps, gaps not filed, and exceptional decisions. Post a new `Detail` after a changed head. When a `Detail` exceeds what one message takes, e.g. `send_to_user`'s 4000 characters, post it as numbered parts, each starting `Detail · <role and id> (<k>/<n>)`. Head Chef reads that thread and cites its threadId, but does not copy the Detail. Detail survives work-folder cleanup.

A Report message uses only its field set below. Max 8 lines and 1200 characters, excluding any [Asking Pascal](#asking-pascal) `$feel-me` block. A QA report uses [QA report and handoff](sop/qa.md#report-and-handoff) instead. So does a wave-feedback report, when the repository defines that round. These reports include their pictures inline.

Each freeze takes the next freeze number, from 1, even when its heads did not change. A Cook gives the freeze number in `🍽️ Batch ready`, `🔀 Batch merging` and `Readiness withdrawn`, and lists the freeze's PRs and heads in the first two. Head Chef's `🔀 Merge`, `⏳ Rework` and `🍽️ Hold` repeat the freeze number of the ready they answer. Later messages give the range only if needed to identify a partial outcome.

Head Chef's Close removes the disposable cache folders. A message to Pascal can cite PR, issue and artifact URLs, durable QA-disk paths, durable display copies and demo folder paths. It never cites a worktree or cache path as evidence. A follow-up can name a folder kept after a failed cleanup. Translate the explanatory text into the language of Pascal. Keep the summary fields, the factual results and the artifact references as they are.

For clock times in messages and Details, follow [Report times](../../SKILL.md#report-times).

`🍽️ Batch ready` or `🔀 Batch merging`, Cook → Head Chef:

```text
🍽️ Batch ready · freeze <n> · Cook <b>.1 <id4>
PR: #<n> <sha> · #<n> <sha>, checks <state>
Gates: <the doubted gate or open hard stop and your recommendation, or all pass>
Loops: loop 1 APPROVE on <n>/<high PRs> high PRs, <low PRs> low, loop 2 <end> at <each seat's score>; <fixed> fixed (<l1> by loop 1, <l2> by loop 2), <declined> declined
Not confirmed: <what and the command that would confirm it, or none>
Confidence: <level, evidence and remaining risk>
Detail: <Cook threadId, read with t3_thread_configure without arguments>
For Pascal: <🙋 lines, or none>
```

For `🔀 Batch merging`, replace first line's message. For `⛳ Batch delivered` or `⏹️ Batch stopped`, send outcome, deploy result, Detail threadId and `For Pascal: <items with GitHub URLs, or none>`. Give PR range only for a partial outcome. A batch that holds the `WNN-DEMO` card adds `Demo: <first line of the demo record, record PR URL, demo folder and the paths of its screenshots or captures>` to `⛳ Batch delivered`.

Head Chef → Pascal, in Canadian French. At Align, send Align plan below, followed by any open questions or advance authorizations formatted under [Asking Pascal](#asking-pascal) (`$feel-me`). Repeat the `Épic` (or `Démo`) block per Cook batch in launch order, one line per acceptance criterion; omit an empty line. The `Épic`, `Démo`, `QA` and `Chemin critique` lines show the wave map. Align plan has no line limit. For a later ask, send only the `$feel-me` block.

```text
⚠️ Conflit : <route rule> contre <repository rule> → <decision>, or omit
Je veux <goal>, pour régler <problem>
Vague : <wave> · <prête pour les agents, or pas prête : <n> points pour toi>
Épic <E##> (Cook <b>) · <repository> · après <dependencies and blocker reason, or aucun> · en parallèle avec <parallel epics/Cooks, or aucun> · release <oui/non> · cook <Cook model> · revue <reviewer model>
- <task> : <acceptance criterion> → <evidence that will prove it>
Démo <WNN-DEMO> (Cook <b>) · <repository> · après toutes les tâches de la vague · cook <Cook model>
QA <q> : teste <tasks> · avant <epics/Cooks that wait on it, or aucun>
Chemin critique : <epics/Cooks in order> · <length> tâches · <Cooks running at once>/<max-parallel> au plus
Pour toi : <Pascal-owned tasks>
```

Head Chef messages Pascal only for an action in Asking Pascal, a requested status or these notices: Align plan, a merge outcome, a wave review's summary, withdrawal of a Pascal ask, QA start and QA end, each full QA report relayed inline, the wave demo record, the wave-end feedback round under [Wave feedback](sop/head-chef.md#wave-feedback) when the repository defines one, final report and kept folders after cleanup. It never relays that there is nothing to do. A merge or withdrawal notice has at most 3 lines: outcome, PR range and next step. The wave demo notice gives the first line of the record, the record link and the video folder. It shows the screenshots or captures inline when they exist, so that Pascal can review the demo quickly. The summary of a wave review has at most 5 lines: the closed wave and whether its exit criteria are met, the QA verdicts and the open findings, each change to the structure of the plan, the wave that is ready, and the plan PR.

Head Chef records overrides, exceptional calls and authorizations in its Detail. Include it in next allowed message as one `<details>` block after any open `$feel-me` block, with summary `Detail · Head Chef <id4>`. Write settled asks in prose inside it. Message's line limit excludes Detail. For the final report, which summarizes the whole run across all executed waves (deduplicated by `<repo>:<epicId>`), use this template:

```text
<⛳ or ⏹️> <done>/<epics> épics livrés : <one-line outcome>
PR fusionnées : <#<n>–#<n>, or aucune>
Plan : <each wave reviewed with its plan PR, or aucun>
QA : <QA <q> verdict, report URL and fixed findings, per QA item, or aucun>
Démo : <per wave, the WNN-DEMO record link and its folder of videos and screenshots, or aucune>
Reste pour toi : <unanswered questions, facts decided on a safe default, decided follow-up work with GitHub URLs after a Stop, then each external_gap machine with its cause and fix command, or rien>
Suite : <C'est terminé : tu peux lancer <WNN> (<wave name>), the next wave the plan marks ready ; or Aucune vague prête : <what it waits on>>
```

`📍` progress, in Cook's own thread, at end of each process step: `📍 <card> <step>/6 · <PR URL> · checks <state>`, where `<step>` is the step's number in the [Process table](#process), never in the repository's own checklist. Cook posts this line as its own message when the step ends, and does not send it to Head Chef. Step 1 posts one line per card. Steps 2 to 6 cover the whole stack: post one line with `stack` as `<card>` and top PR's URL.
