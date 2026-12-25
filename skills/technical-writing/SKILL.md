---
name: "technical-writing"
id: "718214"
description: "Use for /technical-writing or when writing or reviewing docs, RFCs, readmes, PR descriptions, or commit messages."
kind: "dev"
role: "helper"
---

# Technical writing

Write so that a tired engineer understands on the first read. Use these rules to draft and to review. When one of them makes a sentence worse, leave the sentence alone.

For a document, such as a README, an RFC, or a docs page, work in this order:

1. Pick its mode and apply the rules below
2. Apply `unslop`
3. Load `iso-24495-1` if available, which then calls `asd-ste100`. STE wins over `unslop` on rhythm or voice. Keep the mode and any outline a template sets. Skip this step when the calling workflow loads `iso-24495-1` itself

Commit messages and PR descriptions skip the mode and step 3.

## Pick the mode first

One document, one mode. Two questions pick it: does the content inform action or understanding, and does it serve learning or work?

- Action + learning: **tutorial**
- Action + work: **how-to**
- Understanding + work: **reference**
- Understanding + learning: **explanation**

**Tutorial: learning by doing.** The learner's success is your job. Open with what the learner will build. Give every step a visible result and say what the learner should see. Cut explanation to one clause and a link. Stay concrete and write as "we".

**How-to: steps to a goal.** Solve a problem a person has, not an operation the machine can perform. Assume competence. Link background and completeness instead of including them. Allow forks. Name the guide by the task: "How to calibrate the radar array", not "Radar array calibration".

**Reference: facts for lookup.** Only describe: no instruction, persuasion, or opinion. State facts, options, limits, and errors completely, without hedging. Mirror the structure of the thing described. Generate from code where possible, so it stays true.

**Explanation: understanding and why.** Cover one bounded topic, readable away from the product, and anchor it on a real why question. Give design decisions, history, constraints, and alternatives. Opinion is allowed here and nowhere else.

Split and link instead of mixing modes.

Source: diataxis.fr, fetched 2026-07-18.

## Write for the reader

- Talk to the reader as "you"
- Leave "please", "simply", "easy", and "quickly" out of instructions
- Describe what exists. Don't pre-announce ("we will soon support...")
- Link with the page title or a short description, never "click here". Prefer a sentence of context on the page over a link off it
- Use sentence case in headings. A task heading is a bare verb phrase ("Create an instance"), a concept heading a noun phrase. One h1 per page, no skipped levels
- Number sequences and use bullets for other lists. Say up front when a list is partial
- Put code in code font and UI elements in bold. Use serial commas
- Keep "only" and "not" next to the word they change: "only fails on growth" and "fails only on growth" say different things
- Show what "and" or "or" joins when a sentence can group two ways, with "both...and" or "either...or"
- Make text in parentheses a full grammatical unit or its own sentence. Never form plurals with "(s)"
- Cut every word that adds no meaning. Leave sentences alone when their content did not change

Sources: developers.google.com/style and Kohl, The Global English Style Guide (SAS Press), fetched 2026-07-18.

## Stay true to the repository

- The codebase is the word list. Write the real symbol, path, flag, or command name, not a synonym or a description of it
- Make every count or tree claim true at the commit that lands it, and include the command that regenerates it
- When a fact already lives in a file, code, config, or `--help` output, point there, per poteto-mode's [Don't Repeat Yourself (DRY)](../poteto-mode/principles/dont-repeat-yourself.md) principle
- Indent code snippets with tabs
- A PR body is a briefing that a reviewer can read in under a minute. Link swarm logs, SHA lists, and metric tables instead of pasting them
- For product UI strings, use your product's copy guidelines instead of this skill
- When you replace an invented metaphor that `unslop`'s abstract-metaphor rule does not list yet, propose the term, its replacement, and the diff in your reply. Leave that skill unchanged
