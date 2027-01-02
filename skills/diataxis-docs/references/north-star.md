# Write the north-star with the PM

Use the [contract](north-star.json) for exact paths, headings and statuses. The [placeholder text](placeholders.json) supplies prompts in English and French. Use the project's language for prose. Keep required headings in English or French, even when the prose uses another language.

## Gather the substance

1. Read the PM’s decisions and the records behind them. Collect concrete examples, constraints and open questions
2. Show the PM what the sources establish. Ask about the smallest unresolved choice that would change the page. Distinguish goals from current behaviour and estimates from commitments
3. Draft the supported text. Leave unanswered prompts as HTML comments in a `placeholder`. When every required section has substance, change the page to `draft` and show the PM the exact revision for review

Use one level-two heading per required section. Extra sections are allowed. In frontmatter starting on the first line, put `status: placeholder` or the current status at the top level between `---` lines. Headings inside HTML comments or fences do not count. A section needs more than headings, blanks and comments unless the page is a placeholder. A fenced block counts only if it contains a nonblank line between the fences.

### Business case

Write one for the whole project. Show a real failure, who encounters it and the cost. Tie each expected benefit to a change the PM can observe. State the limits of the project.

Keep each permanent requirement here, even if one wave delivers it. In the requirements section, start each bullet with a unique, stable ID in plain text, bold or inline code. Begin with a letter or digit. Use only ASCII characters and include at least one letter and one digit. You can also use dots, hyphens and underscores within the ID. An existing ID without a letter, such as `1.1`, must be bold or inline code. An optional final period or colon is punctuation. Preserve existing IDs and never reuse one. Link by ID from tests and work items.

For example, `- **R-01** A clerk can export only the selected sales.` names the actor and an observable boundary. Ask which sales to include if the source only says “export”.

### Vision

Describe a future day for the people in the business case. Give observable signs that distinguish success from a shipped feature. For example, a manager can reconcile totals without copying rows. Keep the sequence of work in Brigade.

### Principles

Give each principle its own level-two heading. Write at least one. Ask the PM what level of quality the product must maintain. Describe the competing goals, which wins, when an exception applies and how that changes a real choice. Replace the placeholder heading itself. For example, “Show the source” can require each total to link to its rows even when space is scarce.

## Record a settled choice

Confirm the choice and its source. If the question remains open, return the alternatives to the PM. Do not invent a decision or a draft decision status.

Use the next unused number and a short slug, for example `decisions/D001-use-sqlite.md`. Use `status: accepted` for a settled choice. Follow the contract's decision headings.

- Describe the context, constraints, options considered and their tradeoffs
- State the choice and why it won. Separate observed facts from interpretation
- Name the consequences, including costs, risks and when to revisit the choice

Link the record from `decisions/INDEX.md`. If it replaces a choice, mark the old record `superseded`, link both ways and update the index. A decision records a durable choice. Brigade records the PM's go for work.

## Approval and wave readiness

Only the PM can approve a page. Set `status: approved` only to record the PM's explicit yes to that named page and its current text. Silence, prior approval of different text, permission to rewrite, an approved wave and a passing check confer no approval. If the answer is ambiguous, keep the draft and ask which revision the PM approves.

When meaning changes on an approved page, return it to `draft` in the same edit. Show the change and obtain fresh approval. A spelling correction that preserves meaning keeps the status.

Before writing any new wave with an ordinary number, even a draft, check the revision Brigade will use. Require zero north-star problems and PM approval of all three pages. Only backlog drafts W801 through W899 are exempt. If the check fails, stop before writing the wave. Name each gap and offer to finish the north-star with the PM.

Leave activation to Brigade. Work on an already activated wave may continue and change.
