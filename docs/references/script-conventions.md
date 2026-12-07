---
name: Script conventions
description: How to build a script that follows the output rule: flags, exit codes, how each kind of script adopts the contract, the cases to try, the shared code and tests, and the code kept for older machines
tags:
  - area/ea
  - kind/doc
  - topic/scripts
  - status/stable
date_created: 2026-09-26
date_updated: 2026-12-06
---

Every CLI in `scripts/` follows this contract. A skill-local script follows it too, and its skill's own tests cover it

`<name>` is the command a user types: `just <recipe>` for a `scripts/` tool, its path such as `scripts/sync_private.py` when no recipe runs it, and a skill script's current program name, otherwise its file name. `<NAME>_DEBUG` comes from the file stem, such as `SYNC_FLEET_DEBUG`

## Baseline

Every script meets all of these. No exception waives an exit code, the output rule, or help behavior.

Output follows [[script-output]]: every script, in `scripts/` or in a skill, answers in one JSON line, `{"ok":true}` or `{"ok":false,"errors":[…]}`

- stdout holds the answer of a success and nothing else. No banners or status lines
- A failure leaves stdout empty, and its answer is the last line of stderr
- stderr holds every diagnostic. By default, only what explains a failure
- Without a terminal, or with `NO_COLOR` set or `TERM=dumb`: no color, spinners, or progress bars

Exit codes, all listed in `--help`:

- `0` success, including a no-op; `1` runtime failure; `2` usage error: an unknown flag, or a missing, invalid, or out-of-range argument
- `130` on SIGINT and `143` on SIGTERM, without a stack trace; a repeated signal is ignored while cleanup finishes
- `124`–`127`, and every code from `128` up except `130` and `143`, stay reserved for the shell and OS

Help and errors:

- `-h`, `--help`: help on stdout, exit 0, with 2–5 examples. It wins over every other argument before `--`, including unknown flags
- A usage error prints short usage, the error, and `run '<name> --help'` on stderr, then exits 2. A script that answers in JSON puts the error and `"help":"<name> --help"` in its line instead
- An error says what failed, then the exact command that fixes it. Stack traces appear only with `--debug`

Parsing:

- `--opt value` equals `--opt=value`; `-vn` equals `-v -n`; `--` ends option parsing
- Long options need their full name; argparse abbreviation is off
- Every short flag has a long form. `-v` means verbose, never version
- A boolean flag that defaults to on gets a `--no-<flag>` form
- Secrets arrive through `--<x>-file`, stdin, or an environment variable, never as a flag value

Documentation:

- Flags and defaults are documented once, in the argument parser
- Other docs say "run `<name> --help`" instead of copying flag lists, and keep only what code cannot say: why, where, and dependencies
- A doc line that runs a script may use only flags that script accepts; a test checks every such line in docs, hooks, and CI

## Opt-in

Add a row's flags only when the script has the matching behavior.

| When the script... | Add |
|---|---|
| is installed as a command or has a release version | `--version`: one line of text on stdout, `<name> <version>`, exit 0; like `--help`, it is documentation, not an answer |
| has steps worth reporting | `-v`, `--verbose`: progress and step details on stderr |
| has failures worth diagnosing: network, locks, or subprocesses | `--debug`, also `<NAME>_DEBUG=1`: internals, timings, and stack traces on stderr |
| emits color | `--no-color` |
| changes state | `-n`, `--dry-run`: preview in the same format as a real run |
| asks for confirmation | `-y`, `--yes`; `--no-input`: never prompt, and a missing value exits 2 naming the flag |
| has a safety check worth overriding | `-f`, `--force`, separate from `--yes` |
| calls networks or APIs, or takes locks | exit `75` for a temporary, safe-to-retry failure; `--timeout <duration>` with a default |
| reads or writes files | `-` as a filename for stdin only for streamed input, such as text or JSON. Files opened in place, such as SQLite databases, take paths only. For output, `-o`, `--output <file>`. Content goes to a file the answer names, never to stdout, which holds only the answer |
| has subcommands | `<name> help <cmd>`, `<name> <cmd> --help`, and `<name> <cmd> -h` print the same text; global flags work before and after the subcommand; an unknown subcommand exits 2 and suggests the closest match; subcommands need their full name |
| reads config files | `-c`, `--config <path>`; precedence: flag, env, project, `~/.config/<name>/`, system |
| has named environments | `--profile <name>` |
| shows progress bars | `--no-progress` |
| walks directories | `-r`, `--recursive` |
| lists filtered items | `-a`, `--all`; `--limit <n>` |

`-v` and `--debug` only add to stderr: stdout and the exit code stay identical at every level. Tiny validators get no `--debug` and never print a stack trace

A dry run changes nothing a user owns, such as a checkout or installed skills. It may write a preview file in the tool's own state folder and refresh caches. It lists each check that only a real run makes, such as reading a key, under `pending_checks`, as [[script-output]] shows

A command that changes state lists its changes under `changes`, one array per change, `[action, object]` with an optional detail, as [[script-output]] shows. A real run and its dry run list the same `changes`; a no-op answers `{"ok":true}`. `--check` is a dry run that fails when a change is pending, with `changes` beside the errors. A hook answers like any run. A script that reads another's changes uses `changes_in()` in `scripts/_common.py`

Decide at the failing boundary whether a failure is temporary. A network error from git, a timeout, or a held lock exits 75; bad credentials or configuration exit 1. A paid request that may have completed is never retried, by the script itself or through exit 75: only a refusal that proves the request did no work, such as HTTP 429, permits a retry. A script that runs several steps exits 75 only when every failure was temporary and each effect that already landed, such as a write before a lock failed, is safe to repeat; otherwise it exits 1

A duration is `30s`, `5m`, `2h`, or bare seconds

