# Script conventions

Every CLI in `scripts/` and every skill-local script follows this contract.

`<name>` is the command a user types: `just <recipe>` for a `scripts/` tool, its path (such as `scripts/sync_private.py`) when no recipe runs it, or a skill script's program name. `<NAME>_DEBUG` comes from the file stem (for example `SYNC_PRIVATE_DEBUG`).

## Baseline

Every script obeys these rules without exception. Output follows the normative [script output contract](script-output.md).

- **Streams and color.** Stdout holds only the success JSON line; failures leave stdout empty and end stderr with the JSON answer; diagnostics go to stderr. Without a TTY, or with `NO_COLOR` set or `TERM=dumb`, emit no color, spinners, or progress bars
- **Exit codes (listed in `--help`).** `0` success (including no-op), `1` runtime failure, `2` usage error, `130` SIGINT, `143` SIGTERM (no stack trace; ignore repeated signals during cleanup). Codes `124` to `127` and `128+` other than `130` and `143` stay reserved for the shell and OS
- **Help and errors.** `-h` and `--help` print text to stdout with 2 to 5 examples and exit 0, winning over all arguments before `--`. Usage errors exit 2 with `"help":"<name> --help"`. Runtime errors state what failed and the exact command that fixes it; print stack traces only under `--debug`
- **Parsing.** `--opt value` equals `--opt=value`; `-vn` equals `-v -n`; `--` ends options; long options require full names (`allow_abbrev=False`); every short flag has a long form; `-v` means verbose, never version; default-on booleans get `--no-<flag>`; secrets pass through `--<x>-file`, stdin, or environment variables, never flag values
- **Documentation.** Declare flags and defaults once in the argument parser. Prose points to `<name> --help` instead of copying flag lists. `scripts/tests/test_cli_contract.py` fails when any doc, hook, or script passes an unaccepted flag

## Opt-in flags

Add a row only when the script has that behavior.

| Behavior | Add |
|---|---|
| Installed command or versioned release | `--version`: prints `<name> <version>` to stdout, exit 0 |
| Progress steps worth reporting | `-v`, `--verbose`: progress details on stderr |
| Network, lock, or subprocess diagnostics | `--debug` and `<NAME>_DEBUG=1`: internals, timings, tracebacks on stderr |
| Color output | `--no-color` |
| Mutates state | `-n`, `--dry-run` (same `changes` shape, zero user-owned writes); optional `--check` (exits 1 if pending) |
| Prompts for confirmation | `-y`, `--yes`; `--no-input` (exits 2 naming missing value) |
| Overridable safety check | `-f`, `--force` (separate from `--yes`) |
| Network, API, or locks | exit `75` for temporary retryable failure; `--timeout <duration>` (`30s`, `5m`, `2h`, or seconds) |
| Streamed or file I/O | `-` for stdin only on streamed text/JSON (not in-place files like SQLite); `-o`, `--output <file>` (never write content to stdout) |
| Subcommands | `<name> help <cmd>`, `<name> <cmd> --help`, `<name> <cmd> -h` match; global flags work before and after subcommands; unknown subcommands exit 2 |
| Config files | `-c`, `--config <path>` (precedence: flag, env, project, `~/.config/<name>/`, system) |
| Named environments | `--profile <name>` |
| Progress bars | `--no-progress` |
| Directory walk | `-r`, `--recursive` |
| Filtered listing | `-a`, `--all`; `--limit <n>` |

`-v` and `--debug` add only to stderr. Tiny validators omit `--debug`. Exit `75` applies only when every failure was temporary and any prior effect is safe to repeat; never retry a paid request that may have executed (only refusals like HTTP 429 prove zero work). Scripts reading another script's changes call `changes_in()` in `scripts/_common.py`.

## Cases to test

Test every case that can reach the script (see Nicely's [generic cases](https://github.com/pascalandy/nicely/blob/main/docs/reference/contract/generic-cases.md)):

| Case | Expected outcome |
|---|---|
| Wrong config/input type (for example `effort = []`) | JSON error naming the input, no stack trace |
| Unreadable or non-UTF-8 file | Refusal naming the input before work starts |
| Empty or truncated JSON/YAML/TOML | Refusal naming the input, no partial output |
| Filename starting with `-` | Read as path, never parsed as flag |
| Output file already exists without `--force` | Refusal leaving existing file intact |
| SIGINT during work | Exit `130`, no partial output or orphan child |

## Exceptions

- `just check`: runs its children through `Crew` in `scripts/check.py`, not `_common.run()`, to stop several process groups at once
- `scripts/` tools omit `--version` (they ship with the checkout)
- `just check-frontmatter`, `just compile-skills`, `just remote-skills`, `just docs-index`, `just check-docs`: no `-r`, `-o`, or `-` (fixed repository paths)
- `just install-skills`: no `-o`, `-`, or `--force` (fixed targets; `--force` would delete unowned entries)
- `just release-check`: `--notes FILE` replaces `-o`
- `headless`: `--config` has no `-c` (avoids colliding with Codex's `-c key=value` after `--`)
- `scripts/check_cli_block.py`: no `--dry-run` (read-only unless `--fix` is given)
- `transcript`: uses `--output-dir` instead of `-o`/`-`; `--profile` selects an inference profile
- `pele/scripts/render_pages.py`: no `-` (output names derive from input filename)
- `writing-for-agents/scripts/run_evals.py`: uses `--output-dir` instead of `-o`/`-`

## Adopt the contract and shared code

- **`scripts/*.py`.** Import from `scripts/_cli.py`, build a `Parser` with `exit_codes(...)`, return `run_script(parser, work, argv, debug="<NAME>_DEBUG")` from `main()`, run children through `_common.run()` (SIGTERM then SIGKILL after 10 s), register in `ENTRIES` of `scripts/tests/test_cli_contract.py`, and expose a one-line `[no-exit-message]` recipe in `justfile`
- **Skill Python scripts.** Paste the `# >>> cli-block` .. `# <<< cli-block` block from `scripts/_cli.py` whole (standard library, Python 3.10). `just check --only cli-block` verifies parity; `uv run scripts/check_cli_block.py --fix` updates stale copies. Skill scripts cannot import `_common`
- **Bash scripts.** Start from `authoring/andy/coding-language/references/Bash/scripts/pref_bash_script_template.sh`
- **Other languages.** Assert the CLI boundary directly in tests (exit codes, empty stdout on failure, JSON last line of stderr, exit 2 with `help`)

Use standard library modules unless a dependency earns its place. Imported helper functions must not print or install signal handlers. Each `justfile` recipe must be one quiet `uv run --quiet` line forwarding `"$@"` without shell operators (`scripts/tests/test_justfile.py` enforces this, plus `[commands]` before `[checks]` and `[private]` for hook-only recipes).

## Tests

Repository test modules live at `scripts/tests/test_<stem>.py` with a matching `test-<stem>` row in `scripts/check.py` (see [checks reference](checks.md)). `test_cli.py` and `test_common.py` test the shared contract once; `test_cli_contract.py` enforces registration, `--help` flags, stdout isolation, and zero warnings across `scripts/*.py`. Skill tests stay inside their `authoring/` package.

## Related

- [Script output contract](script-output.md)
- [Checks reference](checks.md)
- [Publish a release](../how-to/release.md)
