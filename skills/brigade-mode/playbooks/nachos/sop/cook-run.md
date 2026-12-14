# cook-run

Follow Implement, Docs, Epic Check hand-off, then Proof and [cook-closing](cook-closing.md). Run Fix, Changed scope, QA findings or Stop when their trigger arrives. Report to Head Chef with `t3_thread_send`. Apply [Statuses, Messages and Decisions](../nachos.md#statuses) at phase entry and turn end.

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
   - For a delegated GUI implementation check, ask Head Chef to reserve the desktop and relay notices. Pass the start confirmation for the same run back to the delegate before installation or window launch. Include the Machine and driver section of 🧰 qa-loop's `references/qa-agent.md` in the brief alongside the project driver. Report blocked attempts separately from scenario failures. Leave independent Epic QA to Head Chef
   - Run the planned fast check after each subtask and on the finished task. Record the selection and result in the task PR. Follow stricter repository rules, including full checks due before opening a closing PR
   - Run 🧰 2nd-pass, commit, push, open card's PR with 🧰 file-pr. Pass each PR body through a structured argument or a body file. Helpers treat backticks literally and never evaluate body text as shell. Include the fixture constraints and the stable element keys that downstream QA journeys need. Link it with `link_pull_request` and own its `watch_pull_request`, unless the No-checks rule in 🧰 babysit-pr applies. Renew an ended watch or reconcile PR state when registration fails
   - Rate the PR's [review tier](../nachos.md#vocabulary) and record it with the files that decide it in Detail. On a high PR, run loop 1 as [Loops](#loops) says, until it ends. Only then start next card

   Done when every card has its PR, task check results, green checks and an ended loop 1 or a recorded low tier, or is reported blocked with its reason
2. File worthwhile out-of-scope gaps with 🧰 label-for-issues after checking duplicates; record the rest. Proceed to Docs; in fast track, skip Loop 1 where permitted, do required Release content, then hand off Epic closure to Epic Check. Done when checkout is clean and pushed or hand-off is acknowledged

## Loops

Both loops use 🧰 review-loop's budget, early stop, ledger and dispute rule. [Approval](../nachos.md#approval) governs review coverage and reruns. The implementation Cook runs Loop 1 on each high PR in Implement and Docs. The current Cook runs Loop 2 on the complete stack. On a closing stack this is Epic Check. Loop 2 is a council. Start with both seats in parallel on the same subject and evidence. Keep their reviews independent until both return, then combine their findings. For later rounds select the [seats to recheck](#seats-to-recheck). Immutable subjects below replace review-loop's checkout-based code subject.

1. Use the ordered selections in the launch brief under [Model selection](../nachos.md#model-selection). For an ordinary run these are `[loop-1].reviewer` and `[loop-2].seats`. This selection is review-loop's reviewer and replaces its loader skill. Done when each target is supported
2. Set subject:
   - Loop 1: base SHA at layer below, or trunk for first card, and head SHA of this PR. Lower layers are context
   - Loop 2: base SHA at trunk merge base, head SHA at stack top

   Done when both literal SHAs and covering checks are recorded
3. Delegate each round with `delegate_task`, `isolation: "worktree"`, `mode: "async"`, `role: "review"`, title `👀 loop-<n> · Cook <b>.1 <id4>` and `clientRequestId: <id4>-<b>.1-loop-<n>-<k>`, where `<k>` counts this Cook's delegations from 1, never reset. If worktree isolation would create a checkout outside a required run root, use `isolation: "shared"` on the frozen head instead. Keep its files, index and HEAD unchanged until every reader returns or its cancellation is confirmed. Give a shared reviewer a read-only brief with literal base and head SHAs, and no checkout, detach or mutation step. Reuse the key only to retry that call. Start a fresh delegate for each selected reviewer. For rechecks send the original brief, ledger and open IDs. Include all commits and PR edits since the last head actually reviewed by that Loop 1 reviewer or Loop 2 seat, including any skipped rounds. If that baseline cannot be verified, cover the full current subject. Keep each taskId and follow its `next`. Brief uses review-loop's round 1 contract and severity definitions, with this subject and these additions. Done when every selected reviewer has a taskId

```text
Repo: <assigned isolated or shared checkout of repository>. Base: <sha>. Head: <sha>. Checks: <results>
Subject: git diff <base SHA> <head SHA>. Read surrounding files with git show <head SHA>:<path>.
Checkout: <isolated: use only the T3-prepared checkout; its isolation commit, the Cook's last local commit, is <literal SHA>; detach it at Head to run code; shared: read-only frozen head, inspect with git show, no mutation>. Keep the Cook's worktree untouched.
Plan: <goal, every card's acceptance criteria and batch threat model>
Evidence: <evidence you claim for the acceptance criteria in the subject>
Docs: <doc layers, top docs PR or no-docs decision; loop 2 only>
Scope for loop 2: <closing or intermediate implementation, Epic Outcome, earlier merged PRs and any cards still assigned to other batches. For a demo or record, state its kind and acceptance criteria instead>.
Findings: for each stable ID give the Manic angle, severity, location, evidence, consequence and smallest fix. Distinguish observed results from predictions. Return CHANGES for any open blocker or should. Otherwise return APPROVE, including for nits alone. For each open ID on recheck and each ID transferred from Loop 1, even in the first Loop 2 round, return `resolved` or `still open` with evidence.
Score: for loop 2 only, give a score out of 10 separately from the verdict. It never determines approval.
Loop 1 ledgers: <each PR's ledger and any transferred Defect IDs with fix SHAs, Loop 2 only>
Angles: read <absolute playbook path>/sop/manic-1.md and sop/manic-2.md for loop 1, or sop/manic-3.md and sop/manic-5.md for loop 2. Cover both assigned angles within this round's scope. Report what you checked even when you find nothing.
Priority for loop 2: <first seat: manic-3, Epic Outcome and docs | second seat: manic-5, simplicity and tests>.
Probes: follow the package-copy rule in Rules.
Tools: run your own tool calls. Start no delegate: no reviewer, tool-call delegate or subagent.
Rules: <rules.md path, plus additions>. Read and follow it.
Work folder: <absolute path>
```

4. Save each reviewer's reply verbatim in your work folder as `loop-<n>-<k>.md`, with the reviewed head SHA on its first line, then answer each round's findings as review-loop says, via [Fix](#fix). "The user" in review-loop is Head Chef: send a dispute with both sides and apply its decision under [Decisions](../nachos.md#decisions). Use the [review ledger](#review-ledger) for both loops. Done when every reply is saved and every finding has a ledger outcome
5. Require explicit APPROVE from each required reviewer and no open `blocker` or `should` in the combined ledger. Treat APPROVE with an open finding of either severity as CHANGES. A low or missing score alone never blocks or starts a round. For Loop 2 use only the score table format of 🧰 council on the top PR, recording `no score` for a missing score. If either loop ends short of approval, pause and send the evidence and any disagreement to Head Chef under [Decisions](../nachos.md#decisions). This includes a nits-only CHANGES early stop. Preserve that verdict without starting another round for nits. Record the decision for this diff. Advance only if Head Chef documents that the gate purpose holds, or rework within remaining budget. Otherwise hold for replanning. Never relabel a dispute as approval or reset a spent budget. Permission to proceed to QA cannot authorize merge

Each round reads its recorded SHAs → both loops can run at once. Apply fixes after their active rounds return. Failed or interrupted round is not approval: read its thread with `t3_thread_read` using its `childThreadId`, cancel it, confirm it stopped, start a fresh round with the ledger. Isolation failure goes to Head Chef for repair.

### Seats to recheck

When [Approval](../nachos.md#approval) or review-loop requires another Loop 2 round, use both seats unless **all** of these hold:

- Only one seat requested changes. The other explicitly approved, with no open blocker or should of its own
- The whole delta from the other seat's approved revision addresses only the requesting seat's findings. Check the cumulative diff and any PR edits against that approval, including on repeated returns
- The base, scope, shipped behavior, interfaces, PR tiers and risk are unchanged. No dispute, uncovered change or stricter repository rule requires both

If all hold, send only the requesting seat's model a fresh recheck of its open IDs and the correction. Supply the retained seat's approved base and head, the cumulative diff and PR edits, and the conditions above. Ask the returning reviewer to explicitly confirm that all conditions hold or identify any failure. For example, recheck a missing regression assertion this way. A changed retry policy or uncertain impact requires both seats. A missing or failed vote never qualifies.

In Detail, cite the retained approval's seat, round, base, head and coverage evidence. Mark that seat as carried in the score table without assigning a new score. Carry the other approval only with the returning reviewer's explicit confirmation. A failed condition or missing confirmation invalidates that coverage, even on APPROVE. Record the confirmation in Detail. The returning seat must also approve the corrected subject. Keep the combined ledger, Proof and merge gates.

Loop 2 shares one budget across both seats. Count one round when all selected reviewers have returned valid verdicts, whether one or both ran. Retries stay in the same round. A skipped seat earns no extra round. If coverage lapses, return to both seats. If a required round would exceed the budget, pause for Head Chef under step 5.

### Review ledger

Maintain the ledger from the first attempt. Record each round's loop, base, head, round number, seat, executed model, effort, verdict and review time. Mark unavailable fields explicitly. Pass both the round history and the findings in Loop 1 ledgers, `Epic Check ready` and Detail.

`Defect ID | sources (subject, loop, round, seat, local ID, Manic angle, severity, location and evidence) | Cook decision and reason | fix SHA or PR edit | rechecks and status`

Assign a stable defect ID at first sight. A fresh reviewer can reuse S1 for a different defect. Match by claim and evidence, keep each source on the same row for a duplicate and count the fix once. Preserve unresolved rows and failed attempts across hand-offs.

For each open blocker or should, log every recheck's round, seat, head, evidence and explicit `resolved` or `still open` result. Require explicit `resolved` from the fresh delegate for each seat that raised it as a blocker or should. Loop 1 has one such seat per high PR. For a transferred Loop 1 finding, use [Approval](../nachos.md#approval) instead. A Cook's tests or an omitted ID leave it open. Record an adjudication by Head Chef separately with the evidence and decision. It never supplies a missing reviewer vote.

## Docs

1. Run 🧰 andy-mode ; docs on final diff. Place each doc change as [Decisions](../nachos.md#decisions) tells; use [Approval](../nachos.md#approval) for review coverage. If no doc changes, record no-docs decision for loop 2. Done when every affected doc matches behavior or report explains no-docs decision
2. Do Release content. Rate each PR this step opened, e.g. a top docs PR or release-content layer, run Loop 1 on each high one. Done when docs and required release content are pushed and all required Loop 1 rounds have ended

## Release content

For `Release: yes`, add repository's required release content, e.g. `CHANGELOG.md`, as final stack layer. Done when assigned release content is pushed or `Release: no` applies.

## Closing hand-off

- For a closing stack, finish the required docs, release content and Loop 1 first. Stop writers, release every watch with `unwatch_pull_request`, send `Epic Check ready` with all heads, current PRs, ledger, evidence, remaining budgets, counters and the [retro hand-off](../nachos.md#retros) to Head Chef. Settle without cleanup, merge or a delivery report. Do no more work in that slot
- As successor, follow [Epic Check hand-off](head-chef.md#epic-check-hand-off) and acknowledge ownership. Keep the inherited worktree and identifiers. You now own all fixes, reviews, Full, merge and Closing
- For any other stack keep the original Cook. The current owner runs [Loop 2](#loops) before Proof unless fast track or [Record review](#record-review) permits a skip

## Proof

Only Epic Check runs the three steps below. For other stacks continue at [Common checks](#common-checks). Preserve repository-required earlier gates, including pre-PR Full. Record the exception. Check which tests `Verify` selects before launch. Do not repeat Full inside QA when it can be deferred.

1. Pin the run, slot, owner, attempt, base, ordered PR heads, top SHA, tree, scope and environment. Send `Epic QA request` to Head Chef for all final QA items with that identity. Never hold the gate lock while waiting
2. Wait for matching `Epic QA result` replies with evidence. A missing or blocked result holds the merge. Show ⏸️ and resume through Head Chef after clearance. Keep findings on passing verdicts. On rejection or Full failure follow [Fix](#fix). Escalate scope changes and repeated unresolved gate failures. Do not write to QA issues before publication
3. After every required QA result passes or Pascal waives its scope, run Full in the inherited worktree under the gate lock. Reuse only a repository-valid result on that candidate. Record command, result, SHA, receipt and CI in the closing PR and Detail. A QA waiver never waives Full

### Common checks

For a known baseline failure, reproduce that exact test on clean main from `git archive`, with a separate target and no patch. If the repository procedure permits a waiver, record one signed comment with the baseline SHA, the failing command and output, the exact waived test and the linked fix. Waive only that test through the supported gate procedure, with no manually posted status and no bypass. The waiver expires when the fix merges. If no supported procedure exists, send the doubt to Head Chef. During a storage fault, run gates as [Storage fault](head-chef.md#storage-fault) says.

1. Use 🧰 full-send Proof for author checks on current heads. For each acceptance criterion, cite the QA result when available and keep author observations separate. When a repository file names a tested commit of the stack, give its title with its SHA: a restack or a rebase rewrites stack SHAs but keeps titles. Paste each criterion's evidence untruncated into its PR and read it back, keeping its signature. On each final head, or once on the stack's top head under the stack rule of the [Checks gate](../nachos.md#merge-gates), reconcile existing statuses and receipts before posting any missing required owner status with repository's bare recipe under the gate lock in Shared rules, e.g. `just signoff`. Take an unresolved requirement, including a failing layer the Plan forbids changing, to Decisions. Done when each criterion's evidence is in its PR and each owner status is posted or its unresolved requirement is with Head Chef
2. Babysit every PR with 🧰 babysit-pr, triaging wakes under [Watch findings](#watch-findings). Then follow [cook-closing](cook-closing.md). Done when bots have finished, findings have recorded outcomes, and required checks pass or an unconfirmed check has gone to Head Chef under Decisions

## Watch findings

Treat CI failure or conflict as a finding to fix. Judge external review as 🧰 babysit-pr says. Queue watch findings while a loop round runs, triage them after it; otherwise triage at once. Fix accepted findings via [Fix](#fix). Done when every watch wake has a recorded decision.

## Fix

1. Show 🍳. If you sent `🍽️ Batch ready` or `🔀 Batch merging` for the current freeze, send `Readiness withdrawn` for it. Apply accepted findings using shared layer ownership. For a defect in already merged work add a scoped fix layer without rewriting trunk. Finding on a PR description: edit that PR without a commit. Run 🧰 2nd-pass, commit fixes in their layers, then restack and push with 🧰 gh-stack. Done when each accepted finding is pushed or its PR edit is verified, or reported blocked to Head Chef
2. Rerun affected checks once per set of accepted findings: push every fix of the set first, then run checks on stack's top head, which holds every layer. Keep any check the repository requires on each head or at an intermediate step. Run independent checks in parallel worktrees unless repository forbids it. When a fix changes code or another input the repository's Verify runs or reads, e.g. a prompt, output, exit code, assertion, fixture or the command, rerun that Verify at new heads, even when you expect same end states. Rerun it too when you cannot tell. Copy tool-call delegate's title from Roles word for word. A fix outside those inputs, e.g. docs or comments, keeps existing evidence: name in Detail the tested heads and the changes the evidence does not cover. If Docs already ran, refresh any newly stale docs. On a changed closing candidate withdraw merge clearance, run fast checks and rerun every available failing targeted check before another QA pass. If a failure cannot be isolated, record the limitation. Done when checks cover the new stack
3. Apply [Approval](../nachos.md#approval) to new heads, including after a failed merge or `⏳ Rework`: when it sends a change back, start at once the rounds it requires: loop 1 on each changed high PR, except for a fix to a loop 2 finding that did not make a low PR high or a late Loop 1 fix transferred to Loop 2 under [Approval](../nachos.md#approval), and, once loop 2 has started, its next round. Keep recorded fast-track skips. Return to the interrupted step if still implementing. Otherwise return to Proof once. For new heads get fresh QA and Full evidence, even when code review approval holds. Done when each loop has the coverage or recorded end the merge gate needs

## Changed scope and reporting

- On `⏹️ Cut <card>`, drop the card and report reduced scope. If no cards remain, follow [cook-closing Closing](cook-closing.md#closing), which ends at ⏹️. Done when no cut card remains in the stack
- On fast track during a run, finish or cancel active review rounds, record permitted skips and complete required release content. Continue from the current phase without repeating a hand-off. Keep required QA and checks.

## QA findings

On `🧪 QA findings` or a record-only launch, handle only the delivered record. Head Chef triages findings. Never repeat the QA item.

1. Show 🍳. A returning Cook recreates its work folder and branches `<branch>-qa<q>` from freshly fetched `origin/HEAD` in its kept clean worktree. A fresh Cook uses its assigned clean branch
2. Copy the assigned records unchanged as one chore PR. Run Process steps 1 to 5, replacing card implementation, labels and diagnosis with the supplied verification recipe. Skip unrelated docs. Check the schema, run, tested commit and verdict against the handoff. Use [Record review](#record-review) for the review gate. Keep the handoff pending until merge
3. Follow [Closing](cook-closing.md#closing), skipping card and Epic labels. Include the merged record PR URL in one final report: `🧪 QA fixed` with the assigned QA item, run and exact return attempt ID on a return, `⛳ Batch delivered` for a new batch. On Stop follow [Stop](#stop) and preserve the unfinished handoff

### Record review

Only a standalone PR adding assigned QA JSON files without changing shipped behavior qualifies. For a mixed stack, release content or a stricter review requirement, keep the normal loops. Never reduce required checks, signoff, independent QA or merge gates. Copying a rejected result preserves that verdict.

For eligible copies, fetch origin and run the verification recipe and the check below on the frozen PR before selecting reviewers. Repeat after the final trunk fetch immediately before merge. Apply 🧰 file-pr's intended closure check, including body and commits. Obtain a fresh, complete PR JSON object with `url`, `headRefOid`, `baseRefName` and the full `closingIssuesReferences` array. Never substitute an empty list for missing data.

Run the following block in a fresh Bash process with Git and jq from the repository root. Require exit 0. Pass the full trunk merge base and pushed head SHAs, trunk name, PR URL and PR JSON file as the first five positional arguments. Append one triple per assignment: repository-relative destination, absolute relay file and blob ID from Head Chef. Use literal arguments. The expected diff contains only new regular files with the approved bytes.

```bash
set -Eeuo pipefail
export LC_ALL=C GIT_NO_REPLACE_OBJECTS=1
base=$1 head=$2 trunk=$3 pr=$4 metadata=$5
shift 5
(($# > 0 && $# % 3 == 0)) || exit 1
remote="refs/remotes/origin/$trunk"
[[ $(git symbolic-ref refs/remotes/origin/HEAD) == "$remote" ]] || exit 1
tip=$(git rev-parse --verify --end-of-options "$remote^{commit}")
default=$(git ls-remote --symref origin HEAD)
[[ $default == "ref: refs/heads/$trunk"$'\tHEAD\n'"$tip"$'\tHEAD' ]] || exit 1
[[ $(git rev-parse --verify --end-of-options "$head^{commit}") == "$head" ]] || exit 1
fork=$(git merge-base --all "$tip" "$head")
[[ $fork == "$base" ]] || exit 1
actual=$(git -c core.quotePath=false diff-tree -r --raw --no-abbrev --no-renames --ignore-submodules=none "$base" "$head" | sort)
expected=$(
  while (($#)); do
    [[ $2 == /* && -f $2 && ! -L $2 && $1 == *.json && $1 != *$'\n'* && $1 != *$'\t'* ]] || exit 1
    blob=$(git hash-object --no-filters -- "$2") || exit 1
    [[ $blob == "$3" ]] || exit 1
    printf ':000000 100644 %s %s A\t%s\n' "${base//?/0}" "$blob" "$1"
    shift 3
  done | sort
)
[[ $actual == "$expected" ]] || exit 1
jq -es --arg pr "$pr" --arg head "$head" --arg trunk "$trunk" '
  length == 1 and (.[0] | .url == $pr and .headRefOid == $head
    and .baseRefName == $trunk and .closingIssuesReferences == [])
' "$metadata" >/dev/null
```

- On missing evidence, a mismatch, unexpected closure or command failure, send `Readiness withdrawn` for any announced freeze before holding or entering Fix. Report the blocker to Head Chef. Correct the cause and repeat the checks. A reviewer cannot waive a failure
- On success, keep Loop 1 for a high PR. For a low PR with a remaining judgment call, use one independent Loop 1 reviewer under [Loops](#loops). Otherwise a low PR needs no reviewer. Skip the council only for this verified copy
- In Detail record the inputs, results, tier and any review. Report Loop 2 as `verified record, skipped`. Reassess eligibility after any change to the handoff, PR or candidate

## Stop

1. Finish a merge command or release already running, and land the rest of a stack whose first PR landed, unless a merge fails; record the result. A merge announced with `🔀 Batch merging` whose first merge command has not run does not run. Done when no merge or release runs
2. Show 🧹. Cancel running delegates with `task_cancel`, wait for cancellation to complete; unwatch every PR with `unwatch_pull_request`. Once each cancelled delegate has stopped, clean up its worktree, any T3 branch and temp folders as [Work folders](../nachos.md#work-folders) says. Done when no delegate can still access them and no watch remains
3. Stop on a clean, pushed checkout; record your branches and heads in your Detail. Follow [cook-closing Closing](cook-closing.md#closing).
