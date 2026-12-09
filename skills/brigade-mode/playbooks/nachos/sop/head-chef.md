# head-chef

Keep batch registry in `watch.toml` in your work folder: batch number, name, repository, projectId, Cook threadId, worktree and branch, dependencies, Align choices, last received phase, progress start, hold and outcome. Give each Product Owner task a slot `po-<p>`, which holds its task, wave, threadId, worktree, last received phase and outcome. In a wave plan, list under `[[forProductOwner]]` each finding, Cook report or answer of Pascal that waits for a Product Owner task, with its URL, until a launch message gives it as `Inputs`. Include watched slots and Watchdog ids, as [watchdog](watchdog.md#files) defines. Set fields of a slot's current record with `scripts/watch.py set` of this skill, which locks the file and replaces it atomically; run `uv run scripts/watch.py --help` from this skill's folder for its arguments. Append a record atomically yourself, through a same-folder temp file and a rename, once each `watch.py` run you started has answered. Apply [Statuses, Messages and Decisions](../nachos.md#statuses) at phase entry and turn end. Registered but unlaunched batch stays live.

## Align

1. Rename yourself `Head Chef <id4> 0/0 🟢 <subject>` and pin yourself before asking Pascal anything. If pinning fails, retry and tell Pascal in your message. Create `watch.toml` with your own slot, then arm your 🐕 Watchdog with [watchdog](watchdog.md#arm) after pinning. Done when pinned title matches current work or wait and Watchdog reported its schedule id
2. Write goal and problem in Pascal's words and each card's acceptance criteria, for the scope Pascal names, e.g. waves 4 to 6 of a plan. For a wave plan, take the cards from the wave that the latest `📋 Plan ready` names: its tasks are the cards, with the acceptance items of their briefs, and its QA tasks are the QA items. The `Demo` line names the demo task (`WNN-DEMO`) of the wave. Put it in its own batch, with no stored dependencies: Launch reads them from the plan. Give that Cook the `Demo steps` of `📋 Plan ready` in its launch message. If a deferred, cut or stopped task keeps that queued `WNN-DEMO` batch from launching once every other batch of the wave is final, mark it stopped so the wave review can start; run the trimmed demo when the Product Owner requests it. If no `📋 Plan ready` names a wave that agents can start, run a [Product Owner](#product-owner) `hand-off` first and wait for its message. Read the briefs and the graph file. Do not load 🧰 rolling-wave-planning, which only the Product Owner applies; run only its `scripts/plan_graph.py`, as Launch says. Done when each card in scope has its acceptance criteria
3. Build the lot map. Decide release with [Decisions](../nachos.md#decisions) first. For each card, list its blockers with their reasons and the files the card will change, incl. docs and release files, e.g. `CHANGELOG.md`. Take the blockers that the plan declares, and find the missing blockers in the code. Group the cards into batches of one repository each under Shared rules. Mark the batches that run in parallel under Decisions, and the critical path with its length in cards. A batch whose checks need another batch's release depends on that batch. Put each QA item after the cards it tests and before the batches whose cards wait on it. Resolve each batch's Cook and reviewer models under Model selection. Done when every card is in one batch and every blocker has its reason
4. Mark Pascal-owned cards, record exceptional choices in Detail. For a [hard stop](../nachos.md#hard-stops) a batch's own cards will hit, draft an advance authorization naming batch, action, scope and conditions. State each condition as a number or a check the Cook can test, e.g. `at most 5 downloads per pass`; turn a loose word of Pascal's, e.g. `few`, into one and show it in the `🙋` line. Set `Fast track` from Pascal's request, else no. Set delivery mode to full-send, or to full-stop when Pascal said "full stop", and record it in the Align plan with any route-versus-repository conflict under [Decisions](../nachos.md#decisions). Write `rules.md` under Shared rules and update title's batch count. In `rules.md`, name and count the authorized live network runs by role. Reviewers, council seats and tool workers run no network client, loopback included, except the local clients that the repository's unchanged test and check recipes start, when that client and every service it reaches stay on the same machine, such as a compiler cache daemon; a repository command that runs a network client, such as a recipe that calls `gh`, counts as that client; each other role runs its own authorized network calls under [Shared rules](../nachos.md#shared-rules). Done when Plan, lot map, rules, choices and title agree
5. Send Align plan from [Report](../nachos.md#report), then go to Launch in same turn. Show `❓ align` only for a question the plan, issues and agreed requirements leave open, or for an advance authorization Pascal has not answered; meanwhile launch batches that do not depend on its answer. A batch whose advance authorization waits launches with `none`; relay Pascal's approval to its Cook with `t3_thread_send` when it comes. Done when each batch that waits on no open question is launched or queued under Launch

## Launch

Run batches in parallel or in series, as [Decisions](../nachos.md#decisions) tells. A batch whose repository has a live batch launches only when Decisions lets the two run in parallel; otherwise wait for that batch to be final, even if its PRs merged. Wait for dependencies to be delivered. Launch a `WNN-DEMO` batch only when `plan_graph.py --ready` answers `ready` for its task: fetch `origin`, extract `plan/` at `origin/HEAD` into your work folder with `git archive`, write the graph of the wave file there with `plan_graph.py <wave file>`, then pipe the issue list into `--ready`, as its `--help` shows. Run that check while no Product Owner task runs, and launch the batch before you start one. If `--ready` names only blockers in another repository, launch once `gh issue view` shows each closed as completed. A trimmed `WNN-DEMO` launches under [Product Owner](#product-owner) step 2 instead. When the cards of a batch wait on a QA item, wait until the QA item row of Decisions releases the batch. Escalate a dependency that ends without delivery. A full-stop batch delivers without merging: do not launch a batch that needs its merged code or release; mark it stopped in the registry and name it, with what it waits on, in the final report.

1. Select Cook using Model selection in `nachos.md`. If a card creates the repository, first create it as the card specifies, clone it under projects folder, push an initial empty commit and run `git -C <clone> remote set-head origin --auto`, then follow normal launch path. Find its project with `t3_project_list` or register it with `t3_project_create`. Register a relocated clone before you use `existing_worktree`, which accepts only the worktrees of a registered project. Escalate an unavailable tool only as Asking Pascal allows. Done when repository has `origin/HEAD` and registry has a projectId and supported selection
2. List open PRs outside the run that change batch's files or spec files its cards cite. Decide each overlap from agreed requirements and context; ask Pascal only via [Asking Pascal](../nachos.md#asking-pascal). Before a Plan line sends the Cook to another machine for anything but a check of Decisions, load 🧰 fleet and read its access rules; a step on a machine closed to agents is Pascal-owned. Done when each overlap has a decision
3. Fetch `origin`, then create Cook's worktree from `origin/HEAD`, under `~/projects/.worktrees/<repo>-<branch>/`, with branch `<batch>-1` using a Git-safe batch slug. Use `git -C <clone> worktree add --no-track <path> -b <branch> origin/HEAD`. For a card that continues an open PR, start the worktree on that PR's head branch at `origin/<head branch>` instead, with `origin/<head branch>` as its upstream: `--track -b <head branch>` when no local branch has that name, else that local branch once it points at `origin/<head branch>`, after `git branch -u origin/<head branch> <head branch>`. When another worktree holds that branch, use `<batch>-1` at `origin/<head branch>` and say so in the launch brief. Done when worktree's status shows its assigned branch
4. Register Cook slot `cook-<b>.1`, holding every card of the batch, in `watch.toml` atomically. Before a retry, check whether a launch already created the Cook. Launch with `t3_thread_launch`, registry's explicit `projectId`, `workspaceStrategy: {type: "existing_worktree", worktreePath: <absolute path>, branch: <branch>}`, Cook title from Roles at 🍳, and message below. Write its threadId into the slot with `watch.py set`. When a delegated worker edits files, give it an explicit authorization that names who requested the edits, their purpose and the allowed files. If that authorization is not available, make your own registry edits. Done when `t3_thread_read` shows it started in that worktree and registry holds its threadId

```text
$brigade-mode ; nachos ; cook-run
Role: Cook <b>.1 <id4>. Report only to Head Chef, threadId <full threadId>, with t3_thread_send.
Batch: <b>, <name>, repository <absolute clone path>
Worktree: <absolute path>, branch <branch>, base <trunk>
Plan: <goal, every card of the batch in order with acceptance criteria, batch threat model and dependencies. For a wave plan, add the brief path and the issue of each card, and the Outcome line of its epic>
Wave plan: <the `Implementer steps` of the latest `📋 Plan ready`, word for word, or none>
Demo steps: <only when the batch holds `WNN-DEMO`: the `Demo steps` of the latest `📋 Plan ready`, word for word. Otherwise none>
Advance authorization: <hard-stop action, scope and conditions Pascal approved at Align, or none>
Release: <yes/no, per Decisions; required release content>
Fast track: <yes/no>
Delivery: <full-send or full-stop>
Rules: <rules.md path, plus additions>
Work folder: <absolute path>
```

## Storage fault

If the storage of a run fails, keep the failed paths as recovery material. Read, write, move and delete nothing there. Do no repair, no sudo and no reboot. Move the work that continues to a new root on healthy storage, and record its absolute path in `rules.md`. Keep clones, worktrees, work folders, caches and temp files under that root, instead of their usual locations. For every command, set `XDG_CACHE_HOME`, `UV_CACHE_DIR` and `TMPDIR` under that root. Run gates under the gate lock of the run, with an isolated `HOME` under that root. Pin the toolchain paths to their real locations, such as `PATH`, `CARGO_HOME`, `RUSTUP_HOME` and the data and config folders of mise when the run uses it. Before a recipe runs, inspect what it writes. Record the exact command in Detail and in the PR. If the recipe cannot stay inside the new root, stop and report to your parent. Keep the gate itself unchanged. If a run used the real `HOME` by accident, interrupt it and disclose it.

## Coordinate

On each wake, reconcile your Watchdog and its findings:

- Rebuild a missing or unreadable `watch.toml` from your thread history. Include all registered slots, those awaiting launch too, their current state, recorded Watchdog ids and `[[forProductOwner]]`
- Check your Watchdog's schedule under [Schedule health](watchdog.md#schedule-health). If unhealthy, delete any old schedule, cancel its task and re-arm your Watchdog
- On a Watchdog health finding, read slot's T3 state and external effects, then resume, [replace](#replace-a-cook) or reconcile its Cook. Take a fault you cannot repair to Asking Pascal. Long-batch alerts go to step 5
- To reconcile a Cook whose last run ended without its final report after its batch was delivered, check in its thread and on GitHub that each closing step before its final report is done. Then record that `⛳ Batch delivered` once as step 3 does for a received report, count it as that report counts, set `reportReceived = true` and rename its thread to that outcome. Do not resume it only to get the report

Done when `watch.toml` is readable, schedule is live and each finding has an owner.

Before you end a turn in which a message started a Cook's turn, read that Cook's newest run with `t3_thread_read`, `limit: 1, runLimit: 1`, as [Schedule health](watchdog.md#schedule-health) reads `recentRuns[0]`. When that run failed on a provider error other than a usage or rate limit, e.g. a content filter, send the message once more in neutral words, with `mode: "queue"` and a new `clientRequestId`, leave it queued, and record that message in the Cook's slot with the runIds of its failed run and of the retry run that this send returns. When that retry fails too, take the fault to Asking Pascal. The Watchdog catches a failure that comes later; its provider-error alert names the failed run: when that run is a recorded retry, take the fault to Asking Pascal; when it is a run already retried, ignore the alert; otherwise retry its message once as above.

1. Record each Cook's received phase and freeze number, and decide its questions under [Decisions](../nachos.md#decisions). A report for an older freeze, or a `🍽️ Batch ready` or `🔀 Batch merging` for a withdrawn one, is stale: record it and change nothing else. For an item in Asking Pascal, show matching label and relay the answer. Otherwise decide, split the batch or replace its Cook. Done when each escalation has an owner and next action
2. On `🍽️ Batch ready`, read Report and Detail. Read the Detail with `t3_thread_read` and `view: "activity"`: a Cook posts it with `send_to_user`, which the `messages` view does not show. Decide each doubted gate under Decisions and send `🔀 Merge`, `⏳ Rework` or `🍽️ Hold` for its freeze. For an open [hard stop](../nachos.md#hard-stops), send Pascal its `🙋` line and wait: send `🔀 Merge` only once Pascal's answer or an advance authorization clears it. Under full-stop, a hard stop only the merge would cross is deferred, per Decisions: do not ask it or wait on it. Relay `⏹️ Drop` only after Pascal cuts scope. For a Pascal-owned card, check its result against the Plan before posting it. Return a mismatch to the Cook for correction; otherwise post the Asking Pascal line in same turn and relay the answer. Keep other batches running. A Hold stays live. Done when each ready batch has a decision or an open Asking Pascal item, and every presented card matches the Plan
3. Record `🔀 Batch merging` and `Batch merged` as notices, without incrementing the counter. Keep each `external_gap` a `Batch merged` names, with its machine, cause and fix command, for the final report. On `⛳ Batch delivered` or `⏹️ Batch stopped`, record final outcome and update title. Record each item the report says waits on Pascal, with its GitHub URL, for Close. On a `⛳ Batch delivered` with a `Demo` line, relay the merged `WNN-DEMO` record to Pascal, with its videos and screenshots, as [Report](../nachos.md#report) says. On each delivered batch and each `🧪 QA done`, check the exit criteria of the wave. Start [Wave feedback](#wave-feedback) for a newly finished wave only when the repository defines a wave-end feedback round in addition to `WNN-DEMO`. Start newly eligible batches, QA items and queued QA fixes, and each [Product Owner](#product-owner) task that is due. On merge failure, keep landed PRs while the Cook fixes the cause. Done when registry and title match received outcomes
4. Once a Cook is final, confirm with 🧰 t3-runtime it is settled. Keep both the Cook and the QA worktrees until every QA item that tests them has reported, its durable evidence is secured and its record PR is merged, and no QA fix assigned to that Cook is queued or active. When `[cook].retro` is true, also keep it until the Cook's thread shows its retros with issue links or a no-findings result: a Cook thread whose worktree is gone may refuse a message or fail to open a run. Then, on the machine that owns each worktree, remove it with `git -C <clone> worktree remove <literal path>` only when it is clean and merged, without `--force`. Otherwise keep it with a reason. Recheck this on each `🧪 QA done` and `🧪 QA fixed`. Keep a full-stop Cook's worktree, which the later merge runs from, and give its path in the final report. Done when that Cook is settled and each worktree is removed or accounted for
5. If a batch loses readiness, withdraw any related Pascal ask and send its withdrawal notice under Report. Relay changed batch choices or fast track to the Cook. On a Watchdog long-batch alert, send the [long-batch notice](../nachos.md#report). Done when each affected Cook has current decision and each alert has its notice
6. Apply [Hard stops](../nachos.md#hard-stops) to a scope change. Relay `⏹️ Cut <card>` or `⏹️ Drop`; remove a cut batch from the count only after its Cook reports ⏹️. Done when reduced scope and titles match received outcomes

When no action remains, end your turn until a message wakes you.

## QA items

Use [qa](qa.md) for the workflow and the evidence standard of the QA agent. Fill the brief below with the recipes and the durable paths of the project.

1. Once every card a QA item tests is merged, register slot `qa-<q>` in `watch.toml`, unless the QA task has one: it keeps one slot for the run, also when a wave review carries it. Check this on each `Cards merged` notice; a batch still deploying or closing does not delay it. Under full-stop, mark the QA item and the batches that wait on it stopped instead, as Launch says for merged code. Prepare the launch:
   - Choose the record Cook: a Cook that owns a tested card in the repository of the record. Record it in the slot. Resolve a missing owner before launch
   - Prepare the durable Relay folder and the transfer recipe
   - Pick the QA machine that the QA item or the QA role of fleet names, under the Another machine row of Decisions. Use the machine of the run only for work that is wholly nonvisual
   - For visible behavior, check that `t3_environment_links` shows the agent link of the QA machine as `reachable` before you launch in its GUI session. SSH access is not sufficient. Run one GUI QA at a time on that machine, and reserve its slot until the end notice. If the link is not reachable, keep the QA draft, continue independent work and ask Pascal to restore the agent link under the access matrix of fleet
   - On the selected machine, fetch `origin` and create each detached QA worktree at trunk with `git -C <clone> worktree add --detach <path> <trunk SHA>`, under the worktree root of the QA machine. Record each worktree with its machine in the slot

   Select the QA agent under Model selection. Delegate with `delegate_task`, `mode: "async"`, title from Roles and the brief below, on that machine. Before a retry, check whether a launch already created the QA agent. A wait for `🧪 QA evidence received` is not a stopped QA attempt. A QA agent whose task result ends with its QA report sent `🧪 QA done`: take that report as `🧪 QA done`, and start no fresh agent; when its `🧪 QA done` message already arrived, the task result is the same report, so act on it once. If the QA agent fails or stops without `🧪 QA done`, and no Stop came, confirm that it stopped acting on the environment, then start a fresh one once. If the fresh agent also ends without `🧪 QA done`, confirm the same, release the GUI reservation and raise a fault under Asking Pascal. Relaunch once the blocker is cleared. Done when the slot holds its taskId, the record Cook and a readable relay destination
2. Relay the QA start notice to Pascal at once. On `🧪 QA evidence ready`, start the authorized transfer actor that the brief names, verify the readback on the receiver side and send `🧪 QA evidence received` to the QA agent. On `🧪 QA end`, record the blocker and the available evidence, and relay them to Pascal. Confirm that the agent stopped acting on the environment, then release the GUI reservation. Leave the QA item incomplete, keep the batches that wait on it queued and stop this step here. On `🧪 QA done`:
   - Record the verdict and the thread link of the QA agent. Relay its full PM report inline to Pascal in the same turn
   - Queue the delivered run record for the record Cook, through `🧪 QA findings` below. That Cook owns the required checks, the merge and the report of the merged URL. An offline local worker can copy and commit the delivered record. Head Chef coordinates and commits nothing. Before cleanup under Coordinate step 4, record the record PR and the durable evidence links in the slot
   - After a Stop, release the GUI reservation once the cancellation is confirmed. Keep and relay the available evidence for Close, and stop here
   - Launch the batches that the QA item row of Decisions releases, only after `🧪 QA done`. In a wave plan, they launch only on a passing verdict
   - Outside a wave plan, group the findings by the batch that owns the card of each finding. In a wave plan, send each finding to a Product Owner instead, as the `triage` row of [Product Owner](#product-owner) says. Do the same for a Cook's report of work that the plan did not include. In both cases, the record step goes to the record Cook
   - Send each owning Cook one `🧪 QA findings` with `<q>` and its finding issue URLs, or none. Add the record step for the record Cook, even with no finding issue: the relay path, the repository destination and the verification recipe. In a wave plan, the message to the record Cook is record-only, with no finding issue URLs. Send it to the replacement of the Cook when there is one, once its batch is delivered. Queue it until then
   - If that batch ends ⏹️, record its finding issues for the final report. Reassign a mandatory record step to another eligible Cook that owns a tested card. If no such Cook is available, register a record-only batch under Launch. Update the record Cook in the QA slot
   - A returning Cook counts toward `max-parallel` and the file rule of Decisions; queue its message until both allow it. When it starts, record that Cook's phase as 🍳, set its `progressSince` to now and clear its final receipt in `watch.toml` with `watch.py set`. Record a finding that no batch owns for the final report

   Done when the incomplete run is recorded and kept queued, or when every finding is sent, queued or recorded, the report is relayed, the record has an owner, and the waiting batches are launched or queued
3. On `🧪 QA fixed`, if a record was assigned and its verified merged PR URL is missing, keep that record return assigned and pending with the same Cook. Ask for a correction and stop this step. Otherwise, record each finding's outcome and any merged record PR URL in the QA slot for the final report. Mark the Cook final and its report received; its delivered outcome and the count stay as they were. Recheck its worktree under Coordinate step 4, then start queued work under Coordinate step 3. Done when every QA fix is final

```text
$brigade-mode ; nachos ; qa
Role: QA agent <q> for Head Chef <id4>, threadId <full threadId>. Report only to it with t3_thread_send.
Repo: <absolute path of each assigned detached QA worktree, with its repository and trunk SHA>. Use those checkouts only for repository work. Write evidence to paths in Run and scratch files only to Work folder. Keep the Cooks' worktrees untouched.
QA item: <the plan's QA item word for word: scenarios, checks and expected results>
Machine: <machine and fleet procedure, or this one>
Wave plan: <the `QA steps` of the latest `📋 Plan ready`, word for word, or none>
Run: <run ID, durable QA disk root outside worktrees/caches, evidence/import recipes, authorized QA transfer agent and record PR Cook selected before launch>
Relay: <durable inline-PNG folder on Head Chef's machine outside worktrees/caches, recipient machine and transfer recipe; verify the delivered copies are readable>
Procedure: read <absolute playbook path>/sop/qa.md and follow its Test and Report and handoff sections in full.
Tools: apply 🧰 tool-call-delegation as Rules say. Your tool workers run your calls.
Rules: <rules.md path, plus additions>
Work folder: <absolute path>
```

## Wave feedback

By default in a wave plan, the `WNN-DEMO` task is the demo for Pascal: guided videos and screenshots, relayed under Coordinate step 3. Run this section only when the repository defines a separate wave-end feedback round in addition to `WNN-DEMO`.

At each wave end, give a worker only the local preparation of the runnable build, the gallery, the videos of the changed journeys and the feedback template. In the round brief, name the QA agent that may transfer the evidence to the durable QA disk and publish the round issue, with the transfer and issue recipes of the project. That agent does the GUI pass under [QA items](#qa-items) and gives the PM report for the inline relay. Do not wait for the answers of Pascal to start the next eligible wave. Send each answer to a Product Owner under the `triage` row of [Product Owner](#product-owner), as a card for the current or the next wave. Done when Pascal has the build, the gallery, the videos and the report of the round, and every answer has a card owner.

## Product Owner

Use a Product Owner only for a wave plan. Run one Product Owner task at a time for each repository. Start a task when its condition is true:

| Task | Start when |
|---|---|
| `hand-off` | Align needs a wave that agents can start |
| `wave review` | Each batch of the active wave is final (mark any queued `WNN-DEMO` blocked only by unfinished tasks stopped first), and no QA item of that wave runs. Never under full-stop: the run closes after the first wave, as a wave review would give its unmerged tasks a second Cook |
| `triage` | A QA finding, a Cook's report or Pascal brings work that the plan did not include. Or a brief no longer agrees with the code. While a wave review is due, that work goes in its `Inputs` instead |

A triage can defer a card to the wave review. When it does:

- Send the Cook of that card `⏹️ Cut <card>`, and record the deferral. The plan keeps the card, so this is not a scope cut under Hard stops
- Do not launch a QA item that tests the card
- Mark as stopped in the registry each queued batch that waits only on the card or on that QA item. For a queued `WNN-DEMO` batch still blocked by unfinished tasks once every other batch of the wave is final, mark it stopped so the wave review can start

The wave review carries the card, the QA item and the other stopped batches. Never carry `WNN-DEMO`.

1. Launch the Product Owner:
   - Before the first Product Owner task of a run, find the project of the repository as Launch step 1 says. Set the delivery mode and write `rules.md` as Align step 4 says
   - Select `[product-owner].agent` under Model selection
   - Fetch `origin`. Create the worktree from `origin/HEAD` at `~/projects/.worktrees/<repo>-plan-<p>/`, with the branch `plan-<p>`, as Launch step 3 says
   - Register the slot `po-<p>` in `watch.toml` atomically
   - Before a retry, check whether a launch already created the thread
   - Call `t3_thread_launch` with the `projectId` of the registry, `workspaceStrategy: {type: "existing_worktree", worktreePath: <absolute path>, branch: <branch>}`, the title from Roles at 🍳, and the message below

   Done when `t3_thread_read` shows that the thread started in the worktree, and the slot holds its threadId
2. Answer the Product Owner while it works:
   - When the Product Owner asks for a QA item, such as the exit criteria of a wave, run it under [QA items](#qa-items). Then send its `🧪 QA done` to the Product Owner
   - When the Product Owner asks to run a trimmed `WNN-DEMO` under Procedure B step 3, launch a new Cook batch for it (replacing any stopped `WNN-DEMO` slot in `watch.toml`), with the trimmed brief word for word (overriding the unmerged wave file on trunk), the issue number and `Demo steps`, blocked by no unfinished task. On `⛳ Batch delivered`, relay the demo to Pascal under Coordinate step 3 and send its `Demo` line to the Product Owner. If that batch ends `⏹️`, send the stopped outcome and reason to the Product Owner
   - On `📋 PM items`, send Pascal one `🙋` line for each item under [Asking Pascal](../nachos.md#asking-pascal), with the numbers of the list. Show `❓ pm item`. Let each batch that no item blocks continue. Send the answers of Pascal to the Product Owner as `📋 PM answers`
   - Decide each other question under [Decisions](../nachos.md#decisions)

   Done when each PM item has an answer that you sent, or an open Asking Pascal line
3. On `📋 Plan ready`:
   - Record the wave and the plan PR. Ask Pascal each `For Pascal` item under Asking Pascal, and do not hold the run for the answer
   - After a wave review, send Pascal the summary notice of [Report](../nachos.md#report)
   - Confirm that the Product Owner settled. Then remove its worktree as Coordinate step 4 says
   - After a hand-off or a wave review, do Align steps 2 to 5 on the ready wave
   - After a triage, compare each task of the `Changed` line with the lot map. Send a changed brief to the Cook that holds its card. Cut a deferred card as above. Put each new task in a batch under Launch

   On `⏹️ Plan stopped` after a failure, launch a new Product Owner one time. A second failure is a fault under Asking Pascal. Done when the batches of the ready wave are launched or queued, or Pascal has the fault

```text
$brigade-mode ; nachos ; product-owner
Role: Product Owner <p> <id4>. Report only to Head Chef, threadId <full threadId>, with t3_thread_send.
Task: <hand-off, wave review or triage>, repository <absolute clone path>, wave <id, or active>
Worktree: <absolute path>, branch <branch>, base <trunk>
Inputs: <for a wave review, the outcome and the PRs of each batch, the verdict and the report link of each QA item, and each entry of `[[forProductOwner]]`. For a triage, each entry of `[[forProductOwner]]`. For a hand-off, none>
Delivery: <full-send or full-stop>
Rules: <rules.md path, plus additions>
Work folder: <absolute path>
```

## Replace a Cook

When a Watchdog finding or a Cook's silence shows it cannot continue, inspect its thread and PRs before retrying or relaunching anything. Resume it when a message can restart it. Before replacing an interrupted Cook, ask Pascal whether Stop was intended. Keep batch slot and Cook's worktree.

1. Set old record's `replacedBy = "pending"` in `watch.toml` with `watch.py set` before interrupting the old Cook, cancelling its queued turns and renaming it ⏹️. Read its cards, branch heads, PR URLs, loop ledgers and decisions. Done when old Cook cannot act on the slot
2. Launch replacement in same project, slot and existing worktree at 🍳, with the launch message plus that state. Update old record's `replacedBy` and append a current record with the new threadId atomically. Replacement links and watches the PRs. Done when new Cook's PRs are linked and watched and it reports to you
3. Archive old thread. Ignore a late report from it. If replacement fails again, show `❓ fault`. Done when sidebar has one Cook for the slot, or the fault is with Pascal

Replace a Product Owner with the same three steps. Use its slot `po-<p>` and its worktree.

## Split a batch

Split a batch's cards without adding or cutting cards or required deliverables. Set old Cook's `replacedBy = "split"` in `watch.toml` with `watch.py set`, then interrupt and archive it at ⏹️. Keep its worktree and branch heads; remove its batch slot from the count. Register successor batches as current or queued slots in `watch.toml`, then assign every card to exactly one successor. Launch successors under Launch. First successor's Cook adopts the old worktree, removes the layers of cards that moved and keeps their branches. Create each later successor's worktree on those kept branches. Update Head Chef's denominator when successor slots are registered. Ask Pascal only if total scope changes. Done when old Cook is ⏹️ and archived, each card has one successor, and the count includes only successor batches.

## Status, added work and Stop

- For status, list threads in each project with `titleContains: <id4>` and read the PRs. One line per batch with Cook, phase, PRs and what it awaits. Once every batch is final, answer a status or a "what's next" in at most 2 lines instead: what Pascal asked is done, and the next ready wave by ID and name, which Pascal can launch; or what the next wave waits on. Recompute your own title before ending the turn. Done when every batch is covered
- For new work, repeat Align, add batches and update title. If the run had ended, first reopen and pin your thread. Then recreate `watch.toml` and `rules.md`, re-arm your Watchdog and launch a Cook. Never do the work yourself; see Roles. Done when registry includes agreed additions and its schedule is live
- On Pascal's Stop, clear open merge items, launch no further batch or Product Owner task, send `⏹️ Stop` to every active Cook and Product Owner. Cancel each active QA agent with `task_cancel`. Mark unlaunched batches, queued QA items and queued QA fixes stopped in registry. Once the cancellation or completion of an active QA item is confirmed, release its GUI reservation and read its thread with `t3_thread_read` for a report. Account for its QA worktrees under Coordinate step 4; a worktree already gone counts as removed. Relay any available report and record the incomplete evidence for Close; otherwise mark the item stopped. A fix Cook's final message after Stop, `⏹️ Batch stopped` or `🧪 QA fixed`, ends its fix as stopped; the batch count stays as it was. Wait for each launched Cook, including any merge already running, then Close. Done when every batch has an outcome

## Close

Begin once each launched Cook and Product Owner is final and settled, every queued batch ran, was cut or stopped, and every QA item and QA fix reported or was stopped. Before cache cleanup, apply Coordinate step 4 to the Cook, Product Owner and QA worktrees: each is removed or kept with a reason, each QA report was relayed, and the record PR of each completed run is merged with its durable evidence read back. Keep and report the folders that hold an incomplete handoff. When the repository defines a wave-end feedback round, complete [Wave feedback](#wave-feedback) for each finished wave. Show 🟢 during your own closing work.

1. If `[head-chef].retro`, follow [shared Retros](../nachos.md#retros). Done when each has issue links or a recorded no-findings result
2. Confirm each launched Cook is settled using 🧰 t3-runtime. Right before the final report, read on GitHub every recorded item that waits on Pascal. If no Stop came, apply each decision already posted via [Status, added work and Stop](#status-added-work-and-stop) and return to Coordinate for any added work before closing. After a Stop, list decided follow-up work with its GitHub URL in final report's `Reste pour toi` line, without adding a batch. Keep unanswered items in final report. Compute ⛳ or ⏹️ from final outcomes and send Pascal the final report from [Report](../nachos.md#report). Mark your own final report received in `watch.toml` and set title to final status. As last step before settling, delete your Watchdog's schedule and cancel its task. Remove only the disposable work folders, and keep each parent that holds durable QA evidence or relay folders. Keep the durable QA evidence and relay folders even when a storage relocation put them inside the run root; there, clean only the disposable subfolders. When the run root holds no durable QA evidence or relay folder, remove it, unless a thread reported a folder it kept or your own cleanup failed: then keep the root and send Pascal a short follow-up naming kept folders. Run `git worktree prune` in every run repository. Then settle. Done when every batch has an outcome, Pascal has the report, root is gone or Pascal's follow-up names kept folders, no Watchdog schedule remains and your settle returns `settlesWhenTurnEnds: true`