## Cases to try

Before a script is done, try each case that can reach it, and keep one test per case. A case that cannot reach the script needs no test. Nicely's [generic cases](https://github.com/pascalandy/nicely/blob/main/docs/north-star/contract/generic-cases.md) give the full list and the reason for each outcome

| Case | Example | Safe outcome |
|---|---|---|
| Wrong type | A list where the script expects a string, such as `effort = []` in a TOML file | One JSON answer whose error names the input, never a stack trace |
| Unreadable | A file without read permission, or bytes that are not UTF-8 | A refusal before any work, naming the input |
| Empty or truncated | A JSON file that ends before its last brace | A refusal naming the input, never a partial output |
| Leading dash | A file named `-notes.md` | The script reads it as a file, never as a flag |
| Output exists | `notes.txt` exists before a write, without `--force` | A refusal, and the file stays unchanged |
| Interrupted | Ctrl-C during the work | Exit 130, and no partial output or child process remains |

## Exceptions

Opt-in flags that would give no real choice are left out, and a script outside the shared block's language drops only a Parsing item its language cannot express. Each exception gets one line:

- `scripts/` tools have no `--version`: they ship with the checkout, not as versioned commands
- `just check-frontmatter`, `just compile-skills`, `just remote-skills`: no `-r`; each walks one fixed tree
- `just compile-skills`, `just install-skills`, `just remote-skills`: no `-o` or `-`; they write fixed paths: `skills/` and the skill count, the agent directories, and the skill lists
- `just install-skills`: no `--force`; it would delete entries the installer does not own
- `just release-check`: `--notes FILE` names what `-o` would write
- `headless`: `--config` has no `-c`, because Codex's own `-c key=value` flags pass after `--`, and a short alias would read one typed before `--` as a config path
- `scripts/check_cli_block.py`: no `-n/--dry-run`; it changes nothing without `--fix`
- `transcript`: no `-o` or `-`; a run writes a folder of several files, named by `--output-dir`
- `render_pages.py` in `pele`: no `-` for stdin; its pages and images take their names from the input file
- `oracles.py` in `brigade-mode`: no `-` for a recording; each one is a gzipped file
- `live.py` in `brigade-mode`: no `-o`; it serves its page over HTTP, and `--cache` names the one file it writes
- `run_evals.py` in `writing-for-agents`: no `-o` or `-`; a run writes a folder per scenario and agent under `--output-dir`
- `transcript`: `--profile` names an inference profile, a provider, model, and effort, not an environment

## Adopt the contract

Each kind of script reaches the contract through one path. Then `just check` confirms it

- A script in `scripts/`: import from `_cli`, build a `Parser`, and return `run_script(parser, work, argv, debug="<NAME>_DEBUG")` from `main()`. Add it to `ENTRIES` in `scripts/tests/test_cli_contract.py`, and give it a one-line `justfile` recipe with `[no-exit-message]`
- A Python script in a skill: paste the block below the `cli-block` marker of `scripts/_cli.py` whole, then use it the same way. `uv run scripts/check_cli_block.py` confirms the copy
- A Bash script: start from the Bash template of `coding-language`, `references/Bash/scripts/pref_bash_script_template.sh`
- Another language: no shared code. Its tests assert the same boundary through the command: the exit code, an empty stdout on failure, the answer as the last line of stderr, and a usage error that exits 2 with `help`

## Shared code

`scripts/_cli.py` holds the contract pieces: the parser, the help pre-scan, signal handling, `<NAME>_DEBUG`, color detection, the duration parser, the exit-code table, `ScriptError` (1), `UsageError` (2), and `TemporaryError` (75), and `run_script()` with the `answer()` it prints through. Everything below its `cli-block` marker is the block a skill script pastes whole; `just check --only cli-block` fails when a copy differs, and `uv run scripts/check_cli_block.py --fix` rewrites the copies. Keep the block on the standard library and Python 3.10

Every entry point, in `scripts/` or pasted in a skill, builds a `Parser` with the script's `exit_codes(...)` table, then returns `run_script(parser, work, argv, debug="<NAME>_DEBUG")` from `main()`. `work` returns the data beside `ok`, usually `{}`, and raises one of the error classes with one message per problem. `run_script` adds `-v` and `--debug`, and answers each outcome in one JSON line with its exit code. A script in `scripts/` runs each child through `_common.run()`: on a timeout or an interrupt it sends SIGTERM, so the child can clean up, and SIGKILL 10 seconds later. A skill script cannot import `_common`, since an installed skill ships without `scripts/`. Functions other scripts import print nothing and install no signal handlers

Use only the standard library unless a dependency earns its place. Each `justfile` recipe is one line that forwards its arguments (`recipe *args`, passed as `"$@"`) to one script or tool through `uv run --quiet`; branching and chaining belong in the script. Bare `just` lists recipes in file order: the `commands` group, most-run first, then the `checks` group; hook-only recipes are `[private]`. `scripts/tests/test_justfile.py` enforces it

## Tests

Repository test modules live in `scripts/tests/` as `test_<stem>.py`. Each module has one `test-<stem>` check in `scripts/check.py`, with underscores in the stem written as hyphens in the check name. The registry must cover every module. A skill's tests live inside its `authoring/` package and run when that package changes. [[checks]] explains root test selection, batching, and reruns

`test_cli.py` and `test_common.py` test the shared contract code once. `test_cli_contract.py` fails on a `scripts/` entry point missing from its `ENTRIES`, and runs each script's `--help` once: the help must come from the shared parser, and every doc line that runs the script, in docs, hooks, CI, and `scripts/`, may use only flags the help lists. A script's own tests cover what it does, not the shared contract again

## Related

- [[script-output]]
- [[checks]]
- [[release]]
