# Project structure

Start at `docs/INDEX.md`. Keep it as the only page directly under `docs/`. Link the shared pages and indexes from there. Use these paths in every language.

```text
docs/
├── INDEX.md
├── north-star/
│   ├── 1-business-case.md
│   ├── 2-vision.md
│   ├── 3-principles.md
│   └── decisions/
│       ├── INDEX.md
│       └── D001-short-name.md
├── plan/
│   ├── project.json
│   └── waves/W01.json
├── qa/
│   ├── INDEX.md
│   ├── qa.schema.json
│   └── <user-goal>.yml
├── glossary/
├── how-to/
├── reference/
└── tutorial/
```

Setup creates the indexes, the three north-star placeholders, the procedure schema and the three page folders. Empty folders disappear from Git until they contain pages. Add real decisions and procedures only when they exist. It is normal for `docs/plan/` and `docs/glossary/` to be absent after setup. Their [owners](#planning-and-glossary) create them when needed.

## Route by reader question

| Reader needs | Home |
| --- | --- |
| Why the project exists, whom it serves, its benefits, permanent requirements or exclusions | The single business case |
| What success looks like in the future | Vision |
| How to choose when goals compete | Principles |
| Why we chose SQLite, alternatives and consequences | One [decision](north-star.md#record-a-settled-choice) |
| Why one initiative matters now | The outcome of its Brigade wave |
| An idea for later | A backlog draft through Brigade |
| How something works, exact behaviour, a technical contract | `reference/` or the authoritative source it links to |
| A specification beside the implementation | Leave it there. Link to it and keep permanent requirements in the business case |
| A first guided experience | `tutorial/` with a reproducible starting point and visible result |
| A task or recovery procedure | `how-to/`. Link to stateful operations and their schemas instead of copying steps |
| A repeatable user check | A [test procedure](test-procedures.md) under `qa/` |
| A lesson from an incident or study | A decision for a choice, a guide for recovery or a regression test for recurrence |
| Results, screenshots, evidence or execution logs | The project's run records or evidence store outside `docs/` and all waves |
| A domain term | The glossary |

Split mixed content by question. For example, keep the SQLite choice in its decision, locking behaviour in reference and database recovery in a guide. Link the three.

## Several subjects

A subject is an independent service, product area, machine or routine. For one subject, use the tree above. For several, put only the three page folders under each `docs/<subject>/`, alongside its `INDEX.md`. Keep one shared north-star, plan, QA directory and glossary.

For example, use `docs/billing/how-to/issue-refund.md`, `docs/search/reference/ranking.md` and `docs/qa/search.yml`. Name files by topic without repeating the subject or type. Group related subjects in the main index without adding another directory. Link each page from the nearest index under its type in the reader's language. A short symptom table may come first.

## Planning and glossary

Brigade alone creates, converts and validates plans in `docs/plan/`. Its `project.json` is optional. Before writing any new wave with an ordinary number, even a draft, require [north-star readiness](north-star.md#approval-and-wave-readiness). Only backlog drafts W801 through W899 are exempt. An agreed small fix needs no wave.

Keep ideas in backlog drafts. A selected idea takes the next ordinary number. Never reuse its backlog number. If Brigade is unavailable, report the pending work and preserve the source. Do not create a substitute plan or an ideas folder.

Use `domain-ontology` for the six glossary files in `docs/glossary/` and its checker for validation. Without that skill, link an existing glossary or report the missing definitions. Leave the folder absent until the glossary can be built.
