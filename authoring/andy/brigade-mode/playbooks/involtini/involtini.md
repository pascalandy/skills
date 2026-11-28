---
description: "halloumi with four changes: loop 1 only on a high-risk PR, one check pass on a stack's top head, the critical path length at Align, and QA items that start once their cards merge."
---

# CU1. involtini

Follow `playbooks/halloumi/halloumi.md`, its `sop/` files and its `config.toml`, with the four changes below. Read this file before each halloumi file. Launch Cooks with `involtini` where halloumi writes `halloumi`; launch the Watchdog exactly as halloumi does.

1. **Review by risk.** A PR is high risk unless the repository's `AGENTS.md` rates it low. Loop 1 runs only on a high-risk PR. Loop 2 and the epic review stay. A fix that makes a low PR high gets loop 1
2. **One gate per stack.** When the repository requires no status per layer, post the owner status once, on the stack's top head. Land the layers with merge commits, without rebasing them, so each head stays the one tested. If that check fails, check each layer
3. **Critical path.** The lot map and the Align plan give the critical path's length in cards
4. **Early QA.** A QA item starts once every card it tests is merged. The Cook tells the Head Chef as its PRs merge. The Head Chef sends QA findings to the Cook once its batch is delivered
