# head-chef

Keep batch registry in `watch.toml` in your work folder: batch number, name, repository, projectId, Cook threadId, worktree and branch, dependencies, Align choices, last received phase, hold and outcome. On Head Chef's own slot, record `groupId`, per-repository displayed wave scope (`displayedWaves`), currently settled top-level Cook and Product Owner thread IDs in settlement order (`settledThreads`), and the public-question mapping (`questionMap`: continuous public question number → source slot or `po-<p>#<i>`). Give each Product Owner task a slot `po-<p>`, which holds its task, wave, threadId, worktree, last received phase and outcome. List under `[[forProductOwner]]` each finding, Cook report or answer of Pascal that waits for a Product Owner task, with its URL, until a launch message gives it as `Inputs`. Include watched slots and Watchdog ids, as [watchdog](watchdog.md#files) defines. Set fields of a slot's current record with `scripts/watch.py set` of this skill, which locks the file and replaces it atomically; run `uv run scripts/watch.py --help` from this skill's folder for its arguments. Append a record atomically yourself, through a same-folder temp file and a rename, once each `watch.py` run you started has answered. Apply [Statuses, Messages and Decisions](../nachos.md#statuses) at phase entry and turn end. Registered but unlaunched batch stays live.

## Align

1. Rename yourself `Head Chef <id4> 0/0 epics` and pin yourself before asking Pascal anything. If pinning fails, retry and tell Pascal in your message. Create `watch.toml` with your own slot, then set your T3 group with `t3_thread_group` (reusing your existing `group.id` if already grouped, else a new UUID recorded in `groupId`) to `<project> <id4> 🟢 <wave>` (or `<project> <id4> 🟢` before the wave ID is known) before arming your Watchdog or launching any Product Owner or Cook; if Thread groups is disabled or denied, report it once and use the fallback title from [Roles](../nachos.md#roles). Arm your 🐕 Watchdog with [watchdog](watchdog.md#arm) after grouping. Done when pinned title, group name (or fallback title) match current work or wait and Watchdog reported its schedule id
2. Write goal and problem in Pascal's words and each card's acceptance criteria, for the scope Pascal names, e.g. waves 4 to 6 of a plan. Take the cards from the wave that the latest `📋 Plan ready` names: its tasks are the cards, with the acceptance items of their briefs, and its QA tasks are the QA items. The `Demo` line names the demo task (`WNN-DEMO`) of the wave. Put it in its own batch, with no stored dependencies: Launch reads them from the plan. Give that Cook the `Demo steps` of `📋 Plan ready` in its launch message. If a deferred, cut or stopped task keeps that queued `WNN-DEMO` batch from launching once every other batch of the wave is final, mark it stopped so the wave review can start; run the trimmed demo when the Product Owner requests it. If no `📋 Plan ready` names a wave that agents can start, run a [Product Owner](#product-owner) `hand-off` first and wait for its message. Read the briefs and the graph file. Do not load 🧰 rolling-wave-planning, which only the Product Owner applies; run only its `scripts/plan_graph.py`, as Launch says. Done when each card in scope has its acceptance criteria
3. Build the wave map. Decide release with [Decisions](../nachos.md#decisions) first. For each card, list its blockers with their reasons and the files the card will change, incl. docs and release files, e.g. `CHANGELOG.md`. Take the blockers that the plan declares, and find the missing blockers in the code. Group the cards into batches of one repository each under Shared rules. Mark the batches that run in parallel under Decisions, and the critical path with its length in cards. A batch whose checks need another batch's release depends on that batch. Put each QA item after the cards it tests and before the batches whose cards wait on it. Resolve each batch's Cook and reviewer models under Model selection. Done when every card is in one batch and every blocker has its reason
4. Mark Pascal-owned cards, record exceptional choices in Detail. For a [hard stop](../nachos.md#hard-stops) a batch's own cards will hit, draft an advance authorization naming epic/Cook, action, scope and conditions. State each condition as a number or a check the Cook can test, e.g. `at most 5 downloads per pass`; turn a loose word of Pascal's, e.g. `few`, into one and include it in the `$feel-me` question. Set `Fast track` from Pascal's request, else no. Record any route-versus-repository conflict in the Align plan under [Decisions](../nachos.md#decisions). Record each repository's displayed wave in `displayedWaves`, write `rules.md` under Shared rules, update Head Chef's title to `<done>/<epics> epics` and sync the group name with the wave ID. In `rules.md`, name and count the authorized live network runs by role, under the outside-write rule of [Shared rules](../nachos.md#shared-rules). Done when Plan, wave map, rules, choices, title and group agree
5. Send Align plan from [Report](../nachos.md#report), then go to Launch in same turn. Show ❓ on the group (and include `$feel-me` questions under [Asking Pascal](../nachos.md#asking-pascal)) only for a question the plan, issues and agreed requirements leave open, or for an advance authorization Pascal has not answered; meanwhile launch batches that do not depend on its answer. A batch whose advance authorization waits launches with `none`; relay Pascal's approval to its Cook with `t3_thread_send` when it comes. Done when each batch that waits on no open question is launched or queued under Launch

## Launch

Run batches in parallel or in series, as [Decisions](../nachos.md#decisions) tells. A batch whose repository has a live batch launches only when Decisions lets the two run in parallel; otherwise wait for that batch to be final, even if its PRs merged. Respect all dependencies, including declared QA gates. Do not add a dependency on final acceptance to unrelated work. Launch a `WNN-DEMO` batch only when `plan_graph.py --ready` answers `ready` for its task: fetch `origin`, extract `plan/` at `origin/HEAD` into your work folder with `git archive`, write the graph of the wave file there with `plan_graph.py <wave file>`, then pipe the issue list into `--ready`, as its `--help` shows. Run that check while no Product Owner task runs, and launch the batch before you start one. If `--ready` names only blockers in another repository, launch once `gh issue view` shows each closed as completed. A trimmed `WNN-DEMO` launches under [Product Owner](#product-owner) step 2 instead. For a declared QA dependency, wait only when that task is truly blocked by that QA result and apply the QA item row of Decisions. Escalate a dependency that ends without delivery.

1. Select Cook using Model selection in `nachos.md`. If a card creates the repository, first create it as the card specifies, clone it under projects folder, push an initial empty commit and run `git -C <clone> remote set-head origin --auto`, then follow normal launch path. Find its project with `t3_project_list` or register it with `t3_project_create`. Register a relocated clone before you use `existing_worktree`, which accepts only the worktrees of a registered project. Escalate an unavailable tool only as Asking Pascal allows. Done when repository has `origin/HEAD` and registry has a projectId and supported selection
2. List open PRs outside the run that change batch's files or spec files its cards cite. Decide each overlap from agreed requirements and context; ask Pascal only via [Asking Pascal](../nachos.md#asking-pascal). Before a Plan line sends the Cook to another machine for anything but a check of Decisions, load 🧰 fleet and read its access rules; a step on a machine closed to agents is Pascal-owned. Done when each overlap has a decision
3. Fetch `origin`, then create Cook's worktree from `origin/HEAD`, under `~/projects/.worktrees/<repo>-<branch>/`, with branch `<batch>-1` using a Git-safe batch slug. Use `git -C <clone> worktree add --no-track <path> -b <branch> origin/HEAD`. For a card that continues an open PR, start the worktree on that PR's head branch at `origin/<head branch>` instead, with `origin/<head branch>` as its upstream: `--track -b <head branch>` when no local branch has that name, else that local branch once it points at `origin/<head branch>`, after `git branch -u origin/<head branch> <head branch>`. When another worktree holds that branch, use `<batch>-1` at `origin/<head branch>` and say so in the launch brief. Done when worktree's status shows its assigned branch
4. Register Cook slot `cook-<b>.1`, holding every card of the batch, in `watch.toml` atomically. Before a retry, check whether a launch already created the Cook. Launch with `t3_thread_launch`, registry's explicit `projectId`, `workspaceStrategy: {type: "existing_worktree", worktreePath: <absolute path>, branch: <branch>}`, Cook title from Roles at 🍳, and message below. Write its threadId into the slot with `watch.py set`. When a delegated worker edits files, give it an explicit authorization that names who requested the edits, their purpose and the allowed files. If that authorization is not available, make your own registry edits. Done when `t3_thread_read` shows it started in that worktree and registry holds its threadId

```text
$brigade-mode ; nachos ; cook-run
Role: Cook <b>.1 <id4>. Report only to Head Chef, threadId <full threadId>, with t3_thread_send.
Batch: <b>, <name>, repository <absolute clone path>
Worktree: <absolute path>, branch <branch>, base <trunk>
Plan: <goal, every card of the batch in order with acceptance criteria, batch threat model and dependencies, the brief path and the issue of each card, and the Outcome line of its epic>
Closing: <Epic ID and final QA items for its last implementation stack, otherwise none. Never add a graph node>
Checks: <for implementation, each task's Verify command and the epic's Full check. Name the Cook responsible for the final combined revision and the corresponding final QA item or recorded waiver. For older plans, read the repository's verification rules. For other work, give its required checks>
Wave plan: <the `Implementer steps` of the latest `📋 Plan ready`, word for word>
Demo steps: <only when the batch holds `WNN-DEMO`: the `Demo steps` of the latest `📋 Plan ready`, word for word. Otherwise none>
Advance authorization: <hard-stop action, scope and conditions Pascal approved at Align, or none>
Release: <yes/no, per Decisions; required release content>
Fast track: <yes/no>
Rules: <rules.md path, plus additions>
Work folder: <absolute path>
```

## Storage fault

If the storage of a run fails, keep the failed paths as recovery material. Read, write, move and delete nothing there. Do no repair, no sudo and no reboot. Move the work that continues to a new root on healthy storage, and record its absolute path in `rules.md`. Place that recovery root on a volume that is mounted (`findmnt` on Linux, `mount` on macOS) and accepts a test write, never under `~/.local/state`, `~/.local/share`, `/tmp` or a durable QA evidence folder. If no such volume remains, stop and report to your parent. Keep clones, worktrees, work folders, caches and temp files under that root, instead of their usual locations. For every command, set `XDG_CACHE_HOME`, `UV_CACHE_DIR` and `TMPDIR` under that root. Run gates under the gate lock of the run, with an isolated `HOME` under that root. Pin the toolchain paths to their real locations, such as `PATH`, `CARGO_HOME`, `RUSTUP_HOME` and the data and config folders of mise when the run uses it. Before a recipe runs, inspect what it writes. Record the exact command in Detail and in the PR. If the recipe cannot stay inside the new root, stop and report to your parent. Keep the gate itself unchanged. If a run used the real `HOME` by accident, interrupt it and disclose it.

## Coordinate

On each wake, reconcile your Watchdog and its findings:

- Rebuild a missing or unreadable `watch.toml` from history. Restore all slots, pending launches, current states, incidents, deferred PM items, recorded Watchdog ids and `[[forProductOwner]]`
- For an incident, follow [Shared rules](../nachos.md#shared-rules). Record evidence, impact and unknowns in `watch.toml` and Detail. Add the recovery decision and remaining effects; permission to resume never clears the event
- On a Watchdog finding, read slot's T3 state and external effects, then resume, [replace](#replace-a-cook) or reconcile its Cook. For a failed run, retry it as 🧰 t3-runtime says, unless you already retried it; a recorded retry that failed goes to Asking Pascal. Take a fault you cannot repair to Asking Pascal
- To reconcile a Cook whose last run ended without its final report after its batch was delivered, check in its thread and on GitHub that each closing step before its final report is done. Then record that `⛳ Batch delivered` once as step 3 does for a received report, count it as that report counts, set `reportReceived = true` and rename its thread to that outcome. Do not resume it only to get the report For a record return, reconcile under [QA items](#qa-items) instead; never add another delivery
- Missing Product Owner report: recover the final message from its thread. If absent, reconcile the published plan, PR and issue sync before resuming unfinished steps. Never infer readiness from a merge

Done when `watch.toml` is readable and each finding has an owner.

Before you end a turn in which a message started a Cook's turn, read that Cook's newest run as 🧰 t3-runtime says. When it failed on a provider error, retry it as t3-runtime says and record both runIds in the Cook's slot; a failed retry goes to Asking Pascal. The Watchdog catches a failure that comes later.

1. Record each Cook's received phase and freeze number, and decide its questions under [Decisions](../nachos.md#decisions). A report for an older freeze, or a `🍽️ Batch ready` or `🔀 Batch merging` for a withdrawn one, is stale: record it and change nothing else. For an item in Asking Pascal, show ❓ on the group, present it under [Asking Pascal](../nachos.md#asking-pascal) and relay the answer. Otherwise decide, split the batch or replace its Cook. Done when each escalation has an owner and next action
2. On `🍽️ Batch ready`, read Report and Detail. A Cook posts its Detail with `send_to_user`: read it as 🧰 t3-runtime says. Decide each doubted gate under Decisions and send `🔀 Merge`, `⏳ Rework` or `🍽️ Hold` for its freeze. For an open [hard stop](../nachos.md#hard-stops), ask Pascal under [Asking Pascal](../nachos.md#asking-pascal) and wait: send `🔀 Merge` only once Pascal's answer or an advance authorization clears it. Relay `⏹️ Drop` only after Pascal cuts scope. For a Pascal-owned card, check its result against the Plan before posting it. Return a mismatch to the Cook for correction; otherwise present it under [Asking Pascal](../nachos.md#asking-pascal) in same turn and relay the answer. Keep other batches running. A Hold stays live. Done when each ready batch has a decision or an open Asking Pascal item, and every presented card matches the Plan
3. Record `🔀 Batch merging` and `Batch merged` as notices, without incrementing the internal delivery ledger. Keep each `external_gap` a `Batch merged` names, with its machine, cause and fix command, for the final report. On `⛳ Batch delivered` or `⏹️ Batch stopped`, record final outcome in `watch.toml` and recompute Head Chef's epic title and group status. Record each item the report says waits on Pascal, with its GitHub URL, for Close. On a `⛳ Batch delivered` with a `Demo` line, relay the merged `WNN-DEMO` record to Pascal, with its videos and screenshots, as [Report](../nachos.md#report) says. On each delivered batch and each `🧪 QA done`, recompute Head Chef's epic count and check the exit criteria of the wave. Start [Wave feedback](#wave-feedback) for a newly finished wave only when the repository defines a wave-end feedback round in addition to `WNN-DEMO`. Start newly eligible batches, QA items and queued QA fixes, and each [Product Owner](#product-owner) task that is due. On merge failure, keep landed PRs while the Cook fixes the cause. Done when registry, title and group match received outcomes
4. Once a Cook is final, confirm with 🧰 t3-runtime it is settled, append its threadId to `settledThreads` in `watch.toml`, and sync the current `group.name` onto it. Keep both the Cook and the QA worktrees until every QA item that tests them has reported, its durable evidence is secured and any record PR it requires is merged, and no QA fix assigned to that Cook is queued or active. When `[cook].retro` is true, also keep it until the Cook's thread shows its retros with issue links or a no-findings result: a Cook thread whose worktree is gone may refuse a message or fail to open a run. Then, on the machine that owns each worktree, remove it with `git -C <clone> worktree remove <literal path>` only when it is clean and merged, without `--force`. Otherwise keep it with a reason. Recheck this on each `🧪 QA done` and `🧪 QA fixed`. Done when that Cook is settled and each worktree is removed or accounted for
5. If a batch loses readiness, withdraw any related Pascal ask and send its withdrawal notice under Report. Relay changed batch choices or fast track to the Cook. Done when each affected Cook has current decision
6. Apply [Hard stops](../nachos.md#hard-stops) to a scope change. Relay `⏹️ Cut <card>` or `⏹️ Drop`; remove a cut batch from the internal delivery ledger only after its Cook reports ⏹️, and recompute Head Chef's epic title and group status. Done when reduced scope, titles and group match received outcomes

When no action remains, end your turn until a message wakes you.

## Epic Check hand-off

At Align designate one final stack per Epic. Require a single pushed top including prior deliveries. Merge prerequisites in earlier batches when a dependent needs their merge, release or QA. A Cook may stack a dependent on its own blocker PR if that prerequisite can wait until landing. Never wait for a dependent before releasing its prerequisite. Replan an impossible order.

1. On `Epic Check ready`, verify the closing slot, current thread, completed implementation, required reviews, release content, clean pushed stack and watch release. Confirm settlement and that the old owner cannot write. Hold the slot while reconciling any ambiguity or interrupted launch. Stop forbids a new launch
2. Reuse the replacement mechanics of [Replace a Cook](#replace-a-cook) in the same project, slot, branch and worktree. This planned change requires no failure or extra slot. Preserve the old record, mark it replaced and install one current successor in `watch.toml`. Reconcile any pending launch before retrying. Preserve the freeze counter, review and retry budgets, delegate IDs, attempt history and the evidence folder. The hand-off counts as neither a new delivery nor a new batch
3. Use the original brief with role `Epic Check`, the numbered title from [Roles](../nachos.md#roles), explicit entry at [Closing hand-off](cook-run.md#closing-hand-off), the original assignments and the transferred state. The successor confirms sole ownership with Head Chef, links PRs, restores required watches and reconciles current PR state and missed events before writing. Ignore late messages from previous owners. On recovery restore that same phase. On Stop reconcile in-flight work and cancel outstanding children through their owners

## Final Epic QA

After required reviews, an explicit decision to advance or a permitted skip, on `Epic QA request`, match the Cook, Epic, QA item, pushed SHA and tree ID to the wave map. Confirm that the revision includes all tasks in scope and earlier merged work. For a recorded PM waiver, relay that decision and skip only the waived QA. Otherwise:

1. Use [QA items](#qa-items) now with the closing SHA instead of trunk. Mark the brief `before merge`. Do not wait for the QA issue to become Ready; keep it unclaimed and make no issue writes before Ready. Track each attempt in the same QA slot by run, slot, current owner, attempt number, base, ordered heads, top SHA, tree, scope and environment. Use this identity in every brief and reply. Preserve the independence, GUI reservation, cleanup, report, retry and evidence rules below
2. After securing the report, relay `Epic QA result` with the SHA, verdict, evidence and reproductions to the Epic Check Cook. Ignore stale replies. A blocker holds advancement. On rejection, wait for the corrected candidate, then launch QA again before discretionary Full. Count one rejection per completed attempt across all agents. Infrastructure retries keep matching successes. A new SHA does not reset the counter. After two consecutive rejections or a scope change, pause for Pascal and have the Product Owner log the decision. Reset only on a pass or recorded authority to retry. Keep the attempts. Stop before releasing dependents, assigning record work or sending findings for plan triage
3. On `Cards merged`, once the QA issue is ready, compare the actual landed commit, scope, environment and durable evidence with the [verified integration](cook-closing.md#merge-gate-and-merge). For a match, assign the independent QA agent only publication of the saved report and verdict under [QA](qa.md#final-epic-qa). Pure publication needs no second GUI reservation, test or review. Keep any mandatory post-merge testing separate. Preserve both SHAs. If the evidence no longer matches, hold Epic closure and request fresh evidence for the changed or unverified scope. Apply the remaining steps below to the published result exactly once

## QA items

Use [qa](qa.md) for the workflow and the evidence standard of the QA agent. Fill the brief below with the recipes and the durable paths of the project.

1. On a [final Epic QA](#final-epic-qa) request or once the cards tested by another QA item have merged, register slot `qa-<q>` in `watch.toml`, unless the QA task has one: it keeps one slot for the run, also when a wave review carries it. Recheck queued items when their dependencies or issue states change. Apply the phase rule before reserving a machine or launching an agent:
   - Only final Epic QA in the `before merge` phase may test without waiting for Ready. Keep its issue unclaimed and make no issue writes
   - For intermediate and single-task QA, require `ready` from `plan_graph.py --ready` on the current graph and issue list. Merged cards alone do not establish readiness. Leave blocked items queued. The independent QA agent must recheck readiness and claim the issue before testing. Final publication also requires Ready and a claim
   - When the repository requires a committed QA record, choose the record Cook: a Cook that owns a tested card in the repository of the record. Record it in the slot. Resolve a missing owner before launch
   - Prepare the transfer recipe and a durable relay folder under the project's evidence root or `~/projects/.qa-evidence/`
   - Pick the QA machine that the QA item or the QA role of fleet names, under the Another machine row of Decisions. Use the machine of the run only for work that is wholly nonvisual
   - For each GUI pass, use the coordination host the project requires
     1. Verify that `t3_environment_links` reports a `reachable` link to the QA machine
     2. Use the link’s `environmentId` with `t3_project_list` to verify the target project
     3. Reserve one GUI slot on the QA machine through shutdown

     SSH cannot provide the GUI session. If placement or access fails, keep the draft. Continue independent work and seek access under fleet.
   - On the selected machine, fetch `origin` and create each detached QA worktree at the assigned revision with `git -C <clone> worktree add --detach <path> <assigned SHA>`, under the worktree root of the QA machine. Record each worktree with its machine in the slot

   For GUI work, the QA agent is the sole GUI executor. Select the QA agent under Model selection. Delegate with `delegate_task`, `mode: "async"`, title from Roles and the brief below, on that machine. Before a retry, check whether a launch already created the QA agent. A wait for `🧪 QA evidence received` is not a stopped QA attempt. A QA agent whose task result ends with its QA report sent `🧪 QA done`: take that report as `🧪 QA done`, and start no fresh agent. Count the report once even if both copies arrive. A `🧪 QA end` is a blocker, not a missing report. If the QA agent fails or stops without `🧪 QA done`, and no Stop came, confirm that it stopped acting on the environment, then start a fresh one once. If the fresh agent also ends without `🧪 QA done`, confirm the same, release the GUI reservation and raise a fault under Asking Pascal. Relaunch once the blocker is cleared. Done when the slot holds its taskId, any required record Cook and a readable relay destination
2. Relay the QA start notice to Pascal at once. On `🧪 QA evidence ready`, start the authorized transfer actor that the brief names, verify the readback on the receiver side and send `🧪 QA evidence received` to the QA agent. On `🧪 QA end`, record the blocker and the available evidence, and relay them to Pascal. For a closing revision, also send the Cook a blocked `Epic QA result` with its SHA. Confirm that the agent stopped acting on the environment, then release the GUI reservation. Leave the QA item incomplete, keep the batches that wait on it queued and stop this step here. On `🧪 QA done`:
   - Record the verdict and the thread link of the QA agent. Relay its full PM report inline to Pascal in the same turn, once per attempt. Publication of the same result needs no second relay
   - Secure the durable evidence links in the slot. Head Chef coordinates and commits nothing
   - After a Stop, release the GUI reservation once the cancellation is confirmed. Keep and relay the available evidence for Close, and stop here
   - For a pre-merge attempt, return to [Final Epic QA](#final-epic-qa) step 2 here. For publication, reuse the report already relayed to Pascal
   - Launch the batches that the QA item row of Decisions releases, only after a passing `🧪 QA done`
   - Send each finding to a Product Owner, as the `triage` row of [Product Owner](#product-owner) says. Do the same for a Cook's report of work that the plan did not include
   - For a required record, send the assigned Cook or its replacement one `🧪 QA findings` after its batch is delivered: `<q>`, relay path, destination and verification recipe, never finding URLs. Set `Release` for this record under [Decisions](../nachos.md#decisions), not from the original batch
   - If that batch stopped, reassign to another eligible Cook. If none remains, launch a record-only batch with the same inputs and [QA findings](cook-run.md#qa-findings) instead of Implement. Update the owner in the QA slot
   - A returning Cook counts toward `max-parallel` and the file rule of Decisions; queue its message until both allow it. When it starts, remove its threadId from `settledThreads` in `watch.toml`, reselect the newest currently settled top-level thread and sync `group.name` if needed, record that Cook's phase as 🍳 and clear its final receipt in `watch.toml` with `watch.py set`

   Done when the incomplete run is recorded and kept queued, or when every finding is sent or listed for a Product Owner, the report is relayed, a required record has an owner, and the waiting batches are launched or queued
3. On `🧪 QA fixed` or a record-only `⛳ Batch delivered`, verify the merged PR URL before accepting the report. If missing or unverified, keep the assignment pending and request correction. Otherwise save the URL in the QA slot. Count a new batch under Coordinate step 3; for a return, mark final and received without recounting. Recheck worktrees under Coordinate step 4 and start eligible queued work

```text
$brigade-mode ; nachos ; qa
Role: QA agent <q> for Head Chef <id4>, threadId <full threadId>. Report only to it with t3_thread_send.
Repo: <absolute path of each assigned detached QA worktree, with its repository and assigned SHA>. Use those checkouts only for repository work. Write evidence to paths in Run and scratch files only to Work folder. Keep the Cooks' worktrees untouched.
Phase: <before merge with candidate SHA and tree ID, publish with both SHAs and evidence, or test merged work>
QA item: <the plan's QA item word for word: scenarios, checks and expected results>
Machine: <QA machine, project, reserved slot, fleet procedure and any pre-install confirmation with Head Chef>
Wave plan: <the `QA steps` of the latest `📋 Plan ready`, word for word>
Run: <run ID, durable QA disk root outside worktrees/caches, evidence/import recipes, authorized QA transfer agent, and the record Cook selected before launch or none>
Relay: <durable inline-PNG folder on Head Chef's machine outside worktrees/caches, recipient machine and transfer recipe; verify the delivered copies are readable>
Procedure: read <absolute playbook path>/sop/qa.md and follow its Test and Report and handoff sections in full.
Rules: <rules.md path, plus additions>
Work folder: <absolute path>
```

## Wave feedback

By default, the `WNN-DEMO` task is the demo for Pascal: guided videos and screenshots, relayed under Coordinate step 3. Run this section only when the repository defines a separate wave-end feedback round in addition to `WNN-DEMO`.

At each wave end, give a worker only the local preparation of the runnable build, the gallery, the videos of the changed journeys and the feedback template. In the round brief, name the QA agent that may transfer the evidence to the durable QA disk and publish the round issue, with the transfer and issue recipes of the project. That agent does the GUI pass under [QA items](#qa-items) and gives the PM report for the inline relay. Do not wait for the answers of Pascal to start the next eligible wave. Send each answer to a Product Owner under the `triage` row of [Product Owner](#product-owner), as a card for the current or the next wave. Done when Pascal has the build, the gallery, the videos and the report of the round, and every answer has a card owner.

## Product Owner

Run one Product Owner task at a time for each repository. Start a task when its condition is true:

| Task | Start when |
|---|---|
| `hand-off` | Align needs a wave that agents can start |
| `wave review` | Each batch of the active wave is final (mark any queued `WNN-DEMO` blocked only by unfinished tasks stopped first), and no QA item of that wave runs |
| `triage` | A QA finding, a Cook's report or Pascal brings work that the plan did not include. Or a brief no longer agrees with the code. While a wave review is due, that work goes in its `Inputs` instead |

A triage can defer a card to the wave review. When it does:

- Send the Cook of that card `⏹️ Cut <card>`, and record the deferral. The plan keeps the card, so this is not a scope cut under Hard stops
- Do not launch a QA item that tests the card
- Mark as stopped in the registry each queued batch that waits only on the card or on that QA item. For a queued `WNN-DEMO` batch still blocked by unfinished tasks once every other batch of the wave is final, mark it stopped so the wave review can start

The wave review carries the card, the QA item and the other stopped batches. Never carry `WNN-DEMO`.

1. Launch the Product Owner:
   - Before the first Product Owner task of a run, find the project of the repository as Launch step 1 says. Write `rules.md` as Align step 4 says
   - Select `[product-owner].agent` under Model selection
   - Fetch `origin`. Create the worktree from `origin/HEAD` at `~/projects/.worktrees/<repo>-plan-<p>/`, with the branch `plan-<p>`, as Launch step 3 says
   - Register the slot `po-<p>` in `watch.toml` atomically
   - Before a retry, check whether a launch already created the thread
   - Call `t3_thread_launch` with the `projectId` of the registry, `workspaceStrategy: {type: "existing_worktree", worktreePath: <absolute path>, branch: <branch>}`, the title from Roles at 🍳, and the message below

   Done when `t3_thread_read` shows that the thread started in the worktree, and the slot holds its threadId
2. Answer the Product Owner while it works:
   - When the Product Owner asks for a QA item, such as the exit criteria of a wave, run it under [QA items](#qa-items). Then send its `🧪 QA done` to the Product Owner
   - When the Product Owner asks to run a trimmed `WNN-DEMO` under Procedure B step 3, launch a new Cook batch for it (replacing any stopped `WNN-DEMO` slot in `watch.toml`), with the trimmed brief word for word (overriding the unmerged wave file on trunk), the issue number and `Demo steps`, blocked by no unfinished task. On `⛳ Batch delivered`, relay the demo to Pascal under Coordinate step 3 and send its `Demo` line to the Product Owner. If that batch ends `⏹️`, send the stopped outcome and reason to the Product Owner
   - On `📋 PM items`, follow [Asking Pascal](../nachos.md#asking-pascal). Continue unblocked batches. Send `📋 PM answers` with the original local item numbers
   - Decide each other question under [Decisions](../nachos.md#decisions)

   Done when each PM item has an answer that you sent, or an open Asking Pascal question
3. On either final plan report, record it once with `reportReceived = true`. Confirm settlement with 🧰 t3-runtime, append the threadId to `settledThreads`, sync `group.name` and handle its worktree under Coordinate step 4. On `📋 Plan ready`:
   - Record the wave and plan PR. Keep later `For Pascal` items by wave in `watch.toml` for `Reste pour toi`. Remove resolved entries. If one becomes a blocker, handle it once through `📋 PM items`
   - After a wave review, send Pascal the summary notice of [Report](../nachos.md#report). If a new active wave starts in scope, advance that repository's `displayedWaves` entry and update the group and epic title; if the final wave review leaves no active wave, retain the completed wave scope through Close
   - After a hand-off or wave review, do Align steps 2 to 5 only for a ready wave in scope. If none remains, proceed to Close once its conditions hold
   - After a triage, compare each task of the `Changed` line with the wave map. Send a changed brief to the Cook that holds its card. Cut a deferred card as above. Put each new task in a batch under Launch, and recompute Head Chef's epic title if epic state or scope changed

   On `⏹️ Plan stopped` after a failure, retry once with a new Product Owner unless Pascal stopped the run. Escalate a second failure under Asking Pascal. Done when the outcome is accounted for and all eligible work is launched or queued

```text
$brigade-mode ; nachos ; product-owner
Role: Product Owner <p> <id4>. Report only to Head Chef, threadId <full threadId>, with t3_thread_send.
Task: <hand-off, wave review or triage>, repository <absolute clone path>, wave <id, or active>
Worktree: <absolute path>, branch <branch>, base <trunk>
Inputs: <for a wave review, the outcome and the PRs of each batch, the verdict and the report link of each QA item, and each entry of `[[forProductOwner]]`. For a triage, each entry of `[[forProductOwner]]`. For a hand-off, Pascal's goal and requirements when the repository holds no wave plan, else none>
Rules: <rules.md path, plus additions>
Work folder: <absolute path>
```

## Replace a Cook

When a Watchdog finding or a Cook's silence shows it cannot continue, inspect its thread and PRs before retrying or relaunching anything. Resume it when a message can restart it. Before replacing an interrupted Cook, ask Pascal whether Stop was intended. Keep batch slot and Cook's worktree.

1. Set old record's `replacedBy = "pending"` in `watch.toml` with `watch.py set` before interrupting the old Cook, cancelling its queued turns and renaming it ⏹️. Read its cards, branch heads, PR URLs, loop ledgers and decisions. Done when old Cook cannot act on the slot
2. Launch replacement in same project, slot and existing worktree at 🍳, with the launch message plus that state. Update old record's `replacedBy` and append a current record with the new threadId atomically. Replacement links and watches the PRs. Done when new Cook's PRs are linked and watched and it reports to you
3. Archive old thread. Ignore a late report from it. If replacement fails again, show ❓ on the group and raise a fault under [Asking Pascal](../nachos.md#asking-pascal). Done when sidebar has one Cook for the slot, or the fault is with Pascal

Replace a Product Owner with the same three steps. Use its slot `po-<p>` and its worktree.

## Split a batch

Split a batch's cards without adding or cutting cards or required deliverables. Set old Cook's `replacedBy = "split"` in `watch.toml` with `watch.py set`, then interrupt and archive it at ⏹️. Keep its worktree and branch heads; remove its batch slot from the internal delivery ledger. Register successor batches as current or queued slots in `watch.toml`, then assign every card to exactly one successor. Launch successors under Launch. First successor's Cook adopts the old worktree, removes the layers of cards that moved and keeps their branches. Create each later successor's worktree on those kept branches. Head Chef's epic denominator does not change when one epic splits across Cooks. Ask Pascal only if total scope changes. Done when old Cook is ⏹️ and archived, each card has one successor, and the internal ledger includes only successor batches.

## Status, added work and Stop

- For status, list threads in each project with `titleContains: <id4>` and read the PRs. One line per epic/Cook with Cook, phase, PRs and what it awaits. Once every batch is final, answer a status or a "what's next" in at most 2 lines instead: what Pascal asked is done, and the next ready wave by ID and name, which Pascal can launch; or what the next wave waits on. Recompute your own title and group name before ending the turn. Done when every batch is covered
- For new work, repeat Align, add batches and update title and group name. If the run had ended, first reopen and pin your thread. Then recreate `watch.toml` and `rules.md`, re-arm your Watchdog and launch a Cook. Never do the work yourself; see Roles. Done when registry includes agreed additions and its schedule is live
- On Pascal's Stop, clear open merge items, launch no further batch or Product Owner task, send `⏹️ Stop` to every active Cook and Product Owner. Cancel each active QA agent with `task_cancel`. Mark unlaunched batches, queued QA items and queued QA fixes stopped in registry. Once the cancellation or completion of an active QA item is confirmed, release its GUI reservation and read its thread with `t3_thread_read` for a report. Account for its QA worktrees under Coordinate step 4; a worktree already gone counts as removed. Relay any available report and record the incomplete evidence for Close; otherwise mark the item stopped. A fix Cook's final message after Stop, `⏹️ Batch stopped` or `🧪 QA fixed`, ends its fix as stopped; the internal delivery ledger and epic count stay as they were. Wait for each launched Cook, including any merge already running, then Close. Done when every batch has an outcome

## Close

Begin once each launched Cook and Product Owner is final and settled, every queued batch ran, was cut or stopped, and every QA item and QA fix reported or was stopped. Before cache cleanup, apply Coordinate step 4 to the Cook, Product Owner and QA worktrees: each is removed or kept with a reason, each QA report was relayed, and, when the repository requires a committed QA record, the record PR of each completed run is merged with its durable evidence read back. Keep and report the folders that hold an incomplete handoff. When the repository defines a wave-end feedback round, complete [Wave feedback](#wave-feedback) for each finished wave. Show 🟢 on the group during your own closing work.

1. If `[head-chef].retro`, follow [Retros](../nachos.md#retros). Reconcile the final report with every incident in the register and Detail. Report unknown effects as unknown
2. Confirm each launched Cook is settled using 🧰 t3-runtime. Right before the final report, read on GitHub every recorded item that waits on Pascal. If no Stop came, apply each decision already posted via [Status, added work and Stop](#status-added-work-and-stop) and return to Coordinate for any added work before closing. After a Stop, list decided follow-up work with its GitHub URL in final report's `Reste pour toi` line, without adding a batch. Keep unanswered items in final report. Compute terminal ⛳ or ⏹️ from final outcomes (superseding non-blocking unanswered items retained in `Reste pour toi`) and send Pascal the final report from [Report](../nachos.md#report). Mark your own final report received in `watch.toml`, set your title to the final `<done>/<epics> epics` (retaining the completed wave scope if the final wave review left no active wave) and update the group name to final ⛳ or ⏹️ on yourself (and on the newest entry of `settledThreads`, if any) right before settling last. As last step before settling, delete your Watchdog's schedule and cancel its task. Remove only the disposable work folders, and keep each parent that holds durable QA evidence or relay folders. Keep the durable QA evidence and relay folders even when a storage relocation put them inside the run root; there, clean only the disposable subfolders. When the run root holds no durable QA evidence or relay folder, remove it, unless a thread reported a folder it kept or your own cleanup failed: then keep the root and send Pascal a short follow-up naming kept folders. Run `git worktree prune` in every run repository. Then settle. Done when every batch has an outcome, Pascal has the report, root is gone or Pascal's follow-up names kept folders, no Watchdog schedule remains and your settle returns `settlesWhenTurnEnds: true`
