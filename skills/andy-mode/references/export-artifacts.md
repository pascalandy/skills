---
name: sdlc-pa artifact export
description: Shared artifact export protocol for PA artifacts
tags:
  - area/ea
  - kind/doc
  - status/open
  - bucket/sdlc-pa
date_created: 2026-05-04
date_updated: 2027-01-01
---

# PA artifact export

## Project work

Use the project destination when the user wants to record or change project work.

For a change to the vision or a durable decision, follow `diataxis-docs` for approval and existing layouts. If that skill is unavailable, return the proposed text in the reply.

For ideas and plans, follow `brigade skill plan`. If Brigade is unavailable or the project does not use it, return the finished text in the reply and name the blocker. Never write a substitute plan or an ideas folder.

- For a backlog idea, write the next unused `docs/plan/waves/W8xx.json` from W801 through W899 with `"draft": true`. Run `brigade plan check <wave>` with the draft’s ID. Warnings do not block capture. Only these backlog drafts are exempt from the north-star check
- Before writing each new ordinary wave, even a draft, check the north-star with `diataxis-docs`. Require zero problems and PM approval of the business case, vision and principles. If either condition fails, report each gap, offer to complete the north-star with the PM and stop

## Export root resolution

Use the following rules for a report or a requested copy. Exporting a copy leaves project records unchanged.

For an explicit file path, use its directory and filename unchanged. Skip dated folder creation and filename generation. Otherwise, take the first available root.

1. A directory the user specifies
2. `exports.root` in `.sdlc-pa.yml`, then `exports.public_default_root` in the same file
3. Project instructions such as `AGENTS.md`
4. `~/projects/.reports/<repository>` using the repository name across worktrees, or `~/projects/.reports/_general` outside a repository

Group related exports in one dated folder under that root.

## Shared path variables

For a directory destination, resolve these variables before writing the artifact.

| Variable | Rule |
|---|---|
| `export_root` | First available root above |
| `entry_slug` | 2-4 word kebab-case title |
| `export_date` | Resolve by running `date '+%Y-%m-%d'` |
| `export_dir` | `export_date-entry_slug/` |
| `artifact_kind` | Prefix for the exported copy, such as `idea` or `code-quality-audit` |
| `export_file` | From `exports.artifact_files.<artifact_kind>` when configured; otherwise `artifact_kind-entry_slug.md` |
| `export_path` | `export_root/export_dir/export_file` |

## Slug and folder rules

1. Prefer a strong user-provided title.
2. Otherwise derive a conservative slug from the request or artifact topic.
3. Use lowercase kebab-case.
4. Use 2-4 meaningful words.
5. Do not include the artifact kind in the slug unless it is part of the actual topic.
6. If a dated folder already exists for the same `entry_slug`, reuse that folder so related artifacts stay together.
7. If multiple folders match the same `entry_slug`, reuse the one containing the source artifact for this run. If none is obvious, choose the newest matching folder and state that choice.
8. If no matching folder exists, resolve today's date by running `date '+%Y-%m-%d'`, then create `export_date-entry_slug/`.
9. Resolve the slug and folder before editing or writing the artifact.

## Worked example

Requested copy of the vision for "cron retry policy" when `date '+%Y-%m-%d'` returns `2026-05-04`:

- `entry_slug`: `cron-retry-policy`
- `export_date`: `2026-05-04`
- `export_dir`: `2026-05-04-cron-retry-policy/`
- `artifact_kind`: `vision`
- `export_file`: `vision-cron-retry-policy.md`
- `export_path`: `<export_root>/2026-05-04-cron-retry-policy/vision-cron-retry-policy.md`

A later export of the architecture for the same idea reuses the dated folder and writes `architecture-cron-retry-policy.md` alongside the vision file.

## Export order

For exports to a root, follow these steps.

1. Determine whether this invocation must export an artifact.
2. Resolve `entry_slug`.
3. Resolve `export_date` with `date '+%Y-%m-%d'` when creating a new folder.
4. Resolve `export_dir`, `artifact_kind`, `export_file`, and `export_path`.
5. Produce the artifact content according to the skill's own workflow.
6. Write the artifact to `export_path`.
7. Only after writing, return:
   - folder path
   - file path
   - final slug
   - recommended next workflow move

## Artifact profiles

| Skill or route | Exports? | `artifact_kind` | Export behavior |
|---|---:|---|---|
| `idea` route | On request or outside a project | `idea` | Captures rough idea with minimal editing |
| `figure-it-out` in planning-only mode | Optional | `impl-plan` | Use this local profile when a durable slice plan is requested as an exported copy |
| Separate `poteto-mode` delivery session | No by default | n/a | Implements and verifies through the matching playbook; recommends documentation or postmortem capture when needed |
| `interrogate` | Rare / optional | `code-quality-audit` | Export only when the user asks for a reusable deep code-quality audit artifact |
| `glossary` route | No lifecycle artifact by default | n/a | Use `domain-ontology` for the repository’s canonical glossary. Use the route’s templates for standalone exports and skill glossaries |

## Handoff rule

A skill must not hand off to a later lifecycle phase until its mandatory artifact has been written.

Examples:

- A requested architecture artifact must be delivered before handing off to implementation; `architect` owns its design-package format.
- `figure-it-out` may hand off to a separate `poteto-mode` delivery session without export when the user wants to implement directly from `architect`.

## Skill-local export sections

Individual skills and playbooks should not duplicate the full export protocol. Keep only the pointer to this file and any skill-specific content workflow notes.
