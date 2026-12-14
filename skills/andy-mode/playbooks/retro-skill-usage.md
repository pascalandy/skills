---
description: "Find where a loaded skill caused a detour and propose the smallest complete correction."
---

# Retro skill usage

Follow [Review a run](../references/retro/loop.md) for the skills the agent loaded. Check the instructions the agent actually followed against their callers, examples and hand-offs. If a caller requests both routes, use [Retro global](retro-global.md#where-to-look) for the environment prompts and global issue sections in that same pass.

## Skill issue sections

In the shared issue body, list use cases, edge cases and exclusions. Call the actors "the agent" and "the end user" in the explanation. After the analogy, insert these sections.

```md
### Why it happened

<connect the rule to the actual step, detour and cost>

## The change (FMO)

In `<repository-relative authoring path>` under `<section>`:

> <exact current wording or insertion point>

<replace, add, move or remove>

> <proposed wording, if applicable>
```

Repeat the change block for each affected section of the same fix. Explain how the pieces work together. Include the caller and hand-off in the replay when affected. Add a fourth verification step requiring `just check` to pass.
