# Script output decisions

Why the repository's CLI scripts answer with one compact JSON line as defined in [Script output contract](../references/script-output.md). Core decisions were settled on 2026-10-04 (#430) and extended on 2026-10-06 (#494), 2026-10-07, and 2026-12-06.

## Why one compact JSON line instead of silence or pretty-printing

Silent zero-exit commands caused agents to rerun `just check` three or four times per session (#424, #444, #482) because filtered silence looked like lost output. A single compact line (`{"ok":true}`) costs roughly five tokens, lets `tail -n1 | jq` isolate the verdict unconditionally, and avoids multi-line bloat (indented `just check --sweep` reached ~48 lines).

Alternatives rejected:
- Documenting silent success in `AGENTS.md` (fixes only one command in one repository)
- Emitting text on a TTY and JSON when piped (gives humans and agents two different outputs)
- Adding a `--json` switch (JSON is already the default; only `--help` and `--version` stay plain text because they are documentation, confirmed 2026-10-07)

## Why `ok` boolean, split streams, and `[no-exit-message]`

- **`ok` boolean.** Shorter than `success` and matches Slack and `transcript`. Rejected `"exit": 0` because `jq -e .exit` evaluates non-zero integers (`1`) as truthy
- **Split streams.** Routing success to stdout and failure to the end of stderr reuses existing diagnostic piping and guarantees empty stdout on failure. Both outcomes flow through `answer()` so `ok` cannot disagree with the exit code
- **No warnings on success.** Warnings that require action must fail; non-actionable details belong in `-v`. Pytest (`-W error`) and pyright (`--warnings`) follow the same rule (#487)
- **`[no-exit-message]` on `justfile` recipes.** Without it, `just` appends `error: Recipe '...' failed`, breaking the last-line JSON guarantee

## Why compact payloads, recovery data, and forward-compatible readers

- **Minimal payload.** Return extra keys only when they are the command's job (`--list`, `--dry-run`, `changes` as compact arrays instead of objects). On failure, keep `changes` or `files` already written so callers can recover, and include `help`, `retry`, or `rerun` only when actionable
- **File paths for content, stderr for streams (2026-10-06, #494).** Content-producing scripts write to a file and return `file`/`files` so the answer stays one line; streaming tools write events to stderr and finish with the answer on stdout. Applies to skill-local scripts too
- **`pending_checks` and unknown keys (2026-12-06).** Dry runs declare checks deferred to a real run (such as secret lookup in `transcript --dry-run`), and readers ignore unknown keys so adding fields never breaks callers or tests. Error messages remain plain strings and bad config stays exit `1` because existing callers relay errors without branching on codes
- **Enforcement in `test_cli_contract.py` (#492).** Putting the stdout and warning lock inside the existing entry-point test avoids maintaining a second registry of scripts
