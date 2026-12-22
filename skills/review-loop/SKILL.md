---
name: "review-loop"
id: "661700"
description: "Use when the user says 'review loop', 'deep review', or 'review-loop deep', or when codex-loop, cc-loop, ag-loop, or dsf-loop hands over its reviewer."
kind: "dev"
role: "helper"
---

# review-loop

Review the subject the user names (a code change, plan, file or text).
Verify findings and make the smallest justified fixes within scope.

## Routing and budget

Read [review.json](review.json). Use `standard` for every subject, including
plans, unless the user explicitly requests Deep. Keep a calling workflow's
assigned reviewers and approval rules, including brigade council seats.
Run one reviewer at a time per seat. Reviewers never delegate.
Keep a ledger of finding IDs, severity, outcome and usage if returned.
For each Deep finding, record the focus that raised it and any fix or
rebuttal with its evidence. Keep blockers and shoulds open until verified.

Count a round only when a reviewer returns a valid verdict. Retries and
fallbacks stay in that round. Use the mode's `max_rounds` as the total cap.
An explicit user cap wins. If it cannot fit all required Deep reviews,
stop and report the conflict before launching. A user-specified model,
version or effort wins for the rounds it covers. Never silently replace
a pinned model.

When changing the routing, validate it against [review.schema.json](review.schema.json).
Before starting, check that the Standard extension covers its default cap
and the Deep cap covers every entry in `full_reviews`. Stop on invalid
configuration and identify the field.

### Standard

Use one model throughout. Review the full subject in round 1. Without a user
cap, extend to `extended_max_rounds` only for security, permissions, auth, data loss
or state/concurrency while a blocker or should stays open with evidence.

A loader skill gives the reviewer, T3 driver, effort option and native route.
For `cc-loop`, `ag-loop` and `codex-loop`, use the ID and effort from
`uv run ~/.pi/agent/skills/fleet/scripts/active_models.py resolve <alias> --loop`.
Without fleet, use the newest version of the selected model at `high`.
Other loaders supply their own effort.
Without an assigned reviewer or loader, take the other family than the author of
the subject: `codex-loop` for an author on Claude or Gemini, `ag-loop` for an
author on GPT. Other author, or unknown: ask.

### Deep

Walk `full_reviews` in order. Each entry gets a fresh reviewer of the
entire current subject, even after APPROVE or nits alone. Answer findings
before moving on. Only after the last entry can the loop approve or switch
to targeted rechecks. For `recheck: last_reviewer_model`, start each recheck
with a fresh agent using the model and effort of the final full review.

Before the first Deep round, resolve every entry's `profile` with
`uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-bundle <profile...>`
(or `delegation-profile <profile>` per entry).
Use each candidate's resolved `driver`, `model` and `effort`. Read the matching loader only for
its enabled T3 provider rule, effort option and native route (Codex via `codex-loop`,
Antigravity via `ag-loop`, Claude via `cc-loop`, Pi via `dsf-loop`). Report an unknown or invalid profile
as a configuration error. If Fleet is missing, stop and report it.

For each full review, start with that entry's first candidate. A fallback
applies only to that entry. Try its next candidate only for confirmed lack
of access, an unsupported route or an unsupported effort. Record the reason.
If none can run, stop as blocked.

## 1. Subject

For reviews with a saved brief, follow `review-brief` only for **Use a saved brief**.
This rule applies when the caller requests a saved brief or this conversation has one for the subject.
Otherwise, state the goal and exclusions in one or two sentences.

**Code change.** Run `git status --short`. Do not stash, discard, or include
unrelated changes. Limit review to the change paths if they separate cleanly.
Otherwise stop and ask. Find the base after `git fetch origin`:

- PR: `gh pr view <n> --json baseRefName,headRefOid`. Check out the branch
  only if clean. Confirm `HEAD` is the PR head, or ahead only by this
  change. Base: `git merge-base HEAD origin/<baseRefName>`.
- Local: `git merge-base HEAD origin/<default-branch>`. No remote: a base
  the user names, or `HEAD` for uncommitted changes only.

The change is base to working tree in those paths, with untracked files.
Use one diff command all rounds. Run covering checks. Do not send code this
change breaks. Note missing or pre-failing checks in the brief.

A code review reads the diff and never uses the app as its evidence. Whether
a user can do the task is functional QA, which the `qa-loop` skill owns. Its
"Contract with code review" section says what each review covers, and when a
merge needs both verdicts on the same commit.

**Anything else.** The subject is the files the user names. When it lives
only in the conversation or online, write it to one file in your scratch
directory; the reviewer reads that file, since it gets no history.

## 2. Start the reviewer

In T3, check model and effort support in `orchestrator_capabilities`.
Search by model name when the short list omits it. Pass the effort through
the reviewer's effort option. Record provider, model and effort only if
exposed. Use `delegate_task` every round (`role: "review"`, `mode: "async"`).
Save `taskId`. Give each new run a fresh `clientRequestId`, even within
a round. Reuse it only to recover an uncertain launch of that same run.
`childThreadId` is storage, not the next target.
Do not use `t3_thread_send`, `create_threads`, or `t3_thread_launch` for review.

