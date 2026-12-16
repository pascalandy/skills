---
name: "codex-loop"
id: "252492"
description: "Use when the user says 'codex loop', 'sol loop', 'better call sol', or 'astra loop'."
kind: "dev"
---

# codex-loop

Load `review-loop` and follow it with this reviewer:

- Model: `astra` by default, or `sol` when the user names Sol (such as 'sol loop' or 'better call sol'). Use the shared loop effort from `review-loop`
- T3: a provider whose driver is `codex`, effort option `reasoningEffort`
- Outside T3: a native subagent running the selected model. In Claude Code, use a custom subagent only if it supports that model
- Name in the report: Sol or Astra, whichever ran
