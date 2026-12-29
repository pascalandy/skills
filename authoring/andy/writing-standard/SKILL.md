---
name: "writing-standard"
id: "753009"
description: "Use for writing, rewriting, or reviewing documents in plain language (langage clair), ISO 24495-1, ASD-STE100 Simplified Technical English (STE), or a named PL_NN or STE_NN check."
kind: "general"
---

# Writing standard

## Order of application

Run the selected passes in the order below. Finish each pass before starting the next.
Use the result of each pass as the input to the next, even when the request lists the standards in reverse.

1. **ISO 24495-1 (PL)** — Settle the reader, purpose, content, order, headings, layout and tone. Hand the reader brief and the agreed structure to the next pass.
2. **ASD-STE100 (STE)** — Use that brief to check wording. Keep the outline, headings and decisions fixed.

The calling workflow's scope, rules and templates take priority. If two passes conflict, keep the earlier decision and record the exception.
Protect verbatim text such as quotations and contract clauses throughout.
When adding a standard, give it a position here, a distinct checklist prefix and a clear boundary for what it can change.

## Select the scope

- **Full** is the default, including a request for ISO 24495-1 or plain language
- **ISO only** applies when the user excludes STE, for example "ISO only" or "skip STE"
- **STE only** applies to a request for STE alone or a wording check with STE. Infer the reader from the source. Keep the content and order fixed
- **Named items** limit the work to the requested IDs and passages. For example, "fix STE_06" leaves structure alone. For "fix PL_08", change only the order, then check STE on affected body text unless excluded. If both families are named, apply only the named items in pass order

