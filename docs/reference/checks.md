# Checks reference

`just check` is the repository verdict runner, `just signoff` posts its green status to GitHub, and `lefthook.yml` runs a fast pre-commit subset. There is no GitHub Actions workflow in this repository; `just signoff` is the sole merge gate.

Run `just check --help`, `just check --list --verbose`, `just check-docs --help`, and `just signoff --help` for flags, check commands, and exit codes. For PR signoff, merge, and stack-landing steps, see [Sign off, merge, and land a stack](../how-to/signoff-and-merge.md).

## Signoff ruleset

`gh signoff install` created the `signoff` ruleset on `main`. It requires a green `signoff` commit status on the PR head to merge and blocks force-pushes and branch deletion on `main`. Repository admins bypass it for direct pushes. `gh signoff check` reports the ruleset state; `gh signoff uninstall` removes it and `gh signoff install` restores it.

Commit hooks never sign off because git has no post-push hook and GitHub accepts commit statuses only for commits already on the remote.

## Check selection and registry

Each check is one row of `CHECKS` in `scripts/check.py`. Keep every check self-contained: it may require only `uv` and `pnpm`, use no secrets or private packages, and touch the network only to download pinned tools (such as Bun via `pnpm dlx` for `poteto-mode-ts`).

- **Always selected.** Direct repository validators (`frontmatter`, `compile`, `remote-skills`, `skill-navigation`, `docs-index`, `docs`, `cli-block`, `skills`, `lint`, `typecheck`, `mermaid-sequence`) and the three `cheap=True` rule tests (`test-commands`, `test-docs`, `test-skill-invocation`)
- **Skill checks.** A check whose commands name a path under `authoring/` runs when `origin/main..working-tree` changes that package, any path in `reads=`, or `scripts/check.py`. A row with `inputs=` replaces the package by those paths, and runs in a temporary copy that holds nothing else, so a suite that reads an undeclared file fails. `brigade-replay` and `brigade-scripts` declare theirs, because no playbook reaches them. Selecting `html-mode` first installs its pinned Chromium headless shell into the Playwright browser cache; `--list` and unselected runs install nothing
- **Root test registry.** Every `scripts/tests/test_<stem>.py` module must have one `test-<stem>` row in `CHECKS` (underscores become hyphens). Unregistered, missing, or duplicate modules, an empty `CHECKS`, a row with neither or both of a command and a test module, a path in `reads=` or `inputs=` that no longer exists or is not written plainly from the root, `inputs=` beside `reads=` or without commands, and two rows with one name fail before listing or running. Selected root test modules run in one pytest batch; failures print a `--only` rerun command naming only the failed modules (or every module in the batch on a collection error). Changes to `scripts/check.py`, `scripts/_cli.py`, `scripts/_common.py`, `pytest.ini`, or `scripts/tests/conftest.py` (or an unavailable `origin/main`) select all root tests
- **`evals` check.** Validates authoring `evals.json` files with `run_evals.load_scenarios(evals_dir, [])` without running setup, agents, or network. Changes under a skill's `evals/` select that file; runner changes, `--sweep`, or `--only evals` validate all files

## Scheduling and interruption

- **Side by side.** Selected checks run at the same time, one per four cores. Every worktree of a clone shares those places through lock files in the Git common directory (`check-places/`), so several runs do not multiply the load. The commands of one check still run in order and stop at its first failure
- **pytest workers.** Each suite declared `parallel=True` starts its share of the cores plus one, so five on 20 cores, and the suites that run together start about one worker per core. `PYTEST_XDIST_AUTO_NUM_WORKERS` overrides that number
- **`alone=True`.** `html-mode` reads frame timings, so it runs before the other checks start. It drives six browsers, or one when other work already fills every core
- **`--verbose`.** Checks run one at a time and stream their output
- **Interruption.** SIGINT, SIGTERM, or a closed terminal (SIGHUP) ends every running command and what it started, starts no other, and exits 130, or 143 for the last two. Each command gets SIGINT, then SIGTERM after 5 seconds, then SIGKILL after 3 more

## Python versions and Git isolation

- **pytest.** Each skill suite runs under the highest `>=X.Y` bound in its scripts' PEP 723 `requires-python` (excluding subfolders that have their own `tests/` folder), defaulting to Python 3.11. Root tests run under Python 3.11
- **pyright.** Uses the highest `>=X.Y` bound under its target path, defaulting to Python 3.11. `scripts/_cli.py` stays pinned to Python 3.10 because pasted skill scripts can run on 3.10. `typecheck` reads `scripts` twice, once as Linux and once as macOS, so a call that one of them lacks fails on both
- **Git environment.** `Suite(...)` commands (pytest and Bun test runs) strip inherited `GIT_*` variables except `GIT_NO_REPLACE_OBJECTS`, keeping test fixtures isolated from hooks while preserving signoff's exact-history rule. Non-test validators keep the active `GIT_INDEX_FILE`

## Commit hooks

`lefthook.yml` declares every pre-commit command and file glob. Without `.gitleaks.toml`, gitleaks applies its built-in rules; if you add `.gitleaks.toml` for an allowlist, start it with `[extend]` and `useDefault = true` or built-in rules stop running.

## Related

- [Sign off, merge, and land a stack](../how-to/signoff-and-merge.md)
- [Script conventions](script-conventions.md)
- [Script output contract](script-output.md)
- [Publish a release](../how-to/release.md)
