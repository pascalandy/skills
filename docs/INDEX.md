---
name: Docs
description: The public guide, plus the SDLC ontology, script conventions, checks, installs, releases, the remote skill lists, and the skill count, read on demand from AGENTS.md
schema_version: 3
tags:
  - area/ea
  - kind/wiki
  - status/open
date_created: 2026-09-26
date_updated: 2026-12-12
---

# Docs

> Content catalog. Read this first to find relevant pages
> **Total pages:** 51 | **Last updated:** 2026-12-12

`AGENTS.md` holds what every session needs. These pages hold procedures that only some tasks need, and the guide teaches readers who never open a terminal

## Wiki Map

### kind/guide

| File | Description |
|------|-------------|
| `guide/README.md` | Public tutorial in eight pages for readers who use a chat app such as ChatGPT or Claude: paste one sentence, then use the modes and skills |
| `guide-fr-ca/README.md` | The tutorial in Canadian French, in eight pages. It leads: new guide content lands here first, as `AGENTS.md` in this folder says |

### kind/idea

| File | Description |
|------|-------------|
| `ideas/references/2026-10-13-verify-and-diagnose/design.md` | Agreed design, distilled from Cindy Sridharan's debugging post: one workflow for a feature request and a bug, each project's verify loop, the new `diagnose` skill, adversarial review in `interrogate`, and edits to existing skills |
| `ideas/references/2026-10-13-verify-and-diagnose/plan.md` | Build order for that design, in phases that each end on a check |
| `ideas/references/2026-11-24-headchefs-shadcn/plan.md` | Build shadcn/ui controls once and reuse the standalone dashboard template on every data refresh |
| `ideas/references/2026-12-05-rwp-state-machines/leads.md` | Register of the state machines of `rolling-wave-planning` 4.1.0 and of 44 leads, written before the TLA+ models: states, transitions, actors, guards, GitHub signals, and what the graph script applied |
| `ideas/references/2026-12-05-rwp-state-machines/report.md` | Outcome of each lead after TLC and three reviews, 55 mutations with their traces, the replay of real issue timelines and plan commits, and the charts of the statechart skill |
| `ideas/references/2026-12-05-minestrone-merge-decision/leads.md` | Ledger of the leads on the batch merge decision of the `minestrone` route of `brigade-mode`, with the writers, readers and parity checks of each state variable |
| `ideas/references/2026-12-05-minestrone-merge-decision/report.md` | The TLA+ model of that merge decision: rules, TLC results, seeded bugs, the counterexamples of the route as written, the prose fix and the rule-by-rule comparison after it |
| `ideas/references/2026-12-05-minestrone-wave-cycle/leads.md` | Ledger of the Head Chef's wave cycle in the `minestrone` route of `brigade-mode`: state variables with their writers and readers, the leads and the outcome of each in phases B and C |
| `ideas/references/2026-12-05-minestrone-wave-cycle/report.md` | The wave-cycle model in TLA+, its counterexamples of the route as written, the route fix, the red and green runs, the seeds from git history, and the run of the new demo launch check on real plans |
| `ideas/references/2026-12-09-brigade-archive/README.md` | The CU1 routes of `brigade-mode` before `nachos`, with the replay tooling, the status model and the drafts that only they used, kept outside the skill; a table of what each version added and why |

### kind/doc

| File | Description |
|------|-------------|
| `ontology/README.md` | The SDLC ontology in five rungs: the canonical terms, relations and actors that skills share for delegation, planning, delivery and verification, and the skill that defines each term. Read before naming a lifecycle concept in a skill |
| `references/checks.md` | How `just check`, signoff, merge, commit hooks, and the manual CI workflow fit together, how a stack lands, and how to change them |
| `references/install-skills.md` | Profiles, the private clone, ownership, syncing this machine, and cutover for `just install-skills` |
| `references/pstack-sync.md` | Upstream pstack sync procedure, local adaptations, examined commits and integration history |
| `references/pstack-update-prompt.md` | Copyable prompt for implementing the recommended upstream pstack updates, preserved as shared in the conversation |
| `references/pstack-review-2026-12-12.md` | Review of upstream changes since the partial November sync, with integration priorities, evidence and coverage limits |
| `references/pstack-sync-2026-12-12/report.md` | Functional PStack integration, before and after evidence, behavior scenarios, retained adaptations and limits |
| `references/pstack-sync-2026-12-12/protocol.md` | Preregistered order, scenarios, controls and delivery gate for the bounded PStack update |
| `references/pstack-sync-2026-12-12/no-prose.md` | Claim inventory and verified metadata pruning in two named writing-for-agents references |
| `references/pstack-sync-2026-12-12/pairs.md` | Anonymized outputs for the independent judgment of Eval and Reframe decisions |
| `references/pstack-sync-2026-12-12/judgment.md` | Independent assessment of those outputs, with observable criteria and explicit evidence limits |
| `references/release.md` | Steps to publish a tagged release |
| `references/remote-skills-dev.md` | Generated list of the `dev` skills only |
| `references/remote-skills-general.md` | Generated list of the `general` skills only, for someone who never writes code |
| `references/remote-skills.md` | Generated name and description of every skill in `skills/`, grouped by kind with modes first, each with its routes and their descriptions, for agents that cannot load these skills |
| `references/script-conventions.md` | How to build a script that follows the output rule: flags, exit codes, how each kind of script adopts the contract, the cases to try, the shared code and tests, and the code kept for older machines |
| `references/script-output.md` | The output rule: what a script answers in one JSON line, its keys, how agents and scripts read it, and why each choice was made |
| `references/skill-count.md` | Generated count of skills per `authoring/` category and kind, to spot skills that appeared or vanished |
