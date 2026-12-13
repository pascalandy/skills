# Skill management

`authoring/` is the skill source. `skills/` is generated output committed for GitHub readers

## Change a skill

Before creating, editing, renaming, or removing a skill or its supporting files, follow [writing-great-skills](authoring/matt/writing-great-skills/SKILL.md) using the local [writing-for-agents](authoring/matt/writing-for-agents/SKILL.md). This file decides where the skill lives and how it ships

Run `skill-impact` once before the first edit if available in the workspace or skill catalog. Otherwise use this checkout alone

- Before editing, record the rule and who owns it. Read the [SDLC ontology](docs/ontology/README.md) for relevant terms, relations, actors, and defining skills. Search `AGENTS.md` and `authoring/` for old and proposed names. Trace direct callers and relevant indirect paths. A reference points to data or a convention. A skill call asks for work
- After editing, repeat the search and check the actual decisions against the starting text. Include callers of removed names. For wording alone, verify the same rule still applies

In either case, prepare a short **Impact** section for the PR or final report. Name the changed and preserved decisions, cite the affected callers or search scope, and give the checks and results. Flag exceptions, uncertainties, and any next check. Use only public evidence in this repository

Never set `disable-model-invocation: true` in skill frontmatter or `policy.allow_implicit_invocation: false` in Codex metadata. Agents may invoke skills when relevant

1. For skill content, edit only the skill's package in `authoring/`, including supporting files. Even when working from `skills/<skill-name>/`, never edit generated files directly
2. Run `just compile-skills`, then `just remote-skills`; if compiling fails, rerun `just compile-skills --debug`
3. Review and commit the source and generated output together. The output includes `docs/references/skill-count.md`, the skills per category and kind; confirm each count change matches the skills you added, removed, or moved. Write commit subjects and PR titles in the `commit` skill's format, such as `🧰 skill: <skill>: <subject>`; issue titles keep the retro playbooks' `type(scope): subject`

The compile script maps each package, a folder with a root `SKILL.md` at `authoring/<category>/<skill-name>/` or `authoring/<skill-name>/`, to `skills/<skill-name>/`. It includes supporting files, excludes ignored local artifacts, and fails on duplicate skill names, a package inside another package, or files outside a package

`SKILL.md` frontmatter string values use double quotes; `just check-frontmatter` enforces it

`SKILL.md` frontmatter sets `kind: "general"` when someone who never writes code would ask for the skill, and `kind: "dev"` otherwise. A `general` skill must not need a `dev` skill to run. When `kind` is missing, compiling publishes `kind: "unknown"` and no check fails; `docs/references/remote-skills.md` lists those skills under Unknown

A mode is a skill named `*-mode` with a `playbooks/` folder of routes; `just remote-skills --help` gives the rules it enforces. Set `role: "helper"` on a skill that other skills call more often than Pascal does, so the remote lists show it last

Set `configuration-is-needed: true` in a skill's frontmatter when a public user must set something up before it works, such as a key read from Pascal's keyring, a private service, or a folder on his machine; put it in a route's playbook instead when only that route needs it. A public tool whose install the skill documents does not count. Omit the key otherwise. No script reads it; `rg -l 'configuration-is-needed' authoring` lists the flagged files

Set `api-key` in the same place when the skill reads an API key or token, even on an optional path. Its value names the keyring entry that holds each key, read with `--user=api_key`, separated by commas, such as `"deepgram"` or `"TRELLO_API_KEY, TRELLO_TOKEN"`. A login such as `codex login` does not count. Omit the field otherwise. `just api-keys-validation` checks that this machine's keyring holds every entry; `rg '^api-key:' authoring` lists each skill and its entries. A skill that reads its key from fnox sets no `api-key`; its docs name the fnox key and point to `docs/operations/secrets.md` in pascalandy/dotfiles

`scripts/tests/test_skill_invocation.py` checks every authored skill for metadata that disables agent invocation

If generated output is wrong, fix `authoring/` or the compile script, then rerun `just compile-skills`

Repository-wide scripts live in `scripts/`; skill-specific scripts stay in the package's `scripts/` and travel with the skill. The `justfile` exposes routine operations

## Python execution

Use `uv` for all Python runs, checks, and dependency changes, including skill-local scripts. Never invoke `python3` or bare `python` directly. Scripts in `scripts/` have a PEP 723 block; run them with `uv run scripts/<name>.py`. See the [Python sub-skill](authoring/andy/coding-language/references/Python/MetaSkill.md)

## Checks

- Use plain `just check` for routine work and signoff. The manual CI workflow uses `just check --sweep` to run unrelated suites too. A failure names the `just check --only NAME` to rerun
- `just check` always runs direct repository validators and three cheap project-rule tests, then selects other root tests and skill checks by changed inputs. Root tests use named `test-<stem>` checks; skill tests belong in their authoring package. See [checks](docs/references/checks.md) and [script conventions](docs/references/script-conventions.md) for routing details
- `main` merges a PR only when its head commit carries a green `signoff` status; GitHub Actions runs only to publish a release, as [Manual CI workflow](docs/references/checks.md#manual-ci-workflow) says. After pushing a PR branch, run `just signoff`, then merge one PR with `gh pr merge --squash`, or with the `merge` recipe that a machine's local recipes add. A stack lands with `gh stack merge`, as [Land a stack](docs/references/checks.md#land-a-stack) says. Never merge with `gh pr merge --admin`
- Run `lefthook install` once per clone. To reproduce a pre-commit failure, run its `just` recipe
- When `just` is not installed, use `uvx --from rust-just just <recipe>`

## Install skills

With a private root, `just install-skills` also copies fleet's instruction masters into the five harness files and the projects folder. Change those masters in a skills-private worktree and PR; the installed files are copies. [Install skills](docs/references/install-skills.md#agent-instructions) describes their destinations, backups, and conflicts

`just install-skills` compiles current public `authoring/`, including uncommitted and branch-only changes, then installs the selected skills and `commands/*.md` into Pascal's live agents. `just sync` pulls first, then pulls `skills-private/`, the clone of the private repository `pascalandy/skills-private` beside the main checkout. Change a private skill in a worktree of that repository and a PR, never in the clone. The justfile imports a machine's own recipes from `~/.config/skills/local.just` when it exists. Keep each machine's main checkout on `main` and do branch work in a worktree. Otherwise run apply or `sync` only when Pascal asks; `--dry-run` and `--check` preview without writing. Before any other install work, read [install skills](docs/references/install-skills.md)

## Read on demand

[docs/INDEX.md](docs/INDEX.md) lists every reference page with one line on what it holds

- Before naming a software-lifecycle concept in a skill, such as an actor, a delegation, a plan level, a delivery step or a verification, read the [SDLC ontology](docs/ontology/README.md) and write its canonical term
- Before writing or changing a script in `scripts/` or a skill's `scripts/`, read [script conventions](docs/references/script-conventions.md)
- Before changing `docs/guide/` or `docs/guide-fr-ca/`, read [docs/AGENTS.md](docs/AGENTS.md)
- Before adding or changing a check, hook, or CI step, or when `just signoff` or a merge is refused, read [checks](docs/references/checks.md)
- After changing `compile_skills.py`, `remote_skills.py`, `install_skills.py`, `discover_skills.py`, or a module they import in `scripts/`, load `verify-skills` and run it before `just signoff`
- To release, follow [release](docs/references/release.md). Never move or delete a pushed tag
