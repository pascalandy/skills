---
name: "tool-call-delegation"
description: "Use to delegate tool calls, offload context-heavy or mechanical work to cheaper models, or execute an authorized routine PR merge."
kind: "dev"
configuration-is-needed: true
---

# Tool call delegation

Group independent calls into call batches and limit output to what you need next. Run dependent or conflicting calls in order.

As lead, make implementation decisions, edit files with the harness's file tools, manage your worktree, commits and branch changes, and verify the result yourself. Route public web research, external searches and page fetches to `$search-online`.

- **Routine PR merge** — Once authorized and merge-ready, delegate execution through the mechanical profile unless the caller specifies otherwise or the workflow reserves the merge or external writes for a role. Keep any PR watch and verify the merge commit and required deployments yourself
- **Other calls the workflow permits workers to run** — Delegate the calls requested, including small reads if the caller specifies them or asks for all calls. Otherwise use a cheaper worker when context, cost or time savings justify briefing and verification. For example, read one function directly or offload a large test log and request only failures

Only for delegated work, follow [Run a worker](references/worker.md). Verify the evidence, request missing parts by ID, cursor or range, and report unresolved gaps.

## Retries

Check state before retrying an uncertain operation. Repeat only work still necessary and safe to repeat. Retry a merge only after the prior attempt stops and the PR is still open at the approved base and head. After a merge, retry only pending deployments.
