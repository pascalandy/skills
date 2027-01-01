# SDLC ontology

The vocabulary, relations and actors of the software lifecycle that the skills of this repository share: delegation, planning, delivery and verification. It has five rungs, and each rung uses only the rungs below it. This ontology is in light mode, so 04 and 05 hold only their placeholder

Read it before you name a lifecycle concept in a skill. An agent that runs a skill never loads this ontology: the linked procedures own the rules and permissions behind each term

Use the [decision register](decisions.md) to compare meanings across procedures. The [marketing glossary](../marketing/README.md) covers audience, offer and conversion decisions shared by marketing routes.

## Rungs

- [01-taxonomy.md](01-taxonomy.md): what does this word mean here?
- [02-ontology.md](02-ontology.md): how do these terms relate?
- [03-actors.md](03-actors.md): who acts in the lifecycle?
- [04-knowledge-graph.md](04-knowledge-graph.md): what is true?
- [05-guardrails.md](05-guardrails.md): what is refused or required, and who checks it?

The separate Brigade CLI owns wave planning. Its glossary and instructions define the planning terms and roles. Follow `brigade skill init` for setup or conversion, `brigade skill plan` for waves and `brigade skill run` for execution. The [planning terms](01-taxonomy.md#brigade-planning-plan) connect those instructions to the [project structure](../../skills/diataxis-docs/references/structure.md).

The [QA glossary](../../authoring/andy/qa-loop/docs/glossary/README.md) owns QA terms and actors. See [Test procedure](../../authoring/andy/qa-loop/docs/glossary/01-taxonomy.md#scenarios) for what to test and [the procedure format](../../skills/diataxis-docs/references/test-procedures.md) for how to write it.

## Contexts

- Shared lifecycle `core:`, core: delegation, delivery, findings, and the actors every mode shares
- Brigade planning `plan:`, core. The project’s north-star, wave outcomes and PM approvals
- QA `qa:`, supporting: the functional QA of `qa-loop`, defined in its glossary
- Grooming `groom:`, supporting: the levels of a `grooming-mode` plan
- GitHub `gh:`, generic: issues, sub-issues, labels, pull requests and review threads, as GitHub defines them
- Authoring `doc:`, supporting. How procedures select sources and separate terminology from project decisions
- Presentation `view:`, supporting. How the review question determines the artifact and evidence
- Authoring → Shared lifecycle, conformist. A mode route selects a procedure. Its name alone conveys no authority
- Presentation → Shared lifecycle, customer-supplier. A prototype can inform an implementation handoff. The implementation still needs its own authorization
- QA → Shared lifecycle, conformist: the shared lifecycle uses Check, Code review, Proof, QA and UAT as the `qa-loop` glossary defines them
- Brigade planning and Grooming, separate-ways. [Choose the planning tool](../../skills/grooming-mode/SKILL.md#choose-the-planning-tool) before writing. A grooming Epic groups GitHub issues. A Brigade epic groups outcomes in a wave
- GitHub → Grooming, conformist. Issues, sub-issues and labels keep their GitHub meaning through `label-for-issues`. GitHub holds no wave state

## Conventions

- `Avoid`: words that name this concept elsewhere; translate them as you read, do not write them
- `Is not`: a neighbouring concept that is confused with this one
- `Note`: the skill that defines the term for an agent at run time; its numbers and rules stay in that skill
- `Why`: the reason for a terminology decision; do not undo it without that reason
- Terms in bold in a relation or actor entry are terms of 01-taxonomy.md
- A skill imported from upstream, such as `matt-mode` or `poteto-mode`, keeps its words; translate them with `Avoid` instead of editing that skill
- `tk`: an ambiguity left by an agent; `0o0o`: a flag left by a human
- In each family, terms follow alphabetical order

## Find

From the root of this repository:

- Everything on a term: `rg -ni "brief" docs/ontology`
- A term in the skills: `rg -niw "merge-ready" authoring`
- An actor: `rg -nw "Planning Agent" docs/ontology/03-actors.md`
- The open ambiguities: `rg -n "^\s+- tk " docs/ontology`

## Add

- Bottom up, in the same change: term (01), relation (02), actor (03)
- A renamed term: the old one becomes an `Avoid`, and each rung follows
- With the `domain-ontology` skill, run its checker after each addition: `uv run <domain-ontology>/scripts/check_glossary.py . --glossary docs/ontology --no-code`. It answers `{"ok":true}` when the ontology is valid
