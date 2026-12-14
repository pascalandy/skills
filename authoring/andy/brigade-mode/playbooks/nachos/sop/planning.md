# Planning

Apply [Backend before launch or resume](../nachos.md#backend-before-launch-or-resume) first. On Beads skip every GitHub issue and Markdown sync step below. Use the graph-first conversation and Nachos review in Rolling Wave Planning’s Beads procedure. Stage from the pinned plan ref. Apply Plan reviews 1 then 2 and all merge gates against that ref. Verify the merged tree with `--publish-project` before returning the accepted revision. Stop on a pending or changed candidate. Use this path for the trimmed demo too.

Head Chef runs this procedure in the existing thread. Load 🧰 rolling-wave-planning as Coordinator. Use [Planning](head-chef.md#planning) for triggers, inputs and recovery. Keep one writer per repository. Only plan changes under `plan/` and their PRs are yours. Leave product decisions with Pascal and implementation with Cooks.

## Prepare

1. Read the version in Brigade Mode’s `SKILL.md`. Run Rolling Wave Planning’s `plan_graph.py --release --brigade-version <that version>` on the execution machine. Stop on mismatch and report both versions. Identify the repository and project as in Launch step 1 and prepare `rules.md` before any reviewer starts. Fetch the default branch. Record the operation, inputs, base SHA, wave, worktree, PR and phase in the run registry. Before writing, create a dedicated plan worktree from `origin/HEAD` under `~/projects/.worktrees/<repo>-plan-<id4>-<n>/`. Use branch `plan-<id4>-<n>` and increment the operation number per repository. Follow [Shared rules](../nachos.md#shared-rules) and record outside writes. On recovery check the branch, current approvals, GitHub effects and published plan before repeating any step
2. Treat transitions as local proposals until step 3 clears the applicable checkpoint. Work locally until [Publish](#publish). The only earlier sync is the trimmed demo issue under Procedure B step 3
   - **Hand-off**. Use the existing plan when available. If none exists, run Procedure A on Pascal’s requirements. Small work can use one wave. Collect unresolved items at the first checkpoint. Prepare or recheck the first open non-parked wave only in scope. Activate locally only when approved and ready. Run the local Hand off a wave checks only for an active wave. If no eligible wave remains, report why and hold launch. Prepare the Status report
   - **Triage**. Apply Procedure C to each discovery or finding in the inputs. Preserve the finding recheck and re-QA rules. Reopen invalid Epic closures under E5 at sync
   - **Wave review**. Run Procedure B up to its checkpoint, with Procedure C on each discovery or finding in the inputs. Reconcile closure evidence under [Epic closure](cook-closing.md#epic-closure). Reuse matching QA and request [QA](head-chef.md#qa-items) for gaps only. Follow the trimmed demo rule in [Planning](head-chef.md#planning). Prepare step 18 locally. Clear the reviewed wave’s flag, mark it implemented, and activate only an eligible next wave in scope. Never skip an earlier open row
3. Apply the [PM item rule](../nachos.md#decisions) to the checkpoints. Ask Pascal directly about blocking items under [Asking Pascal](../nachos.md#asking-pascal). Show the demo and review evidence first. Keep later items by wave for the final report. Continue unrelated work. Log answers and recheck affected plans. Leave the published plan unchanged while the decision is pending
4. Update the table and graphs. Follow Rolling Wave Planning’s `references/versions.md`. Run the current plan checks on the selected wave even when it started as an older draft. Use `--prepare` for a new plan or replan. Automatically run `--revalidate` for a selected older or changed ready wave, passing `--brigade-version <that version>`. Publish any changed files as usual. On failure, hold that wave and name each gap. Run `--hitl`. If there are no changes or sync actions, go directly to [Verify](#verify)

## Publish

1. Commit plan changes with the `plan:` prefix, push and use 🧰 file-pr to open or update one plan PR. Assign `pr-assignee`, link the PR and follow 🧰 babysit-pr. Complete [Plan review](#plan-review) before sync. If a sync alone is due, have both reviewers check the intended issue writes against the pinned plan before sync. Skip PR steps if no files change
2. Only after both approvals, apply the pending sync under rolling-wave-planning. Read back each write. After adding issue numbers, regenerate all affected graphs, revalidate the changed ready waves, then run `--hitl` on the complete set. Commit and push any sync changes on the same PR. A commit recording only the approved GitHub results keeps the approvals. Review substantive changes again. For sync-only edits, open the plan PR and review the resulting diff without repeating the sync
3. Apply the repository signoff under the gate lock and the Checks and Judgment gates in [Merge gates](../nachos.md#merge-gates). Verify intended closures with 🧰 file-pr. Expect none. Use the repository merge procedure. Record the merged revision. A failed review, gate or sync holds the affected work. Reconcile partial results before retrying and escalate unresolved faults

## Verify

Fetch the published plan. Read it at the merged revision or a later verified default branch revision. Record the exact revision and command, `--hitl` result, wave, plan PR, changes and pending items. Check the shared release again with `--brigade-version` on `--hitl`. Only an in-scope active wave with `validation: current` and `agent_ready: true` can start. If the release or content changed, return to Prepare. Recheck after a plan change. On failure hold affected work and report the blocker. Keep a hand-off in the registry for the launch briefs.

- **Epic scope**. Record the shared release and wave creation, planning and validation versions. Record the project forecast separately from displayed wave progress, issues, tasks in graph order, closures still pending, and intermediate and final QA IDs separately. Copy the E2 conditions from rolling-wave-planning into the closing brief
- **Implementer steps**. Include plan revision, readiness recheck, implementation signals, checks and handling of unplanned work
- **QA steps**. Distinguish pre-merge proof from publication on a verified integration, and include the independent procedure and evidence transfer
- **Demo steps**. Give the separate demo ID, issue and instructions from the demo procedure and project QA playbook, including videos, screenshots, record and index

Reconcile and clear only processed inputs. Remove watches when done. Remove clean unchanged or merged plan worktrees under [Work folders](../nachos.md#work-folders). Keep and report unfinished work. Return to [Planning](head-chef.md#planning) in the same thread.

## Plan review

A plan PR gets two reviews in sequence: plan review 1 with `[plan-review].review-1`, then plan review 2 with `[plan-review].review-2`. Start plan review 2 when plan review 1 has ended and you pushed its fixes. A fix for a finding of plan review 2 needs only the next round of plan review 2; a change that no finding asked for, such as a new task, also gets one more round of plan review 1 on that change, even after its round budget is spent. Each plan review is one 🧰 review-loop, with the budget, the early stop, the ledger and the dispute rule of review-loop. Escalate unresolved disputes under Asking Pascal.

1. Select the reviewer with shared [Model selection](../nachos.md#model-selection). This selection is the reviewer of review-loop, and it replaces the loader skill. Done when the provider supports the selection
2. For each round, delegate a read-only review with `delegate_task`, `isolation: "shared"`, `mode: "async"`, `role: "review"` and title `👀 plan-review-<n> · Head Chef <id4>`. Give the absolute plan worktree and literal base and head SHAs. Keep the checkout frozen until completion or confirmed cancellation. Use the review-loop round 1 contract and severity definitions and include the following lines
3. Answer the findings of each round as review-loop says. Fix, push, then start the next round on the new head. Done when each finding has a result in the ledger, and your Detail records how the plan review ended

```text
Repo: <absolute plan worktree>. Base: <sha>. Head: <sha>. Checks: <results>
Subject: git diff <base SHA> <head SHA>. Read surrounding files with git show <head SHA>:<path>.
Checkout: Read only. Use git show at the pinned revisions. Do not change files, index or HEAD.
Task: <hand-off, wave review or triage>, with its Inputs
Angles: use 🧰 poteto-mode. Load 🧰 rolling-wave-planning and run its Plan checks on the subject. For a wave review, check each verdict and each bucket against the default branch, and each new brief against the goal of the wave.
Tools: run your own tool calls. Start no delegate: no reviewer, tool-call delegate or subagent.
Rules: <rules.md path, plus additions>. Read and follow it.
Work folder: <absolute path>
```

## Stop

Launch no further plan work. Let any in-flight merge finish. Cancel outstanding review delegates through `task_cancel`, reconcile writes, remove watches and report the branch, head, pending inputs and any kept worktree. Resume only on Pascal’s instruction.
