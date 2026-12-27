---
name: "diataxis-docs"
id: "337106"
description: "Use when auditing, updating, or rewriting documentation for code, business processes, or workflows in native Markdown organized by subject and page type, capturing shipped changes, changelogs, or settled decisions, or verifying docs against primary sources. Use technical-writing alone for standalone prose such as a single README, RFC, or PR description."
kind: "dev"
---

# Project documentation

Audit, update, or rewrite documentation for software, business processes, or workflows in native Markdown, kept in the repository with the work it describes, grounded in primary sources and verified against real behavior. Write the target documentation in the requested language, or match the repository's existing documentation language.

## Page types

Every page has one type, chosen by what the reader needs:

| Type | Folder | The reader wants to |
| --- | --- | --- |
| Tutorial | `tutorial/` | Learn by doing |
| How-to guide | `how-to/` | Complete a task |
| Reference | `reference/` | Look up a fact |
| Explanation | `explanation/` | Understand why |

These are plain requirements, and the documentation shows them through its folders, section headings, and plain labels. Never name or explain the method in [Credit](#credit), or this skill, in a project file: pages, `README.md`, `AGENTS.md`, code comments, tool messages, and configuration keys. Say "page type" in the documentation's language, never "quadrant". Skills and skill catalogs may name this skill.

For mentions already in the project, leave dated journals and archives as they are in every mode. Otherwise:

- **audit** reports them
- **update** rewords them in the files it edits, and reports others it comes across without searching for more
- **rewrite** rewords every one in scope

## Choose the mode

Pick one mode from the request before reading deeply or planning edits:

- **audit** leaves all files unchanged, runs applicable read-only checks, and returns evidence-backed classifications and recommendations
- **update** scopes work to a recent change, a single bounded artifact, a settled decision, or an existing changelog or release notes file without touching unrelated pages
- **rewrite** restructures or rewrites a documentation set by subject and page type and pauses for approval before moving or deleting existing files unless full autonomy was explicitly granted

For a mixed request, resolve factual drift before consolidating duplicates. Keep a single-artifact refresh bounded to that artifact instead of turning it into a stale-doc sweep.

## Delegate to companion skills

Call companion skills by portable name and fall back cleanly when one is absent from the environment:

- Load `writing-for-agents` when creating, editing, or reviewing agent-facing files such as `AGENTS.md`, `CLAUDE.md`, or `SKILL.md`
- For human or mixed documentation, work in this order, so that nothing rewords the text after `writing-standard`. If a skill is absent, keep one type per page, write active plain prose, and cut filler:
  1. Settle the [page type](#page-types), which overrides the document type decision (PL_04) of `writing-standard`
  2. Settle the subject, only when the documentation covers several, with the [subject layout](#subject-layout)
  3. Load `technical-writing`, which applies `unslop` once. Load `unslop` directly only if `technical-writing` is unavailable
  4. Run `writing-standard` once within the chosen mode. STE wins over `unslop`. Use the cold-start check in [Verify objectively](#4-verify-objectively) for PL_14 when applicable
- Load `cookbook` and `schema-designer` when authoring or updating a procedure that tracks states, prerequisites, approvals, partial mandates, or resume steps; during **audit** mode or on existing JSON or TOML procedures, apply only their design and validation rules without starting a new YAML authoring flow
- Load `blast-radius` when affected files, downstream impact, or canonical placement are unclear; if sources still conflict, preserve the conflict, list the candidate targets, and ask instead of guessing
- Load `review-loop` for an independent review of a structural rewrite when available

## 1. Inspect primary sources first

Start from whatever primary source defines ground truth in the target project before trusting existing prose:

- In software or technical repositories, read entry points, argument parsers, routes, exported interfaces, task runners such as `justfile`, `Makefile`, or `package.json`, configuration loaders, defaults, environment variables, schemas, exit codes, integration tests, and live `--help` output
- In non-code repositories such as business processes, editorial sites, or personal workflows, read authoritative records, policies, templates, configurations, and linked structured procedures
- In a Git workspace, capture both committed branch changes and local working-tree changes with `git diff --stat <base>...HEAD` and `git diff <base>...HEAD`, using the requested base or the merge-base with the default branch, alongside `git status --short`, `git diff`, and `git diff --cached` when staged changes matter; if neither range nor working tree has a diff, state that explicitly and rely on other primary evidence
- Read existing documentation last as claims to verify against those primary sources, and list every inbound caller pointing to doc paths across `README.md`, `AGENTS.md`, ancestor `INDEX.md` files, CLI help strings, CI workflows, and source comments
- Read any existing `postmortem-*.md` only as input evidence; leave postmortems, incident reviews, and retrospectives outside this skill

## 2. Build the inventory and branch

- In **update** mode, check whether the inspected diff or target changes documented behavior; if nothing needs changing, record an explicit `no-docs` decision with its evidence and stop without entering steps 3 to 5
- For a settled architecture decision record on an explanation page, capture context, alternatives, tradeoffs, and consequences while separating facts from interpretation; if the decision is still open, stop and hand back to planning instead of inventing a choice
- For a shipped change in a repository that maintains `CHANGELOG.md` or release notes, update that file in **update** mode when the change calls for it
- In **audit** and **rewrite** modes, classify each existing page as `keep`, `update`, `split`, `merge`, `move`, `redirect`, or `remove`
- Distinguish stale claims from older material that remains valid, preserve unique examples and domain terms when merging, and remove material only with evidence that it is wrong, duplicated, superseded, or intentionally retired
- Use the four [page type](#page-types) folders in every layout. A subject is an independent service, machine, product area, or routine. When `docs/` covers several subjects, nest the type folders inside each subject as in the [subject layout](#subject-layout); when it covers one, put them directly under `docs/`
- When the repository declares a different layout, such as in `AGENTS.md`, keep it for the current work and propose migrating to this one, including the declaration. Migrate only when the request asks for it or after explicit approval; autonomy granted for a rewrite does not cover it, so finish in the declared layout and put the proposal in the report
- In **update** mode, keep the layout already in place, including for a new page, and report a mismatch with the page type layout as a recommendation
- Create only the pages and type folders each subject actually needs rather than empty placeholders
- In **audit** mode, skip step 3, run only applicable read-only checks from step 4, and report findings and recommendations without editing files
- In **rewrite** mode, present the inventory and wait for approval before moving or deleting existing pages unless the caller already authorized autonomous execution

### Subject layout

```text
docs/
├── INDEX.md
├── billing/
│   ├── INDEX.md
│   ├── how-to/
│   │   └── issue-refund.md
│   ├── reference/
│   │   └── api.md
│   └── refund.yml
└── search/
    ├── INDEX.md
    └── explanation/
        └── ranking.md
```

- Give each subject one folder directly under `docs/`. Keep only its `INDEX.md`, type folders, structured procedures with their schemas and journals, and configuration files at the subject root
- Put every other page in its type folder, even when the subject has only one page
- Use these four folder names in any documentation language. Name the file for its topic without repeating the subject or type: `billing/how-to/issue-refund.md`, not `billing/how-to/how-to-issue-refund.md`
- In each subject's `INDEX.md`, link every page under one section per type present, titled in the documentation's language, such as "How-to guides" or « Guides pratiques ». A short table that routes urgent symptoms or alerts can come first
- Keep `docs/INDEX.md` as the only page at the `docs/` root. Group subjects by family there with sections, not extra folders
- Never create or keep a catch-all `references/` folder: move each of its pages to its subject and type folder
- Leave existing folders of dated ideas, logs, or journals in place. A work plan fits no page type: report it with a suggested destination, such as its ticket, instead of filing it under `explanation/`
- If the repository has a docs validator, recommend enforcing this layout there so it lasts

### Split example

**Input.** In a repository documenting one subject, a single `docs/deploy.md` mixes why the project uses SQLite, every flag of `deploy`, and a production cutover procedure with approvals and recovery.

**Output.**

- `docs/explanation/sqlite-storage.md` explains the design choice and tradeoffs
- `docs/reference/cli.md` documents `deploy` flags from code or `deploy --help`
- `docs/how-to/deploy-to-production.md` frames the task and links by relative path to the structured procedure
- `cookbooks/deploy-prod.yml` holds the schema-validated steps, prerequisites, approvals, and resume rules

## 3. Write native Markdown and link structured procedures

Enter this step only for authorized edits in **update** or **rewrite** mode:

- During targeted **update** edits, preserve each existing page's structure, voice, terminology apart from the [method name](#page-types), required site frontmatter, and publishing conventions; flag pages that mix types or generator lock-in as a recommendation instead of restructuring or converting without authorization
- For new pages and authorized **rewrite** work, write standard CommonMark or GitHub Flavored Markdown with relative forward-slash links, no generator-locked directives, and one page type per file, placed according to the layout chosen in step 2, splitting and linking where types meet
- Keep one canonical source for every volatile fact by generating reference material from code or pointing to `--help`, schemas, or configuration files instead of copying options across pages
- Place stateful operational procedures in standalone YAML, JSON, or TOML files with their schema, preserving an existing format contract when one already exists, link them from how-to pages without duplicating steps, and keep execution logs separate from instructions
- Update every inbound caller in `README.md`, `AGENTS.md`, ancestor `INDEX.md` files, code, or CI whenever a document path or heading changes

## 4. Verify objectively

Run every check that applies to the target project and record actual commands, tool availability, and outcomes:

- Execute every command, flag, and runnable snippet from affected tutorials and how-to guides in a clean environment against the active working state and confirm the exit code and output match the page; mark commands with external side effects as `not executed` and verify them by dry-run instead
- Run an automated link and heading-fragment check with `lychee` or a local script across affected Markdown files and repo callers; assess page reachability separately from declared entry points such as `README.md` or a root `INDEX.md`, and in **update** mode report unrelated pre-existing link errors or orphans without expanding the authorized edit scope
- Confirm every symbol, file path, flag, environment variable, default value, or policy rule in any reference page, regardless of directory name, matches the active working state or authoritative project records verbatim
- Validate both the schema metaschema and every affected structured procedure with the project's validator first, falling back to `uvx check-jsonschema --check-metaschema` and `uvx check-jsonschema --schemafile` after confirming `uv --version`, and report an explicit validation gap when no validator is available; parse the procedure with the target format parser, verify uniqueness of step IDs and internal references, and have a fresh worker without drafting history dry-run three simulations covering a partial mandate, an interruption, and an already-completed operation, or run them sequentially and report missing independence as unmet when delegation is unavailable
- Run an independent cold-start check for affected tutorials, how-to guides, or structured procedures with a fresh worker that has no drafting history and reads only the updated documentation without opening implementation code, running a step-by-step dry-run for non-code workflows; mark changelog-only, pure reference, or rationale-only updates as inapplicable, and when delegation is unavailable or disallowed, run the walkthrough sequentially and report missing independence as unmet

## 5. Fix loop and stop condition

Enter the fix loop only for authorized edits in **update** or **rewrite** mode:

- Fix each in-scope documentation defect surfaced by checks or the cold-start run, then rerun every affected check until it passes or a concrete blocker prevents progress
- Report real software or process defects exposed during verification separately instead of hiding them in prose
- Stop in **audit** mode once the evidence-backed inventory and read-only findings are ready, in **update** mode immediately after a `no-docs` decision, and in **update** or **rewrite** mode once every applicable check passes or concrete blockers are documented
- Return the final mode, file inventory or `no-docs` decision, verification commands with observed results, cold-start findings or applicability status, exposed software or process defects, and any unverified gaps

## Credit

The four page types come from [Diátaxis](https://diataxis.fr/) by Daniele Procida. This credit stays in this skill.
