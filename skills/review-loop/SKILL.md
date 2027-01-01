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

## Reviewer family

**The reviewer comes from another model family than the author.** The author is
the model that wrote the subject, whichever agent runs this loop. Fleet owns the
families, the available models and their order:

```bash
uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile review-loop --author <author>
```

- `<author>` is a model ID, a Fleet alias or a family such as `claude` or `gpt`.
  Repeat `--author` for several authors. If the author is unknown or the command
  fails, ask
- Take the first candidate. Try the next only when it has no access or no
  supported route or effort, and report the reason
- A reviewer, model, version or effort named by the user or assigned by a
  calling workflow wins for the rounds it covers. Never replace it silently.
  If it shares the author's family, run it and say so in the report
- Without Fleet, use the newest available model of another family at `high`

## Mode and budget

Use Standard for every subject, plans included. Only when the user explicitly
requests Deep, also follow [Deep mode](references/deep.md). Limits live in
[review.json](review.json). After editing it, validate against
[review.schema.json](review.schema.json).

- `max_rounds` is the total cap. An explicit user cap wins. Stop if
  `extended_max_rounds` is below Standard's `max_rounds`, and name the field
- A round counts only when a reviewer returns a valid verdict. Retries and
  fallbacks stay in that round
- Run one reviewer at a time per seat. Reviewers never delegate
- Keep a ledger of stable finding IDs, severity, outcome and evidence, plus
  usage if returned. Blockers and shoulds stay open until verified
- Keep a calling workflow's approval rules

**Standard** uses one model throughout and reviews the full subject in round 1.
Without a user cap, extend to `extended_max_rounds` only for security,
permissions, auth, data loss or state/concurrency while a blocker or should
stays open with evidence.

The loader skill matching the candidate's `driver` gives the T3 provider, effort
option and native route: `codex-loop` (`codex`), `cc-loop` (`claudeAgent`),
`ag-loop` (`antigravity`) or `dsf-loop` (`pi`). When the user starts from
`cc-loop`, `ag-loop` or `codex-loop`, get that model's ID and effort from
`uv run ~/.pi/agent/skills/fleet/scripts/active_models.py resolve <alias> --loop`.
`dsf-loop` supplies its own.

## 1. Subject

With a saved brief (requested by the caller, or already in this conversation
for the subject), follow `review-brief` only for **Use a saved brief**.
Otherwise state the goal and exclusions in one or two sentences.

**Code change.** Run `git status --short`. Never stash, discard or include
unrelated changes. Limit the review to the change's paths, or stop and ask if
they do not separate cleanly. After `git fetch origin`, find the base:

- PR: `gh pr view <n> --json baseRefName,headRefOid`. Check out the branch only
  if clean. Confirm `HEAD` is the PR head, or ahead only by this change. Then
  run `git merge-base HEAD origin/<baseRefName>`
- Local: `git merge-base HEAD origin/<default-branch>`. No remote: a base the
  user names, or `HEAD` for uncommitted changes only

The change runs from base to working tree, untracked files included. Use one
diff command all rounds. Run covering checks, do not send code this change
breaks, and note missing or pre-failing checks in the brief.

A code review reads the diff and never uses the app as evidence. Functional QA
belongs to `qa-loop`, whose "Contract with code review" section says when a
merge needs both verdicts.

**Anything else.** The subject is the files the user names. Write a subject
that lives only in the conversation or online to one scratch file, since the
reviewer gets no history.

## 2. Start the reviewer

**In T3**, check model and effort in `orchestrator_capabilities`, searching by
model name if needed. If T3 tools are not listed, try one direct call.
Use `delegate_task` every round (`role: "review"`, `mode: "async"`, the
reviewer's effort option), never `t3_thread_send`, `create_threads` or
`t3_thread_launch`. Save `taskId`. Give each run a fresh `clientRequestId`.
Reuse it only to recover an uncertain launch of that same run.
Record provider, model and effort only if exposed.

**Outside T3**, use the loader's native route. Keep the native ID for follow-up
unless the loader requires a fresh run.

Do not edit the subject while review runs. Do not poll or start a second
reviewer. A timeout, error or missing reply is not approval. Cancel a failed
run and verify it stopped, then retry the same brief once if the failure is
transient. If it still fails, or no allowed reviewer has a route, report the
blocker.

Round 1 brief (with a saved brief, its reference and verification instructions
replace the goal line):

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

Verify each finding empirically, then judge its severity with the brief's rules.

- **Agree** — Make the smallest fix. Prefer delete or narrow over a new lock,
  cache, helper, option or section. For code, add one focused test that fails
  without the fix, if the goal needs it
- **Disagree** — Say why, with evidence (file:line, test, output, source). Do
  not agree just to end the loop
- **Nit or out of scope** — Decline in one line and list it as follow-up. After
  APPROVE with no open blocker or should, make no code edits for nits

Update the ledger. For code, rerun checks and `git diff --shortstat <base>`. If
review grew the subject, cut first.

## 4. Next round

Finish every required review and seat first, including Deep's full reviews. Then
take the first rule that applies:

1. **Nothing open.** The ledger has no open blocker or should, and nothing
   substantive changed since the last review. Stop on the latest verdict:
   APPROVE ends the loop, and CHANGES with nits alone ends as "nits only",
   never as APPROVE. Comment, wording or formatting edits are not substantive
   when they sit outside the goal and leave behavior unchanged
2. **Stuck.** The budget ran out, or an item stays disputed after two replies
3. **Recheck.** Start a round as in step 2, limited to open blockers and
   shoulds, substantive changes and parts the approval does not cover. Send the
   round 1 instructions, the changes since the last round and the ledger
   (`fixed:` / `disagree:` / `declined:` with evidence). Ask for
   `resolved` or `still open: <reason>` per open ID. Keep a saved brief's
   reference and update the subject revision

## 5. Stop and report

**Agreed** requires all required reviews completed, APPROVE on the current
subject, no open blocker or should, and no concern of your own. An approval on
the last allowed round counts. Budget end is not approval. When stuck, show both
sides in 2-3 lines each and let the user decide.

Change only the subject's local files. Do not commit, push, or post.

Report: mode, rounds, author family, model and verified effort per round, any
fallback and its reason, what the review changed, size before/after, fixed and
declined findings with reasons, usage if exposed (else say not).
