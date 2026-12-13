---
name: "docs"
description: "Choose a capture or maintenance mode for one bounded documentation job."
---

# Choose a documentation mode

Route by the requested result. Load only the primary mode at first. If the user says "fix our docs" and the target or problem is unclear, clarify it within `docs` before choosing a mode.

| Job | Requested result | Mode |
|---|---|---|
| Capture | Document a recent change or fix, sync docs with what shipped, write release notes, or update a changelog | [ChangeCapture](ChangeCapture/MetaSkill.md) |
| Capture | Record a settled decision in an ADR or explain the reasons, rejected alternatives, tradeoffs, and consequences | [RationaleCapture](RationaleCapture/MetaSkill.md) |
| Capture | Create or refresh a current reference for one module, workflow, page, board, or note set | [ArtifactDocumenter](ArtifactDocumenter/MetaSkill.md) |
| Maintenance | Audit existing docs against current evidence, refresh stale claims, or decide what still holds | [DriftRefresh](DriftRefresh/MetaSkill.md) |
| Maintenance | Merge duplicate guides, condense repeated notes, or prune obsolete material once the canonical source is clear | [ConsolidationPass](ConsolidationPass/MetaSkill.md) |
| Maintenance | Repair frontmatter, indexes, routing, taxonomy, placement, cross-references, or navigation | [StructureGovernance](StructureGovernance/MetaSkill.md) |

For a changed module, choose `ChangeCapture` when the reader needs the change and `ArtifactDocumenter` when the reader needs the current interface. For overlapping docs, resolve uncertain claims with `DriftRefresh` before consolidation. Start with `StructureGovernance` only if structure is the objective or blocks the other work.

## Outside this route

- For postmortems, incident reviews, retrospectives, lessons learned, or durable feedback capture, state that the request falls outside `docs`. Leave existing postmortems intact.
- For discovery, product direction, unresolved decisions, architecture, or implementation plans, hand off to `architect` or `figure-it-out`.
- For implementation or bug fixes, use a separate `poteto-mode` delivery session with the Feature or Bug fix playbook.
- For glossary creation, terminology ownership, or canonical vocabulary, use the `glossary` route.

If the required handoff is unavailable, report the scope limit and stop.
