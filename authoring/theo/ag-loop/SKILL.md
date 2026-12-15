---
name: "ag-loop"
id: "805821"
description: "Use when the user says 'ag loop', 'antigravity loop', 'neon loop', or 'better call neon'."
kind: "dev"
---

# ag-loop

Load `review-loop` and follow it with this reviewer:

- Model: `neon` with the shared loop effort from `review-loop`
- T3: the enabled provider whose driver is `antigravity`, effort option
  `thought_level`
- Outside T3: the Antigravity CLI, `agy -p --model <id> --effort <effort>`.
  Confirm the ID with `agy models` on first use; it needs a signed-in `agy`.
  Each round is a fresh run with the round 1 brief and the ledger
- Route: Antigravity calls Google directly, never the CLIProxy hub
- Name in the report: Neon
