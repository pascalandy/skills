---
name: "diataxis-docs"
id: "337106"
description: "Use to set up, audit, reorganize or update project documentation for software, business processes or workflows. Covers the north-star, business case, decisions, test procedures, subject indexes, guides, references and release notes. Use technical-writing alone for standalone prose such as a README, RFC or PR description."
kind: "dev"
---

# Project documentation

Give each fact one home in the repository. Use the requested language or match the project's documentation. Read the project's instructions before choosing where to write.

## Choose the scope

- **Audit** — Leave files unchanged. [Map the requested material](references/repackage.md#map-existing-content) and report discrepancies with evidence. Run only read-only checks
- **Update** — Limit edits to the change, artifact or settled decision and its callers. Include the existing changelog or release notes when the change calls for it. If nothing documented needs to change, report `no-docs` with evidence and stop
- **Rewrite** — Set up a new project or reorganize the requested set. For existing material, follow [Repackage a project](references/repackage.md) before creating, moving or removing anything

A first project setup creates placeholders. A bounded update never triggers setup or migration. For a declared layout or an existing nonstandard tree, check [Conflicting layouts](references/repackage.md#conflicting-layouts) before writing.

## Establish the facts

1. Inspect primary sources before existing prose. Check entry points, interfaces, defaults, schemas, task runners, live help and tests. For non-code work, inspect policies, records, templates and procedures
2. When Git has a base revision, compare committed changes against the requested base or default branch. Use `git diff --stat <base>...HEAD` and `git diff <base>...HEAD`. Check `git status --short`, `git diff` and `git diff --cached` for local changes. If there is no diff or base, say so and use the other evidence
3. Verify existing claims against those sources. Find inbound links in indexes, repository instructions, README files, help text, CI and code
4. If placement or impact is unclear, use `blast-radius` when available. If sources still conflict, preserve the conflict, list the candidate targets, and ask before changing the disputed claim

## Choose a destination

Use the [project structure and routing table](references/structure.md) for setup, classification or a new page. For a specific task, read its instructions.

- For the project’s purpose, vision, requirements, principles or durable choices, [write the north-star with the product manager (PM)](references/north-star.md). Never approve a page yourself
- For repeatable checks of user goals, [write test procedures](references/test-procedures.md). If the request could mean automated tests, settle the scope first
- For plans, ideas or a glossary, follow the [ownership rules](references/structure.md#planning-and-glossary). Missing companion tools do not block other documentation

## Set up or check a project

Check `uv --version` ([install uv](https://docs.astral.sh/uv/getting-started/installation/)). From this skill's directory, run the [project script](scripts/project_docs.py) with the absolute project root. See its help for languages and multiple subjects.

```sh
uv run scripts/project_docs.py --help
uv run scripts/project_docs.py /path/to/project
```

If the check finds retired directories, stop before setup. [Map the existing content](references/repackage.md#map-existing-content) and confirm permission to apply the mapping. If permission is missing, report the proposed mapping and leave the tree unchanged.

For setup only, preview with the chosen language and subjects. Check the paths, then repeat the same command without `--dry-run`.

```sh
uv run scripts/project_docs.py --init --dry-run /path/to/project
```

Setup creates missing paths only. Reconcile existing indexes by hand. Use the north-star instructions to fill what the evidence supports. Offer to resolve gaps with the PM.

The default check writes nothing. It reports north-star problems and page statuses, missing shared files, invalid procedures and retired directories. If the report omits QA details, rerun the check with `--verbose` to see them on stderr. Read `approved` as the north-star verdict alone. A valid draft passes the check without approval. Report which pages still need review. The checker cannot establish consent, factual accuracy, placement by meaning or link reachability.

## Write and maintain

- Use native Markdown and relative links with forward slashes. Preserve existing voice, frontmatter and publishing conventions in updates. Split mixed pages only within an authorized rewrite
- Use plain labels such as “page type”. Never name or teach the [method](#credit) or this skill in project files, including instructions, configuration, messages and comments. Skill catalogs may name it. Report existing mentions in audits. Reword them in edited files or throughout an authorized rewrite
- Keep volatile facts at their source. Generate reference material or link to schemas, configuration and live help. Repair all affected callers and index entries when paths or headings change
- For agent instructions, use `writing-for-agents` if available. For human or mixed prose, select the page type and subject here first. Run `technical-writing` (or `unslop` if unavailable), then `writing-standard` once. Its wording rules take precedence. If a companion is missing, use active, plain prose
- For stateful operations, use `cookbook` and `schema-designer` when available. Preserve existing JSON, YAML or TOML contracts. In audits, use only their design and validation rules

## Verify and finish

1. Run the documentation check and applicable project checks. Compare reference claims, paths, symbols, flags and policy rules directly with their sources
2. Check links and heading fragments automatically with a project checker, `lychee` or a local script. Check reachability separately from the project's entry points
3. For changed guides and tutorials, run each safe command and snippet in a clean environment. Compare exit codes and output. For external effects, use a dry run and report the real action as unexecuted
4. For structured procedures, check the schema against its metaschema and parse each file. Validate the files, IDs and references. If the project lacks a validator, use `uvx check-jsonschema --check-metaschema` and `uvx check-jsonschema --schemafile`. Simulate partial permission, interruption and an already completed action
5. For changed guides, tutorials and procedures, have a fresh reader use only the docs. Use this walkthrough for the plain-language check too. If independent work is unavailable or disallowed, walk through the steps yourself and report missing independence. For a structural rewrite, use `review-loop` when available and authorized

In an audit, stop after reporting findings and recommendations. Otherwise fix in-scope defects and repeat affected checks until they pass or a concrete blocker remains. Report the mode, file inventory, commands and outcomes, walkthroughs, unverified gaps and product defects. In updates, report unrelated failures separately without expanding scope.

## Credit

The distinction between reader needs draws on [Diátaxis](https://diataxis.fr/) by Daniele Procida. Keep this credit here.
