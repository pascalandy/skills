---
description: "Update documentation for changes, decisions, and artifacts or clean up existing docs by fixing drift, duplicates, frontmatter, and structure."
---

# Update or maintain documentation

Use `andy-mode ; docs` for one bounded job. You can batch related changes at the end of a session or day.

## Choose the job

1. Restate the objective and target. Read `references/docs/ROUTER.md` to check scope and select exactly one primary mode. Name it before planning edits. Follow its instructions and the matching workflow below.
2. Inspect project instructions, the target, nearby canonical pages, indexes, maps, frontmatter, links, and backlinks. Identify the strongest evidence and the canonical owner before drafting, merging, or recommending removal.
3. If the target, current state, dependencies, impact, validation, or relevance of an artifact is unclear, reload `$blast-radius` and use its scope judgment. If sources conflict, follow the stronger evidence. If authority or placement remains ambiguous, preserve the conflict, show the candidates, and ask before editing.

## Fit the document to its purpose

Limit changes to the target and directly affected references. Prefer the existing canonical page. Preserve its structure, voice, terminology, taxonomy, frontmatter, and link conventions unless the request calls for a change. Flag assumptions and missing evidence.

Choose what to emphasize by what the reader needs to do. Adapt the language and detail to the audience.

- **Perform a task** — Give prerequisites, ordered steps, a way to verify success, and when to stop or recover
- **Look something up** — Lead with the answer and group details by the terms readers search for
- **Learn** — Walk through a concrete example before introducing variations
- **Understand a decision** — Record the choice, constraints, alternatives, and consequences

Keep the essentials together. Give each rule one home. Link to optional details where they matter and say when to read them.

When creating, editing, or reviewing instructions or references for agents, use `$writing-for-agents` for wording and validation. Apply skill-specific checks only to skills. Follow the active `docs` mode and this playbook for workflow, checkpoints, exports, Wiki Map checks, and reporting.

## Capture a change, decision, or artifact

For `ChangeCapture`, `RationaleCapture`, or `ArtifactDocumenter`, gather evidence before drafting.

- Inspect the artifact and existing documentation. In a Git workspace, run `git status --short`, `git diff --stat`, and `git diff` for relevant paths. Include `git diff --cached` when staged changes matter. State when there is no diff or no Git workspace.
- Identify local filesystem targets, including any separate artifact the user explicitly asks to export through `references/docs/export-artifacts.md`. Before writing, record each target's bounded documentation or workspace root, paths, and ancestor indexes. Preserve the original contents of affected `INDEX.md` files so moves and deletions remain verifiable.

### Documentation update loop

1. Draft the smallest durable update the evidence supports. Keep guesses about intent and future plans out of the facts.
2. For agent-only documents, skip prose tightening and go straight to step 3. For human or mixed audiences, reload and use `andy-mode ; write-with-clarity` ([write-with-clarity.md](write-with-clarity.md)) to tighten the prose while preserving facts, rationale, scope, and placement.
3. Apply, propose, or export the update as requested. Check accuracy, canonical placement, duplication, and cross-references against the evidence and documentation map before running the Wiki Map prefilter.

### Wiki Map prefilter after capture

Only after verification passes, account for every documentation target created, changed, moved, or deleted by this job.

- If nothing was written, report `not run: no documentation targets changed`.
- For each non-local target, report `not applicable: no local filesystem Wiki Map surface`. Stop the postflight if no local targets remain.
- For each local target, compare its pre-write and current paths within the bounded root. Inspect every ancestor `INDEX.md` and the target itself if it is `INDEX.md`. An index qualifies if its frontmatter contains `kind/wiki`. Otherwise, require `schema_version` in frontmatter plus either `wiki_type: collection` in frontmatter or a `references/` directory beside the index.
- For each local target without a candidate, report `skipped: no Wiki Map boundary`.
- Only now, if candidates remain, load `references/docs/WikiMapPostflight.md` for those candidates. Obtain a result for every candidate boundary.

## Maintain existing documentation

For `DriftRefresh`, `ConsolidationPass`, or `StructureGovernance`, keep the work within existing documentation. Use a secondary maintenance mode only when evidence shows a second concern within scope. Explain why before loading it.

1. Compare claims with current code, configuration, artifacts, decisions, or user evidence. Distinguish stale content from older material that remains valid. For `StructureGovernance`, follow its Wiki Map detection step before planning repairs. Load `references/docs/WikiMapStructure.md` only for a detected boundary.
2. Classify each item as keep, update, consolidate, move, cross-link, or remove. Preserve unique examples, decisions, language, and domain terms. Keep distinct concepts separate. Retain intentional duplication only with a reason and a cross-link strategy.
3. **Checkpoint before edits.** Restate the classifications and risky assumptions. Remove material only with evidence that it is wrong, duplicated, superseded, or intentionally retired. Preserve uncertain material and report the open question.
4. Apply the smallest authorized repairs. For an audit, return recommendations. Treat new documentation and any unrequested redesign as separate work.
5. Verify the result against the objective. Recheck affected frontmatter, indexes, routes, anchors, links, backlinks, and wiki links. Report any check you could not complete.

## Export and report

Default to the canonical target. Only if the user explicitly requests a separate lifecycle artifact about the update or cleanup, follow `references/docs/export-artifacts.md`; for capture jobs, resolve, write, and verify that export before the Wiki Map prefilter.

Other skills may read `references/docs/export-artifacts.md` directly for paths and profiles or `references/docs/eval-rubric.md` for an explicitly requested scored evaluation. Resolve both from this skill's directory. Each caller keeps its own scope, execution method, and export trigger. Reading either reference neither starts this workflow nor authorizes additional writes.

Use the selected mode's output format. After significant edits, summarize the target, evidence, changes, affected links, and unknowns before closing. Include files changed or proposed and any scope judgment. For capture, include the Wiki Map result. For maintenance, include the mode, classifications, actions, and structural effects.

Recommend the next step. Continue only with the user's next target, requested handoff, or scope question. Stop on the user's signal.
