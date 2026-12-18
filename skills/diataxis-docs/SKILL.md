---
name: "diataxis-docs"
id: "337106"
description: "Use when auditing, updating, or rewriting project documentation in native Markdown with Diátaxis and Docs-as-Code, capturing shipped changes, changelogs, or settled decisions, or verifying docs against primary sources. Use technical-writing alone for standalone prose such as a single README, RFC, or PR description."
kind: "dev"
---

# Diátaxis documentation

Audit, update, or rewrite project documentation in native Markdown with Diátaxis and Docs-as-Code, grounded in primary sources and verified against real behavior. Write the target documentation in the requested language, or match the repository's existing documentation language.

## Choose the mode

Pick one mode from the request before reading deeply or planning edits:

- **audit** leaves all files unchanged and returns evidence-backed classifications and recommendations
- **update** scopes work to a recent change, a single bounded artifact, a settled decision, or an existing changelog or release notes file without touching unrelated pages
- **rewrite** restructures or rewrites a documentation set across Diátaxis quadrants and pauses for approval before moving or deleting existing files unless full autonomy was explicitly granted

For a mixed request, resolve factual drift before consolidating duplicates. Keep a single-artifact refresh bounded to that artifact instead of turning it into a stale-doc sweep.

## Delegate to companion skills

Call companion skills by portable name and fall back cleanly when one is absent from the environment:

- Load `writing-for-agents` when creating, editing, or reviewing agent-facing files such as `AGENTS.md`, `CLAUDE.md`, or `SKILL.md`
- Load `technical-writing` and `unslop` for human or mixed documentation; if absent, keep one Diátaxis quadrant per page, write active plain prose, and cut filler
- Load `cookbook` and `schema-designer` when a procedure tracks states, prerequisites, approvals, partial mandates, or resume steps
- Load `blast-radius` when affected files, downstream impact, or canonical placement are unclear; if sources still conflict, preserve the conflict, list the candidate targets, and ask instead of guessing
- Load `review-loop` for an independent review of a structural rewrite when available

## 1. Inspect primary sources first

Start from whatever primary source defines ground truth in the target project before trusting existing prose:

- In software or technical repositories, read entry points, argument parsers, routes, exported interfaces, task runners such as `justfile`, `Makefile`, or `package.json`, configuration loaders, defaults, environment variables, schemas, exit codes, integration tests, and live `--help` output
- In non-code repositories such as business processes, editorial sites, or personal workflows, read authoritative records, policies, templates, configurations, and linked structured procedures
- In a Git workspace, capture the change baseline with `git status --short`, `git diff --stat`, `git diff`, and `git diff --cached` when staged changes matter; if no diff exists, state that explicitly and rely on other primary evidence
- Read existing documentation last as claims to verify against those primary sources, and list every inbound caller pointing to doc paths across `README.md`, `AGENTS.md`, ancestor `INDEX.md` files, CLI help strings, CI workflows, and source comments
- Read any existing `postmortem-*.md` only as input evidence; leave postmortems, incident reviews, and retrospectives outside this skill

## 2. Build the inventory and guardrails

- In **update** mode, check whether the diff or target actually changes documented behavior; if nothing needs changing, record an explicit `no-docs` decision with its reason instead of making a gratuitous edit
- For a settled architecture decision record in `explanation/`, capture context, alternatives, tradeoffs, and consequences while separating facts from interpretation; if the decision is still open, stop and hand back to planning instead of inventing a choice
- For a shipped change in a repository that maintains `CHANGELOG.md` or release notes, update that file in **update** mode when the change calls for it
- In **audit** and **rewrite** modes, classify each existing page as `keep`, `update`, `split`, `merge`, `move`, `redirect`, or `remove`
- Distinguish stale claims from older material that remains valid, preserve unique examples and domain terms when merging, and remove material only with evidence that it is wrong, duplicated, superseded, or intentionally retired
- Create only the Diátaxis quadrants the project actually needs rather than empty placeholder folders
- In **rewrite** mode, present the inventory and wait for approval before moving or deleting existing pages unless the caller already authorized autonomous execution

### Split example

**Input.** A single `docs/deploy.md` mixes why the project uses SQLite, every flag of `deploy`, and a production cutover procedure with approvals and recovery.

**Output.**

- `docs/explanation/sqlite-storage.md` explains the design choice and tradeoffs
- `docs/reference/cli.md` documents `deploy` flags from code or `deploy --help`
- `docs/how-to/deploy-to-production.md` frames the task and links by relative path to the structured procedure
- `cookbooks/deploy-prod.yml` holds the schema-validated steps, prerequisites, approvals, and resume rules

## 3. Write native Markdown and link structured procedures

- Write standard CommonMark or GitHub Flavored Markdown with relative forward-slash links and no generator-locked directives
- Keep one Diátaxis quadrant per file, splitting and linking where modes meet
- Keep one canonical source for every volatile fact by generating reference material from code or pointing to `--help`, schemas, or configuration files instead of copying options across pages
- Place stateful operational procedures in standalone YAML, JSON, or TOML files with their schema under `cookbook` and `schema-designer`, link them from `how-to/` without duplicating steps, and keep execution logs separate from instructions
- Update every inbound caller in `README.md`, `AGENTS.md`, ancestor `INDEX.md` files, code, or CI whenever a document path or heading changes

## 4. Verify objectively

Run every check that applies to the target project and record actual commands and outcomes:

- Execute every command, flag, and runnable snippet from tutorials and how-to guides in a clean environment against the current commit and confirm the exit code and output match the page; mark commands with external side effects as `not executed` and verify them by dry-run instead
- Run an automated link check with `lychee` or a local script across all Markdown files and repo callers to confirm zero broken relative links, zero dead anchors, and zero orphaned pages
- Confirm every symbol, file path, flag, environment variable, and default value in `reference/` matches `HEAD` verbatim
- Validate every linked structured procedure with `uvx check-jsonschema --check-metaschema` and `uvx check-jsonschema --schemafile`, parse it with the target format parser, check uniqueness of step IDs and internal references, and run the three independent simulations required by `cookbook`
- Run an independent cold-start check with a fresh worker that has no drafting history and reads only the updated documentation for a target tutorial or how-to task, without opening implementation code, to expose hidden prerequisites, logic gaps, or wrong outputs; for non-code workflows, run that cold-start check as a step-by-step dry-run

## 5. Fix loop and stop condition

- Fix each documentation defect surfaced by checks or the cold-start run, then rerun every affected check until it passes or a concrete blocker prevents progress
- Report real software or process defects exposed during verification separately instead of hiding them in prose
- Stop in **audit** mode once the evidence-backed inventory and recommendations are ready, and in **update** or **rewrite** mode once every applicable check passes or blockers are documented
- Return the final mode, file inventory or `no-docs` decision, verification commands with observed results, cold-start findings, exposed software or process defects, and any unverified gaps
