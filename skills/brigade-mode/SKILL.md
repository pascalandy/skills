---
name: "brigade-mode"
description: "Use only when explicitly invoked as `brigade` or `brigade-mode`, followed by `;` and a route name, where `brigade` may be any voice-to-text spelling that sounds like it, such as `brigad` or `brigade mode`."
kind: "dev"
version: "6.0.0"
---

# Brigade mode

**Creating or archiving a route?** Follow [Brigade lifecycle](references/brigade-lifecycle.md) instead of launching a run.

## Pick the route

For Nachos require the paired Rolling Wave Planning release before routing. Follow [Backend before launch or resume](playbooks/nachos/nachos.md#backend-before-launch-or-resume) before issue access.

- Load 🧰 t3-runtime before following the route. A nachos Head Chef or Cook also loads 🧰 oem first. The route's chain replaces oem's When You Need Me for Cooks; Head Chef follows oem's When You Need Me (🧰 feel-me) under [Asking Pascal](playbooks/nachos/nachos.md#asking-pascal)
- **A delegated nachos Watchdog, ending in `watchdog`:** read only `playbooks/nachos/sop/watchdog.md` and your brief, then run its scheduled tick
- **Two parts, `$brigade ; <route>` or `$brigade-mode ; <route>`:** you are the Head Chef, the thread the user talks to. Read `playbooks/<route>/<route>.md` and run its use case on the agreed plan
- **Three parts ending in `manic-4`, such as `$brigade ; nachos ; manic-4`:** you are the thread the user talks to. Read `playbooks/<route>/<route>.md` and run its use case on the agreed plan, in fast track as the playbook defines it
- **Other three-part invocations, `$brigade-mode ; <route> ; <sop>`:** another thread of the route launched or delegated you. Only dispatch a current role. Head Chef runs planning directly. Read `playbooks/<route>/<route>.md` for your role and the shared rules, then read `playbooks/<route>/sop/<sop>.md` and follow it

No SOP is ever named `manic-4`, so the cases never overlap.

## Report times

Use the time zone the user states for clock times in messages and Details. If the user gives no time zone, use `timezone` in `fleet/references/fleet.toml` when available, or UTC otherwise. Convert timestamps from GitHub and T3 before reporting them.

## Routes

[Earlier brigades](https://github.com/pascalandy/skills/tree/main/docs/ideas/references/2026-12-09-brigade-archive) are for reference only. Run only routes listed below.

### Appetizers

| Route | Aliases | Use when |
|---|---|---|
| [`nachos`](playbooks/nachos/nachos.md) | | Deliver a wave plan in batches under one Head Chef. Cooks merge under the route's gates |
