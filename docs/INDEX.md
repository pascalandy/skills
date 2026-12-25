# Documentation index

<!-- Generated from docs/ by `just docs-index`; do not edit -->

Entry point for repository documentation, organized by page type. See [`AGENTS.md`](../AGENTS.md) for session rules and [`README.md`](../README.md) for the public overview.

## Tutorials

| Document | Summary |
|---|---|
| [Le guide](guide-fr-ca/README.md) | Mes skills donnent leur meilleur quand tu arrêtes de microgérer l'agent. |
| [The guide](guide/README.md) | These skills work best when you stop micromanaging the agent. |

## How-to guides

| Document | Summary |
|---|---|
| [Publish a release](how-to/release.md) | Pushing a `vX.Y.Z` tag publishes nothing on its own, and this repository uses no GitHub Actions release workflow. |
| [Sign off, merge, and land a stack](how-to/signoff-and-merge.md) | Use this guide when a PR branch is ready for its required `signoff` commit status or ready to merge into `main`. |

## Operational cookbooks

| Document | Summary |
|---|---|
| [Operational procedure cookbook](cookbooks/cookbook.schema.json) | Schema for stateful operational procedures with prerequisites, approval mandates, idempotency, and recovery rules. |
| [Land a GitHub PR stack](cookbooks/land-stack.yml) | Sign off each authorized stack layer up to the approved ceiling, collect cross-OS proof when scripts or check config change, and merge with gh stack. |
| [Publish a tagged GitHub release locally](cookbooks/release.yml) | Validate main with a full check sweep, tag an immutable vX.Y.Z commit, and publish its GitHub Release from CHANGELOG.md. |

## Reference

| Document | Summary |
|---|---|
| [Marketing glossary](marketing/README.md) | Several playbooks exchange a product document and describe different points in one funnel. |
| [SDLC ontology](ontology/README.md) | The vocabulary, relations and actors of the software lifecycle that the skills of this repository share: delegation, planning, delivery and verification. |
| [Checks reference](reference/checks.md) | `just check` is the repository verdict runner, `just signoff` posts its green status to GitHub, and `lefthook.yml` runs a fast pre-commit subset. |
| [Install skills reference](reference/install-skills.md) | `just install-skills` installs public skills, private packages from `skills-private/authoring/`, `commands/*.md`, and (when a private root exists) seven instruction files into local agent directories. |
| [Synchro avec pstack](reference/pstack-sync.md) | `poteto-mode` et ses skills apparentés proviennent de `pstack` dans cursor/plugins (licence MIT conservée dans LICENSE). |
| [remote-skills-dev](reference/remote-skills-dev.md) | Use andy's dev skills remotely |
| [remote-skills-general](reference/remote-skills-general.md) | Use andy's general skills remotely |
| [remote-skills](reference/remote-skills.md) | Use andy's skills remotely |
| [Script conventions](reference/script-conventions.md) | Every CLI in `scripts/` and every skill-local script follows this contract. |
| [Script output contract](reference/script-output.md) | Every script in `scripts/` and in a skill answers in one compact JSON line so agents and calling scripts parse the outcome in one read. |
| [skill-count](reference/skill-count.md) | How many skills authoring/ holds, by category and kind |
| [Find a skill by intent](skill-navigation/README.md) | Choose a domain or search for an alias. |

## Explanation

| Document | Summary |
|---|---|
| [Script output decisions](explanation/script-output-decisions.md) | Why the repository's CLI scripts answer with one compact JSON line as defined in Script output contract. |

## Historical archives

| Document | Summary |
|---|---|
| [Archive of the earlier brigade-mode routes](ideas/references/2026-12-09-brigade-archive/README.md) | This folder keeps the CU1 routes of `brigade-mode` that came before `nachos`, with the tooling that only they used, for later studies of how the route evolved. |
| [Archive of the nachos brigade-mode route](ideas/references/2026-12-17-brigade-archive/README.md) | This folder keeps the retired `nachos` route of `brigade-mode` and its exclusive tests for reference. |

## Moved pages

| Document | Summary |
|---|---|
| [remote-skills-general has moved](references/remote-skills-general.md) | Moved to reference/remote-skills-general.md. This page only keeps the old URL working |
| [remote-skills has moved](references/remote-skills.md) | Moved to reference/remote-skills.md. This page only keeps the old URL working |
