---
name: "council"
id: "329873"
description: "Use only when explicitly invoked as `council` or `concile`."
kind: "dev"
configuration-is-needed: true
---

# Council

Bring in delegates in parallel to review or give feedback on a code change,
plan or document. Pick the mode and fetch its seats from Fleet (without fleet,
stop and report it):

- **Advice mode (default, `max_rounds = 1`)** — Get 2 seats with
  `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile council`,
  or 3 seats when the user asks for three agents with
  `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile council-3`.
  Keep the reviewed subject read-only: collect the responses, summarize useful
  findings, disagreements and recommended next steps, and stop with no
  automatic edits to the subject or follow-up rounds (still update the PR score
  table below when a PR is open).
- **Consensus mode (explicit)** — Only when the user explicitly asks for
  agreement (such as "vrai council" or "que les agents s'entendent"). Get 3
  seats with
  `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile council-consensus`.
  Default target is `8.6/10` per seat with no open `blocker` or `should` on the
  current subject, and `max_rounds = 4`. An explicit user score target or round
  cap wins.

Each candidate is one seat with its driver, model and effort. For each seat,
read only the reviewer card of the loader skill for that driver (`ag-loop` for
`antigravity`, `cc-loop` for `claudeAgent`, `codex-loop` for `codex`,
`dsf-loop` for `pi`): enabled T3 provider rule, T3 effort option, route outside
T3 and name in the report. Use the profile's effort, not the card's loop
effort. Do not run `review-loop`.

For each seat with a saved brief, follow `review-brief` only for **Use a saved brief**.
This rule applies when the caller requests a saved brief or this conversation has one for the subject.

A member or effort the user names wins. In T3 Code, call
`orchestrator_capabilities` with `search` set to each model name, match each
seat's driver to an enabled provider instance supporting the selected model and
effort, then start all selected seats in parallel with `delegate_task` using
that `providerInstanceId` (`role: "review"`, `mode: "async"`, a fresh
`clientRequestId` per seat and per round). Do not use `t3_thread_send`,
`create_threads` or `t3_thread_launch`. Freeze the subject while seats run.
Cancel a failed seat and verify it stopped before replacing it. Outside T3, use
each card's route. If a seat cannot run, report it instead of substituting.

Give each delegate the request and relevant context; keep their work read-only.
Ask each delegate for a score out of 10. Count each parallel review pass as one
round.

In **Consensus mode**, apply these rules to any subject (code, plan or
document):

- Ask each delegate for a score out of 10, `VERDICT: APPROVE` or `CHANGES`, and
  findings classified as `blocker`, `should` or `nit` (as `review-loop` defines
  them).
- Verify each finding empirically and keep a finding ledger with stable IDs.
  Between rounds, make the smallest justified fixes within scope. Once
  agreement is reached, make no edits for `nit`s alone.
- Agreement requires every seat to return `VERDICT: APPROVE` and a numeric
  score `>= 8.6/10` (or the user's target) with no open `blocker` or `should`
  on the current revision. A missing score (`no score`) never satisfies
  agreement. If a seat returns `CHANGES` with nits alone and no open `blocker`
  or `should`, stop and report nits-only `CHANGES` without claiming agreement.
- For round 2+, rerun all selected seats in parallel as targeted rechecks on
  the delta and open findings after any substantive edit so every score covers
  the same revision. After a rebuttal or clarification with no substantive
  edit, rerun only seats that have not yet met agreement (missing or
  below-target score, open `blocker`/`should`, or non-`APPROVE` verdict).
- Stop as blocked if `max_rounds` runs out or a finding stays disputed after
  two replies, and show both sides for the user to decide. Exhausting the
  budget or hitting a dispute is never agreement.

If the work ends in a pull request, put the results in the PR description.
Put this section before the model and harness line at the end:

```markdown
## Council review

Rounds: 2

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| Neon | 7/10 | 9/10 |
| Opus | 7/10 | 9/10 |
| Astra | 8/10 | 10/10 |
```

If a delegate gives no score, write `no score`. Do not invent one.
If the PR is open, edit the description. Do not post a comment for this.
If there is no PR, put the same results in the final reply only.

Do not let repeated reviews result in scope creep. It is your job to fight to
keep scope limited.
