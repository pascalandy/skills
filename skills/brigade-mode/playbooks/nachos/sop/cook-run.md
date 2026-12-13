# cook-run

Follow Implement, Docs, loop 2 under Loops and Proof in process order, then [cook-closing](cook-closing.md). Run Fix, Changed scope, QA findings or Stop when their trigger arrives. Report to Head Chef with `t3_thread_send`. Apply [Statuses, Messages and Decisions](../nachos.md#statuses) at phase entry and turn end.

## Solo recipe

Use each named skill for its assigned step only. Keep this SOP's order, stop conditions and report:

- Ask Head Chef with `t3_thread_send`; show ⏸️ until it answers. Never use a question tool, e.g. AskUserQuestion
- Run each write outside your machine yourself, never through a tool-call delegate, as [Shared rules](../nachos.md#shared-rules) say, and record each such command in the PR body
- Use only Proof and babysitting from 🧰 full-send. [Loops](#loops) owns reviews and [cook-closing](cook-closing.md) owns the merge
- Between rounds, follow [Fix](#fix) instead of review-loop's local-only restriction
- [Shared rules](../nachos.md#shared-rules) set one PR per card, layer ownership and repository's `AGENTS.md` first

## Implement

For wave cards, use `agent_ready: true` for this wave and published plan revision in `Wave plan`. If the plan changed, rerun the supplied command against the current plan. On failure, missing, stale or false readiness, pause and request a refreshed brief from Head Chef. Still check each card's dependencies.

1. Show 🍳. For each card, in Plan's order:
   - For each card, do the `Wave plan` steps of your launch message. When a step makes you open or label an issue, send that issue to Head Chef immediately. These steps replace the gap filing of step 2
   - Demo card (`WNN-DEMO`): do the `Demo steps` of your launch message. They replace the `Wave plan` steps for this card. Its PR holds the demo record and the index line. After it merges, add the `Demo` line of [Report](../nachos.md#report) to `⛳ Batch delivered`
   - Bug card: run 🧰 diagnose before reading source code. Proceed with its in-scope repair. Ask Head Chef only when a decision remains
   - With 🧰 label-for-issues, set card to `1-wip-by-agent`. When an Epic's first card starts, set its Epic to `1-wip-by-agent` too. Read labels back
   - Implement card with 🧰 poteto-mode on a new layer with 🧰 gh-stack. Name each layer above your worktree's branch `<branch>-<concern>`, `<branch>` = branch Head Chef created for you. Run checks for other machines as [Decisions](../nachos.md#decisions) tells. Apply shared Model selection for delegated side work. Copy tool-call delegate's title from Roles word for word
   - Run the planned fast check after each subtask and on the finished task. Record the selection and result in the task PR. Follow stricter repository rules, including full checks due before opening a closing PR
   - Run 🧰 2nd-pass, commit, push, open card's PR with 🧰 file-pr. Pass each PR body through a structured argument or a body file. Helpers treat backticks literally and never evaluate body text as shell. Include the fixture constraints and the stable element keys that downstream QA journeys need. Link it with `link_pull_request` and own its `watch_pull_request`, unless the No-checks rule in 🧰 babysit-pr applies. Renew an ended watch or reconcile PR state when registration fails
   - Rate the PR's [review tier](../nachos.md#vocabulary) and record it with the files that decide it in Detail. On a high PR, run loop 1 as [Loops](#loops) says, until it ends. Only then start next card

   Done when every card has its PR, task check results, green checks and an ended loop 1 or a recorded low tier, or is reported blocked with its reason
2. File worthwhile out-of-scope gaps with 🧰 label-for-issues after checking duplicates; record the rest. Proceed to Docs; in fast track, skip each loop 1, do Release content, then Proof. Done when checkout is clean and pushed

## Loops

Both loops use 🧰 review-loop's budget, early stop, ledger and dispute rule. [Approval](../nachos.md#approval) governs review coverage and reruns. Loop 1 starts on each high PR in Implement and Docs; loop 2 starts after Docs on what will merge together. Loop 2 is a council. Each round delegates one reviewer for each seat of `[loop-2].seats`, in parallel, on one subject. The findings of a round are the findings of both seats. Immutable subjects below replace review-loop's checkout-based code subject.

1. Select `[loop-1].reviewer`, or each seat of `[loop-2].seats`, with shared Model selection. This selection is review-loop's reviewer and replaces its loader skill. Done when each target is supported
2. Set subject:
   - Loop 1: base SHA at layer below, or trunk for first card, and head SHA of this PR. Lower layers are context
   - Loop 2: base SHA at trunk merge base, head SHA at stack top

   Done when both literal SHAs and covering checks are recorded
3. Delegate each round with `delegate_task`, `isolation: "worktree"`, `mode: "async"`, `role: "review"`, title `👀 loop-<n> · Cook <b>.1 <id4>` and `clientRequestId: <id4>-<b>.1-loop-<n>-<k>`, where `<k>` counts this Cook's delegations from 1, never reset. If worktree isolation would create a checkout outside a required run root, use `isolation: "shared"` on the frozen head instead. Keep its files, index and HEAD unchanged until every reader returns or its cancellation is confirmed. Give a shared reviewer a read-only brief with literal base and head SHAs, and no checkout, detach or mutation step. Reuse the key only to retry that call. A round of loop 2 makes one delegation for each seat. Keep each taskId and follow its `next`. Brief uses review-loop's round 1 contract and severity definitions, with this subject and these additions. Done when round has a taskId

```text
Repo: <assigned isolated or shared checkout of repository>. Base: <sha>. Head: <sha>. Checks: <results>
Subject: git diff <base SHA> <head SHA>. Read surrounding files with git show <head SHA>:<path>.
Checkout: <isolated: use only the T3-prepared checkout; its isolation commit, the Cook's last local commit, is <literal SHA>; detach it at Head to run code; shared: read-only frozen head, inspect with git show, no mutation>. Keep the Cook's worktree untouched.
Plan: <goal, every card's acceptance criteria and batch threat model>
Evidence: <evidence you claim for the acceptance criteria in the subject>
Docs: <doc layers, top docs PR or no-docs decision; loop 2 only>
Epic: <for loop 2 only: the Outcome line of the epic from the Plan, and the PRs of the epic that earlier batches merged>. Check that the subject and those PRs together deliver this Outcome.
Score: for loop 2 only, end your reply with a score out of 10 for the subject.
Loop 1 ledgers: <each PR's loop 1 ledger; loop 2 only>
Angles: read <absolute playbook path>/sop/manic-1.md and sop/manic-2.md for loop 1, or sop/manic-3.md and sop/manic-5.md for loop 2, and review through each.
Probes: follow the package-copy rule in Rules.
Tools: run your own tool calls. Start no delegate: no reviewer, tool-call delegate or subagent.
Rules: <rules.md path, plus additions>. Read and follow it.
Work folder: <absolute path>
```

4. Save each reviewer's reply verbatim in your work folder as `loop-<n>-<k>.md`, with the reviewed head SHA on its first line, then answer each round's findings as review-loop says, via [Fix](#fix). "The user" in review-loop is Head Chef: send a dispute with both sides and apply its decision under [Decisions](../nachos.md#decisions). Done when every reply is saved and every finding has a ledger outcome
5. Loop 2 ends APPROVE on a round in which each seat has no open `blocker` or `should` and gives a score of `pass-score` or more. Write the score of each seat for each round in the description of the top PR, using only the score table from 🧰 council. Record each loop's rounds, reviewer, ledger and end in Detail. Any end other than APPROVE: continue to Proof and merge gate with Head Chef's decision or remaining doubt. Done when loop's end is recorded

Each round reads its recorded SHAs → both loops can run at once. Apply fixes after their active rounds return. Failed or interrupted round is not approval: read its thread with `t3_thread_read` using its `childThreadId`, cancel it, confirm it stopped, start a fresh round with the ledger. Isolation failure goes to Head Chef for repair.

## Docs

1. Run 🧰 andy-mode ; docs on final diff. Place each doc change as [Decisions](../nachos.md#decisions) tells; use [Approval](../nachos.md#approval) for review coverage. If no doc changes, record no-docs decision for loop 2. Done when every affected doc matches behavior or report explains no-docs decision
2. Do Release content. Rate each PR this step opened, e.g. a top docs PR or release-content layer, run loop 1 on each high one, then run loop 2. Done when docs and required release content are pushed, every high PR has an ended loop 1 and loop 2 has ended

## Release content

For `Release: yes`, add repository's required release content, e.g. `CHANGELOG.md`, as final stack layer. Done when assigned release content is pushed or `Release: no` applies.

## Proof

When your assignment completes an Epic, use its combined revision, including earlier merged work. Even in fast track:

- Send `Epic QA request` to Head Chef with the Epic, QA item, pushed top SHA and tree ID. Run the full check on that revision alongside [final Epic QA](head-chef.md#final-epic-qa). Follow the repository's timing, CI and signoff rules. Reuse matching full results when permitted. Release the gate lock before waiting
- Wait for `Epic QA result` on the same revision. The QA agent owns acceptance. A blocked or missing result holds the merge. On rejection or a failed check, use [Fix](#fix), repeat the applicable reviews and return here with the new SHA. Stop for Head Chef on a scope change or a second consecutive rejection
- Record the command, result, SHA and independent evidence in the closing PR and Detail. Require a passing full check. Also require matching QA acceptance unless Pascal waived QA in a recorded decision. A new candidate invalidates both results

For a known baseline failure, reproduce that exact test on clean main from `git archive`, with a separate target and no patch. If the repository procedure permits a waiver, record one signed comment with the baseline SHA, the failing command and output, the exact waived test and the linked fix. Waive only that test through the supported gate procedure, with no manually posted status and no bypass. The waiver expires when the fix merges. If no supported procedure exists, send the doubt to Head Chef. During a storage fault, run gates as [Storage fault](head-chef.md#storage-fault) says.

1. Use 🧰 full-send Proof for author checks on current heads. For each acceptance criterion, cite the QA result when available and keep author observations separate. When a repository file names a tested commit of the stack, give its title with its SHA: a restack or a rebase rewrites stack SHAs but keeps titles. Paste each criterion's evidence untruncated into its PR and read it back, keeping its signature. On each final head, or once on the stack's top head under the stack rule of the [Checks gate](../nachos.md#merge-gates), post required owner statuses with repository's bare recipe under the gate lock in Shared rules, e.g. `just signoff`. Take an unresolved requirement, including a failing layer the Plan forbids changing, to Decisions. Done when each criterion's evidence is in its PR and each owner status is posted or its unresolved requirement is with Head Chef
2. Babysit every PR with 🧰 babysit-pr, triaging wakes under [Watch findings](#watch-findings). Then follow [cook-closing](cook-closing.md). Done when bots have finished, findings have recorded outcomes, and required checks pass or an unconfirmed check has gone to Head Chef under Decisions

## Watch findings

Treat CI failure or conflict as a finding to fix. Judge external review as 🧰 babysit-pr says. Queue watch findings while a loop round runs, triage them after it; otherwise triage at once. Fix accepted findings via [Fix](#fix). Done when every watch wake has a recorded decision.

## Fix

1. Show 🍳. If you sent `🍽️ Batch ready` or `🔀 Batch merging` for the current freeze, send `Readiness withdrawn` for it. Apply accepted findings using shared layer ownership. Finding on a PR description: edit that PR without a commit. Run 🧰 2nd-pass, commit fixes in their layers, then restack and push with 🧰 gh-stack. Done when each accepted finding is pushed or its PR edit is verified, or reported blocked to Head Chef
2. Rerun affected checks once per set of accepted findings: push every fix of the set first, then run checks on stack's top head, which holds every layer. Keep any check the repository requires on each head or at an intermediate step. Run independent checks in parallel worktrees unless repository forbids it. When a fix changes code or another input the repository's Verify runs or reads, e.g. a prompt, output, exit code, assertion, fixture or the command, rerun that Verify at new heads, even when you expect same end states. Rerun it too when you cannot tell. Copy tool-call delegate's title from Roles word for word. A fix outside those inputs, e.g. docs or comments, keeps existing evidence: name in Detail the tested heads and the changes the evidence does not cover. If Docs already ran, refresh any newly stale docs. Done when checks cover the new stack
3. Apply [Approval](../nachos.md#approval) to new heads, including after a failed merge or `⏳ Rework`: when it sends a change back, start at once the rounds it requires: loop 1 on each changed high PR, except for a fix to a loop 2 finding that did not make a low PR high or a fix to a loop 1 finding made after loop 1 ended that the loop 2 brief names with its SHA and asks an explicit verdict on, and, once loop 2 has started, its next round. Fast track keeps its recorded skip. Then return to Proof. Done when each loop has the coverage or recorded end the merge gate needs

## Changed scope and reporting

- On `⏹️ Cut <card>`, drop the card and report reduced scope. If no cards remain, follow [cook-closing Closing](cook-closing.md#closing), which ends at ⏹️. Done when no cut card remains in the stack
- On fast track during a run, let an active loop round finish or cancel it, then do Release content and Proof after implementing remaining work. Done when no skipped loop or docs step still runs

## QA findings

On `🧪 QA findings` or a record-only launch, handle only the delivered record. Findings go to Product Owner. Never repeat the QA item.

1. Show 🍳. A returning Cook recreates its work folder and branches `<branch>-qa<q>` from freshly fetched `origin/HEAD` in its kept clean worktree. A fresh Cook uses its assigned clean branch
2. Copy the relay file unchanged to its assigned path as one chore layer. Run Process steps 1 to 5, replacing card implementation, labels and diagnosis with the supplied verification recipe. For Proof, check that only the assigned path changed in the record layer and compare its committed bytes with the relay. Skip unrelated docs, not required reviews or gates. On missing or mismatched evidence, pause and report the blocker. Keep the handoff pending until merge
3. Follow [Closing](cook-closing.md#closing), skipping card and Epic labels. Include the merged record PR URL in one final report: `🧪 QA fixed` on a return, `⛳ Batch delivered` for a new batch. On Stop follow [Stop](#stop) and preserve the unfinished handoff

## Stop

1. Finish a merge command or release already running, and land the rest of a stack whose first PR landed, unless a merge fails; record the result. A merge announced with `🔀 Batch merging` whose first merge command has not run does not run. Done when no merge or release runs
2. Show 🧹. Cancel running delegates with `task_cancel`, wait for cancellation to complete; unwatch every PR with `unwatch_pull_request`. Once each cancelled delegate has stopped, clean up its worktree, any T3 branch and temp folders as [Work folders](../nachos.md#work-folders) says. Done when no delegate can still access them and no watch remains
3. Stop on a clean, pushed checkout; record your branches and heads in your Detail. Follow [cook-closing Closing](cook-closing.md#closing).