If T3 tools are not listed, try one direct capability call. Outside T3,
use the reviewer's native route. In Deep, start a new native session every
round, including rechecks. In Standard, save the native ID for follow-up
unless the loader requires a fresh run. If the route is unavailable, follow
the Deep candidate rule or report the blocker in Standard.

Do not edit the subject while review runs. Wait for the notice. Do not
poll or start a second reviewer. Timeout, error, or no reply is not
approval. Before replacing a failed run, cancel it if still active and
verify it stopped. Retry the same brief once on a transient failure.
If it still fails, report the blocker.

Withhold prior verdicts and findings from each independent full review.
For each Deep full review, add the entry's `focus` to the round 1 instructions.
Ask it to assess risks in scope for the focus even when rare.
Reconcile its findings with the ledger yourself, keeping stable IDs for
duplicates and checking unresolved items against the current subject.
Silence on an earlier finding does not resolve it.

For a saved brief, replace the goal and scope line below with the reference and verification instructions.
Keep the subject block and round instructions separate.
Keep rechecks targeted as in step 4.

Round 1 brief (T3 children get no history):

```
Review only. Do not edit, commit, push, comment, or start subagents.
Goal: <goal> Out of scope: <scope>
<subject block>
Hold to the smallest change. Flag anything the goal does not need. Other
paths, rare cases, small perf, extra compat: nits unless the focus covers them.
Reply:
VERDICT: APPROVE or CHANGES
S1 [blocker|should|nit] <location> <claim>. Fix: <suggestion> (stable ids)
```

Code subject block:

```
Repo: <abs path> Base: <sha> Checks: <results>
See: git diff <base> [-- <paths>]; git status --short (read untracked).
Read surrounding code. Find bugs, broken callers, mismatch with the goal.
Skip style unless it hides a bug. Do not run the app as evidence.
blocker = intended case wrong. should = real bug callers will hit, in goal. nit = rest.
```

Other subject block:

```
Read: <abs paths>. Context you may read: <abs paths or repo>.
Find wrong facts, false assumptions, gaps, contradictions with the context,
mismatch with the goal. Judge what the subject says; judge its wording only
when wording is the goal.
blocker = the subject misses its goal. should = a real gap that will bite. nit = rest.
```

## 3. Answer findings

Empirically verify each finding yourself. Then judge its severity.
Treat another path, rare case or small cost as a nit unless the assigned
Deep focus covers it.

- Agree: smallest fix. Prefer delete or narrow over new lock, cache,
  helper, option, or section. Fix the case that happened. For code, add one
  focused test that fails without the fix, if the goal needs it.
- Disagree: say why, with evidence (file:line, test, output, source).
- Out of scope or nit: decline in one line. List as follow-up.
- On `VERDICT: APPROVE` with no open `blocker` or `should`: make no code edits for `nit`s; record them in the ledger.

Update the ledger. For code, re-run checks and `git diff --shortstat <base>`.
If review grew the subject, cut first. Do not agree just to end the loop.

## 4. Next round

First, if a mandatory Deep entry remains, run its independent full review
from step 2. Apply the following rules only after all full reviews.

1. Apply this shortcut only if the entire ledger has no open blocker or
   should and nothing substantive changed since the last review. Comment,
   wording or formatting edits are cosmetic only when outside the goal
   and behavior is unchanged. Use only the latest round's verdict.
   - On APPROVE with no open blocker or should once all required reviews and seats have completed, stop immediately without starting an extra round for nits (APPROVE still covers cosmetic edits). Check step 5 for agreement.
   - For CHANGES with nits alone, stop and report nits only, whether
     declined, fixed cosmetically or both. Do not claim APPROVE.
2. Stop for approval, persistent dispute or exhausted budget as in step 5.
   Otherwise recheck only open blockers or shoulds, substantive changes
   and parts the approval does not cover.
3. Start the recheck as in step 2. For a saved brief, keep the reference and update the subject revision.
   Send the round 1 instructions, changes since
   the last round and the ledger (`fixed:` / `disagree:` / `declined:` with
   evidence). Include each open finding's original focus if any, and the
   changes addressing it even from earlier rounds. Ask the reviewer to
   apply that focus, check only open IDs and relevant changes, and mark
   each open ID `resolved` or `still open: <reason>`.

## 5. Stop and report

Agreed: all required reviews completed, APPROVE on the current subject,
no blocker or should open and no concern of your own. Count an approval
on the last allowed round. Stop as stuck if the budget runs out before
resolution or an item remains disputed after two replies. In Deep, count
only rebuttals a rechecker read and explicitly rejected for that ID.
Independent full reviews cannot count toward this limit. Show both sides
in 2-3 lines each. The user decides. Budget end is not approval.

Change only the subject's local files. Do not commit, push, or post.

Report: mode, rounds, model and verified effort per round, any fallback
and its reason, what the review changed, size before/after, fixed and
declined findings with reasons, usage if exposed (else say not).
