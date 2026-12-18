---
name: "tool-call-delegation"
id: "882710"
description: "Use to delegate tool calls, offload context-heavy or mechanical work to cheaper models, or execute an authorized routine PR merge."
kind: "dev"
configuration-is-needed: true
---

# Tool call delegation

Group independent calls that the workflow permits. Limit output to what you need next. Run dependent or conflicting calls in order and respect caller overrides.

As lead, make implementation decisions, edit files with the harness's file tools, manage your worktree, commits and branch changes, and verify the result yourself. Route public web research, external searches and page fetches to `$search-online`.

## Choose the tier

If the caller explicitly specifies which calls to delegate (including small reads or all calls), follow that instruction. Otherwise evaluate the tiers below from top to bottom and apply the first matching rule.

1. **Tier 1 — Direct local (0 workers)** — Handle directly without running delegation setup or starting a worker when any condition holds (or when conditions combine in one bounded task):
   - You are reading files you will edit directly or must hold verbatim for an immediate implementation decision (skip delegation whenever briefing plus re-reading to edit would erase the savings)
   - The files to read total `<= 250` lines combined (regardless of file count, even for semantic synthesis or diagnosis)
   - A deterministic local command (`rg -n`, `awk`, `uv run`, `git`) reduces a scan or log triage to `<= 80` clean lines, and any follow-up source inspection totals `<= 250` lines
2. **Tier 3 — Judgment call batch (`tool-call-delegation-judgment`)** — Applies next when Tier 1 does not match and the work requires semantic reading, synthesis or multi-module root-cause diagnosis across `> 250` lines of source or documentation. Send the entire semantic phase in one judgment call batch; do not split a semantic task across multiple workers or route a semantic slice to the mechanical profile
3. **Tier 2 — Mechanical call batch (`tool-call-delegation`)** — Applies otherwise: multi-step mechanical scans or inventories (`> 80` filtered or `> 150` raw lines), noisy test or build executions with fixed extraction rules, or an authorized routine PR merge (unless the caller specifies otherwise or the workflow reserves the merge or external writes for a role). Group independent operations of a phase into one call batch per distinct result

## Cold-start setup

Run setup only when Tier 2 or Tier 3 applies; skip it for Tier 1. Handle setup and worker communication yourself, and reuse verified setup across all later call batches in the same thread (0 extra setup turns). Honor explicit caller model, effort, driver and provider choices. When the request already names a scope that clearly exceeds Tier 1, proceed directly to Turn 1 without pre-probing each file.

- **Turn 1 (parallel)** — In T3, load `$t3-runtime` (if not already loaded), discover deferred delegation tools if your harness requires it, and run one command: `uv --version && uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-bundle` ([install uv](https://docs.astral.sh/uv/getting-started/installation/)). Fall back to `delegation-profile <profile>` if `delegation-bundle` is unavailable; use `resolve <alias>` only for an explicit alias. Report lookup failures before launching
- **Turn 2 (after resolver output)** — In T3, call `orchestrator_capabilities` once per thread before the first `delegate_task`. Pass `search` set to the common model-family prefix of the resolved first candidates when it covers the needed profiles; omit `search` only when the needed profiles span disjoint model families. Never re-call `orchestrator_capabilities` for an automatic fallback not triggered by an error; re-call only after an error (such as a failed launch or unavailable provider) or a user-named provider change
- **Turn 3 (launch)** — In T3, launch `delegate_task` with `mode: "async"` by default so multi-file call batches never hit wait timeouts. Include the full brief and operations at launch, assign each attempt a unique ID (`clientRequestId`), request its acknowledgement and record the worker handle. **After launching an async call batch, if no independent lead work remains, end your turn immediately so completion wakes you; never run the delegated reads or commands yourself while waiting.** Outside T3, run the resolver command above and verify worker settings before sending operations (see [Run a worker](references/worker.md))

## Brief and verify

Include only the context needed for this call batch. Give each operation an ID, exact tool or command (with machine and absolute working directory), mark parallel calls and order the rest, and specify derivation rules and required independently verifiable evidence: exact command and exit code, `path:line` anchors, verbatim excerpts or counts (or an authorized artifact path if long), explicit `NOT_FOUND`, `TRUNCATED` or `UNVERIFIED` flags, and concise prose (`<= 500` words without truncating required rows or items).

Include these worker rules in the brief:

- Run the calls yourself, concurrently where marked. Leave project edits and worktree management to the lead (only an assigned merge procedure may change the worktree)
- Follow commands to completion. When redirection is permitted on a long command, capture both streams and status (`<command> >file 2>&1; echo "exit=$?" >>file`) and read the file
- Return each ID, exit code or status, and requested verbatim evidence. Flag missing, truncated or unverified output
- Use only assigned choices and triggered fallbacks. Continue independent work, send no messages to other threads or agents, and report blockers only to the lead in your final reply

Before trusting a result, check returned `providerInstanceId`, driver (from capabilities), exact `model` and effort against harness metadata. For read-only synthesis already backed by verbatim `path:line` excerpts, spot-check in **at most one** combined command or parallel read batch rather than re-reading each file across multiple turns. For consequential claims (such as a root cause before editing, an external or destructive action, or a routine merge/deployment outcome), critical `NOT_FOUND` flags, and anomalies (`TRUNCATED`, omission, or any contradiction surfaced by a spot-check), run targeted verification until the claim is confirmed or resolved. Avoid full `t3_thread_read` dumps and whole-file rereads. Request missing parts by ID, cursor or range, and report unresolved gaps.

## Exceptions, merges and escalation

Read [Run a worker](references/worker.md) only when you need:

- An authorized routine PR merge procedure
- Ordered candidate fallback when a provider or model is unavailable
- Recovery from a settings mismatch, refusal, timeout or uncertain launch
- Worker reuse for follow-ups that depend on local worker state
- Escalation of a worker reasoning error (`tool-call-delegation-escalation`)

## Retries

Check state before retrying an uncertain operation. Repeat only work still necessary and safe to repeat. Retry a merge only after the prior attempt stops and the PR is still open at the approved base and head. After a merge, retry only pending deployments.
