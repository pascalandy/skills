---
name: "asd-ste100"
id: "809513"
description: "Use when the user requests ASD-STE100 Simplified Technical English (STE) for writing, rewriting, or review, or cites an `STE_NN` checklist ID."
kind: "general"
---

# ASD-STE100

Make technical text clear enough for a person or an agent to understand in one reading.
For text in a language other than English, apply the checklist in that language and name it in the result.
Use the writing rules of Issue 9, adapted to software work.
The checklist guides writing and sets the acceptance criteria for a review.

## Terms

- **Target text**: the text you write or review, such as a spec, GitHub issue, idea, or procedure
- **Item**: one checklist entry with a fixed `STE_NN` identifier
- **Issue 9**: the January 2025 edition of ASD-STE100 Simplified Technical English
- **Project glossary**: the project's names and their plain meanings. See [words](references/words.md)
- **Step**: one marked unit in an ordered set of instructions. See [structure](references/structure.md)
- **Instruction**: a sentence that directs the reader to act. See [structure](references/structure.md)
- **Descriptive text**: text that explains a fact or behavior. See [sentences](references/sentences.md)
- **Note**: extra information that the reader can skip. See [structure](references/structure.md)
- **Risk note**: a labeled message that states a safe action or condition and the harm if the reader ignores the precaution. See [structure](references/structure.md)
- **Noun group**: words that together name one thing. See [words](references/words.md)

## Keep the meaning

In every branch, each rewrite and each proposed fix changes wording only.
Keep every fact, number, actor, condition, scope limit, and open question.
Keep the strength of each "must", "should", "may", and "not".
If no source establishes an actor, a condition, or the meaning of a term, state an open question.

**Write the shortest clear instruction that preserves every decision the agent must make.**

## Pick the branch

Choose one branch. Then follow **Report** once for the final result.

- Write or rewrite: follow **Write**
- Review: follow **Review**
- Fix named items, such as `fix STE_06`: apply those items to the specified lines. Follow **Review** on the changed lines and return the corrected text

## Write

1. Collect the project glossary from the repository, request, and user.
   Done when each thing named in the target text has one name.
2. Sort the content into descriptive text, instructions, notes, and risk notes.
   Done when each block belongs to one of these four types.
3. Draft or rewrite the target text against the checklist.
   Done when the draft preserves the source meaning and covers every applicable item.
4. Run **Review** on the draft. Fix findings without changing the meaning. Repeat the review after corrections.
   Done when no new findings appear and each remaining finding has a recorded reason.
5. Return the target text.

## Review

1. Mark descriptive text, instructions, notes, and risk notes in the target text.
   Use the applicability table below. Done when each block has a type.
2. Check each applicable item, starting with STE_01, STE_07, STE_15, STE_02, STE_06, and STE_12.
   If an item's condition is unclear for a sentence, read that item's reference entry.
   Done when each item has findings, passes, or does not apply.
3. Assign each finding to the most specific item.

## Report

Keep the result separate from the target text. Flag unresolved questions and risks immediately.

When another workflow calls this skill, follow its format and skip the offer.
Use the formats in **Detailed report** for the parts the workflow requires.

For direct use, give one line with the number of applicable items checked and the number of remaining findings.
Count each applicable item once.
Unless the user already requested or declined the detailed report, offer it on that line.
Deliver the work without waiting for an answer.
For a review, also give the findings and proposed fixes or open questions.

> STE · 13 items checked, 1 finding. Would you like the detailed report?

### Detailed report

When requested, give the full results for the text you checked.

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

## Applicability

Use each item for the text types in this table:

| Items | Text types |
|---|---|
| STE_01–STE_13 | All text |
| STE_14–STE_15 | Instructions |
| STE_16 | Notes |
| STE_17 | An instruction that can cause harm |

Mark items that do not apply as `n/a`.

## Checklist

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
- [ ] **STE_13 Lists for complex text**: A long sentence that lists many items, or a series of dependent actions, becomes a vertical list after an introductory sentence. List items use parallel forms. A list keeps facts and instructions apart. _(Issue 9: 4.3)_
- [ ] **STE_14 One instruction per step**: Each step gives one action, in command form, after any leading condition. Sequential actions have separate steps. Simultaneous actions may share a step. _(Issue 9: 5.2, 5.3)_
- [ ] **STE_15 Condition before command**: A condition, prerequisite, or purpose precedes the command that it governs. _(Issue 9: 5.4)_
- [ ] **STE_16 Notes hold no instructions**: A note contains information only. Steps or risk notes hold actions, requirements, and risks. The steps work without the notes. _(Issue 9: 5.5)_
- [ ] **STE_17 Risk note before the risky instruction**: Before an instruction that can cause harm, a risk note gives a label, a safe action or condition, and the consequence. Risks include data loss, production failure, secret exposure, and irreversible changes. _(Issue 9: 7.1, 7.2, 7.3)_

IDs never change and are never reused. To change the meaning of a published item, move its line under `### Voided` with `void <date>, replaced by STE_NN`. Give the new item the next free ID.

## References

Read the file for an item's details when its condition is unclear:

- [Words](references/words.md): STE_01–STE_06, with permitted cases and examples
- [Sentences](references/sentences.md): STE_07–STE_11, with permitted cases, examples, and word count conventions
- [Structure](references/structure.md): STE_12–STE_17, with permitted cases and examples
- [Coverage](references/coverage.md): read when tracing a rule number to an item or checking a rule left out

## Limits and source

This skill checks selected writing rules only. It ships no dictionary, so never claim STE compliance.

The person who publishes the target text remains accountable for its facts and risk notes.

This independent skill refers by rule number to ASD-STE100 Simplified Technical English, Issue 9, January 2025.
The name ASD-STE100 Simplified Technical English is a registered trademark of ASD in the European Union.
This skill has no affiliation with or endorsement from ASD or STEMG, the group that maintains the standard.
Get the official text free from the [ASD-STE100 website](https://www.asd-ste100.org).
