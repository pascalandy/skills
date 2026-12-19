---
name: "t3-runtime"
id: "540381"
description: "Use inside T3 Code before the first repository edit in a top-level thread, or before delegating, launching, naming, grouping, messaging or checking a thread, linking or watching a PR, scheduling, settling, or reading thread history."
kind: "general"
role: "helper"
---

# T3 runtime

Follow the current T3 orchestration rules and tool contracts. From a shell outside a thread, use `t3cli`.

## Pick the mechanism

Use these mechanisms only for work and models the user authorizes directly or through an explicitly requested workflow.

- **Subagent** — Use the harness's native tool when T3 requires it
- **Delegate** — Use `delegate_task` for child work that needs another provider, requested settings or a separate checkout. For a requested Pi delegation, read [Delegate through Pi](references/pi.md) before choosing the model
- **Thread** — Launch a sidebar conversation only at the user’s request. If the requested workflow explicitly calls for named threads, follow its launch instructions within T3’s rules. A request to delegate stays child work

A delegate shares the checkout by default. Find delegates in the parent’s Lineage panel. For a separate checkout, set `isolation: "worktree"`. It starts from the parent's last local commit and excludes uncommitted edits. Let T3 prepare it. Keep PR watches with a top-level thread.

## Load only what the step needs

- Before the first repository edit in a top-level thread, follow [Primary repository](references/primary-repository.md). Skip this for read-only work
- For coordinated sidebar work, before launching a worker thread, awaiting its report or settling, read [Thread lifecycle](references/lifecycle.md)
- Before naming or grouping threads, read [Sidebar](references/sidebar.md). For a custom group name or to include early delegates, do this before starting any worker
- To send a message, check a thread or recover a failed run, read [Messages and run status](references/messages.md)
- Before linking or watching a PR, read [Pull requests](references/pull-requests.md)
- Before scheduling work, pausing it or transferring ownership, read [Schedules](references/schedules.md)
- To search past messages, audit threads or inventory worktrees, read [History](references/history.md)
