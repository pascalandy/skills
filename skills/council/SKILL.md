---
name: "council"
id: "329873"
description: "Use only when explicitly invoked as `council`."
kind: "dev"
configuration-is-needed: true
---

# Council

Bring in delegates to help with the user's request, usually for review or
feedback. Get the seats with
`uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile council`.
Each candidate is one seat with its driver, model and effort. Without fleet,
stop and report it.

For each seat, read only the reviewer card of the loader skill for that driver
(`ag-loop` for `antigravity`, `cc-loop` for `claudeAgent`, `codex-loop` for
`codex`): T3 effort option, route outside T3 and name in the report. Use the
profile's effort, not the card's loop effort. Do not run `review-loop`.

For each seat with a saved brief, follow `review-brief` only for **Use a saved brief**.
This rule applies when the caller requests a saved brief or this conversation has one for the subject.

A member or effort the user names wins. In T3 Code, call
`orchestrator_capabilities` with `search` set to each model name, then start
all seats in parallel with `delegate_task`. Outside T3, use each card's route. If a seat
cannot run, report it instead of substituting.

Give each delegate the request and relevant context. For review or feedback,
keep their work read-only. Collect their responses and summarize the useful
findings, disagreements, and recommended next steps.

For a code review, ask each delegate for a score out of 10.
Count each full review pass as one round.
A fresh review after fixes starts a new round.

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

If you agree with their recommendations, make the changes and request a fresh
review after. Continue this process until all delegates are satisfied with the
outcome.

Do not let repeated reviews result in scope creep. It is your job to fight to
keep scope limited.
