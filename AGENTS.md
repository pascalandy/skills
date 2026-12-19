# Skill management

`authoring/` is the skill source. `skills/` is generated output committed for GitHub readers. Never edit generated files in `skills/` directly; fix `authoring/` or `scripts/compile_skills.py` and recompile.

## Change a skill

Before creating, editing, renaming, or removing a skill or its supporting files, follow [writing-for-agents](authoring/matt/writing-for-agents/SKILL.md). Run `skill-impact` only when explicitly requested, using public repository evidence only. Never set `disable-model-invocation: true` in skill frontmatter or `policy.allow_implicit_invocation: false` in Codex metadata (`scripts/tests/test_skill_invocation.py` enforces this).

1. Edit only the package under `authoring/<category>/<skill>/` or `authoring/<skill>/`
2. Run `just compile-skills`, then `just remote-skills` (rerun `just compile-skills --debug` on failure)
3. Update [annotations.toml](docs/skill-navigation/annotations.toml) for new or renamed packages (routes inherit their mode's domains and SDLC facets unless overridden), then run `just skill-navigation`
4. Review and commit source and generated output together (including `docs/references/skill-count.md`, confirming counts match added, removed, or moved packages). Use `commit` format for commit subjects and PR titles (such as `🧰 skill: <skill>: <subject>`); keep `type(scope): subject` for issue titles from retro playbooks

Frontmatter and packaging rules not enforced by `--help` alone:

- Run `just compile-skills --help`, `just check-frontmatter --help`, `just remote-skills --help`, and `just api-keys-validation --help` for enforced packaging, ID, quoting, mode, and keyring rules
- Keep a skill's six-digit `id` across renames and moves; assign a fresh ID to a fork and never recycle a retired ID
- Set `kind: "general"` when someone who never writes code would ask for the skill, and `kind: "dev"` otherwise. A `general` skill must not require a `dev` skill to run
- Set `role: "helper"` on a skill that other skills call more often than Pascal does
- Set `configuration-is-needed: true` when a public user must configure a private key, service, or local path first (put it in the route playbook when only that route needs it; omit for documented public tools; `rg -l 'configuration-is-needed' authoring` lists flagged files)
- Set `api-key` to comma-separated keyring service names read with `--user=api_key` (not logins such as `codex login`). Omit `api-key` for skills reading secrets from fnox; document the fnox key and point to `docs/operations/secrets.md` in `pascalandy/dotfiles`

Repository-wide scripts live in `scripts/`. Skill-specific scripts stay in the package's `scripts/` folder. The `justfile` exposes routine commands and checks.

## Python execution

Use `uv` for all Python runs, checks, and dependency changes, including skill-local scripts. Never invoke `python3` or bare `python` directly. Run PEP 723 scripts in `scripts/` with `uv run scripts/<name>.py`. See the [Python sub-skill](authoring/andy/coding-language/references/Python/MetaSkill.md).

## Checks and delivery

- Run `just check` for routine work and `just check --sweep` for full validation. Run `just docs-index` after adding, moving, or removing docs
- Run `lefthook install` once per clone. Reproduce a hook failure by running its `just` recipe. When `just` is absent, run `uvx --from rust-just just <recipe>`
- `main` requires a green `signoff` commit status from `just signoff`. Never bypass it with `gh pr merge --admin`. Follow [sign off and merge](docs/how-to/signoff-and-merge.md) for single PRs and stacks

## Local installs

Run `just install-skills` or `just sync` only when Pascal asks (`--dry-run` and `--check` preview without writing). Keep each machine's main checkout on `main` and do branch work in a worktree. Change private skills and fleet instruction masters in a `skills-private` worktree and PR, never in the local clone. See [install skills reference](docs/references/install-skills.md) and `just install-skills --help`.

## Read on demand

[docs/INDEX.md](docs/INDEX.md) catalogs every document by Diátaxis quadrant.

- Before naming a software-lifecycle concept in a skill, read the [SDLC ontology](docs/ontology/README.md) and use its canonical term
- Before writing or changing any script, read [script conventions](docs/references/script-conventions.md)
- Before changing `docs/guide/` or `docs/guide-fr-ca/`, read [docs/AGENTS.md](docs/AGENTS.md)
- Before adding or changing a check or hook, read [checks reference](docs/references/checks.md)
- Before signing off, merging a PR, or landing a stack, read [sign off and merge](docs/how-to/signoff-and-merge.md)
- After changing `compile_skills.py`, `remote_skills.py`, `install_skills.py`, `discover_skills.py`, or a module they import in `scripts/`, load `verify-skills` and run it before `just signoff`
- To publish a release, follow [publish a release](docs/how-to/release.md). Never move or delete a pushed tag
