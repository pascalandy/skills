# cook-run

Follow Implement, Docs, Epic Check hand-off, then Proof and [cook-closing](cook-closing.md). Run Fix, Changed scope or Stop when their trigger arrives. Report to Head Chef with `t3_thread_send`. Apply [Statuses, Messages and Decisions](../onigiri.md#statuses) at phase entry and turn end.

## Solo recipe

Use each named skill for its assigned step only. Keep this SOP's order, stop conditions and report:

- Ask Head Chef with `t3_thread_send`; show ⏸️ until it answers. Never use a question tool, e.g. AskUserQuestion
- Run each write outside your machine yourself, never through a tool-call delegate, as [Shared rules](../onigiri.md#shared-rules) say, and note each such command in the PR body
- Use only Proof and babysitting from 🧰 full-send. [Loops](#loops) owns reviews and [cook-closing](cook-closing.md) owns the merge
- Between rounds, follow [Fix](#fix) instead of review-loop's local-only restriction
- [Shared rules](../onigiri.md#shared-rules) set one PR per card, layer ownership and repository's `AGENTS.md` first

## Implement

Follow the complete card from `show <ID>` and the repository's agent instructions. Do not recheck readiness or request a refreshed brief. Escalate only a replan, an impediment or a hard stop.

1. Show 🍳. For each card, in the order shown by the graph, follow its acceptance criteria and required checks:
   - Demo card (`WNN-DEMO`): follow its complete `show <ID>` card. Its PR holds the demo report and the index line. After it merges, add the `Demo` line of [Report](../onigiri.md#report) to `⛳ Batch delivered`
   - Bug card: run 🧰 diagnose before reading source code. Proceed with its in-scope repair. Ask Head Chef only for a replan, an impediment or a hard stop
   - Implement card with 🧰 poteto-mode on a new layer with 🧰 gh-stack. Name each layer above your worktree's branch `<branch>-<concern>`, `<branch>` = branch Head Chef created for you. Run checks for other machines as [Decisions](../onigiri.md#decisions) tells. Apply shared Model selection for delegated side work. Copy tool-call delegate's title from Roles word for word
   - Run task-scoped fast checks (`Verify`) after each subtask. Run 🧰 2nd-pass and commit. On the clean committed head, run the finished task’s `Verify` and any `Full` the repository requires before opening that PR, including a standalone demo. A docs-only fast selection cannot waive a mandatory gate. Otherwise defer `Full` and signoff until required Loop 2 settles or Epic Check on a closing stack
   - Push the tested commit and open the card’s PR with 🧰 file-pr. Record the check selection, command, tested full SHA and result in the PR. For per-PR measures include the base SHA. Refresh the evidence if the measured range changes. Pass each PR body through a structured argument or a body file. Helpers treat backticks literally and never evaluate body text as shell. Include the fixture constraints and the stable element keys that downstream QA journeys need. Link it with `link_pull_request` and own its `watch_pull_request`, unless the No-checks rule in 🧰 babysit-pr applies. Renew an ended watch or reconcile PR state when registration fails
   - Rate the PR's [review tier](../onigiri.md#vocabulary) and note it with the files that decide it in Detail. On a high PR, run loop 1 as [Loops](#loops) says, until it ends. Only then start next card

   Done when every card has its PR, task check results, green checks and an ended loop 1 or a noted low tier, or is reported blocked with its reason
2. Report out-of-scope work to Head Chef for triage. Proceed to Docs; in fast track, skip Loop 1 where permitted, do required Release content, then hand off the final stack to Epic Check. Done when checkout is clean and pushed or hand-off is acknowledged

## Loops

Both loops use 🧰 review-loop's budget, early stop, ledger and dispute rule. [Approval](../onigiri.md#approval) governs review coverage and reruns. The implementation Cook runs Loop 1 on each high PR in Implement and Docs. The current Cook runs Loop 2 on the complete stack. On a closing stack this is Epic Check. Loop 2 is a council. Start with both seats in parallel on the same subject and evidence, except when every PR in the complete cumulative Loop 2 subject (the closing stack plus any earlier merged PRs from `epic.merged_prs` that skipped Loop 2) is `low` and touches only QA evidence or demo files under the repository's `AGENTS.md` path rules: then run seat 1 alone across both angles. Keep two-seat reviews independent until both return, then combine their findings. For later rounds select the [seats to recheck](#seats-to-recheck). Immutable subjects below replace review-loop's checkout-based code subject.

1. Use the ordered selections in the launch brief under [Model selection](../onigiri.md#model-selection), taking the matching Cook-provider entries in `[loop-1]` and `[loop-2]` (never the Cook's own provider; seat 1 alone only when the complete cumulative Loop 2 subject qualifies as a low-tier QA-evidence or demo-only subject). This selection is review-loop's reviewer and replaces its loader skill. Done when each target is supported
2. Set subject:
   - Loop 1: base SHA at layer below, or trunk for first card, and head SHA of this PR. Lower layers are context
   - Loop 2: base SHA at trunk merge base, head SHA at stack top. When `Closing: yes` lists earlier merged PRs of the same epic (`epic.merged_prs`, regardless of wave, including earlier-wave PRs whose final QA was carried) that skipped Loop 2, resolve every such PR to its literal landed merge or commit SHA range before delegating (`git log` or `gh pr view <n> --json mergeCommit,commits`) and include them in `Earlier merged epic commits:` so offline or read-only council seats review the cumulative epic once

   Done when both literal SHAs and covering checks are noted
3. Delegate each static review round with `delegate_task`, `isolation: "shared"` on the frozen head, `mode: "async"`, `role: "review"`, title `👀 loop-<n> · Cook <b>.1 <id4>` and `clientRequestId: <id4>-<b>.1-loop-<n>-<k>`, where `<k>` counts this Cook's delegations from 1, never reset. Use `isolation: "worktree"` only when a concrete `blocker`/`should` hypothesis requires running code that static inspection cannot settle (and if worktree isolation would create a checkout outside a required run root, keep `isolation: "shared"` read-only). While any shared reader runs, keep the worktree's files, index and HEAD unchanged until every reader returns or its cancellation is confirmed. Give a shared reviewer a read-only brief with literal base and head SHAs, and no checkout, detach or mutation step. Reuse the key only to retry that call. Start a fresh delegate for each selected reviewer. For rechecks send the original brief, ledger and open IDs. Include all commits and PR edits since the last head actually reviewed by that Loop 1 reviewer or Loop 2 seat, including any skipped rounds. If that baseline cannot be verified, cover the full current subject. Follow [Review delivery](../onigiri.md#review-delivery) at launch and whenever yielding. Brief uses review-loop's round 1 contract and severity definitions, with this subject and these additions. Done when each seat is bound in the ledger and each outstanding review is linked on yield

```text
Repo: <assigned isolated or shared checkout of repository>. Base: <sha>. Head: <sha>. Checks: <results>
Subject: git diff <base SHA> <head SHA>. Read surrounding files with git show <head SHA>:<path>.
Earlier merged epic commits: <loop 2 only: for every deferred-review PR returned by epic.merged_prs regardless of wave, list PR #<n> and its literal landed commit range (e.g. git show <sha> or git diff <merge>^1 <merge>); or none>
Checkout: <isolated: use only the T3-prepared checkout; its isolation commit, the Cook's last local commit, is <literal SHA>; detach it at Head to run code; shared: read-only frozen head, inspect with git show, no mutation>. Keep the Cook's worktree untouched.
Plan: <goal, every card's acceptance criteria and batch threat model>
Evidence: <evidence you claim for the acceptance criteria in the subject>
Docs: <doc layers, top docs PR or no-docs decision; loop 2 only>
Scope for loop 2: <closing or intermediate implementation and Epic Outcome, or demo or report with its acceptance criteria>.
Findings: for each stable ID give the Manic angle, severity, location, evidence, consequence and smallest fix. Distinguish observed results from predictions. Return CHANGES for any open blocker or should. Otherwise return APPROVE, including for nits alone. For each open ID on recheck and each ID transferred from Loop 1, even in the first Loop 2 round, return `resolved` or `still open` with evidence.
Score: for loop 2 only, give a score out of 10 separately from the verdict. It never determines approval.
Loop 1 ledgers: <each PR's ledger and any transferred Defect IDs with fix SHAs, Loop 2 only>
Angles: read <absolute playbook path>/sop/manic-1.md and sop/manic-2.md for loop 1, or sop/manic-3.md and sop/manic-5.md for loop 2. Cover both assigned angles within this round's scope. Report what you checked even when you find nothing.
Priority for loop 2: <first seat: manic-3, Epic Outcome and docs | second seat: manic-5, simplicity and tests>.
Probes: default to static review. Do not run builds, test suites or sleeps when the Cook's test evidence is attached, unless a concrete `blocker`/`should` hypothesis cannot be settled statically; when a probe runs, follow the package-copy rule in Rules.
Tools: run your own tool calls. Start no delegate: no reviewer, tool-call delegate or subagent.
Rules: <rules.md path, plus additions>. Read and follow it.
Work folder: <absolute path>
```

4. Verify [Review delivery](../onigiri.md#review-delivery) before counting any reply. Save each reviewer's reply verbatim in your work folder as `loop-<n>-<k>.md`, with the reviewed head SHA on its first line, then answer each round's findings as review-loop says, via [Fix](#fix). "The user" in review-loop is Head Chef: send a dispute with both sides and apply its decision under [Decisions](../onigiri.md#decisions). Use the [review ledger](#review-ledger) for both loops. Done when every reply is saved and every finding has a ledger outcome
5. Require explicit APPROVE from each required reviewer and no open `blocker` or `should` in the combined ledger. Treat APPROVE with an open finding of either severity as CHANGES. Once every required reviewer for the loop has returned `VERDICT: APPROVE` with no open `blocker` or `should` in the combined ledger, stop the loop immediately: make no code edits and start no extra round for `nit`s; record them in the ledger. During a `CHANGES` fix pass, apply a `nit` only when trivial (under 10 lines, with no I/O, locking, or state-machine order change). A low or missing score alone never blocks or starts a round. For Loop 2 use only the score table format of 🧰 council on the top PR, noting `no score` for a missing score. If either loop ends short of approval, pause and send the evidence and any disagreement to Head Chef under [Decisions](../onigiri.md#decisions). This includes a nits-only CHANGES early stop. Preserve that verdict without starting another round for nits. Note the decision for this diff. For a dispute over a returned verdict, advance only if Head Chef documents that the gate purpose holds, or rework within remaining budget. Hold a missing vote under Review delivery. Otherwise hold for replanning. Never relabel a dispute as approval or reset a spent budget. Permission to proceed to QA cannot authorize merge

Each round reads its noted SHAs → both loops can run at once. Apply fixes after their active rounds return. Isolation failure goes to Head Chef for repair.

### Seats to recheck

When [Approval](../onigiri.md#approval) or review-loop requires another Loop 2 round, use both seats unless **all** of these hold:

- Only one seat requested changes. The other explicitly approved, with no open blocker or should of its own
- The whole delta from the other seat's approved revision addresses only the requesting seat's findings. Check the cumulative diff and any PR edits against that approval, including on repeated returns
- The base, scope, shipped behavior (including prompts, skills or agent runbooks under [Vocabulary](../onigiri.md#vocabulary)), interfaces, PR tiers and risk are unchanged. No dispute, uncovered change or stricter repository rule requires both

If all hold, send only the requesting seat's model a fresh recheck of its open IDs and the correction. Supply the retained seat's approved base and head, the cumulative diff and PR edits, and the conditions above. Ask the returning reviewer to explicitly confirm that all conditions hold or identify any failure. For example, recheck a missing regression assertion this way. A changed retry policy or uncertain impact requires both seats. A missing or failed vote never qualifies.

In Detail, cite the retained approval's seat, round, base, head and coverage evidence. Mark that seat as carried in the score table without assigning a new score. Carry the other approval only with the returning reviewer's explicit confirmation. A failed condition or missing confirmation invalidates that coverage, even on APPROVE. Note the confirmation in Detail. The returning seat must also approve the corrected subject. Keep the combined ledger, Proof and merge gates.

Loop 2 shares one budget across both seats. Count one round when all selected reviewers have returned valid verdicts, whether one or both ran. Retries stay in the same round. A skipped seat earns no extra round. If coverage lapses while `base` SHA, `head` SHA and PR edits are all unchanged since the returning seat approved in this round, run only the lapsed seat on that exact unchanged revision rather than re-running the seat that already approved it; that rerun consumes the next round of the shared Loop 2 budget. Return to both seats when `base` SHA, `head` SHA or PR edits changed, or when the returning seat did not approve. If a required round would exceed the budget, pause for Head Chef under step 5.

### Review ledger

Maintain the ledger from the first attempt. Note each round's loop, base, head, round number, seat, `taskId`, `childThreadId`, terminal run ID, executed model, effort, verdict and review time. Mark unavailable fields explicitly. Pass both the round history and the findings in Loop 1 ledgers, `Epic Check ready` and Detail.

`Defect ID | sources (subject, loop, round, seat, local ID, Manic angle, severity, location and evidence) | Cook decision and reason | fix SHA or PR edit | rechecks and status`

Assign a stable defect ID at first sight. A fresh reviewer can reuse S1 for a different defect. Match by claim and evidence, keep each source on the same row for a duplicate and count the fix once. Preserve unresolved rows and failed attempts across hand-offs.

For each open blocker or should, log every recheck's round, seat, head, evidence and explicit `resolved` or `still open` result. Require explicit `resolved` from the fresh delegate for each seat that raised it as a blocker or should. Loop 1 has one such seat per high PR. For a transferred Loop 1 finding, use [Approval](../onigiri.md#approval) instead. A Cook's tests or an omitted ID leave it open. Note an adjudication by Head Chef separately with the evidence and decision. It never supplies a missing reviewer vote.

## Docs

1. Run 🧰 diataxis-docs in update mode on final diff. Place each doc change as [Decisions](../onigiri.md#decisions) tells; use [Approval](../onigiri.md#approval) for review coverage. If no doc changes, note no-docs decision for loop 2. Done when every affected doc matches behavior or report explains no-docs decision
2. Do Release content. Rate each PR this step opened, e.g. a top docs PR or release-content layer, run Loop 1 on each high one. Done when docs and required release content are pushed and all required Loop 1 rounds have ended

## Release content

For `Release: yes`, add repository's required release content, e.g. `CHANGELOG.md`, as final stack layer. Done when assigned release content is pushed or `Release: no` applies.

## Closing hand-off

- For a closing stack, finish the required docs, release content and Loop 1 first. Stop writers, release every watch with `unwatch_pull_request`, rename your own thread to `🧑‍🍳 Cook <b>.1 <id4> ⏹️ <batch> → Epic Check`, send `Epic Check ready` with all heads, current PRs, ledger, evidence, remaining budgets and counters to Head Chef, then settle without cleanup, merge or a delivery report. Do no more work in that slot
- As successor, follow [Epic Check hand-off](head-chef.md#epic-check-hand-off) and acknowledge ownership. Keep the inherited worktree and identifiers. You now own all fixes, reviews, Full, merge and Closing
- For a `standalone` stack (demo or non-epic PR), keep the original Cook. The current owner runs [Loop 2](#loops) before Proof unless fast track permits a skip
- For an `intermediate` stack of an open epic, keep the original Cook. When the repository's `AGENTS.md` exempts open-epic subtasks, skip Loop 2, `Full` and `signoff` after fast checks and required Loop 1; Epic Check owns the single cumulative Loop 2, final QA and `Full` at epic closure

## Proof

Only Epic Check runs the three steps below. For other stacks continue at [Common checks](#common-checks). Preserve repository-required earlier gates, including mandatory pre-PR Full in the repository's `AGENTS.md` or repository guards. Note the exception. Check which tests `Verify` selects before launch. Do not repeat Full inside QA when it can be deferred.

1. Pin the run, slot, owner, attempt, base, ordered PR heads, top SHA, tree, scope and environment. Send `Epic QA request` to Head Chef for the current final QA items named in the brief's `Closing:` line, with that identity. Include the [check records](qa.md#coverage) for the pinned candidate and any temporary measures on individual PRs, including earlier tasks. Never request an ID that already has a verdict. Never hold the gate lock while idle waiting for QA
2. On that exact frozen candidate SHA, Epic Check may run Full in the inherited worktree under the gate lock in parallel while waiting for `Epic QA result`, keeping the worktree clean and HEAD frozen. Skip parallel Full on the same host when QA runs timing or benchmark scenarios or shares the same host check lock; wait for QA to finish first in those cases. Reuse only a repository-valid result on that candidate. Note command, result, SHA, receipt and CI in the closing PR and Detail. A QA waiver never waives Full
3. Wait for matching `Epic QA result` replies with evidence (and Full completion on the same SHA). A missing or blocked result holds the merge. Show ⏸️ and resume through Head Chef after clearance. Keep findings on passing verdicts. If Full fails while QA is still running on the old SHA, either wait for the in-flight `Epic QA result` (folding any QA findings into one fix pass) or notify Head Chef to cancel the stale QA pass before pushing a new SHA. On QA rejection or Full failure follow [Fix](#fix) and refresh both on the new candidate SHA. Escalate scope changes and repeated unresolved gate failures. Do not make plan changes; report QA findings to Head Chef. Merge only after both QA (or PM waiver) and Full pass on that exact SHA

### Common checks

For a known baseline failure, reproduce that exact test on clean main from `git archive`, with a separate target and no patch. If the repository procedure permits a waiver, note one signed comment with the baseline SHA, the failing command and output, the exact waived test and the linked fix. Waive only that test through the supported gate procedure, with no manually posted status and no bypass. The waiver expires when the fix merges. If no supported procedure exists, send the doubt to Head Chef. During a storage fault, run gates as [Storage fault](head-chef.md#storage-fault) says.

1. Use 🧰 full-send Proof for author checks on current heads. For each acceptance criterion, cite the QA result when available and keep author observations separate. When a repository file names a tested commit of the stack, give its title with its SHA: a restack or a rebase rewrites stack SHAs but keeps titles. Paste each criterion's evidence untruncated into its PR and read it back, keeping its signature. Wait until required Loop 2 approval is settled before running `Full` (`epic.full_check`) or `just signoff` (or another merge-assigned signoff), so review fixes do not invalidate them. On each final head, or once on the stack's top head under the stack rule of the [Checks gate](../onigiri.md#merge-gates), reconcile existing statuses and receipts before posting any missing required owner status with repository's bare recipe under the gate lock in Shared rules, e.g. `just signoff` (skipping `Full` and `signoff` on a `Closing: intermediate` stack exempted by the repository's `AGENTS.md` when GitHub branch protection requires no status check). Take an unresolved requirement, including a failing layer the Plan forbids changing, to Decisions. Done when each criterion's evidence is in its PR and each required owner status is posted (or exempted under the Checks gate) or its unresolved requirement is with Head Chef
2. Babysit every PR with 🧰 babysit-pr, triaging wakes under [Watch findings](#watch-findings). Then follow [cook-closing](cook-closing.md). Done when bots have finished, findings have noted outcomes, and required checks pass or an unconfirmed check has gone to Head Chef under Decisions

## Watch findings

Treat CI failure or conflict as a finding to fix. Judge external review as 🧰 babysit-pr says. Queue watch findings while a loop round runs, triage them after it; otherwise triage at once. Fix accepted findings via [Fix](#fix). Done when every watch wake has a noted decision.

## Fix

1. Show 🍳. If you sent `🍽️ Batch ready` or `🔀 Batch merging` for the current freeze, send `Readiness withdrawn` for it. Apply accepted findings using shared layer ownership. For a defect in already merged work add a scoped fix layer without rewriting trunk. Finding on a PR description: edit that PR without a commit. Run 🧰 2nd-pass, commit fixes in their layers, then restack and push with 🧰 gh-stack. Done when each accepted finding is pushed or its PR edit is verified, or reported blocked to Head Chef
2. Rerun affected checks once per set of accepted findings: push every fix of the set first, then run checks on stack's top head, which holds every layer. Keep any check the repository requires on each head or at an intermediate step. Run independent checks in parallel worktrees unless repository forbids it. When a fix changes code or another input the repository's Verify runs or reads, e.g. a prompt, output, exit code, assertion, fixture or the command, rerun that Verify at new heads, even when you expect same end states. Rerun it too when you cannot tell. Copy tool-call delegate's title from Roles word for word. A fix outside those inputs, e.g. docs or comments, keeps existing evidence: name in Detail the tested heads and the changes the evidence does not cover. If Docs already ran, refresh any newly stale docs. On a changed closing candidate withdraw merge clearance, run fast checks and rerun every available failing targeted check before another QA pass. If a failure cannot be isolated, note the limitation. Done when checks cover the new stack
3. Apply [Approval](../onigiri.md#approval) to new heads, including after a failed merge or `⏳ Rework`: when it sends a change back, start at once the rounds it requires: loop 1 on each changed high PR, except for a fix to a loop 2 finding that did not make a low PR high or a late Loop 1 fix transferred to Loop 2 under [Approval](../onigiri.md#approval), and, once loop 2 has started, its next round. Keep noted fast-track skips. Return to the interrupted step if still implementing. Otherwise return to Proof once. For a closing candidate, a fresh final QA ID is required only when an accepted final-QA verdict is already logged and the candidate then changes; follow [Planning](planning.md#triage). For other new heads, get fresh QA and Full evidence even when code review approval holds. Done when each loop has the coverage or reported end the merge gate needs

## Changed scope and reporting

- On `⏹️ Cut <card>`, drop the card and report reduced scope. If no cards remain, follow [cook-closing Closing](cook-closing.md#closing), which ends at ⏹️. Done when no cut card remains in the stack
- On fast track during a run, finish or cancel active review rounds, note permitted skips and complete required release content. Continue from the current phase without repeating a hand-off. Keep required QA and checks.

## Stop

1. Finish a merge command or release already running, and land the rest of a stack whose first PR landed, unless a merge fails; note the result. A merge announced with `🔀 Batch merging` whose first merge command has not run does not run. Done when no merge or release runs
2. Show 🧹. Cancel running delegates with `task_cancel`, wait for cancellation to complete; unwatch every PR with `unwatch_pull_request`. Once each cancelled delegate has stopped, clean up its worktree, any T3 branch and temp folders as [Work folders](../onigiri.md#work-folders) says. Done when no delegate can still access them and no watch remains
3. Stop on a clean, pushed checkout; note your branches and heads in your Detail. Follow [cook-closing Closing](cook-closing.md#closing).
