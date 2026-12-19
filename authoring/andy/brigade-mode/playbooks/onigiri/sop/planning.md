# Planning

Head Chef runs this procedure in the existing thread and loads 🧰 rolling-wave-planning as Coordinator. Keep one journal worktree and branch per repository for the wave; run `log`, `status` and `ready` there. Each `log` appends to `events.jsonl` and re-renders `plan/views/`; commit each append. A commit changing only those paths is journal-only: it needs no plan review, no sparring, and merges in batches through a plan PR at checkpoints (with the next triage or review PR, after each epic merge, and before Close). Launch, Coordinate and QA read `status` and `ready` on that journal branch. Recovery reads that branch. Cook PRs never touch `plan/`, so no rebase conflict arises except in `plan/views/`, which `render` regenerates. Only Head Chef edits `plan/` and appends journal events with `log`. Cooks, QA and the Watchdog report facts and never edit the plan or log events. Leave product decisions with Pascal and implementation with Cooks.

## Prepare

1. Identify the repository and plan from the requested wave. Read the business case and current JSON project, wave and journal. Prepare `rules.md` before any reviewer starts. Fetch the default branch. Note the base SHA, wave, worktree, PR and phase in the run registry. During a wave, make every plan change (triage, carry, review and journal batches) in the repository’s one journal worktree, on its current journal branch, so its plan PR carries pending journal commits. After that plan PR merges, fetch `origin`; on the current journal branch run `git switch -c <next journal branch>`, then `git rebase --onto origin/HEAD <merged PR head>` to replay the journal commits logged while the PR waited. Resolve a `plan/views/` conflict by taking either side, run `render`, and check that `events.jsonl` has as many lines as on the previous branch before you retire it. Keep the journal worktree until Close. Start its first branch from `origin/HEAD` in a dedicated worktree under `~/projects/.worktrees/<repo>-plan-<id4>-<n>/`; increment the operation number per repository. Follow [Shared rules](../onigiri.md#shared-rules) and note outside writes. On recovery check the branch, current approvals, external effects and published plan before repeating any step
2. Treat plan transitions as local proposals until the applicable checkpoint clears. Work locally until [Publish](#publish)
   - **Hand-off**. Use the existing plan when available. If none exists, plan the project and wave with Pascal. Small work can use one wave. Collect unresolved PM questions and human tasks at the first checkpoint. Prepare or recheck the first open wave in scope. Run `check -v`, `status`, and `ready`; activate only after Pascal authorizes the wave. If no eligible wave remains, report why and hold launch. Prepare the Status report
3. Apply the [PM item rule](../onigiri.md#decisions) to the checkpoints. Ask Pascal directly about blocking items under [Asking Pascal](../onigiri.md#asking-pascal). Show the demo and review evidence first. Keep later items by wave for the final report. Continue unrelated work. Log answers and recheck affected plans. Leave the published plan unchanged while the decision is pending
4. Update the JSON project or wave file. Run `plan_graph.py check -v` and fix each reported error. Run `render` after plan-file changes. Confirm `status.next`, `ready.agent_ready` and the active wave's entry in `status.waves[]`; run `ready` to see eligible cards. On failure, hold that wave and name each gap. If there are no changes, go directly to [Verify](#verify)

### Triage

When `status.next` is `triage`, reconcile each discovery, stopped task and finding in the journal, then update the wave file. A discovery that fits the wave goal and affects no other task becomes a task with `from`; otherwise log a coordinator decision that resolves it and defer it to wave review. Only when an accepted final-QA verdict is already logged and the candidate then changes (such as work added in triage after the epic's final verdict was logged), add a fresh final QA task with `final: true`, no `replaces`, and retarget each `waits_for` that pointed at the old QA ID. This rule does not apply after intermediate QA.

For a stopped task, change the plan and log a decision that resolves it, or have Pascal authorize a `drop`. For a rejected final QA, log `qa_attempt` (`verdict: "rejected"`, `revision`, `report`), Epic Check fixes the candidate in place, and QA retests under the same ID without logging a settling `verdict` or findings yet. After a second rejection on that epic, ask Pascal. For a rejected intermediate QA, add a re-QA task with `replaces` and the same `final: false`; include the same-epic `fixes` task in its `verifies`, with the original coverage, so it waits for the fix to merge. A re-QA does not hold a merge. For each blocker or should finding from intermediate QA, add a fix task with `fixes`; a post-merge fix task follows the ordinary Cook batch flow. After its merge, QA reruns the reproduction on the default branch and Head Chef logs `finding_closed` before wave review. The fresh-final-QA-ID rule applies only after an accepted final verdict, never after intermediate QA. A nit creates no fix task. When triage defers a card from a closing stack, move it to the next wave file and log `carry` before the remaining stack closes, then rerun `ready` so the final QA covers only the remaining cards. Put the card under that epic's entry in the receiving wave with `continued_from`; when that wave is `ready`, add the epic's final QA task there; when no later wave exists, draft one first. A failure of a required `needs` check is an `impediment`; a changed contract, invalidated task, exceeded limit or PM question is a `replan`. For a replan stop, log a `decision` with `resolves`; for an impediment stop, log `resume` (a `resume` after the decision fails). Run `check`, render changed plan files, and review triage text once.

### Wave review

Start wave review on Head Chef's trigger: every batch is final or stopped. Map every exit criterion to evidence from QA reports, PRs or a check run during review. Request new QA only for criteria without evidence. For each unfinished task or QA task, carry it to the next wave or ask Pascal to authorize a drop, at the same checkpoint. Move one item at a time, then log `carry`; `log` renders the plan views. Run `check` after each carry. For a drop, log Pascal's decision and then `drop`. Started work moves only with its `carry`. Never carry or drop the demo; update its `after` instead.

Compare each open discovery with the default branch and place its work in the next wave, an inserted wave, a later wave or drop an invalid wave. Write `learnings`, including the cause of each late question and replan. When the next wave is already `ready`, recheck it; leave a `draft` wave as `draft` with concise `scope` bullets until Pascal asks to plan it. At the checkpoint, show Pascal the demo, QA verdicts, open findings, unmet criteria and plan changes. After approval, log Pascal's decision and `close` with one `exit` entry for each exact criterion and its evidence. After close, adjust project limits from PR sizes and rejections (including logged `qa_attempt` rejections). Keep unfinished work with its receiving wave.

## Publish

1. Commit plan changes with the `plan:` prefix, push and use 🧰 file-pr to open or update one plan PR. Assign `pr-assignee`, link the PR and follow 🧰 babysit-pr. Complete [Plan review](#plan-review) for substantive plan changes; journal-only batches skip it. Skip PR steps if no files change
2. After review, push plan changes on the same PR. Commit journal appends and `plan/views/` in batches through this plan PR at checkpoints. Review substantive plan changes under [Plan review](#plan-review)
3. Apply the repository signoff under the gate lock and the Checks gate in [Merge gates](../onigiri.md#merge-gates), plus the Judgment gate for substantive plan changes; journal-only batches pass Checks only. Use the repository merge procedure. Note the merged revision. Then start the next journal branch as Prepare step 1 says. A failed review or gate holds the affected work. Reconcile partial results before retrying and escalate unresolved faults

## Verify

Read the journal branch. Run `check -v`, `status` and `ready` there. Note the exact revision, command results, wave, plan PR, changes and pending items. Only an in-scope active wave with `ready.agent_ready: true` can start. If content changed, return to Prepare. Recheck after a plan change. On failure hold affected work and report the blocker. Give each executor its card from `show <ID>`.

- **Epic scope**. Note the project and wave, tasks in graph order, and intermediate and final QA IDs. Use the plan graph for dependencies and closure conditions
- **Implementer steps**. Include plan revision, checks and how to report unplanned work
- **QA steps**. Include the independent procedure, pinned revision and evidence transfer
- **Demo steps**. Give the demo ID and direct the Cook to the `show <ID>` card, which carries the recipe from the demo procedure and project QA playbook, including videos and screenshots

Reconcile and clear only processed inputs. Remove watches when done. Keep the journal worktree until Close; do not remove it during Verify. Remove it at Close only when clean and merged. Keep and report unfinished work. Return to [Planning](head-chef.md#planning) in the same thread.

## Plan review

Promoting a wave to `ready`, substantively restructuring an already-`ready` wave, or restructuring `project.json` gets two reviews (`[plan-review].review-1` and `[plan-review].review-2`); run round 1 of both reviewers in parallel on the frozen diff to avoid contradictory sequential edits, then run targeted rechecks as needed. Wave-review edits to a `draft` wave or ordinary triage edits get one review (`[plan-review].review-1`). Journal-only commits need no plan review or sparring. Each review is one 🧰 review-loop, with the budget, early stop, ledger and dispute rule of review-loop. Never report a plan review as `approved` when a reviewer hit its round limit on `CHANGES`; escalate unresolved disputes under Asking Pascal.

1. Select the reviewer with shared [Model selection](../onigiri.md#model-selection). This selection is the reviewer of review-loop, and it replaces the loader skill. Done when the provider supports the selection
2. For each round, delegate a read-only review with `delegate_task`, `isolation: "shared"`, `mode: "async"`, `role: "review"` and title `👀 plan-review-<n> · Head Chef <id4>`. Give the absolute plan worktree and literal base and head SHAs. When running `review-1` and `review-2` in parallel for round 1, keep the shared checkout frozen until both reviewers return or their cancellation is confirmed. Use the review-loop round 1 contract and severity definitions and include the following lines
3. Verify [Review delivery](../onigiri.md#review-delivery) for each selected reviewer. Answer the findings of each round as review-loop says; after a parallel round 1, reconcile both reviewers' findings together before editing and pushing. Fix, push, then start the next round on the new head, rechecking any reviewer whose prior `APPROVE` is invalidated by substantive edits made for the other reviewer's findings. Done when each finding has a result in the ledger, and your Detail notes how the plan review ended

```text
Repo: <absolute plan worktree>. Base: <sha>. Head: <sha>. Checks: <results>
Subject: git diff <base SHA> <head SHA>. Read surrounding files with git show <head SHA>:<path>.
Checkout: Read only. Use git show at the pinned revisions. Do not change files, index or HEAD.
Task: <hand-off, wave review or triage>, with its Inputs
Angles: use 🧰 poteto-mode. Load 🧰 rolling-wave-planning and run its Plan checks on the subject. For a wave review, check each verdict and each discovery against the default branch, and each new card against the goal of the wave.
Tools: run your own tool calls. Start no delegate: no reviewer, tool-call delegate or subagent.
Rules: <rules.md path, plus additions>. Read and follow it.
Work folder: <absolute path>
```

## Stop

Launch no further plan work. Let any in-flight merge finish. Cancel outstanding review delegates through `task_cancel`, reconcile writes, remove watches and report the branch, head, pending inputs and any kept worktree. Resume only on Pascal’s instruction.
