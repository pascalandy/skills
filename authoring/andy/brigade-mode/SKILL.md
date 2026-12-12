---
name: "brigade-mode"
description: "Use only when explicitly invoked as `brigade` or `brigade-mode`, followed by `;` and a route name, where `brigade` may be any voice-to-text spelling that sounds like it, such as `brigad` or `brigade mode`."
kind: "dev"
---

# Brigade mode

**Creating or archiving a route?** Follow [Brigade lifecycle](references/brigade-lifecycle.md) instead of launching a run.

## Pick the route

- Load 🧰 t3-runtime before following the route. A nachos Head Chef, Cook or Product Owner also loads 🧰 oem first. The route's chain replaces oem's When You Need Me for Cooks and Product Owners; Head Chef follows oem's When You Need Me (🧰 feel-me) under [Asking Pascal](playbooks/nachos/nachos.md#asking-pascal)
- **A delegated nachos Watchdog, ending in `watchdog`:** read only `playbooks/nachos/sop/watchdog.md` and your brief, then run its scheduled tick
- **Two parts, `$brigade ; <route>` or `$brigade-mode ; <route>`:** you are the Head Chef, the thread the user talks to. Read `playbooks/<route>/<route>.md` and run its use case on the agreed plan
- **Three parts ending in `manic-4`, such as `$brigade ; nachos ; manic-4`:** you are the thread the user talks to. Read `playbooks/<route>/<route>.md` and run its use case on the agreed plan, in fast track as the playbook defines it
- **Other three-part invocations, `$brigade-mode ; <route> ; <sop>`:** another thread of the route launched or delegated you. Read `playbooks/<route>/<route>.md` for your role and the shared rules, then read `playbooks/<route>/sop/<sop>.md` and follow it

No SOP is ever named `manic-4`, so the cases never overlap.

## Models

A `model` in a route's `config.toml` is an alias, such as `sol`, `opus`, `terra` or `haiku`, or a Pi ID with its provider, such as `openrouter-hub/ds4p1-slow`, used as given. Read `fleet/references/active-models.toml` and resolve the alias before a selection: its `id` for the `codex` and `claudeAgent` drivers, its Pi ID on this machine for `pi`. A selection without `reasoning-level` takes the alias's `effort`; a written `reasoning-level` is a deliberate exception. Without the fleet skill, take the newest model of that family that `orchestrator_capabilities` lists, at `xhigh` for Sol and Opus or `high` for the others when the selection writes no `reasoning-level`. A version Pascal names wins over the alias. Then check the ID and the reasoning level in `orchestrator_capabilities` as the route's model selection says; a missing ID is an unavailable setting, escalated with the ID expected.

## Report times

Use the time zone the user states for clock times in messages and Details. If the user gives no time zone, use `timezone` in `fleet/references/fleet.toml` when available, or UTC otherwise. Convert timestamps from GitHub and T3 before reporting them.

## Routes

[Earlier brigades](https://github.com/pascalandy/skills/tree/main/docs/ideas/references/2026-12-09-brigade-archive) are for reference only. Run only routes listed below.

### Appetizers

| Route | Aliases | Use when |
|---|---|---|
| [`nachos`](playbooks/nachos/nachos.md) | | Deliver a wave plan in batches under one Head Chef. Cooks merge under the route's gates |
