---
description: "Review a coding session for changes to the agent's environment, such as checks, steering files, or tools, that would help the next run."
---

# Retro global

Follow [Review a run](../references/retro/loop.md) for the agent's environment. When the caller requests both routes, include loaded skills in the same pass. For a skill finding use the [skill issue sections](retro-skill-usage.md#skill-issue-sections) without starting another review.

## Where to look

Use these prompts when relevant. A category alone never proves a problem.

- **Navigation**. Did hidden dependencies or a missing pointer delay the work?
- **Automated checks**. Inspect `justfile`, `just check`, `lefthook.yml` or their equivalents. Which missing, broken or unwired check let a mistake through?
- **Coding standards**. Could a deterministic check catch a violation that review missed?
- **Steering files**. Did an always-loaded instruction obscure a decision? Did a skill trigger at the wrong time or fail to trigger?
- **Tool economy**. Which calls, waits or repeated checks could the agent avoid without weakening a gate?
- **No-ops**. Did following the instruction make no difference, or did the agent skip it?
- **Information access**. Which missing result or permission forced a guess or a retry?

## Global issue sections

In the shared issue body, give the **Area** from the list above. After the analogy, insert these sections.

```md
### What we saw

<what happened and what it cost>

### What exists today

<the current mechanism and why it fell short>

## Start, Stop, Continue (FMO)

- **Start:** <smallest change>
- **Stop:** <what to drop>
- **Continue:** <what already works>
```
