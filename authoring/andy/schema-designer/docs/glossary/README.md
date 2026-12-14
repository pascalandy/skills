# schema-designer glossary

The vocabulary, relations and actors of structured data in the `schema-designer` skill, in five rungs: each rung uses only the rungs below it. This glossary is in light mode, so 04 and 05 hold only their placeholder

## Rungs

- [01-taxonomy.md](01-taxonomy.md): what does this word mean here?
- [02-ontology.md](02-ontology.md): how do these terms relate?
- [03-actors.md](03-actors.md): who acts in the domain?
- [04-knowledge-graph.md](04-knowledge-graph.md): what is true?
- [05-guardrails.md](05-guardrails.md): what is refused or required, and who checks it?

The SDLC ontology of the skills repository, in `docs/ontology/`, defines the words of the software lifecycle, such as check and finding; this glossary does not redefine them

## Contexts

- Structured data `data:`, core: the data model, its format, its contract and schema, and the practices of the checklist

## Conventions

- `Avoid`: words that name this concept elsewhere; translate them as you read, do not write them
- `Is not`: a neighbouring concept that is confused with this one
- `Why`: the reason for a terminology decision; do not undo it without that reason
- Terms in bold in a relation are terms of 01-taxonomy.md
- Names that the skill writes as code, such as `SCHEMA_12`, `schema_version` and `$schema`, keep its spelling, in backticks
- `tk`: an ambiguity left by an agent; `0o0o`: a flag left by a human
- In each family, terms follow alphabetical order

## Find

From the folder of the skill:

- Everything on a term: `rg -ni "contract" docs/glossary`
- A term in the whole skill: `rg -niw "record" .`
- An actor: `rg -nw "Main reader"`
- The open ambiguities: `rg -n "^\s+- tk " docs/glossary`

## Add

- Bottom up, in the same change: term (01), relation (02), actor (03); facts (04) and guardrails (05) exist only in full mode
- A renamed term: the old one becomes an `Avoid`, and each rung follows
- With the domain-ontology skill, run its checker after each addition, with `--no-code`: this glossary describes a skill, not an application
