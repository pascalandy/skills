---
name: "dsf-loop"
id: "639375"
description: "Use when the user says 'dsf loop', 'deepseek loop', or 'better call deepseek'."
kind: "dev"
configuration-is-needed: true
---

# dsf-loop

Load `review-loop` and follow it with this reviewer:

- Model: `deepseek-slow` resolved with
  `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py resolve deepseek-slow --route openrouter-hub`
  (use its `pi` field; without fleet, fall back to `openrouter-hub/ds4p1-slow`),
  at `max`
- T3: the enabled provider whose driver is `pi`, that Pi model ID, effort option
  `thinking`
- Outside T3: Pi headless, as the `headless` skill's Pi reference says, with
  `--model <pi id> --thinking max`. The recipe keeps no session, so
  each round is a fresh run with the round 1 brief and the ledger. Its tools
  cannot run git, so put the diff in the prompt file
- Name in the report: DeepSeek Flash
