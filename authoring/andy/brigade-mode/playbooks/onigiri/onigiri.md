---
description: "Run a wave plan under one Head Chef. Head Chef prepares the wave, Cooks deliver reviewed PR stacks in parallel where possible, and independent QA verifies Epic acceptance before merge. Route findings to triage, preserve evidence and close each wave with a demo."
---

# CU1. Batches under one Head Chef

## Vocabulary

- **SOP**: a role's procedure in `sop/`
- **Batch**: one Cook's work in one repository, tracked in `watch.toml`. For implementation, group cards by epic under [Decisions](#decisions). The wave demo has its own batch. In messages to Pascal, use wave-plan terms (Wave, Epic, Task, QA, Demo). Never call a batch a "lot"
- **Card**: the complete output of `plan_graph.py show <ID>`
- **Blocker**: a graph edge from the RWP 6.1.0 plan. A shared file is not a blocker; stack cards that change the same file in one batch
- **Wave map**: Head Chef's view of graph batches, dependencies, parallel work and the critical path
- **QA item**: a plan task for independent tests. Final Epic QA tests the candidate before merge. Intermediate QA tests merged cards. It opens no PR and has no Cook
- **Wave plan**: a rolling-wave-planning 6.1.0 JSON plan in `plan/project.json`, `plan/waves/*.json` and `plan/events.jsonl`. Execute only the active wave after `check` passes, `ready.agent_ready` is true and `ready` lists the card
- **PM item**: a point for which a wave plan waits on Pascal, such as a human task or an open question. Head Chef identifies PM items and asks Pascal directly
- **Demo task**: the task `WNN-DEMO` of a wave plan. Each active wave has one by default. It gives Pascal a demo that is easy to watch: guided videos and screenshots of what the wave changed for a user, or the reason that nothing visible changed. It tests nothing. The `show <ID>` card gives the demo recipe, based on `references/demo-task.md` of rolling-wave-planning and the `## Demo` section of `plan/qa.md`
- **Tool-call delegate**: a delegate that runs tool calls for its lead under 🧰 tool-call-delegation. The lead is the role that schedules those calls
- **Chain**: reviewer or tool-call delegate reports to its lead, Cook and QA to Head Chef, Head Chef to Pascal
- **Review tier**: `high` or `low` for one PR, from the rule the repository's `AGENTS.md` gives, applied to the files the PR changes. Without such a rule, every PR is high
- **Loop 1**: 🧰 review-loop on one high PR, using the manic-1 (adversarial) and manic-2 (blast radius) barrages
- **Loop 2**: the epic council. A seat is one reviewer that `[loop-2]` names for the Cook's provider. Both seats review independently within one 🧰 review-loop budget on what will merge together, whole stack or single PR, using the manic-3 (Outcome and docs) and manic-5 (simplicity and tests) barrages. Exception: when every PR in the complete cumulative Loop 2 subject (the closing stack plus any earlier merged PRs from `epic.merged_prs` that skipped Loop 2) is `low` and touches only QA evidence or demo files under the repository's `AGENTS.md` path rules, Loop 2 runs seat 1 alone. Each reviewer gives a score out of 10
- **Epic Check Cook**: the fresh `🍳 Cook · Epic Check 01` that takes over the closing Cook's slot and worktree after implementation, docs and Loop 1. It owns Loop 2, independent QA coordination, discretionary Full, fixes and merge
- **Fast track**: `$brigade ; onigiri ; manic-4` or Pascal’s request during a run. Skip docs and both review loops where permitted. Keep the hand-off, required release content, QA and mandatory checks
- **Shipped behavior**: what a user or caller of the cards' work can observe. A comment, wording, format, docs or test-only change keeps approval when it leaves that unchanged, even if a reviewer proposed it. Text an agent executes, e.g. a prompt or a skill instruction, is behavior

## Plan and journal contract

Use the RWP 6.1.0 CLI and JSON plan. Head Chef alone runs `log` and edits `plan/`. Cooks, QA and the Watchdog never run `log` or edit the plan; they report facts to Head Chef. The launch brief contains each task card: Head Chef pastes `show <ID>` verbatim, adds route execution rules and reviewer selections, and may append short `Head Chef notes` for mid-wave decisions, traps or risks that realign a Cook. Do not rewrite the card, write a full file analysis, or leak implementation notes into QA briefs.

Head Chef keeps one journal worktree and branch per repository for the wave and runs `log`, `status` and `ready` there. Each `log` appends to `events.jsonl` and re-renders `plan/views/`; commit each append. A commit that changes only `events.jsonl` and `plan/views/` is journal-only: it needs no plan review, no sparring, and merges in batches through a plan PR at checkpoints (with the next triage or review PR, after each epic merge, and before Close). Launch, Coordinate and QA items read `status`/`ready` on that journal branch, not on the published default branch. Recovery reads that branch. Cook PRs never touch `plan/`, so no rebase conflict arises except in `plan/views/`, which `render` regenerates.

Head Chef uses `check -v`, `status`, `ready`, `show`, `log` and `render`. Require a clean check and `ready.agent_ready: true` with eligible work before launch. Graph dependencies determine order. `check -v` touch overlaps within one epic mean stack those cards in one batch. Before launching, Head Chef logs a `start` event for each task with `by` set to its slot ID (for a Cook, `cook-<b>.1`; for QA, `qa-<q>`); the event is the claim. Use `ready --by cook-<b>.1` to find stackable work.