For both branches, run the [walkthrough](#walkthrough) only if PL_14 is selected. Report real reader testing only if PL_15 is selected.

Choose **Write** for drafting, rewriting or fixing text. Choose **Review** for findings only.
Use the target language throughout. When applying STE outside English, name the language in the result.

## Write

For a named fix, infer the brief and apply only the named PL changes, if any. Continue at step 5.
For STE only, start at step 5 with the source text or a draft based on the supplied facts.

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
4. Draft from the outline and check [PL_01 through PL_13](#iso-checklist).
5. If STE applies, use the [wording procedure](#wording-procedure) to rewrite and check the draft. For a fix, check only changed passages and dependent text, such as a pronoun whose noun moved. Skip STE for a heading-only fix.
6. Verify the resulting text. Complete the selected usability checks on the final draft. For each defect, resume at the earliest affected pass and repeat the selected passes from there on the affected text. Stop when every applicable item passes or has a recorded reason.

## Review

Leave the document unchanged. Infer the reader brief and label assumptions.

1. If ISO applies, check the selected [PL items](#iso-checklist). Identify passages to remove or replace before checking wording.
2. If STE applies, use the [wording procedure](#wording-procedure) on the remaining text. Skip verbatim text and passages that ISO would remove or replace.
3. Report each problem once under the most specific item, in pass order. Give a location and a proposed fix or open question.

## Walkthrough

Start with what the primary reader knows. Answer concrete reader questions using only the document. Execute nothing.
For a risky procedure or client deliverable, use a fresh agent with only the document and questions.
Reuse a calling workflow's equivalent cold-start check on the same revision for PL_14. If scheduled later, leave PL_14 pending until that check finishes.
If no fresh agent is available, walk through the text yourself and disclose the limitation.
Treat each hesitation as a PL_14 failure. Distinguish agent checks from real reader tests.

## Wording procedure

Keep every fact, number, actor, condition, scope limit, and open question.
Keep the strength of each "must", "should", "may", and "not".
If no source establishes an actor, a condition, or the meaning of a term, state an open question.

**Write the shortest clear instruction that preserves every decision the agent must make.**

1. Build the project glossary from the request and sources. Use one name per thing.
2. Identify descriptive text, instructions, notes and risk notes. Use the [applicability table](#applicability).
3. Check the selected [STE items](#ste-checklist), starting with STE_01, STE_07, STE_15, STE_02, STE_06 and STE_12 where applicable. Read the linked references for unclear cases.
4. In Write, correct wording only. Recheck the changes until no new findings appear. Record a reason for each remaining finding.

## ISO checklist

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

## Applicability

Use each item for the text types in this table:

| Items | Text types |
|---|---|
| STE_01–STE_13 | All text |
| STE_14–STE_15 | Instructions |
| STE_16 | Notes |
| STE_17 | An instruction that can cause harm |

Mark items that do not apply as `n/a`.

## STE checklist

### Words

- [ ] **STE_01 One name per thing**: Each thing has one name, and each name means one thing. Use the project's real name or the user's term throughout the target text. _(Issue 9: 1.8, 1.11, 6.2, 9.4)_
- [ ] **STE_02 New terms explained at first use**: Each unfamiliar name, acronym, or project term has a plain explanation at first use. _(Issue 9: 2.2)_
- [ ] **STE_03 Plain words, one meaning each**: General prose uses everyday words in their usual senses. Specialized words name real software concepts. Replace team slang, Latin abbreviations, and words mistaken for similar words in another language. _(Issue 9: 1.1, 1.3, 1.5, 1.6, 1.10, 1.12, 9.2, GR-5, GR-6)_
- [ ] **STE_04 Each word keeps its role**: Nouns stay nouns and verbs stay verbs. Use ordinary word forms. _(Issue 9: 1.2, 1.4, 1.7, 1.13)_
- [ ] **STE_05 Short noun groups**: A noun group that the writer creates has at most three words. A longer official name appears in full with an explanation at first use. Later uses keep that exact name, or a short form defined at first use. _(Issue 9: 1.9, 2.1, 2.2, 8.2)_
- [ ] **STE_06 One referent per pronoun**: Each pronoun or shortened reference, such as "the skill", points to one thing. A noun follows "this". _(Issue 9: 4.5, GR-3, GR-4)_

### Sentences

- [ ] **STE_07 The actor is named**: A sentence about an action names the actor. Descriptive text permits passive voice when the actor is unknown or does not matter. _(Issue 9: 3.6)_
- [ ] **STE_08 Actions in simple verbs**: An action uses a verb in a simple tense. Replace a phrasal verb, or an action noun such as "perform validation", with one equally precise verb. Rewrite an ambiguous "-ing" form. _(Issue 9: 3.2, 3.3, 3.4, 3.5, 3.7, 9.3)_
- [ ] **STE_09 One idea per complete sentence**: Each sentence keeps one idea and its needed words, including articles and "that". Spell out contractions. Use complete prose instead of arrows, slashes, semicolons, or missing words. List items can be fragments that fit their introductory sentence. When "with" can mean two relationships, name the relationship. _(Issue 9: 4.1, 4.2, 4.5, 6.1, 8.1, 9.1, GR-1, GR-2)_
- [ ] **STE_10 Linked sentences**: A sentence that continues, explains, or contrasts the preceding sentence states that link with a connecting word or a repeated key term. _(Issue 9: 4.4, 6.2)_
- [ ] **STE_11 Sentence length limits**: Each instruction, and each sentence in a step or a risk note, has at most 20 words. Other sentences, including notes, have at most 25. Before you report a sentence over its limit, count its words by the conventions in [sentences](references/sentences.md). Split a longer sentence when it carries two ideas, and report the others as a count. _(Issue 9: 5.1, 6.3, 8.4, 8.5, 8.6, 8.7)_

### Structure

- [ ] **STE_12 Point first**: Each section and paragraph opens with its problem, answer, or decision. Each paragraph covers one topic. _(Issue 9: 6.4, 6.5)_
- [ ] **STE_13 Lists for complex text**: A long sentence that lists many items, or a series of dependent actions, becomes a vertical list after an introductory sentence. List items use parallel forms. A list keeps facts and instructions apart. An acceptance criterion opens with one sentence that states the observable result. Its conditions, exceptions, and specs follow as short sentences or as a list. Do not join them into one long sentence. _(Issue 9: 4.3)_
- [ ] **STE_14 One instruction per step**: Each step gives one action, in command form, after any leading condition. Sequential actions have separate steps. Simultaneous actions may share a step. _(Issue 9: 5.2, 5.3)_
- [ ] **STE_15 Condition before command**: A condition, prerequisite, or purpose precedes the command that it governs. _(Issue 9: 5.4)_
- [ ] **STE_16 Notes hold no instructions**: A note contains information only. Steps or risk notes hold actions, requirements, and risks. The steps work without the notes. _(Issue 9: 5.5)_
- [ ] **STE_17 Risk note before the risky instruction**: Before an instruction that can cause harm, a risk note gives a label, a safe action or condition, and the consequence. Risks include data loss, production failure, secret exposure, and irreversible changes. _(Issue 9: 7.1, 7.2, 7.3)_

## Report

Keep one report separate from the document. Follow the calling workflow's format when it specifies one.
Otherwise include the reader brief and assumptions, removed content, open questions, risks and remaining findings in pass order.
For an important document, suggest one task for real readers to try.

Include a final result line only in the default format or when the caller requests it.
Write it in the reply language. Count each applicable item once per pass.
Mark each skipped pass as `not run`.

> PL · 15 items checked, 1 finding. STE · 13 items checked, 0 findings. No real reader has tested this document.

### Detailed STE report

When requested, include these STE details before any final result line:

- Group findings by item with a count, location, and proposed fix or open question. Explain each kept finding. For kept STE_11 overruns, give a count and a shared reason. Omit word counts for sentences within the limit
- List passed items and items marked `n/a` together on one `Pass:` line. For new or rewritten text, use `STE: Pass: <IDs>`
- End with the scope line below. For other languages, add the target language to that line

Example report for descriptive text:

```text
STE_06 One referent per pronoun: 1
- issue.md:12 "It retries failed jobs." Open question: does the scheduler or the worker retry failed jobs?
Pass: STE_01–STE_05, STE_07–STE_13, STE_14–STE_17 (n/a)
Scope: Selected Issue 9 writing rules, adapted to software. Dictionary not checked.
```

## References

Read the file for an item's details when its condition is unclear:

- [Words](references/words.md): STE_01–STE_06, with permitted cases and examples
- [Sentences](references/sentences.md): STE_07–STE_11, with permitted cases, examples, and word count conventions
- [Structure](references/structure.md): STE_12–STE_17, with permitted cases and examples
- [STE coverage](references/coverage-ste.md): read when tracing a rule number to an item or checking a rule left out

Keep published IDs stable. To replace an item, move it under `### Voided` with the date and replacement ID.
Use the next free ID within the same prefix. Never reuse an ID.

## Limits and source

This skill adapts selected guidelines, so never claim ISO 24495-1 conformance.
Its wording is original. [ISO coverage](references/coverage-iso.md) maps each guideline to its owner and names the ones known by title only. Read it when tracing a section number or changing an item.

This independent skill refers by section number to ISO 24495-1:2023, Plain language, Part 1: Governing principles and guidelines.
It has no affiliation with or endorsement from ISO. The full text is sold by [ISO](https://www.iso.org/standard/78907.html).

This skill checks selected writing rules only. It ships no dictionary, so never claim STE compliance.

The person who publishes the target text remains accountable for its facts and risk notes.

This independent skill refers by rule number to ASD-STE100 Simplified Technical English, Issue 9, January 2025.
The name ASD-STE100 Simplified Technical English is a registered trademark of ASD in the European Union.
This skill has no affiliation with or endorsement from ASD or STEMG, the group that maintains the standard.
Get the official text free from the [ASD-STE100 website](https://www.asd-ste100.org).
