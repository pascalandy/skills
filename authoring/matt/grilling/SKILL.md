---
name: "grilling"
id: "680019"
description: "Use when the user wants to stress-test a plan, decision, or idea through an interview or says `grill me`."
kind: "general"
---

Read and follow the complete [upstream interview procedure](references/upstream/grilling.md).

## Local conversation and documentation rules

Conduct the interview in conversation by default. Reading project documents does not authorize writing documentation or implementing the resulting plan.

When the user requests glossary or ADR documentation, or a calling workflow includes it in the authorized scope, resolve the `matt-mode` package. Read its `references/local-adaptations.md` and `playbooks/domain-modeling/domain-modeling.md`, then apply the local adaptations to the domain procedure. Local rules take precedence over upstream paths and templates. Preserve the caller's task. If the user requests a different document, produce that document instead of inventing a glossary or ADR.

Capture authorized documentation during the interview. Wait for unresolved human choices, and keep implementation separate from agreement on the plan. Honor prior approvals without asking for them again. If the user resumes conversation-only work, stop documentation writes.

Use available background agents for bounded research and inspection, preserving the caller's scope. If delegation is unavailable, investigate facts directly and report that limitation. Planning work never delegates implementation.
