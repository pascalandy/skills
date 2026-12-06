# qa-loop glossary

The vocabulary, relations and actors of functional QA in the `qa-loop` skill, in five rungs: each rung uses only the rungs below it. This glossary is in light mode, so 04 and 05 hold only their placeholder

## Rungs

- [01-taxonomy.md](01-taxonomy.md): what does this word mean here?
- [02-ontology.md](02-ontology.md): how do these terms relate?
- [03-actors.md](03-actors.md): who acts in the domain?
- [04-knowledge-graph.md](04-knowledge-graph.md): what is true?
- [05-guardrails.md](05-guardrails.md): what is refused or required, and who checks it?

The `rolling-wave-planning` skill defines the words of a wave plan, such as wave and demo task; this glossary does not redefine them

## Contexts

- QA `qa:`, core: the kinds of verification, the rounds of QA, and the scenarios of the QA map

## Conventions

- `Avoid`: words that name this concept elsewhere; translate them as you read, do not write them
- `Is not`: a neighbouring concept that is confused with this one
- Terms in bold in a relation are terms of 01-taxonomy.md
- Values that the skill writes as code, such as `ACCEPTED`, `blocker` and `gui`, keep its spelling, in backticks
- `tk`: an ambiguity left by an agent; `0o0o`: a flag left by a human
- In each family, terms follow alphabetical order

## Find

From the folder of the skill:

- Everything on a term: `rg -ni "verdict" docs/glossary`
- A term in the whole skill: `rg -niw "subject" .`
- An actor: `rg -nw "QA agent"`
- The open ambiguities: `rg -n "^\s+- tk " docs/glossary`

## Add

- Bottom up, in the same change: term (01), relation (02), actor (03); facts (04) and guardrails (05) exist only in full mode
- A renamed term: the old one becomes an `Avoid`, and each rung follows
- With the domain-ontology skill, run its checker after each addition, with `--no-code`: this glossary describes a skill, not an application