During a wave, every plan change (triage, carry, review and journal batches) happens in the repository’s one journal worktree, on its current journal branch, so the plan PR carries pending journal commits. After that plan PR merges, branch from the current journal branch and replay the journal commits logged while the PR waited onto updated `origin/HEAD`, as [Planning](sop/planning.md#prepare) step 1 says. Keep the journal worktree until Close. Journal-only batches (only `events.jsonl` and `plan/views/`) pass the Checks gate only: no plan review and no sparring. Plan PRs with wave or project changes keep their reviews.

After merge, Head Chef logs task `done` with merged `pr` in dependency order; `stop` (`replan` or `impediment`), `resume`, `discovery`, `release` with `why` identifying split or abandon, QA `verdict` (`revision`, `report`), each `finding`, and `finding_closed` after QA recheck. Demo uses `start` then `done` with `result`. At wave review (every batch final or stopped), log `carry`, PM-authorized `drop`, the PM decision and `close` with each exit criterion and evidence. Log an in-scope PM question as soon as it arises. Launch new work only while `ready.agent_ready` is true for the active wave. Use `ready.agent_ready` for launch eligibility and the active wave's entry in `status.waves[]` for `epics_done` and `epics`. Dependents of a QA task wait until its verified tasks are `done`; run `ready` after logging `done`. See [Planning](sop/planning.md).

Journal-only commits need no plan review. Ordinary triage edits and wave-review edits to a `draft` wave get one review (`review-1`). Promoting a wave to `ready`, substantively restructuring an already-`ready` wave, or restructuring `project.json` keeps both plan reviews (with round 1 in parallel).

## Roles

**Primary roles** coordinate or own delivery. Head Chef owns the wave plan and the run. Cook owns a batch, with Epic Check as its closing specialization. **Supporting roles** are QA, Reviewer, Watchdog and Tool-call delegate. QA owns the independent verdict. Required reviews and QA can block a merge. Pascal retains product decisions and UAT.

| Role | Runs as | Title | Statuses | Responsibility |
|---|---|---|---|---|
| Head Chef | Pascal's pinned thread in the brigade's T3 group | Group: `<project> <id4> <status> <wave>`; Title: `Head Chef <id4> <done>/<epics> epics` | 🟢 ⏳ ❓ ⛳ ⏹️ | Bridges needs and requirements, splits batches, creates each Cook's worktree, launches and guides Cooks, resumes coordination on escalation, relays QA evidence and the wave demo report, retains and removes Cook and QA worktrees under Coordinate. Edits only `plan/` in the project and opens only plan PRs during the run |
| Cook | Thread bound to its own worktree | `🧑‍🍳 Cook <b>.1 <id4> <status> <batch>` or `🍳 Cook · Epic Check 01` | 🍳 ⏸️ 🍽️ 🔀 🧹 ⛳ ⏹️ | Implementation Cook delivers cards, fast checks, docs and required Loop 1. Epic Check Cook takes over its same slot and worktree, owns Loop 2, QA coordination, discretionary Full, fixes and merge. Epic Check verifies and merges the Epic |
| Watchdog | Head Chef's delegate | `🐕 Watchdog · Head Chef <id4>` | none | Ticks in its own thread, wakes a thread whose last turn failed, alerts Head Chef on persistent failure, an unreported end or a stranded review |
| Reviewer | Cook's or Head Chef's delegate, one review-loop round | `👀 loop-<n> · Cook <b>.1 <id4>` or `👀 plan-review-<n> · Head Chef <id4>` | none | Reviews one round of loop or plan review `<n>` under its brief |
| Tool-call delegate | Delegate of its lead: a Head Chef or Cook | `🔧 <task> · <role and number of its lead> <id4>` | none | Runs the tool calls or the side work that its lead delegates, such as the Verify of the repository |
| QA | Head Chef's delegate, one per QA item | `🧪 QA <q> · Head Chef <id4>` | none | Tests the QA card on its pinned revision without implementation context. Reports its verdict, findings and evidence to Head Chef |

`<id4>` = last four characters of first Head Chef's threadId; a Head Chef that takes over the run keeps it. `<b>` numbers batches in launch order. The implementation title keeps `.1`. Number Epic Check hand-offs from `01` within the run, separately from Epic IDs. Keep the assigned number on recovery. The first active title is `🍳 Cook · Epic Check 01`. Use the slot and thread ID for routing. `<n>` is `1` or `2`. `<q>` numbers QA items in launch order. `<task>` names the side work in one word, e.g. `verify`. `<done>/<epics>` counts completed epics in the displayed wave scope. Status is always the emoji alone (never add an item label after ❓). Words in the Statuses table are a glossary; never put them in a title or group name. For multi-repo runs, the group name uses `<projects> <id4> <status> <waves>` within T3's 80-character limit; before the wave ID is known during initial hand-off, omit `<wave>`. Progress goes in `📍` lines, never in a title.

A title or group name shows computed status. It does not prove a report arrived or an external action finished. Parent's `watch.toml` notes received child phases, holds and report receipts. Check T3 for a launched thread's run state and settlement. Check GitHub for PR heads, checks and merges.

Rename and group as 🧰 t3-runtime says; Head Chef reports its own rename or group failure to Pascal. While Head Chef is pinned, T3 places live Cooks with it in `Pinned` under Head Chef's header, so on every group status or wave change, after confirming a Cook settled, or after reactivating the newest settled Cook, Head Chef updates `group.name` on itself and on the newest currently settled top-level Cook in `settledThreads` (at most 2 `t3_thread_group` calls, never delegates, preserving every thread title). If pinning failed or was removed so the group sits in `Active`, also update live top-level Cooks. If `t3_thread_group` is unavailable or denied (e.g. Thread groups disabled), report it once, never stop, and append `<status> <project> <wave>` to Head Chef's thread title (`Head Chef <id4> <done>/<epics> epics <status> <project> <wave>`). A denied rename or group call never starts the Stop procedure: only Pascal's Stop does. A Done when that names the title or group counts that condition as met once that failure is reported; its other conditions still apply.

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
| 🧹 closing | Cook records objective frictions and runs cleanup | none |
| 🍽️ served | Cook sent `🍽️ Batch ready`, waits for Head Chef's decision | none |
| ⏸️ paused | Cook waits on the Head Chef | none |
| ⛳ delivered | All in-scope slots and own deliverables are done | Head Chef, Cook |
| ⏹️ stopped | Work closed without delivery after Stop, a cut or replacement | Head Chef, Cook |

Cook, in priority order:

1. ⏸️ while waiting on Head Chef for an answer other than a decision on `🍽️ Batch ready`
2. Once batch stops, or its stack merged and its release is done: 🧹 until friction notes and cleanup are done; then ⛳ for a merged and released batch, else ⏹️
3. 🔀 after the merge rule in Decisions authorizes frozen heads or Head Chef sends `🔀 Merge` for their freeze, through release; a Stop read before the first merge command ends it with no merge
4. 🍽️ after `🍽️ Batch ready`, while waiting for Head Chef's decision
5. 🍳 otherwise

Batch without PRs: finishing Cook's own work satisfies its checks, merge and merged facts. A release is done when completed, not required or cut by Pascal.

Head Chef's 5-state machine (group status, emoji alone):

- **Open run**, in priority order:
  1. ❓ while Pascal owes an answer to an item in Asking Pascal. A held batch adds an item once no other batch or Head Chef work can progress
  2. 🟢 while doing its own work, answering a Cook or preparing Close
  3. ⏳ while any in-scope batch (including `WNN-DEMO`), plan change or QA task is unfinished, launched or not, or any launched Cook is not yet settled
- **Completed Close** (terminal states, superseding non-blocking unanswered items retained in `Reste pour toi`):
  4. ⛳ when every launched Cook is final and settled, at least one in-scope item was delivered and no Stop came
  5. ⏹️ otherwise once Close completes (after Stop or when nothing was delivered)

Head Chef keeps two separate counts:

- **Displayed epic count (`Head Chef <id4> <done>/<epics> epics`):** tracks the displayed wave scope per repository in `watch.toml` (`displayedWaves`), identifying each epic by `<repo>:<epicId>`. `<epics>` counts non-dropped in-scope epics of the displayed wave scope (`WNN-DEMO` belongs to the wave, not to an epic, and keeps the group at ⏳ until done); splitting one epic across Cooks does not change `<epics>`. `<done>` counts epics whose tasks are done or dropped, whose current final QA passed or was waived, and whose blocker and should findings are closed or waived. Apply the same plan conditions at wave review. If triage adds a task or QA rejects an epic, `<done>` recomputes downward. When a wave review opens a new active wave in scope, advance that repository's displayed wave scope; when the final wave review leaves no active wave, retain the completed wave scope through Close
- **Internal delivery ledger (`watch.toml`):** counts delivered Cook batches over in-scope batch slots for Cook completion and wave-review readiness. A cut batch, or one whose cards were all cut, leaves that ledger count. A stopped thread keeps the count it had. A replaced thread leaves the tree when archived; its replacement takes the slot. Only `⛳ Batch delivered` increments the ledger count. `Batch merged` notice does not. Plan changes stay out of that count

## Messages

Use the resulting status emoji. For a handoff that needs a reply, follow 🧰 t3-runtime through receipt and stay live until the receiver acts. Acknowledge by acting, not with a separate progress message.

For final Cook reports, send once and settle in the same turn on success. A queued send permits settlement, not a receipt. Resolve uncertainty with the same `clientRequestId`. Head Chef notes receipt only on seeing the outcome; reconcile a missing report under [Coordinate](sop/head-chef.md#coordinate). QA follows [QA](sop/qa.md).

| Message | From → to | Effect |
|---|---|---|
| 🍽️ Batch ready | Cook → Head Chef | A real doubt or hard stop remains; Cook freezes its stack, waits for a decision |
| 🔀 Merge | Head Chef → Cook | Settles the doubted gate for the heads of its freeze under Decisions and authorizes their merge |
| 🔀 Batch merging | Cook → Head Chef | Notifies a merge the merge rule allows |
| Cards merged | Cook → Head Chef | Names the PRs that landed so Head Chef can log completion in dependency order; counts nothing |
| Batch merged, with deploy results | Cook → Head Chef | notes merge progress, without counting delivery |
| Readiness withdrawn | Cook → Head Chef | notes a return to Fix, withdraws its freeze and any merge decision for it |
| ⛳ Batch delivered or ⏹️ Batch stopped | Cook → Head Chef | Counts final batch outcome |
| ⏹️ Stop | Pascal → Head Chef → Cook | Closes remaining work once a stack whose first PR landed has landed |
| ⛳ or ⏹️ `<done>/<epics>` épics livrés | Head Chef → Pascal | Reports final run outcome across all executed waves |
| ⏳ Rework, 🍽️ Hold, ⏹️ Drop | Head Chef → Cook | notes Head Chef's decision or relays Pascal's answer; only Pascal can Drop |
| Epic Check ready | Implementation Cook → Head Chef | Transfers the closing slot under [Epic Check hand-off](sop/head-chef.md#epic-check-hand-off). Never counts as delivery |
| Epic QA request | Cook → Head Chef | Names the Epic, final QA item, closing SHA and tree ID for [final Epic QA](sop/head-chef.md#final-epic-qa) |
| Epic QA result | Head Chef → Cook | After each attempt report, relays its SHA, verdict, evidence and reproductions. A failed or blocked run holds the merge |
| QA start | QA → Head Chef → Pascal | Announces the reserved GUI session under [QA items](sop/head-chef.md#qa-items) |
| 🧪 QA evidence ready | QA → Head Chef | Starts the authorized transfer actor that the brief names, for the durable relay copies and the run summary |
| 🧪 QA evidence received | Head Chef → QA | Confirms the readback on the receiver side. QA reports done only after it |
| 🧪 QA end | QA → Head Chef → Pascal | Reports a blocked or cancelled run and its available evidence. Releases the GUI reservation. The QA item stays incomplete |
| 🧪 QA done | QA → Head Chef → Pascal | Gives the verdict, scenario results, findings and PM evidence report. Head Chef relays the full report inline. The settling final verdict is logged on `Cards merged` |
| `🙋 <card> : <URL>` | Cook → Head Chef | Reports a ready Pascal-owned card to Head Chef, which verifies it against the Plan and presents it to Pascal under Asking Pascal |
| ⏹️ Cut `<card>` | Head Chef → Cook | Removes scope Pascal cut |
| `🐕 Watchdog <id4>: wake` | Watchdog → watched thread | Queues a resume turn after a failed turn |
| `🐕 Watchdog <id4>: <finding>` | Watchdog → Head Chef | Reports a failed turn that a wake did not resume, or a thread that ended without its report; [Coordinate](sop/head-chef.md#coordinate) owns the response |

Cook → Head Chef messages use only this table, questions and a report another rule asks for, e.g. a kept folder. Note other progress in Detail.

## Decisions

When a rule's words do not fit your case, apply its purpose, decide and note the decision in your Detail. Applies to every rule of this route. Never stop to ask which rule wins. One exception: when this route and a repository rule conflict and this route does not settle it, decide as above and state the conflict and your decision as the first line of Head Chef's Align plan, or of its next message to Pascal when found later; a Cook sends it to Head Chef. An explicit instruction from Pascal overrides a rule; Head Chef writes it in the Cook's Plan.

Invoking this route is Pascal's "full send" request: it decides that a batch merges. A repository's `AGENTS.md` or docs own only the procedure, e.g. recipes, gates and commands, never that decision. Cook merges alone when every merge gate's purpose is met and no [hard stop](#hard-stops) is open; nobody asks Pascal for merge permission. Send a real doubt to Head Chef, incl. a loop ended at budget or on a dispute, or a required check that stays unconfirmed. Head Chef decides from the evidence and notes its reasons and remaining risk in Detail. Its `🔀 Merge` settles the doubted gate for the frozen heads; loop's noted end stays as it was. Only a hard stop goes to Pascal. Other questions follow Asking Pascal.

| Choice | Rule | Decides |
|---|---|---|
| Wave plan | Head Chef follows [Planning](sop/head-chef.md#planning) for hand-off, triage and wave review. Only Head Chef and plan reviewers load 🧰 rolling-wave-planning. For each Cook or QA task, paste the `show <ID>` output verbatim and add route execution rules and reviewer selections; for Cooks, Head Chef may append short `Head Chef notes` to realign on mid-wave decisions or traps. Launch only after `check -v` passes and `ready.agent_ready` is true | Head Chef |
| PM item | For the initial plan and wave review, apply Pascal’s existing authorization only within scope. Ask about unresolved blockers for the current decision or the next wave to start. Preserve all hard stops, explicit refusals and PM-only waivers. Keep later items by wave for `Reste pour toi` without pausing | Head Chef |
| Implementation | Cook decides implementation details and states them in its PR; escalate only a replan, an impediment or a hard stop | Cook |
| Parallel or serial | Give each epic one batch, so that loop 2 reads one epic. Graph-required merge and QA boundaries, including intermediate QA between tasks of one epic, take precedence over one batch per epic and over `touches` stacking; split the batch at such a boundary. Stack other `touches` overlaps of one epic inside its batch. Run two epics' batches in parallel unless `check -v` lists a `touches` overlap between them, in which case run them in series; absent `touches` never serializes. Stay within `max-parallel`. A batch has one Cook, which implements its cards in graph order | Head Chef |
| Epic Check | After implementation, required docs and Loop 1, Head Chef replaces the closing Cook with a fresh Cook in the same slot. The successor runs Loop 2, requests independent QA and may run discretionary Full in parallel on that exact frozen candidate SHA. It fixes failures, preserves all required checks and merges only once both QA (or PM waiver) and Full pass on that exact SHA | Epic Check Cook; Head Chef controls hand-off and QA |
| Merge | Apply [Merge gates](#merge-gates) to frozen heads, then follow [cook-closing](sop/cook-closing.md#merge-gate-and-merge) | Current Cook; Head Chef settles doubts |
| Release | If repository's `AGENTS.md` or release doc requires a release after a merge, release. Otherwise do not release | Head Chef, at Align |
| Docs | Put a card's doc change in that card's layer. Open a top docs PR only for docs no card owns | Cook |
| Another machine, e.g. macOS | Use 🧰 fleet from the machine of the run. For macOS, follow its Roles section for the machine and who runs the check. When the Roles section calls for a handoff, give Pascal the commit and exact check command and collect the result. Use the remote procedures below when the fleet access matrix lets you run the check. Name the machine in the report. Public repository: use fleet's `check_remote.py` receipt for the tested head and exact `--command`. Private repository: note in your Detail host, worktree, folder and tested SHA, plus borrowed checkout's `git worktree list --porcelain` and `git for-each-ref` before adding yours. Create a detached worktree at `HEAD`, fetch with `git fetch --no-tags --no-prune <repository URL> <tested SHA>` inside it, then check out that SHA there; only its `FETCH_HEAD` is written. Before your final report, remove that worktree without `--force`, then your folder under Work folders. Check both paths are gone and borrowed checkout's refs match your note. If either procedure fails, stop, keep what remains and report remaining paths to Head Chef with the reason. Leave borrowed checkouts. Optional check: explain why its absence cannot change the result | Cook |
| Pascal-owned card ready, e.g. a mockup | Align marks these cards in the Plan. When one is ready, Cook sends `🙋 <card> : <URL>` at once and keeps other work running. Head Chef checks the card against the Plan, then presents it to Pascal under [Asking Pascal](#asking-pascal) in same turn or returns the card with each mismatch | Cook sends; Head Chef checks and presents |
| QA item | For final Epic QA, launch independent QA after required reviews (Epic Check may run discretionary Full in parallel on the exact same frozen candidate SHA). The QA attempt keeps one `start` for the QA ID across retries; Head Chef checks `ready` and logs `start` with `by: qa-<q>` before delegation, while a finding recheck logs no new `start`. On rejection, Head Chef logs `qa_attempt` (`verdict: "rejected"`, `revision`, `report`) and relays the `Epic QA result` to Epic Check, which fixes in place on the candidate; QA tests the new candidate SHA under the same QA ID. When a passing candidate QA attempt must still be retested (for example after a `Full` failure before merge), Head Chef logs `qa_attempt` (`verdict: "accepted"` or `"accepted-with-findings"`, `revision`, `report`) so the journal resets the consecutive rejection streak without closing the QA ID. A blocker or should holds merge. For the settling attempt, Head Chef logs `verdict` (with `revision` and `report`) and findings once, on `Cards merged`, after the landed revisions match the tested integration and before the tasks' `done`; a Full fix is a retest under the same QA ID. The verdict is `accepted` or `accepted-with-findings` with nits only. After two consecutive rejections on the same epic, or a scope change, ask Pascal and log the decision. A fresh final QA ID applies only when an accepted final-QA verdict is already logged and the candidate then changes (such as work added in triage after the epic's final verdict was logged); Planning adds a fresh task without `replaces` and retargets every dependent `waits_for` from the old QA. It never applies after intermediate QA. See [Planning](sop/planning.md#triage). Dependents wait for verified task `done`, then run `ready`; QA verdict alone does not release them | Head Chef |
| Work after Close | Reopen the run. Align the addition, rewrite `rules.md`, re-arm the Watchdog, launch a Cook | Head Chef |
| Anything else with a safe default, e.g. a cost trade-off | If you have the context, decide and log it. Otherwise send it one level up with your default | Lowest role that has the context |

### Merge gates

Each gate passes when its purpose holds on frozen heads; its mechanics show how.

| Gate | Purpose | Mechanics |
|---|---|---|
| Checks | The code that merges is the code that was tested | Required checks pass on every frozen head. When the repository requires no status on each layer's head and merges with merge commits, one pass on the stack's top head covers every layer below it: post the owner status there, land the layers at their frozen heads as [cook-closing](sop/cook-closing.md#merge-gate-and-merge) step 3 says, and cite the tested SHA in each PR. When that pass fails, check each layer to find the cause. For a `Closing: intermediate` open-epic stack exempted from `Full` and `signoff` by the repository's `AGENTS.md` (when GitHub branch protection requires no status check), the required task-scoped fast-check evidence in the PR body satisfies this gate even if GitHub shows `no checks reported`; otherwise `no checks reported` proves no pass. A check on another machine follows the Another machine row; never skip it because it runs elsewhere. A pass holds when trunk moves after it. Rebase and run the checks again when GitHub reports a conflict, or when a trunk commit since the head's base touches a file that the PR changes. Do the same when that commit uses a type, function or file that the PR changes. After a rebase, note `git diff --stat <base>..origin/<trunk>` in Detail |
| Proof | Each acceptance criterion has evidence a reader can check | [Proof](sop/cook-run.md#proof) notes it in the PR. Epic Check needs passing independent QA (subject only to a noted PM waiver) and passing discretionary Full on the exact same frozen candidate SHA (they may run in parallel). Preserve every repository-required check |
| Review | A reviewer other than the author read every change to shipped behavior | Loop 2 and Loop 1 on each high PR have APPROVE under [Approval](#approval), no open `blocker` or `should`. An intermediate open-epic batch exempted by the repository's `AGENTS.md` needs Loop 1 on each high PR and defers Loop 2 to Epic Check on the cumulative epic. A stop without APPROVE leaves this gate open. Fast track notes the permitted skips |
| Undo | Everything the batch does can be undone: by a revert, by an edit history, or by a restore the Cook ran once | Reverting its PRs undoes its code. A required external edit keeps its own edit history. Real data the batch or a job it schedules removes or rewrites has the restore proof Shared rules require; with none, it is a hard stop |
| Reach | The merge changes nothing the public sees, or Pascal authorized what it changes | Deploy to Pascal's machines is not public. Deploy to a public site or live service is a hard stop. A required release follows the Release row |
| Judgment | The remaining risk cannot change the result | Apply Pareto 90-10 to work left. Challenge your verdict with 🧰 andy-mode ; sparring. Report confidence, evidence and low-impact remainder |

### Review delivery

Cook and Head Chef apply this to each selected seat, including plan reviews. At launch bind the seat, round and frozen subject (base, head, earlier ranges and PR edits) to its `taskId` and `childThreadId` in the ledger. Follow the delegate's `next`. When yielding for reviews, include each outstanding child thread link and seat in the turn's final progress message. On a partial return keep only the outstanding links. This lets the [Watchdog](sop/watchdog.md#one-tick) identify the current wait without reading a child's result.

On completion, save the returned `task_status` JSON object in your work folder. Only the delegating owner may call `task_status` or `t3_thread_read` on that child. Wait for the completion wake or confirmed terminal state. Never poll a running task. Run `uv run scripts/watch.py review <saved-taskId> <saved-childThreadId> <status.json>` from this skill. Record the returned run ID once. This verifies delivery only. Count the explicit verdict from that run for the bound subject and seat only. Apply [Approval](#approval) separately to any later subject.

On a missing or mismatched result, reconcile the original task before acting. A failed, cancelled or interrupted run supplies no vote even if its text says APPROVE. Preserve its findings. Respect Stop and holds. Once authorized to continue, confirm the old reader has stopped, then retry only that seat with a fresh task and the ledger in the same round on the unchanged subject. Withhold other seats’ findings from that round until all return. For a changed subject, reassess coverage first. Neither a score nor a decision by Head Chef fills a missing vote.

### Approval

An approval holds until shipped behavior changes. A behavior change goes back through both loops, in parallel: loop 1 on each changed high PR, loop 2 on what will merge together. Rate a changed PR's tier again at its new head; a PR that became high gets loop 1. A fix for a loop 2 finding needs only the next round of loop 2, unless it made a low PR high. Apply [Seats to recheck](sop/cook-run.md#seats-to-recheck) to determine which approvals still cover the stack. For a fix made after Loop 1 ended, the Cook can transfer the Loop 1 finding to both Loop 2 seats by including its Defect ID and fix SHA in their briefs. The transfer replaces a new Loop 1 round only when both seats explicitly return `resolved` for that ID on the corrected subject. An omitted ID or `still open` leaves the finding open. This covers each loop's APPROVE and each `🔀 Merge`. [Loops](sop/cook-run.md#loops) gives each reviewer an immutable base SHA and head SHA.

A restack or a change moved between layers keeps approval when top tree is unchanged on the same base. Compare `git rev-parse <approved-top>^{tree} <new-top>^{tree}` and both base SHAs. Note matching base and tree IDs in Detail; approval then covers the new frozen heads. Each new head still needs its required checks. Otherwise compare shipped behavior under the rule above before another merge decision. Stop voids unused approval: approval that no merge command used yet.

### Hard stops

Ask Pascal before proceeding with:

1. Real data with no proven restore
2. A change to secrets, auth or billing
3. A deploy that reaches the public
4. Scope: cutting a card, batch or required deliverable, or leaving the agreed repositories, incl. force-pushing a branch the run did not create

Pascal's answer clears a hard stop. So does an advance authorization from Align, while the frozen stack's own diff stays within its approved scope and conditions; describe that comparison in Detail. A scope change, cut or Stop voids it.

### Asking Pascal

Only these items set the group status to ❓ (emoji alone, with no extra label):

1. Align: a question the plan and agreed requirements leave open, at Align or for work added during the run. Never ask Pascal a choice a Decisions row covers
2. A hard stop above. At Align, ask in advance for each one the batch's own cards will hit
3. A fact only Pascal knows that the work needs now. Use a safe default when available and list it in `Reste pour toi`
4. Fault the brigade cannot repair, incl. a replacement Cook that fails again or a merge that fails twice for the same cause
5. Held batch once nothing else in the run can progress
6. Pascal-owned card ready, per Decisions
7. A blocking PM item under [Decisions](#decisions)

Head Chef uses 🧰 oem's When You Need Me in Canadian French. Use 🧰 feel-me's question rules, `### Décisions de l'agent`, `### N) 🙋` FMO/CMO options with `🟢 recommandé` and diagram for dependent parts. Skip goal restatement, file freeze and per-round `2nd-pass`.

Number questions continuously across the run. Map each number to its source slot and local item (e.g. `head-chef#1`) in `watch.toml` (`questionMap`). Ask up to 4 per round, blockers first. Keep ❓ for queued overflow. Put the block last above Detail; on later notices cite unchanged open numbers rather than reposting. Repeat the block only for new or changed items.

Pascal's reply decides the items it names (e.g. `1a, 2b`). `$feel-me`'s unanswered-question default applies only when Pascal replies to a presented round and leaves a non-exempt question from that round unnamed: that question takes its `🟢 recommandé` option, and Head Chef announces every accepted default in the next message. Silence never triggers that default, nor does a reply decide queued overflow not yet presented. All four [Hard stops](#hard-stops) above (including scope cuts), facts only Pascal knows, faults, Pascal-owned cards and human-task PM items are exempt: each stays open at ❓ (and in `Reste pour toi` if still open at Close) until Pascal answers it explicitly or an Align advance authorization clears a hard stop. A reply naming no item applies only to items open when sent: with one open item that has a `🟢 recommandé` option, `oui` accepts it; with several, `oui` accepts all stated `🟢 recommandé` options only when none is exempt. Otherwise ask in one line which item Pascal means. Keep a batch with an unanswered hard stop at 🍽️.

Before a role publishes a command block for Pascal to run that holds a guard, such as a revision check before `sudo`, it writes the block's refusal and success cases, in a file that holds only guarded blocks, and runs `uv run scripts/check_refusals.py <file>` from this skill's folder; `--help` gives the case format, where each refusal case names with `expect=` the explanation the block must print and a `privileged:` comment names each guarded command the block calls besides `sudo`, which the checker always stubs. It publishes the block only when the checker's answer has `"ok": true`.

## SOPs

Read only the SOP for your current role and step, plus each section it links to.

| SOP | Read when |
|---|---|
| [head-chef](sop/head-chef.md) | Coordinating the run, launching or replacing a Cook, or removing its worktree |
| [planning](sop/planning.md) | Handing off a wave, reviewing a finished wave, triaging work the plan did not include, or listing PM items |
| [cook-run](sop/cook-run.md) | Implementing, running a loop, documenting, proving, babysitting, fixing, a cut or Stop |
| [cook-closing](sop/cook-closing.md) | Applying the merge gate, merging, releasing or closing the batch |
| [qa](sop/qa.md) | Testing a QA item and producing its durable evidence and PM report |
| [watchdog](sop/watchdog.md) | Delegated tick: wake a failed thread, alert Head Chef |
| [manic-1](sop/manic-1.md) | Loop 1 reviewer: adversarial angle |
| [manic-2](sop/manic-2.md) | Loop 1 reviewer: blast-radius angle |
| [manic-3](sop/manic-3.md) | Loop 2 seat: Outcome and docs |
| [manic-5](sop/manic-5.md) | Loop 2 seat: simplicity and tests |

## Settings

Read [config.toml](config.toml) for settings and their readers; edit the source copy when changing them. Once per run at Align step 1 (before any role selection), Head Chef copies it to `<run-root>/config.snapshot.toml` and reuses that snapshot across waves and recovery so mid-run skill updates never cause silent config drift; reload only on Pascal's explicit order.

## Process

Follow only your role's steps:

| # | Step | Owner and SOP |
|---|---|---|
| 0 | Arm Watchdog, verify the published wave plan and prepare the wave map | Head Chef and Pascal, `head-chef` |
| 1 | For each card in Plan's order: diagnose first for a bug card, implement it on a new stack layer, open its PR, rate its tier, run loop 1 on a high PR until it ends; only then start next card | Cook, `cook-run` Implement and Loops |
| 2 | Docs and required release content; loop 1 on each high PR this step opens | Cook, `cook-run` Docs |
| 3 | For an Epic closing stack, [hand off](sop/head-chef.md#epic-check-hand-off) once. Epic Check runs Loop 2 on the stack unless fast track permits a skip | Head Chef and Cook, `cook-run` Loops |
| 4 | On the closing candidate obtain independent QA and Full (in parallel on the frozen candidate SHA). All Cooks collect proof and babysit checks | Current Cook, `cook-run` Proof. Head Chef and QA for final QA |
| 5 | Merge gate, merge and release | Current Cook, `cook-closing`. Head Chef for doubts |
| 6 | Closing, remove Cook's worktree, then the Watchdog at run end | Cook and Head Chef, `cook-closing` and `head-chef` |

Only the last implementation stack of each Epic (`Closing: yes`, derived from `plan_graph.py`'s `epic.remaining_tasks`) needs an Epic Check successor. Intermediate open-epic batches (`Closing: intermediate`) and the Demo (`Closing: standalone`) keep their Cook and never wait on final Epic QA unless the plan declares a dependency. Start eligible work under the existing wave scope. Keep the [wave review](sop/head-chef.md#planning) and repeat Align for the next ready wave.

The [numbered sequence diagram](diagram.md) shows the Epic Check execution sequence. Use the roles and steps above for execution.

A Cook without a PR reports that choice and goes directly to Closing after its work. Fast track skips the reviews and docs permitted by [Vocabulary](#vocabulary), never the closing hand-off or Proof.

## Shared rules

- Head Chef plans one stack per batch. Graph edges determine order. Same-file cards go in one stack; a card that needs another card's merge, release or QA result goes in a later batch. An independent chain of cards goes in that stack, or in a separate batch that runs in parallel under Decisions. Cook uses 🧰 gh-stack for one PR per card. Assign each PR to `pr-assignee` with `gh pr edit <n> --add-assignee <pr-assignee>`, since T3's PR tools cannot set an assignee; 🧰 file-pr writes each description
- Cook is sole writer in its worktree and owns every restack and the merge
- Every role isolates test launches, including preflight checks. On a boundary breach or unintended data change, stop affected work, preserve evidence and notify the lead immediately. Escalate to Head Chef, who informs Pascal, notes the incident and applies [Hard stops](#hard-stops) before resuming
- Head Chef and Cook follow 🧰 tool-call-delegation's three-tier routing to keep bounded reads and deterministic filters local and offload heavier mechanical or semantic phases in one call batch per distinct result. Other roles run their own calls. Tool-call delegates return cited evidence verbatim (in the lead's work folder if long); the lead verifies consequential claims with targeted checks instead of re-reading every cited file
- Reviewers, council seats and tool-call delegates write nothing outside their machine; network reads are allowed. Their lead runs each outside write a step needs, e.g. a push or a GitHub write, and notes the command in its Detail or PR body
- Serialize full gates (including Proof and merge signoffs) on each machine with `flock <run-root>/gate.lock <command>` or its local equivalent. Retry load failures under the same lock. Narrow tests need no lock
- Before a reviewer probe patches an installed dependency, the reviewer asks Cook for a package copy. Cook copies it into a separate private scratch directory per reviewer, without hardlinks or symlinks to installed files. Run the probe against that copy; keep installed packages and shared package caches unchanged
- While a delegate reads your worktree directly, e.g. a Verify run needing uncommitted changes, keep its files, index and commit unchanged until completion or confirmed cancellation. Reviewers follow the checkout choice in [Loops](sop/cook-run.md#loops) and [Plan review](sop/planning.md#plan-review)
- Put each fix in the layer whose change added the faulty text, even when a later layer also changed its line; for text from trunk, use the layer whose change made it wrong
- Cook follows repository's `AGENTS.md` procedure first: recipes, gates and commands, never the decision to merge, which [Decisions](#decisions) owns. Solo skills [cook-run](sop/cook-run.md#solo-recipe) names, starting with 🧰 poteto-mode, fill what it leaves open. Verify proposed commands and messages against the tool's source or a throwaway run before copying them. Report each false line and its fix to Head Chef
- Head Chef writes `<run-root>/rules.md` once per machine: the judgment rule that opens [Decisions](#decisions), these Shared rules, [Work folders](#work-folders) and Pascal's standing instructions, leaving out any rule a role's loaded skills already give, e.g. oem's signature line. Every launch message, loop brief and brief for a tool-call delegate carries `Rules: <rules.md path>`, plus the additions it inherited and its own. A delegate that tests how an agent acts without the run's context gets a separate `rules.md` with both data-safety rules and only its checkout, work-folder, deletion, repository, concurrency and GitHub limits
- A comment posted via Pascal's account does not wake the Cook's watch; Head Chef also sends it to the Cook with `t3_thread_send`
- When Pascal writes to a Cook directly, act, note the change in Detail and include it in next allowed message to Head Chef
- Keep going without Pascal within agreed repositories and their PRs. The run may push, open or update PRs, and force-push its own branches with `--force-with-lease`. Merge deploys under the merge rule in Decisions are allowed
- Before a live proof removes, rewrites or refreshes real data, or before merging a job that will, Cook takes a backup or snapshot, runs the restore path once and checks restored data. Include needed token and API budget. A scheduled job writes and verifies a backup of each item before deleting it, outside every path any scheduled job prunes. Note restore result and backup location in Detail
- Never print the text or diff of a file that can hold a secret, e.g. a shell startup file, keyring template, `.env` or credentials file, context lines included. Note only its path, status and line count; check a move with a count or a hash
- Before retrying a launch, merge, deploy or release, check in T3, GitHub or deploy output whether it already happened
- If a skill is missing, find it in https://raw.githubusercontent.com/pascalandy/skills/refs/heads/main/docs/references/remote-skills.md

### Retros

During the run, any local role that hits an objective friction (a skill script error, more than one `Full` run on the same stack, a redundant review round, a lock wait over 2 minutes, or a missing/dead skill reference) writes one factual line (`<slot> | <category> | <evidence>`) to its own file `<run-root>/frictions/<slot>.md`. Remote QA and read-only delegates include any objective friction line directly in their report to Head Chef instead of writing to a remote run root.

At Close, if `[head-chef].retro` is enabled, Head Chef runs one centralized retro pass over `<run-root>/frictions/*.md`, remote QA reports and cross-role Details instead of per-Cook end-of-thread retros. For a skill defect use 🧰 andy-mode ; retro-skill-usage. For a broader process issue use 🧰 andy-mode ; retro-global. Note `no findings` only when `<run-root>/frictions/*.md`, remote QA reports and Details show neither. On a return, consider only new evidence. File each finding once, up to `retro-max-issues` per retro. Quote the evidence, including command and exit code when applicable. Describe screenshots. Never cite a temporary path.

## Work folders

Head Chef chooses one absolute `<run-root>` per machine at `${TMPDIR:-$HOME/.cache}/brigade-<id4>` before setting per-thread `TMPDIR`. Share that root for rules and the gate lock. Give each delegate its own absolute folder, never the lead's.

- Create `<run-root>/<thread>/` for scratch and caches. Set `TMPDIR` to its `tmp/` subfolder and create it. Recreate on resume. Start shared daemons such as sccache with `TMPDIR` outside folders a thread removes
- Use `head-chef`, `cook-<b>.1`, `watchdog-head-chef` or `qa-<q>`. Use `<task>-<b>.1-<k>` for Cook delegates and `<task>-head-chef-<k>` for Head Chef delegates. Reviewer tasks are `loop-<n>` and `plan-review-<n>` respectively

**Evidence before cleanup**

- Tool-call delegate: follow the repository’s Verify, cleanup and quote steps in the required order. On any failure, stop cleanup and report all remaining paths and the error
  1. Copy the command, tested head, exit code and ready-to-paste quote output to `<lead work folder>/evidence/<task>/`
  2. **Data loss:** Before removing any worktree or work folder, read back the lead’s copy. Otherwise, cleanup can erase the only evidence
  3. Keep the lead’s copy and shared caches. Keep and report paths the repository protects
  4. Remove only the separate temporary run folders you or your tools created
- Cook: paste the evidence untruncated into the PR and read it back. On failure, keep and report the folder. Never cite a cache or an untracked worktree file. First copy it to a durable location chosen by the repository or Head Chef and check the copy before citing it in a PR, issue or merged file
- QA: in the [durable run folder](sop/qa.md#test), list SHA-256 hashes of evidence cited in the verdict. Cite the list there and relay it with the copies

**Ownership and removal**

- Follow 🧰 oem for deletion. Cooks, reviewers and tool-call delegates remove their own folders before the final report. Cook keeps briefs through `🍽️ Batch ready` and Fix. After children stop, remove their remaining folders except those reported kept. Head Chef follows [Close](sop/head-chef.md#close) for run roots and durable evidence. Missing means removed. On failure keep that folder and its parents and relay the exact path to Head Chef
- For worktrees use `git -C <clone> worktree remove <literal path>`, never `--force`. A delegate removes extra worktrees it created, but reports its T3 checkout path and branch before detaching. Its lead notes both and removes that checkout only after the delegate stops
- Delete only the verified run-created local `t3/` branch after checkout removal: `git -C <clone> update-ref -d refs/heads/<branch> <literal nonzero isolation commit from the delegation brief>`. Keep and report the branch if attribution or SHA is missing or the guard fails. Never escalate

## Model selection

Before launching a role, read its entry from `<run-root>/config.snapshot.toml` (written once per run at Align step 1, or [config.toml](config.toml) before that snapshot exists). Pascal's explicit model, version or effort wins for the requested role only; cap `low`-tier docs, QA-evidence and demo reviews at `high` even when a code-review override uses `xhigh`. For tool-call delegates follow [Shared rules](#shared-rules) instead.

1. Read your selection with `t3_thread_configure` without `modelSelection`. For Cooks, default to `[cook].agent`. Note requested alternatives with Align choices and use the matching `on-request-*` entry for the named batches or all batches, only for Cooks not yet launched
2. Resolve aliases with 🧰 fleet: `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py resolve <alias>`. For Pi add `--pi` and, when configured, `--route <pi-route>`. Use the returned `id` (Pi: `pi`) and effort. Only when fleet is absent, use an unambiguous catalog match and its default effort. A role's `reasoning-level` overrides the default
3. Check the exact ID and options in `orchestrator_capabilities`. Match `instance` to an enabled provider's `driverKind`, not its ID. Code reviewers never share the Cook's provider: pick the matching entry in `[loop-1]` and `[loop-2]`. Use two providers for a two-seat loop 2 and a provider different from Head Chef's for the Watchdog. Escalate missing or unsupported selections through the chain before launch
4. Map effort to Codex `reasoningEffort`, claudeAgent `effort`, Pi `thinking` or antigravity `thought_level`. Map `service-tier` `standard`/`fast` to Codex `serviceTier` `default`/`priority` or claudeAgent `fastMode` `false`/`true`. Role settings override top-level defaults. Send only supported options. Threads use `modelSelection`; delegates use `target` with `providerInstanceId` instead of `instanceId`. Inherit runtime and interaction modes throughout

## Report

Before sending `🍽️ Batch ready`, `🔀 Batch merging` or a final outcome, each Cook posts a message in its own thread starting with `Detail · <role and id>`, e.g. `Detail · Cook 1.1 7f3a`. Name the freeze number and frozen heads it covers. Give each acceptance criterion of its cards with its evidence. Note each loop's rounds, reviewer and end, its review ledger, each merge gate's result, skipped steps, gaps not filed, and exceptional decisions. Post a new `Detail` after a changed head. When a `Detail` exceeds what one message takes, e.g. `send_to_user`'s 4000 characters, post it as numbered parts, each starting `Detail · <role and id> (<k>/<n>)`. Head Chef reads that thread and cites its threadId, but does not copy the Detail. Detail survives work-folder cleanup.

A Report message uses only its field set below. Max 8 lines and 1200 characters, excluding Head Chef's Detail and any [Asking Pascal](#asking-pascal) `$feel-me` block. A QA report uses [QA report and handoff](sop/qa.md#report-and-handoff) instead. So does a wave-feedback report, when the repository defines that round. These reports include their pictures inline.

Each freeze takes the next freeze number, from 1, even when its heads did not change. A Cook gives the freeze number in `🍽️ Batch ready`, `🔀 Batch merging` and `Readiness withdrawn`, and lists the freeze's PRs and heads in the first two. Head Chef's `🔀 Merge`, `⏳ Rework` and `🍽️ Hold` repeat the freeze number of the ready they answer. Later messages give the range only if needed to identify a partial outcome.

Head Chef's Close removes the disposable cache folders. A message to Pascal can cite PR and artifact URLs, durable QA-disk paths, durable display copies and demo folder paths. It never cites a worktree or cache path as evidence. A follow-up can name a folder kept after a failed cleanup. Translate the explanatory text into the language of Pascal. Keep the summary fields, the factual results and the artifact references as they are.

For clock times in messages and Details, follow [Report times](../../SKILL.md#report-times).

`🍽️ Batch ready` or `🔀 Batch merging`, Cook → Head Chef:

```text
🍽️ Batch ready · freeze <n> · Cook <b>.1 <id4>
PR: #<n> <sha> · #<n> <sha>, checks <state>
Gates: <the doubted gate or open hard stop and your recommendation, or all pass>
Loops: loop 1 APPROVE on <n>/<high PRs> high PRs, <low PRs> low, loop 2 <end>, scores <each seat's score or no score>; <fixed> fixed (<l1> by loop 1, <l2> by loop 2), <declined> declined
Not confirmed: <what and the command that would confirm it, or none>
Confidence: <level, evidence and remaining risk>
Detail: <Cook threadId, read with t3_thread_configure without arguments>
For Pascal: <🙋 lines, or none>
```

For `🔀 Batch merging`, replace first line's message. For `⛳ Batch delivered` or `⏹️ Batch stopped`, send outcome, deploy result, Detail threadId and `For Pascal: <items with relevant URLs, or none>`. Give PR range only for a partial outcome. A batch that holds the `WNN-DEMO` card adds `Demo: <first line of the demo report, PR URL, demo folder and the paths of its screenshots or captures>` to `⛳ Batch delivered`.

Head Chef → Pascal, in Canadian French. At Align, send Align plan below, followed by any open questions or advance authorizations formatted under [Asking Pascal](#asking-pascal) (`$feel-me`). Repeat the `Épic` (or `Démo`) block per Cook batch in launch order, one line per acceptance criterion; omit an empty line. The `Épic`, `Démo`, `QA` and `Chemin critique` lines show the wave map. Align plan has no line limit. For a later ask, send only the `$feel-me` block.

```text
⚠️ Conflit : <route rule> contre <repository rule> → <decision>, or omit
Je veux <goal>, pour régler <problem>
Planification <version> · Vague <wave> · <prête pour les agents, or pas prête : <n> points pour toi>
Épic <E##> (Cook <b>) · <repository> · après <dependencies and blocker reason, or aucun> · en parallèle avec <parallel epics/Cooks, or aucun> · release <oui/non> · cook <Cook model> · revue <Loop 1 et les deux modèles du conseil>
- <task> : <acceptance criterion> → <evidence that will prove it>
Démo <WNN-DEMO> (Cook <b>) · <repository> · après toutes les tâches de la vague · cook <Cook model>
QA <q> : teste <tasks> · avant <epics/Cooks that wait on it, or aucun>
Chemin critique : <epics/Cooks in order> · <length> tâches · <Cooks running at once>/<max-parallel> au plus
Pour toi : <Pascal-owned tasks>
```

Head Chef messages Pascal only for an action in Asking Pascal, a requested status or these notices: Align plan, an incident, a merge outcome, a wave review's summary, withdrawal of a Pascal ask, QA start and QA end, each full QA report relayed inline, the wave demo report, the wave-end feedback round under [Wave feedback](sop/head-chef.md#wave-feedback) when the repository defines one, final report and kept folders after cleanup. It never relays that there is nothing to do. A merge or withdrawal notice has at most 3 lines: outcome, PR range and next step. The wave demo notice gives the first line of the demo report, its link and the video folder. It shows the screenshots or captures inline when they exist, so that Pascal can review the demo quickly. The summary of a wave review has at most 5 lines: the closed wave and whether its exit criteria are met, the QA verdicts and the open findings, each change to the structure of the plan, the wave that is ready, and the plan PR.

Head Chef notes overrides, exceptional calls and authorizations in its Detail. Include it in next allowed message as one `<details>` block after any open `$feel-me` block, with summary `Detail · Head Chef <id4>`. Write settled asks in prose inside it. For the final report, which summarizes the whole run across all executed waves (deduplicated by `<repo>:<epicId>`), use this template:

```text
<⛳ or ⏹️> <done>/<epics> épics livrés : <one-line outcome>
PR fusionnées : <#<n>–#<n>, or aucune>
Plan : <each wave reviewed with its plan PR, or aucun>
QA : <QA <q> verdict, report URL and fixed findings, per QA item, or aucun>
Démo : <per wave, the WNN-DEMO note link and its folder of videos and screenshots, or aucune>
Incidents : <if any, impact, decision and remaining effects, including after recovery>
Reste pour toi : <open questions, deferred PM items by wave, safe defaults, decided follow-up URLs after Stop and each external_gap machine with cause and fix command, or rien>
Suite : <C'est terminé : tu peux lancer <WNN> (<wave name>), the next wave the plan marks ready ; or Aucune vague prête : <what it waits on>>
```

`📍` progress, in Cook's own thread, at end of each process step: `📍 <card> <step>/6 · <PR URL> · checks <state>`, where `<step>` is the step's number in the [Process table](#process), never in the repository's own checklist. Cook posts this line as its own message when the step ends, and does not send it to Head Chef. Step 1 posts one line per card. Steps 2 to 6 cover the whole stack: post one line with `stack` as `<card>` and top PR's URL.
