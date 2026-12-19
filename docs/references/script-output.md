# Script output contract

Every script in `scripts/` and in a skill answers in one compact JSON line so agents and calling scripts parse the outcome in one read. The contract is language-agnostic.

For design rationale and rejected alternatives, see [Script output decisions](../explanation/script-output-decisions.md).

## The rule

This section is the normative definition. Other pages and skills link here instead of restating it.

- **Success.** `{"ok":true}` (plus command data when applicable) on stdout, exit code `0`
- **Failure.** Empty stdout, `{"ok":false,"errors":["..."]}` as the last line of stderr after diagnostics, non-zero exit code; each error states what failed and the command that fixes it
- `ok` always matches `exit_code == 0`
- Warnings do not exist on success: anything needing action fails the run; informational progress moves to `-v` on stderr
- `--help` and `--version` are documentation and remain plain text on stdout, exit `0`

## Read the answer

Agents read the JSON line directly without piping to `jq >/dev/null`. Calling scripts check the exit code or run `jq -e .ok`:

| stdout | `jq -e .ok` exit (jq 1.8) |
|---|---|
| `{"ok":true}` | `0` |
| `{"ok":false,...}` | `1` |
| empty (failure) | `4` |
| object without `ok` | `1` |
| non-JSON prefix | `5` |

To read failure errors: `just check 2>&1 | tail -n1 | jq .errors`.

Treat answers as JSON objects: never rely on key order, ignore unknown keys so new fields stay backward-compatible, and assert only the keys a test reads. `scripts/_common.py` provides `answer_in()` and `changes_in()`. `just check` guarantees a trailing newline after child output (including under `--verbose`) so diagnostics never merge into the JSON line.

## Keys

| Key | When | Value |
|---|---|---|
| `ok` | Always | `true` iff exit code is `0` |
| `errors` | Failure | List of error strings, each ending with the fix command |
| `help` | Usage error (exit `2`) | `<name> --help` |
| `retry` | Temporary failure (exit `75`) | Same command, safe to rerun |
| `rerun` | Unexpected exception | Same command with `--debug` |
| `changes` | Mutating command (apply, `--dry-run`, `--check`, or partial failure) | List of `[action, object]` (optional third detail element) |
| `pending_checks` | Dry run | List of checks deferred to a real run (for example secret lookup) |
| `file`, `files` | Content-producing command | Output path, or list of paths or detail objects with `path` |

Any other key carries command-specific payload (such as `checks` for `just check --list`). Reuse an existing key name whenever the meaning matches.

## Examples

```console
$ just check
{"ok":true}
$ just check --list --only lint --only typecheck
{"ok":true,"checks":["lint","typecheck"]}
```

A usage error exits `2` on stderr:

```json
{"ok":false,"errors":["unrecognized arguments: --typo"],"help":"just check --help"}
```

```console
$ uv run scripts/check_cli_block.py --fix
{"ok":true,"changes":[["update","authoring/andy/headless/scripts/headless.py"]]}
```

## Enforcement in this repository

- `answer()` and `run_script()` in `scripts/_cli.py` (and pasted `cli-block` copies) emit every outcome, including `{"ok":false,"errors":["interrupted"]}` on exit `130`
- Every `justfile` recipe invoking a script carries `[no-exit-message]` so `just` does not print a trailing error line after the JSON object
- `scripts/tests/test_cli_contract.py` rejects `print()`/`sys.stdout` writes outside `answer()`, `log.warning()` calls, and non-JSON usage errors; `scripts/tests/test_justfile.py` enforces `[no-exit-message]`
- `scripts/check.py` runs pytest with `-W error` and pyright with `--warnings` (filter third-party dependency warnings narrowly with a comment)

## Related

- [Script output decisions](../explanation/script-output-decisions.md)
- [Script conventions](script-conventions.md)
- [Checks reference](checks.md)
- [Nicely's output contract](https://github.com/pascalandy/nicely/blob/main/docs/north-star/contract/output.md) (extends this contract with error codes, exit `78`, and opt-in `--json` for human-facing CLIs)
