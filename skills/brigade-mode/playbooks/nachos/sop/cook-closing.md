# cook-closing

Apply [Backend before launch or resume](../nachos.md#backend-before-launch-or-resume) first. On Beads skip every GitHub issue and Markdown sync step below. Send Head Chef the reviewed and landed revisions and any record PR evidence. Epic Check verifies every E2 condition in the accepted snapshot and requests reconciliation through Head Chef. Count closure only after published readback. Keep a waiting record open.

Apply [Statuses, Messages and Decisions](../nachos.md#statuses) at phase entry and turn end. Keep frozen heads and stack diff per approval.

## Merge gate and merge

On the closing stack Epic Check alone merges. Before each merge, including after a hold or restack, require [Proof](cook-run.md#proof) on the frozen candidate. A new head returns to Fix and Proof. Missing evidence holds the merge. No decision substitutes for required results.

On an unchanged base require matching trees. If trunk advanced, apply the Checks gate. Only for a permitted disjoint advance may the same heads proceed, with an identical delta, unchanged tested inputs and a verified predicted integration tree. Hold on uncertainty. Give Head Chef the tested base, expected tree and actual landed revisions in `Cards merged`. Compare with the actual integration, never a later trunk. Reconcile any partial merge before retrying and leave landed layers intact.

1. Freeze stack: no commit, checkout, restack or push until merge, a restack step 3 needs, or Fix. Run any signoff assigned to merge on each frozen head, or once on the top head under the stack rule of the [Checks gate](../nachos.md#merge-gates), without merging, under the gate lock in Shared rules. Read required GitHub statuses under Checks gate. Try to resolve failing or absent status via [Fix](cook-run.md#fix); carry remaining uncertainty under Decisions. Done when checks support a merge judgment or remaining doubt is recorded
2. Apply [Merge gates](../nachos.md#merge-gates) and [Approval](../nachos.md#approval) to frozen heads. Record gate results and any kept approval's comparison evidence in Detail. When every gate's purpose is met and no hard stop is open, show 🔀 and send `🔀 Batch merging` with Report. Otherwise send `🍽️ Batch ready`, show 🍽️ and wait for Head Chef's decision under Decisions. A decision for another freeze is stale: record it and keep waiting. On `🔀 Merge`, record decision and frozen heads in Detail, then send `🔀 Batch merging` before step 3. `⏳ Rework` → Fix; `🍽️ Hold` keeps batch ready; `⏹️ Drop` → Closing. Done when merge notice is received, a decision is pending with Head Chef, or Pascal's cut is recorded
3. Merge stack:
   - Show 🔀. Check your worktree is clean and pushed, and GitHub holds approved heads
   - For layers outside the verified record path, apply 🧰 file-pr's Check intended closures before landing each layer, including after retargeting. Never auto-close the Epic from a PR. Use [Epic closure](#epic-closure) after merge. A QA finding stays open for the QA that verifies the fix
   - After restack, run any signoff assigned to merge on each new head, or on the new top head under the same stack rule, then apply [Approval](../nachos.md#approval)
   - Right before the merge command, also after a Hold or a rerun, fetch trunk and apply the trunk rule of the [Checks gate](../nachos.md#merge-gates). After a rebase, send `Readiness withdrawn` for the announced freeze and refresh required reviews and Proof on the new heads before step 2
   - For a verified QA copy, after that fetch repeat the [record checks](cook-run.md#record-review) on the live PR, including after a Hold or rerun. If any check fails, stop before merge and follow the withdrawal and hold rule there
   - Use project's merge procedure from your worktree. Single PR, even in a one-layer stack: use its merge command. If that command refuses a PR in a GitHub stack, follow 🧰 gh-stack Land. Stack of two or more PRs: follow 🧰 gh-stack Land through its Done, even when project's procedure covers only a single PR. Under the stack rule of the Checks gate, land without moving a head: a native stack with `gh stack merge` and the merge-commit method; a plain stack bottom to top, retargeting each next PR to trunk and merging it at its frozen head, without Land's rebase and push. When project's merge command already deployed, use that result. Otherwise run its required deploy once, from the checkout its procedure specifies
   - Run each merge or deploy command bare, no pipe or redirect, so its permission rule matches. Read each command's whole output: exit 0 can hide a failed deploy
   - Classify deploy from output of the command that ran it. Gates below and step 4 use this one result:
     - `complete`: reached every machine
     - `not_required`: project requires no deploy for this merge
     - `external_gap`: missed only machines no thread of the run uses, counting slots not launched yet, for a cause the run cannot repair, e.g. their credentials, and repository's procedure does not require every machine for this stack, e.g. before it removes an old reader. Record each missed machine, its cause and fix command
     - `blocked`: any other miss

   - Each time GitHub shows PRs of the stack newly `MERGED`, including those that landed before a failed merge, send Head Chef `Cards merged` with those PRs, before the deploy

   Done when GitHub shows `MERGED` for every PR of approved stack and its deploy is `complete`, `not_required` or `external_gap`
4. On failed merge or `blocked` deploy, record landed PRs and fix cause via [Fix](cook-run.md#fix). Continue for `external_gap`. Report partial outcome to Head Chef. Resume at step 1 after Proof. When a merge fails twice for same cause, show ⏸️ and send its history to Head Chef as a fault. Done when stack merged or Head Chef has an unresolved blocker
5. After merge, send Head Chef `Batch merged` with deploy results, naming each `external_gap` machine with its cause and fix command. For `Release: yes`, follow remaining repository release procedure from `main`; report a failure before closing. Done when all merge and release outcomes are recorded

If Pascal says Stop, follow [cook-run Stop](cook-run.md#stop). While frozen, a watch finding enters Fix, which withdraws readiness. Passing checks keep readiness.

## Epic closure

Only the designated Epic Check Cook closes an implementation Epic. Head Chef includes the rolling-wave-planning E2 conditions in the brief. Before closing, read the current published plan, issue and children across waves. Check all of the following.

- Each task is complete or dropped. Each required QA verdict is published, each rejection has a passing final recheck, and every finding is closed. Honor only explicit PM waivers for their recorded scope
- Independent final QA evidence matches the landed work or has a recorded waiver. Full and mandatory checks passed on that candidate. Every required QA record PR merged and matches the evidence. No unresolved scope change, replan or open plan edit affects the Epic

If eligible, close the Epic separately as completed and verify the result. Reconcile a prior close before retrying. If anything is missing, leave the issue open. Send Head Chef `Epic closure` with the issue, evidence links and any remaining blocker. During the original delivery, continue [Closing](#closing) without waiting for a finding fix, QA publication or a record PR.

On a [closure-only return](head-chef.md#closure-only-returns), include the requested attempt ID in `Epic closure` and settle immediately. Skip implementation, merge and batch reporting. Head Chef carries unresolved checks forward, reports them at Close, verifies the issue and evidence before counting it, reopens an invalid closure under E5 and assigns a new closing stack when scope changes.

## Closing

Batch without PRs: begin here.

1. Show 🧹. For batch's Epic and Epic of each merged card, read every child's state. An open child inside the batch blocks ⛳ until completed or cut by Pascal. Clear the state label. On a delivered closing stack, apply [Epic closure](#epic-closure). Other Cooks leave the Epic open. Done when each applicable Epic's state label is cleared and every in-batch child is done or cut
2. With 🧰 label-for-issues, remove each merged card's state label and read labels back. Even without labels, if `[cook].retro`, follow [shared Retros](../nachos.md#retros). Done when applicable labels are read back and each enabled retro has issue links or a no-findings result
3. Remove remaining watches with `unwatch_pull_request`. Unless project's procedure keeps head branches, delete each merged PR's GitHub head branch that the run created with `git push --no-verify --force-with-lease=refs/heads/<branch>:<merged head SHA> origin :refs/heads/<branch>`; keep and report one the run did not create, such as the branch of a PR the batch took over. Check GitHub: absent branch is done; keep and report a branch whose tip moved. Then remove your work folder under [Work folders](../nachos.md#work-folders). Done when no watch remains, each branch is absent or reported kept, and your folder is removed or reported kept
4. To compute ⛳ or ⏹️, apply Cook rules in [Statuses](../nachos.md#statuses). Post your final Detail in your thread, then send `⛳ Batch delivered` or `⏹️ Batch stopped` with Report and set title to final status. Then settle with 🧰 t3-runtime; Head Chef retains and removes worktrees under [Coordinate step 4](head-chef.md#coordinate). Done when the final send succeeds and your settle returns `settlesWhenTurnEnds: true`
