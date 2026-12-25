---
name: "iso-24495-1"
id: "753009"
description: "Use when the user requests ISO 24495-1, plain language, or « langage clair » for writing, rewriting, or review of a document, or cites a `PL_NN` checklist ID."
kind: "general"
---

# ISO 24495-1

Make a document that its readers can find their way through, understand, and use.
This skill frames the document: its readers, content, order, and headings. Then `asd-ste100` words the sentences.

## Who decides what

| Decision | Owner |
|---|---|
| Readers, purpose, content to add or remove, document type | This skill |
| Order of the document and of processes, headings, visual layout, images, tone | This skill |
| Words, sentences, wording and form of paragraphs, lists, steps, notes, and risk notes | `asd-ste100` |

If a PL or STE item conflicts with a rule or template of the workflow that leads here, directly or through another skill, follow the workflow.
Report each problem once, under the item of its owner.

## Call `asd-ste100`

`asd-ste100` changes wording only, so settle the content before you call it. For each call:

- Use its **Write** branch to change text and its **Review** branch to report only
- Give it the reader brief, so that it judges which words are unfamiliar to this reader
- Keep three things fixed: the outline, the headings, and text that must stay word for word, such as a contract clause or a quotation
- After a fix, cover the changed passages and the neighbors that depend on them, such as a sentence whose pronoun lost its noun. Leave the rest unchanged. Skip the call when the fix changes no body text, such as a new heading
- When an STE item conflicts with a PL decision, keep the PL decision and record the exception

If `asd-ste100` is unavailable, finish the branch without it. Report `STE · not run` whenever no call was made.

## Pick the branch

- **Write or rewrite**: follow **Write**
- **Review**: follow **Review** and leave the document unchanged
- **Fix named items**, such as `fix PL_08`: infer the reader brief, apply those items, call `asd-ste100` on the fix unless **ISO only**, then report
- **ISO only**, when the user excludes STE, as in "ISO only" or "skip STE": follow the matching branch and skip every `asd-ste100` call.
  A request that only names ISO 24495-1 still gets both skills

## Write

1. Write the reader brief. Take each answer from the request, the repository, or the source document:
   - Primary reader, and what that reader already knows
   - Purpose: what the reader must do, decide, or understand
   - Context: where, when, and under what pressure the reader reads
   - Questions the reader needs answered

   Label each answer you infer as an assumption. Ask the user only when two plausible readers would need different documents.
   Done when all four lines have an answer.
2. Choose the document type and the content. Match each block of content to a question in the brief.
   - A question without a sourced answer becomes an open question. Never invent the answer
   - Where and how to do the main action is always a reader question. When the source does not say, report it as an open question, even if you assume that the reader knows
   - A block that serves no question moves to supplementary information or comes out. List what you removed so the user can restore it
   - Keep content that a law, a contract, or the user requires. Note which text must stay word for word

   Done when each question has an answer or an open question, and each block has a reason to stay.
3. Outline the sections in the reader's order and write the headings.
   Done when PL_08 to PL_11 pass on the outline.
4. Draft the document from the outline. Then, unless **ISO only**, call `asd-ste100` on the draft.
   Done when the draft covers the outline and `asd-ste100` returned its result or was skipped.
5. Walk through the document as the primary reader and check PL_01 to PL_15.
   When the document matters, such as a risky procedure or a client deliverable, a fresh agent does the walkthrough.
   Give it only the text and a few concrete reader questions. It says what it would do and executes nothing.
   Treat each hesitation as a PL_14 failure. If no fresh agent is available, do the walkthrough yourself and say so in the report.
   Fix each failed item in place, call `asd-ste100` on the fix unless **ISO only**, then check again the PL items that the fix touches.
   Done when each item passes, does not apply, or has a recorded reason.

## Review

1. Infer the reader brief from the document and the request. Label each assumption.
2. Check PL_01 to PL_15. Give each finding a location and a proposed fix or an open question.
3. Unless **ISO only**, call `asd-ste100`. Skip passages that a PL finding would remove or replace, and text that must stay word for word.
4. List the PL findings first, because they can make a wording fix unnecessary.

## Checklist

### Relevant

- [ ] **PL_01 Primary reader named**: The document serves one named primary reader. When two readers need different things, the primary reader's needs win
- [ ] **PL_02 Purpose served**: The reader can do, decide, or understand what they came for
- [ ] **PL_03 Context respected**: Length, format, and detail fit the reader's time, device, and state of mind
- [ ] **PL_04 Document type fits**: The type suits the purpose, such as a form, a letter, a guide, or a page. Say so when something other than a document would serve better
- [ ] **PL_05 Reader questions answered**: Each question in the brief has an answer or a visible open question
- [ ] **PL_06 Unneeded content out**: Each block answers a reader question or is required
- [ ] **PL_07 Honest content**: Content is accurate. No cost, limit, or risk that the reader needs is missing or hidden. `STE_17` owns the warning before a risky step

### Findable

- [ ] **PL_08 Reader's order**: The main message comes first and related content sits together. Processes run in time order. Content for most readers precedes content for a few. `STE_12` owns how a paragraph opens
- [ ] **PL_09 Headings predict**: Each heading tells the reader what its section answers. The headings alone give the outline
- [ ] **PL_10 Layout shows structure**: Important elements stand out, related elements sit together, and elements with the same role look alike
- [ ] **PL_11 Supplementary content apart**: Background and rare cases sit outside the main path, with a pointer to them

### Understandable

- [ ] **PL_12 Images where they help**: An image or a table replaces text only when it is clearer. Its meaning also exists in text
- [ ] **PL_13 Respectful tone**: The text treats the reader as capable. It does not blame, threaten, or talk down

### Usable

- [ ] **PL_14 Walkthrough passes**: Starting from what the reader knows, the document alone gets that reader to the purpose
- [ ] **PL_15 Evidence stated**: The report says whether real readers tested the document. An agent walkthrough is not a reader test

IDs never change and are never reused. To change the meaning of a published item, move its line under `### Voided` with `void <date>, replaced by PL_NN`. Give the new item the next free ID.

## Report

Keep the report separate from the document. When another workflow calls this skill, follow its format.
Otherwise give these parts, and leave out a part that is empty:

- The reader brief in one line, with its assumptions marked
- Removed content and open questions
- Remaining findings, or all findings for a review
- For a document that matters, a suggestion to test it with a few real readers and one task to give them
- Always end with one result line for both skills, with their counts, in the form of the example below. Translate it into the language of the reply. Without an `asd-ste100` call, its STE part is `STE · not run`

> PL · 15 items checked, 1 finding. STE · 13 items checked, 0 findings. No real reader has tested this document.

## Limits and source

This skill adapts selected guidelines, so never claim ISO 24495-1 conformance.
Its wording is original. [Coverage](references/coverage.md) maps each guideline to its owner and names the ones known by title only. Read it when tracing a section number or changing an item.

This independent skill refers by section number to ISO 24495-1:2023, Plain language, Part 1: Governing principles and guidelines.
It has no affiliation with or endorsement from ISO. The full text is sold by [ISO](https://www.iso.org/standard/78907.html).
