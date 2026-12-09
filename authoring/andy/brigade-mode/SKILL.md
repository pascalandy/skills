---
name: "brigade-mode"
description: "Use only when explicitly invoked as `brigade` or `brigade-mode`, followed by `;` and a route name, where `brigade` may be any voice-to-text spelling that sounds like it, such as `brigad` or `brigade mode`."
kind: "dev"
---

# Brigade mode

## Pick the route

- For any role except a barrage, load 🧰 t3-runtime before following the route. A carpaccio, dolma or escargot Head Chef, Chef or Cook, or a falafel, gravlax, halloumi, involtini, minestrone or nachos Head Chef or Cook, or a minestrone or nachos Product Owner, also loads 🧰 oem first; the route's chain and Asking Pascal replace oem's When You Need Me
- **A delegated carpaccio, dolma or escargot barrage, ending in `manic-1`, `manic-2`, `manic-3` or `manic-5`:** read only `playbooks/<route>/sop/<sop>.md` and your brief, then review under that contract
- **A delegated carpaccio, dolma, escargot, falafel, gravlax, halloumi, minestrone or nachos Watchdog, ending in `watchdog`:** read only `playbooks/<route>/sop/watchdog.md` and your brief, then run its scheduled tick
- **Two parts, `$brigade ; <route>` or `$brigade-mode ; <route>`:** you are the thread the user talks to: the Chef in arancini, the Head Chef in bisque, carpaccio, dolma, escargot, falafel, gravlax, halloumi, involtini, minestrone and nachos. Read `playbooks/<route>/<route>.md` and run its use case on the agreed plan
- **Three parts ending in `manic-4`, such as `$brigade ; arancini ; manic-4`:** you are the thread the user talks to. Read `playbooks/<route>/<route>.md` and run its use case on the agreed plan, in fast track as the playbook defines it
- **Other three-part invocations, `$brigade-mode ; <route> ; <sop>`:** another thread of the route launched or delegated you. Read `playbooks/<route>/<route>.md` for your role and the shared rules, then read `playbooks/<route>/sop/<sop>.md` and follow it

No SOP is ever named `manic-4`, so the cases never overlap.

## Models

A `model` in a route's `config.toml` is an alias, such as `sol`, `opus`, `terra` or `haiku`, or a Pi ID with its provider, such as `openrouter-hub/ds4p1-slow`, used as given. Read `fleet/references/active-models.toml` and resolve the alias before a selection: its `id` for the `codex` and `claudeAgent` drivers, its Pi ID on this machine for `pi`. A selection without `reasoning-level` takes the alias's `effort`; a written `reasoning-level` is a deliberate exception. Without the fleet skill, take the newest model of that family that `orchestrator_capabilities` lists, at `xhigh` for Sol and Opus or `high` for the others when the selection writes no `reasoning-level`. A version Pascal names wins over the alias. Then check the ID and the reasoning level in `orchestrator_capabilities` as the route's model selection says; a missing ID is an unavailable setting, escalated with the ID expected.

## Report times

Use the time zone the user states for clock times in messages and Details. If the user gives no time zone, use `timezone` in `fleet/references/fleet.toml` when available, or UTC otherwise. Convert timestamps from GitHub and T3 before reporting them.

## Routes

The newest route of a use case is the live one. An older route stays as written: put every change in the live route, and change a shared file, such as this one or `references/`, only in ways that leave the older routes' behavior as it is. An older route keeps its own merge rule; gravlax and halloumi set their own delivery mode, full-send by default; oem's full-stop default governs work outside a route.

### Appetizers

| Route | Aliases | Use when |
|---|---|---|
| [`arancini`](playbooks/arancini/arancini.md) | | The approved CU1: rounds in one Chef, with one Cook per card, then the barrages in order, then closing |
| [`bisque`](playbooks/bisque/bisque.md) | | The approved CU1, second version: a Head Chef splits the plan into batches, one Chef per batch runs a Cook and delegates the barrages, and the Head Chef green-lights each merge |
| [`carpaccio`](playbooks/carpaccio/carpaccio.md) | | CU1: a Head Chef aligns batches, Cooks own implementation, docs and delegated reviews, and each Chef validates, merges and closes its batch |
| [`dolma`](playbooks/dolma/dolma.md) | | CU1, fourth version: a Head Chef aligns batches, one Cook per batch implements every card in one stack and runs each review pair on it, and each Chef validates, merges and closes its batch |
| [`escargot`](playbooks/escargot/escargot.md) | | CU1, fifth version: dolma with fewer review passes, checks rerun once per set of fixes, Watchdogs narrowed to failures and stalled Cooks, and advance authorizations at Align |
| [`falafel`](playbooks/falafel/falafel.md) | | CU1, sixth version: escargot without the Chef; each Cook runs Pascal's solo recipe with loop 1 per PR and loop 2 per stack |
| [`gravlax`](playbooks/gravlax/gravlax.md) | | CU1, seventh version: falafel with merge gates stated by purpose; under full-send, the default, the Cook merges alone, under full-stop it stops at ready PRs; the Head Chef settles a doubt, and only a hard stop reaches Pascal |
| [`halloumi`](playbooks/halloumi/halloumi.md) | | CU1, eighth version: gravlax with a lot map at Align, parallel Cooks in one repository when their cards share no blocker and no file, one full gate at a time per machine, check passes that survive an unrelated trunk move, and QA items whose findings go back to their Cook without stopping the run |
| [`involtini`](playbooks/involtini/involtini.md) | | CU1, ninth version: halloumi with loop 1 only on a high-risk PR, one check pass on a stack's top head, the critical path length at Align, and QA items that start once their cards merge |
| [`minestrone`](playbooks/minestrone/minestrone.md) | | CU1, tenth version: involtini with a Product Owner that writes each wave's tasks and lists what waits on Pascal, tool-call delegation for every named role, and loop 2 as an epic council of two seats |
| [`nachos`](playbooks/nachos/nachos.md) | | CU1, eleventh and live version: minestrone under a new name, the route where its run postmortems get fixed |

To replay a run's Epics, Cooks and four steps, run `uv run scripts/replay/replay.py --help` from this skill's folder; requires `uv` and authenticated `gh`. Beside it, `live.py` serves the same page live from T3, `record.py` records a run for the tests, and `oracles.py` checks those recordings; each explains itself with `--help`. falafel, gravlax, halloumi, involtini, minestrone and nachos runs do not replay yet: https://github.com/pascalandy/skills/issues/1172
