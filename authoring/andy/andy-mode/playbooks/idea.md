---
description: "Capture a rough idea in its author's voice for the backlog or export."
---

# Write Down Idea

## Capture the idea

Mandatory on every run.

For a project idea, use the backlog rules in [export-artifacts.md](../references/export-artifacts.md). Use the `idea` export profile for an explicit export request, a user-supplied path or an idea outside a project.

## Workflow

1. Use the user's remaining input as the raw idea text.
2. For an export, resolve the slug and destination before editing any text.
3. Start from the raw text.
4. If the idea is very short, output a simple bullet-point list — do not expand or embellish.
5. Otherwise, use (and reload) the `simple-editor` route for a light pass that preserves the user's voice while cleaning obvious rough edges.
6. Then use (and reload) the `write-with-clarity` route for clarity and concision without adding analysis, advice, new sections, or changing the original language/voice.
7. For the backlog, give Brigade the final text and return the draft wave ID and path. For an export, write to the resolved path and return the folder, file path and slug.

## Verification

Before returning, confirm:

- [ ] For an export, the slug and destination were resolved before editing.
- [ ] The original language, voice, and intent were preserved.
- [ ] No analysis, advice, new requirements, or follow-up questions were added.
- [ ] Short input stayed short.
- [ ] Brigade saved the draft wave or the export exists at the resolved path.

## Rules

- Never challenge the user or ask follow-up questions. This skill captures thoughts quickly — it does not interrogate.
- Keep the original language, including mixed French and English.
- Keep the edit small.
- Preserve contradictions, uncertainty, and rough edges instead of resolving them.
- Short input stays short: a bullet list is a valid final output.
- Do not add sections, advice, or analysis the user did not ask for.
- Do not silently turn a raw idea into requirements, scope, or implementation intent.
- If the user gives a strong title, prefer it.
- Keep export naming mechanical and separate from the writing pass.
- Fail loud if capture fails or the original intent cannot be preserved.
