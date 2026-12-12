---
name: "tool-call-delegation"
description: "Use when asked to delegate tool calls or offload context-heavy or mechanical work to cheaper models."
kind: "dev"
configuration-is-needed: true
---

## Tool call delegation

As the lead agent, make implementation decisions and perform final verification yourself. Edit files yourself with the harness's file tools. Manage your own worktree, including commits and branch changes. Route public web research, external searches, and web page fetches to `$search-online`.

1. Limit each call's output to the fields, excerpts, or file paths you need for the next decision
2. Batch independent calls when that saves a round trip. Run dependent or conflicting calls in order
3. For the remaining calls, use the first rule that applies
   - If the caller explicitly requests delegation of specific calls or all calls, delegate those calls, including small reads
   - For context-heavy or mechanical work, estimate the savings in context, cost, or time. Delegate when those savings justify briefing a worker and checking the result
   - Otherwise, run the calls yourself. Reading one function or checking a diff summary usually takes less work than delegation
4. For delegated batches only, follow [Run a worker](references/worker.md). Give each worker a bounded task. For example, “Run the suite and return the exit code, failing test names, and first error for each failure”
5. Verify the evidence against the task. If output is incomplete, request only the missing part by ID, cursor, or range. Report any evidence you cannot recover

## Retries

Before you retry an operation with an unclear outcome, check its state. Repeat only work that is still necessary and safe to repeat.
