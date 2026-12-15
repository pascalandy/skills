# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check the dependency graph of a wave file and write it as one JSON file.

Each brief of the wave file has one fenced `json` block, as
references/wave-file.md defines. The script reads those blocks and fails when:
a brief has no valid block, an ID is unknown or dropped, the graph has a cycle,
or two tasks that can run at the same time have a common path in `touches`.

It also checks the `Executor` of the wave, its epics and its tasks: a value
the wave or an epic declares must agree with its tasks, a brief never says
`tbd`, and an open human task never waits for an unfinished agent or QA task of
the same wave. A wave file with `skill_version` 3.0.0 or later must give each
of these `Executor` values.

It checks each invariant of references/state-machines.md that the files show:
the states that the status of the wave permits, the copy of each carried task,
one brief for each ID, the verdict of each QA task, the blockers of a finished
task, the QA tasks that a task waits for, and the blockers of the demo task.

In a ready wave or a file with `skill_version` 4.5.0 or later, it also fails when a `todo`
brief lacks a line that its executor works from, as the brief rules of
references/wave-file.md list them.

It writes the graph beside the wave file, as `<wave file name>.graph.json`:
`schema_version`, creation, planning and validation history, `wave`, `executor`,
`epic_count`, `epics` (work and checks by ID),
`status`, `active` for a ready wave, `tbd` (what stops the hand-off), `issues` (the issue number of
each ID), `unread` (each heading whose issue is not `→ #57`), `nodes` (each block with its kind, state and executor), `edges`
(blocker, blocked and why), `batches` (the IDs that can run at the same time,
in execution order) and `gates` (for each blocking QA task, the tasks that it
blocks).

Answers in one JSON line: {"ok":true,"file":"...","epic_count":2,"changes":[["write","..."]]}.
`changes` is absent when the file is already up to date.

Use --release for the common version. Only --prepare and --revalidate record
validation. Both check current rules and bind the result to the wave content.
Graph generation alone leaves stale work on hold.

With --hitl, it reads every wave file of a waves folder, writes nothing, fails
on an invalid or missing `Executor`, on two active waves, on invalid ready graphs, on
a wave table that disagrees with the wave files and on a `Next IDs` line that
gives an ID that the plan uses. It reports distinct project and upcoming epic
counts, draft waves and `waves`: for
each wave its `executor`, its `unresolved` items (human tasks that are not done
or dropped, and each `tbd`) and `agent_ready`.

With --ready, it reads a graph file and, on piped stdin, the JSON of
`gh issue list`. It refuses a terminal on stdin, writes nothing, calls no
network, and answers `ids`: for each ID whether it is ready, blocked, in
impediment, taken or closed, with the reason.

With --next, it reads the waves folder and, on piped stdin, the same JSON.
It refuses a terminal on stdin, writes nothing, calls no network, and answers
`due`: each procedure that is due for the Coordinator (a sync, Procedure C,
Procedure B or a hand-off), `waits`: what holds the plan, and `taken`: who has
each task. The `Next step` section of references/state-machines.md gives each
condition.
"""

# >>> cli-block: canonical copy in scripts/_cli.py; do not edit a pasted copy
import argparse
import json
import logging
import os
import re
import shlex
import signal
import sys
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from typing import Any, NoReturn, TextIO

USAGE = 2
TEMPORARY = 75
INTERRUPTED = 128 + signal.SIGINT
TERMINATED = 128 + signal.SIGTERM


class ScriptError(Exception):
    """An expected failure; each argument is one message that says what to fix.

    `detail` is text printed on stderr before the answer; `report` holds the
    fields the answer carries beside `errors`, such as `changes`.
    """

    code = 1

    def __init__(
        self, *messages: str, detail: str = "", report: Mapping[str, Any] | None = None
    ) -> None:
        super().__init__(*messages)
        self.detail = detail
        self.report = dict(report or {})


class UsageError(ScriptError):
    """A bad argument the parser cannot catch, such as an unknown name."""

    code = USAGE


class TemporaryError(ScriptError):
    """A failure a later retry may fix: an outage, a timeout, or a held lock."""

    code = TEMPORARY


class Interrupted(KeyboardInterrupt):
    """SIGINT or SIGTERM arrived; `code` is 130 or 143."""

    def __init__(self, code: int) -> None:
        super().__init__(code)
        self.code = code


def exit_codes(specific: Mapping[int, str]) -> dict[int, str]:
    """Every code a script returns, in order, for its --help and its tests.

    `specific` adds codes or renames 1; 0, 1, 2, 130, and 143 are always there.
    """
    codes = {
        0: "success",
        1: "failure",
        USAGE: "bad usage",
        INTERRUPTED: "interrupted (SIGINT)",
        TERMINATED: "terminated (SIGTERM)",
        **specific,
    }
    reserved = [
        code for code in codes if code >= 124 and code not in (INTERRUPTED, TERMINATED)
    ]
    if reserved:
        raise ValueError(f"exit codes {reserved} are reserved for the shell and OS")
    return dict(sorted(codes.items()))


class Parser(argparse.ArgumentParser):
    """argparse without abbreviated options, whose help ends with the exit codes
    and whose usage errors print short usage and the help hint, then exit 2;
    run_script() makes them answer in JSON instead."""

    def __init__(
        self, *, exit_codes: Mapping[int, str], epilog: str = "", **kwargs: Any
    ) -> None:
        table = "\n".join(
            f"  {code:<4} {meaning}" for code, meaning in exit_codes.items()
        )
        kwargs.setdefault("formatter_class", argparse.RawDescriptionHelpFormatter)
        super().__init__(
            epilog=f"{epilog}\n\nexit codes:\n{table}".lstrip("\n"),
            allow_abbrev=False,
            **kwargs,
        )
        self.exit_codes = dict(exit_codes)

    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(USAGE, f"error: {message}\nrun '{self.prog} --help'\n")


def answer(code: int, fields: Mapping[str, Any]) -> int:
    """Print the one JSON line a script answers with, and return `code`.

    `ok` comes first and is true exactly when `code` is 0, whatever `fields`
    says. Success goes to stdout; a failure goes to stderr, after its
    diagnostics, and leaves stdout empty (docs/references/script-output.md).
    """
    body = {"ok": code == 0, **fields}
    body["ok"] = code == 0
    line = json.dumps(body, separators=(",", ":"))
    print(line, file=sys.stderr if code else sys.stdout)
    return code


def given(
    argv: Sequence[str], *flags: str, parser: argparse.ArgumentParser | None = None
) -> bool:
    """Whether one of `flags` comes before `--`, where options end; use it to let
    -h and --help win over every other argument.

    With `parser`, a bundle of its flag letters counts too, such as -vh for
    -v -h; a bundle holding an option that takes a value never does.
    """
    letters = {flag[1] for flag in flags if len(flag) == 2 and flag[1] != "-"}
    bundled = flag_letters(parser) if parser is not None and letters else set()
    for arg in argv:
        if arg == "--":
            return False
        if arg in flags:
            return True
        bundle = set(arg[1:]) if re.fullmatch(r"-[A-Za-z]{2,}", arg) else set()
        if bundle & letters and bundle <= bundled:
            return True
    return False


def flag_letters(parser: argparse.ArgumentParser) -> set[str]:
    """The one-letter options of `parser` and its commands that take no value."""
    letters: set[str] = set()
    parsers = [parser]
    while parsers:
        each = parsers.pop()
        for option, action in each._option_string_actions.items():
            if len(option) == 2 and option[1] != "-" and action.nargs == 0:
                letters.add(option[1])
        for action in each._actions:
            if isinstance(action, argparse._SubParsersAction):
                parsers.extend(action.choices.values())
    return letters


@contextmanager
def signals_interrupt() -> Iterator[None]:
    """Raise Interrupted(130) on SIGINT and Interrupted(143) on SIGTERM.

    The first signal ignores any repeat, so cleanup in `finally` blocks runs to
    the end. Handlers need the main thread; elsewhere this changes nothing.
    """
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    handled = (signal.SIGINT, signal.SIGTERM)
    previous = {number: signal.getsignal(number) for number in handled}
    fired = False

    def interrupt(number: int, _frame: object) -> None:
        nonlocal fired
        fired = True
        for each in handled:
            signal.signal(each, signal.SIG_IGN)
        raise Interrupted(128 + number)

    for number in handled:
        signal.signal(number, interrupt)
    try:
        yield
    finally:
        if not fired:
            for number, handler in previous.items():
                signal.signal(number, handler)


def env_flag(name: str) -> bool:
    """Whether an environment switch such as SYNC_FLEET_DEBUG is on: set, and not 0."""
    return os.environ.get(name, "") not in ("", "0")


def color_enabled(stream: TextIO, disabled: bool = False) -> bool:
    """Color only on a terminal, and never with --no-color, NO_COLOR, or TERM=dumb."""
    return (
        not disabled
        and not os.environ.get("NO_COLOR")
        and os.environ.get("TERM") != "dumb"
        and stream.isatty()
    )


DURATION = re.compile(r"(\d+(?:\.\d+)?)([smh]?)")


def duration(text: str) -> float:
    """Seconds from `30s`, `5m`, `2h`, or bare seconds; use it as an argparse type."""
    match = DURATION.fullmatch(text.strip())
    if match is None or float(match[1]) <= 0:
        raise argparse.ArgumentTypeError(
            f"invalid duration {text!r}; use a positive number of seconds, or 30s, 5m, 2h"
        )
    return float(match[1]) * {"": 1, "s": 1, "m": 60, "h": 3600}[match[2]]


def command_parsers(parser: argparse.ArgumentParser) -> list[argparse.ArgumentParser]:
    """The parser of every command below `parser`, at any depth."""
    found: list[argparse.ArgumentParser] = []
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for command in dict.fromkeys(action.choices.values()):
                found += [command, *command_parsers(command)]
    return found


def named_command(
    parser: argparse.ArgumentParser, argv: Sequence[str]
) -> argparse.ArgumentParser:
    """The deepest command `argv` names, whose help -h asks for."""
    for arg in argv:
        if arg == "--":
            break
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction) and arg in action.choices:
                parser = action.choices[arg]
                break
    return parser


def usage_error_for(parser: argparse.ArgumentParser) -> Callable[[str], NoReturn]:
    """The error method of `parser`: a usage error whose help hint names it, so
    a command's mistake points to that command's help."""

    def error(message: str) -> NoReturn:
        raise UsageError(message, report={"help": f"{parser.prog} --help"})

    return error


def run_script(
    parser: Parser,
    work: Callable[[argparse.Namespace], Mapping[str, Any]],
    argv: Sequence[str] | None = None,
    *,
    debug: str | None = None,
) -> int:
    """Parse arguments, run `work`, and answer its outcome in one JSON line with
    its exit code, as docs/references/script-output.md describes.

    Every outcome answers, even a usage error, a bug, or an interrupt. `work`
    returns the data beside `ok`, usually {}, and raises ScriptError,
    UsageError, or TemporaryError for expected failures. `debug` names the
    script's <NAME>_DEBUG variable and adds --debug; without it the script never
    prints a traceback. Call it from `main()` and pass the result to `SystemExit`.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    # A command's parser takes -v and --debug too, after the command; SUPPRESS
    # keeps a flag given before it
    for each in (parser, *command_parsers(parser)):
        default = False if each is parser else argparse.SUPPRESS
        if "-v" not in each._option_string_actions:
            each.add_argument(
                "-v",
                "--verbose",
                action="store_true",
                default=default,
                help="print progress and step details on stderr",
            )
        if debug and "--debug" not in each._option_string_actions:
            each.add_argument(
                "--debug",
                action="store_true",
                default=default,
                help=f"print internals, timings, and tracebacks on stderr; also {debug}=1",
            )
        # Parser.error prints usage errors itself; raising sends each one
        # through answer_failure(). The root reports unknown arguments, which
        # belong to the command argv names
        named = named_command(parser, argv) if each is parser else each
        each.error = usage_error_for(named)  # pyright: ignore[reportAttributeAccessIssue]
    if given(argv, "-h", "--help", parser=parser):
        named_command(parser, argv).print_help()
        return 0

    command = shlex.join([*parser.prog.split(), *argv])
    tracing = False
    with signals_interrupt():
        try:
            args = parser.parse_args(argv)
            tracing = debug is not None and (args.debug or env_flag(debug))
            logging.basicConfig(
                format="%(message)s",
                level=logging.DEBUG
                if tracing
                else logging.INFO
                if args.verbose
                else logging.WARNING,
                stream=sys.stderr,
                force=True,
            )
            return answer(0, work(args))
        except KeyboardInterrupt as stop:
            code = getattr(stop, "code", INTERRUPTED)
            word = "interrupted" if code == INTERRUPTED else "terminated"
            return answer(code, {"errors": [word]})
        except ScriptError as error:
            return answer_failure(error, parser, command)
        except Exception as error:
            # The traceback comes first, so the answer ends stderr
            logging.getLogger(__name__).debug("unexpected failure", exc_info=True)
            unexpected = ScriptError(f"{type(error).__name__}: {error}")
            return answer_failure(
                unexpected, parser, command, rerun=bool(debug) and not tracing
            )


def answer_failure(
    error: ScriptError, parser: Parser, command: str, rerun: bool = False
) -> int:
    """Answer a failure on stderr, after its detail, and return its exit code.
    Hints name the command to run next: help for a usage error, retry for a
    temporary failure, and rerun with --debug for a bug."""
    messages = [str(message) for message in error.args]
    hints: dict[str, str] = {}
    if isinstance(error, UsageError) and "help" not in error.report:
        hints["help"] = f"{parser.prog} --help"
    elif isinstance(error, TemporaryError) and messages:
        hints["retry"] = command
    elif rerun:
        hints["rerun"] = f"{command} --debug"
    if error.detail:
        print(error.detail, file=sys.stderr)
    return answer(error.code, {"errors": messages, **error.report, **hints})


# <<< cli-block

import hashlib
import select
import stat
import tempfile
import time
from functools import cache
from pathlib import Path, PurePosixPath

GH_ISSUE_LIST = (
    "gh issue list --state all --limit 1000 "
    "--json number,state,stateReason,labels,assignees"
)
DEFAULT_STDIN_TIMEOUT = 30.0

EPILOG = """\
examples:
  uv run scripts/plan_graph.py plan/waves/W02-user-onboarding.md
  uv run scripts/plan_graph.py --check plan/waves/W02-user-onboarding.md
  uv run scripts/plan_graph.py --dry-run plan/waves/W02-user-onboarding.md
  uv run scripts/plan_graph.py --hitl plan/waves
  gh issue list --state all --limit 1000 --json number,state,stateReason,labels,assignees \\
    | uv run scripts/plan_graph.py --ready plan/waves/W02-user-onboarding.graph.json
  gh issue list --state all --limit 1000 --json number,state,stateReason,labels,assignees \\
    | uv run scripts/plan_graph.py --next plan/waves"""

EXIT_CODES = exit_codes(
    {
        1: "a brief or the graph has an error, or --check found a stale graph file",
        TEMPORARY: "timed out waiting for stdin",
    }
)

log = logging.getLogger("plan_graph")

HEADING = re.compile(r"^#{1,6} ")
BRIEF = re.compile(
    r"^#### (?P<id>E[0-9]+-(?P<kind>T|QA)[0-9]+|(?P<wave>W[0-9]+[A-Z]?)-DEMO): "
)
TASK_HEADING = re.compile(r"^ *#+\s*(?:E\d+-(?:T|QA)\d+|W\d+[A-Z]?-DEMO)\b")
ISSUE = re.compile(r"→ #(?P<number>[1-9][0-9]*)\s*$")
# What a heading gives after its arrow when it is not `→ #57`
UNREAD = re.compile(r"→\s*(?P<reference>\S.*?)\s*$")
STATE = re.compile(r"^- Kind:.*\bState: (?P<state>\S+)")
VERDICT = re.compile(r"\bVerdict: `?(?P<verdict>[A-Za-z-]+|—)")
TASK_KEYS = {"id", "blocked_by", "needs", "touches"}
QA_KEYS = {"id", "verifies", "needs"}
WILDCARD = re.compile(r"[*?]")
STATES = re.compile(r"todo|done|dropped|carried→W[0-9]+[A-Z]?")
EXECUTOR = re.compile(r"\bExecutor: (?P<executor>[^·]*?)\s*(?:·|$)")
EPIC = re.compile(
    r"^### (?P<id>E[0-9]+)\b(?: \(continued from (?P<continued>[^)]*)\))?(?=[: ]|$)"
)
EPIC_EXECUTOR = re.compile(r"^- Executor: (?P<executor>.*?)\s*$")
EXECUTORS = {"agent", "human", "tbd"}
FINISHED = {"done", "dropped"}
PASSING = {"accepted", "accepted-with-findings"}
VERDICTS = {*PASSING, "rejected"}
WAVE_ID = re.compile(r"W[0-9]+[A-Z]?")
STATUS_CELL = re.compile(r"[`*]*(?P<status>[a-z]+)[`*]*(?:\s*\(.*\))?[`*]*")
# The first cell of a row of the wave table: `W02`, or a link such as `[W02](waves/W02-x.md)`
TABLE_ID = re.compile(r"\[?[`*]*(?P<id>W\d+[A-Z]?)[`*]*(?:\]\([^)]*\))?")
# A cell of a markdown table ends at a pipe that no backslash escapes
CELL = re.compile(r"(?<!\\)\|")
LEGACY = {
    "proposed": "draft",
    "planned": "draft",
    "active": "ready",
    "done": "implemented",
}
STATUSES = {"draft", "ready", "implemented", "dropped", *LEGACY}
PARKED = re.compile(r"W8\d\d[A-Z]?")
# Labels of the issues, as references/github-sync.md and label-for-issues define
STOP_LABELS = ("0-impediment", "needs-replan")
WIP_PREFIX = "1-wip-"
PASSING_LABELS = {"qa:accepted", "qa:accepted-with-findings"}
VERDICT_LABELS = {*PASSING_LABELS, "qa:rejected"}
# An open issue with one of these labels waits for Procedure C
TRIAGE_LABELS = {"discovery", "qa-finding", "needs-replan"}
EPIC_LABEL = "4-epic"
# ID rule 3: `Next IDs: E12, D007` in 01-project.md
NEXT_IDS = re.compile(r"^\W*Next IDs:(?P<ids>.*)$", re.MULTILINE)
DECISION = re.compile(r"^#{1,6} D(?P<number>\d+)\b", re.MULTILINE)
SKILL = Path(__file__).resolve().parents[1]
BRIGADE = SKILL.parent / "brigade-mode" / "SKILL.md"
SCHEMA = SKILL / "references" / "graph.schema.json"
RELEASE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
HISTORY = ("created_with", "planned_with", "validated_with")
ISSUE_NUMBER = re.compile(r"#(\d+)\b")
# A line of a brief, such as `- Verify: …` or `- QA scenarios (≤ 8):`, and an
# item to do below it
FIELD = re.compile(r"^- (?P<name>[A-Z][A-Za-z ]*?)(?: \([^)]*\))?:")
ITEM = re.compile(r"^\s+- \[ \] \S")
# The first or the last line of an example in a brief. The last line has the
# run of the first line or a longer one, and nothing after it
FENCE = re.compile(r"^\s*(?P<run>`{3,}|~{3,})(?P<info>[^`]*)$")
# The lines that the executor of a `todo` brief works from, as the brief rules
# of references/wave-file.md list them
REQUIRED_LINES = {
    "task": ("Today", "After", "Acceptance", "Verify"),
    "qa": ("Procedure", "QA scenarios"),
    "demo": ("Procedure", "Today", "After", "Acceptance", "Verify"),
}
# Each of these lines has one `- [ ]` item or more
LIST_LINES = {"Acceptance", "QA scenarios"}


def briefs_in(
    text: str, *, outline: bool = False
) -> tuple[dict[str, dict[str, Any]], list[int]]:
    """Return briefs by ID and the line numbers of malformed headings or fences."""
    briefs: dict[str, dict[str, Any]] = {}
    malformed: list[int] = []
    current: dict[str, Any] | None = None
    block: list[str] | None = None
    section: str | None = None
    fence: str | None = None
    opened = 0
    parent = None
    lines = text.splitlines()
    for number, line in enumerate(lines, start=1):
        if block is not None:
            if line.strip() == "```":
                if current is None and any(
                    '"blocked_by"' in part or '"verifies"' in part for part in block
                ):
                    malformed.append(opened)
                if current is not None:
                    current["blocks"].append("\n".join(block))
                    current["source"] = "\n".join(lines[current["line"] - 1 : number])
                block = None
            else:
                block.append(line)
            continue
        if fence is not None:
            if (
                (mark := FENCE.match(line))
                and mark["run"].startswith(fence)
                and not mark["info"].strip()
            ):
                fence = None
            continue
        if TASK_HEADING.match(line) and not BRIEF.match(line):
            malformed.append(number)
            current = None
            continue
        if line.strip() != "```json" and (mark := FENCE.match(line)):
            fence = mark["run"]
            opened = number
        elif current is not None and not current["blocks"] and fence is None:
            if field := FIELD.match(line):
                section = field["name"]
                current["lines"].setdefault(section, 0)
                if section in ("Verify", "Final epic QA") and (
                    value := line[field.end() :].strip()
                ):
                    current[section] = value
            elif section and ITEM.match(line):
                current["lines"][section] += 1
        if line.strip() == "```json":
            block = []
            opened = number
        elif (
            current is not None
            and current["blocks"]
            and line.strip()
            and not HEADING.match(line)
        ):
            current.setdefault("after", number)
        elif HEADING.match(line):
            found = BRIEF.match(line)
            current = None
            section = None
            fence = None
            if line.startswith("#### ") and not found and not outline:
                malformed.append(number)
            if not line.startswith("####"):
                epic = EPIC.match(line)
                parent = epic["id"] if epic else None
            if found:
                issue = ISSUE.search(line)
                unread = None if issue else UNREAD.search(line)
                current = {
                    "line": number,
                    "parent": parent,
                    "qa": found["kind"] == "QA",
                    "wave": found["wave"],
                    "state": "todo",
                    "issue": int(issue["number"]) if issue else None,
                    "unread": unread["reference"] if unread else None,
                    "blocks": [],
                    "lines": {},
                    "duplicate": found["id"] in briefs,
                }
                briefs[found["id"]] = current
        elif current is not None and (state := STATE.match(line)):
            if current.get("kind_line") or line.count("State:") != 1:
                raise ScriptError(
                    f"line {number}: keep one Kind line and one State per brief"
                )
            current["kind_line"] = number
            current["state"] = state["state"]
            if executor := EXECUTOR.search(line):
                current["executor"] = executor["executor"]
            if verdict := VERDICT.search(line):
                current["verdict"] = verdict["verdict"]
        elif current is not None and line.startswith("- Fixes finding:"):
            current["fix"] = True
    if block is not None or fence is not None:
        malformed.append(opened)
    return briefs, malformed


def front_matter(text: str) -> dict[str, str]:
    """The `key: value` lines of the front matter, without comments or quotes."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    found: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, colon, value = line.partition(":")
        if colon:
            if key.strip() in found:
                raise ScriptError(
                    f"duplicate front matter key {key.strip()!r}; keep one value"
                )
            found[key.strip()] = value.split("#")[0].strip().strip("\"'")
    else:
        raise ScriptError("close the wave front matter with ---")
    return found


@cache
def release() -> str:
    version = front_matter((SKILL / "SKILL.md").read_text(encoding="utf-8")).get(
        "version", ""
    )
    if not RELEASE.fullmatch(version):
        raise ScriptError(f"{SKILL}/SKILL.md: expected version X.Y.Z")
    return version


def release_files(version: str, *, sync: bool, dry_run: bool) -> Mapping[str, Any]:
    """The planning skill owns the release. Authoring sync derives the other two copies."""
    if sync and SKILL.parent.parent.name != "authoring":
        raise UsageError("--sync-version only runs in the authoring tree")
    files = {}
    schema_text = SCHEMA.read_text(encoding="utf-8")
    schema = json.loads(schema_text, object_pairs_hook=unique_object)
    if schema["properties"]["schema_version"]["const"] != version:
        files[SCHEMA] = re.sub(
            r'("schema_version": \{ "const": )"[^"]+"',
            rf'\g<1>"{version}"',
            schema_text,
        )
    if BRIGADE.is_file() or sync:
        brigade = BRIGADE.read_text(encoding="utf-8")
        if front_matter(brigade).get("version") != version:
            files[BRIGADE] = re.sub(
                r"(?m)^version: .*$", f'version: "{version}"', brigade, count=1
            )
    report: dict[str, Any] = {"version": version}
    if files:
        if not sync:
            raise ScriptError(
                f"planning release {version} differs in {', '.join(map(str, files))}; reinstall matching skills or run --sync-version in authoring"
            )
        report["changes"] = [["write", str(path)] for path in files]
        for path, body in files.items():
            if body == path.read_text(encoding="utf-8"):
                raise ScriptError(
                    f"{path}: missing release marker; restore it before syncing"
                )
        if not dry_run:
            for path, body in files.items():
                replace_text(path, body)
    return report


def replace_text(path: Path, text: str) -> None:
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        pending = Path(folder) / path.name
        pending.write_text(text, encoding="utf-8")
        if path.exists():
            pending.chmod(stat.S_IMODE(path.stat().st_mode))
        pending.replace(path)


class IncompatibleRelease(ScriptError):
    """The installed release cannot interpret this wave or graph."""


def history(front: Mapping[str, str]) -> dict[str, str | None]:
    values = {key: front.get(key) for key in HISTORY}
    if legacy := front.get("skill_version"):
        if values["created_with"] not in (None, legacy):
            raise ScriptError(
                "created_with disagrees with skill_version; preserve the creation version"
            )
        values["created_with"] = legacy
    previous = (0,)
    for key, value in values.items():
        if value is None:
            continue
        if not RELEASE.fullmatch(value):
            raise ScriptError(f"{key}: expected X.Y.Z, got {value!r}")
        number = tuple(map(int, value.split(".")))
        if number < previous or number > tuple(map(int, release().split("."))):
            raise IncompatibleRelease(
                f"{key}: incompatible planning version {value}; check history and install a compatible release"
            )
        previous = number
    return values


Scope = list[tuple[str, str, str]]


def wave_digest(text: str, scope: Scope | None = None) -> str:
    # Only the digest itself is omitted. Brief edits must invalidate a same-release receipt.
    content = re.sub(r"(?m)^validation_sha256:[^\n]*\n", "", text, count=1)
    if scope:
        content = json.dumps([content, scope], ensure_ascii=False)
    return hashlib.sha256(content.encode()).hexdigest()


def validation_state(
    text: str, version: str | None = None, *, scope: Scope | None = None
) -> str:
    front = front_matter(text)
    status = front.get("status", "")
    if LEGACY.get(status, status) != "ready":
        return "draft" if LEGACY.get(status, status) == "draft" else "historical"
    if front.get("validated_with") == (version or release()) and front.get(
        "validation_sha256"
    ) == wave_digest(text, scope):
        return "current"
    return "revalidate"


def stamped(text: str, *, prepare: bool, scope: Scope) -> str:
    front = front_matter(text)
    fields = history(front)
    if front.get("status") not in ("ready", "active"):
        raise ScriptError(
            "only a ready wave can be prepared or revalidated; keep drafts and closed waves unchanged"
        )
    lines = text.splitlines(keepends=True)
    end = next(
        (i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None
    )
    if end is None:
        raise ScriptError("close the wave front matter with ---")
    if prepare:
        fields["planned_with"] = release()
    fields["validated_with"] = release()
    prefix = [
        line
        for line in lines[:end]
        if line.partition(":")[0].strip() not in {*fields, "validation_sha256"}
    ]
    prefix += [
        f'{key}: "{value}"\n' for key, value in fields.items() if value is not None
    ]
    before, after = "".join(prefix), "".join(lines[end:])
    return (
        before + f'validation_sha256: "{wave_digest(before + after, scope)}"\n' + after
    )


def is_active(front: Mapping[str, str]) -> bool:
    return front.get("status") == "active" or (
        front.get("status") == "ready" and front.get("active") == "true"
    )


def wave_errors(
    path: Path, front: Mapping[str, str], briefs: Mapping[str, dict[str, Any]]
) -> list[str]:
    status = front.get("status", "unknown")
    wave = front.get("id", path.stem.split("-")[0])
    errors = []
    version = version_of(front, creation=True)
    if "id" in front and not WAVE_ID.fullmatch(wave):
        errors.append(f"{path}:1: invalid wave ID {wave!r}; use WNN or WNNB")
    if front.get("executor") == "tbd" and "id" not in front:
        errors.append(f"{path}: give the tbd wave an id")
    if "status" in front and (
        status not in STATUSES or (status in LEGACY and version >= (4, 7))
    ):
        errors.append(
            f"{path}:1: `status` is {status!r}; write draft, ready, implemented or dropped"
        )
    if front.get("active", "false") not in (
        ("true", "false") if status == "ready" else ("false",)
    ):
        errors.append(f"{path}:1: use `active: true` only with `status: ready`")
    if PARKED.fullmatch(wave) and LEGACY.get(status, status) != "draft":
        errors.append(
            f"{path}:1: {wave} is parked; keep it draft and move its scope to a regular wave"
        )
    for name, brief in briefs.items():
        where = f"{path}:{brief['line']}: {name}"
        state = brief["state"]
        if status in ("implemented", "done", "dropped") and state == "todo":
            errors.append(
                f"{where} is `todo` in a wave that is `{status}`; give it `done`, "
                "`dropped` or `carried→WNN`"
            )
        if brief["wave"] and status == "implemented" and state != "done":
            errors.append(
                f"{where}: finish the demo before marking the wave implemented"
            )
        if is_carried(brief) and PARKED.fullmatch(state.removeprefix("carried→")):
            errors.append(
                f"{where} is `{state}`; carry work to a regular wave outside parking"
            )
    return errors


def epics_in(text: str) -> dict[str, dict[str, Any]]:
    """Read declared epic metadata, including continuations without a title."""
    epics: dict[str, dict[str, Any]] = {}
    current: dict[str, Any] | None = None
    fence = None
    for number, line in enumerate(text.splitlines(), start=1):
        if mark := FENCE.match(line):
            if fence is None:
                fence = mark["run"]
            elif mark["run"].startswith(fence) and not mark["info"].strip():
                fence = None
        if fence:
            continue
        if HEADING.match(line):
            found = EPIC.match(line)
            current = None
            if found:
                current = {
                    "line": number,
                    "continued": found["continued"],
                    "duplicate": found["id"] in epics,
                }
                epics[found["id"]] = current
                if issue := ISSUE.search(line):
                    current["issue"] = int(issue["number"])
                elif unread := UNREAD.search(line):
                    current["unread"] = unread["reference"]
                if title := line[found.end() :].partition("→")[0].lstrip(": ").strip():
                    current["title"] = title
        elif current is not None and (executor := EPIC_EXECUTOR.match(line)):
            current["executor"] = executor["executor"]
        elif (
            current is not None
            and line.startswith("- Full check:")
            and (full := line.partition(":")[2].strip())
        ):
            current["full_check"] = full
    return epics


def epic_ids(epics: Mapping[str, Any], briefs: Mapping[str, Any]) -> set[str]:
    """Old files can have local briefs without an epic heading. Exclude demos."""
    return set(epics) | {epic_of(name) for name in briefs if name.startswith("E")}


def version_of(front: Mapping[str, str], *, creation: bool = False) -> tuple[int, ...]:
    """Use creation only for historical syntax. Validation runs under the selected release."""
    version = front.get("created_with", front.get("skill_version", ""))
    if not creation:
        version = front.get("validated_with", front.get("planned_with", version))
    numbers = re.findall(r"\d+", version)
    return tuple(int(number) for number in numbers) or (0,)


def epic_of(brief_id: str) -> str:
    return brief_id.split("-")[0]


def is_carried(brief: Mapping[str, Any]) -> bool:
    return brief["state"].startswith("carried")


def declaration_errors(
    wave_file: Path, text: str, briefs: Mapping[str, dict[str, Any]]
) -> list[str]:
    """What is wrong with each `Executor` value of the wave, its epics and its
    tasks. An explicit value always counts; only a file of version 3.0.0 or
    later must give each one."""
    errors: list[str] = []
    front = front_matter(text)
    epics = epics_in(text)
    required = version_of(front) >= (3,) or front.get("status") == "ready"
    wave = front.get("executor")
    if wave is None and required:
        errors.append(
            f"{wave_file}:1: the front matter has no `executor`; "
            "add `executor: agent`, `human` or `tbd`"
        )
    elif wave is not None and wave not in EXECUTORS:
        errors.append(
            f"{wave_file}:1: `executor` is {wave!r}; write agent, human or tbd"
        )
    for epic_id, epic in epics.items():
        where = f"{wave_file}:{epic['line']}: {epic_id}"
        if epic["duplicate"]:
            errors.append(f"{where} has more than one epic heading; keep one")
        if epic["continued"] is not None and not WAVE_ID.fullmatch(epic["continued"]):
            errors.append(f"{where} needs a wave ID in (continued from WNN)")
        value = epic.get("executor")
        if value is None and required and not epic["continued"]:
            errors.append(
                f"{where} has no `- Executor:` line; add `agent`, `human` or `tbd`"
            )
        elif value is not None and value not in EXECUTORS:
            errors.append(f"{where} has `Executor: {value}`; write agent, human or tbd")
    for brief_id, brief in briefs.items():
        if brief["qa"]:
            continue
        where = f"{wave_file}:{brief['line']}: {brief_id}"
        value = brief.get("executor")
        if value == "tbd":
            errors.append(
                f"{where} has `Executor: tbd`; make it a spike or a human task, "
                "or move it to a later wave"
            )
        elif value is None and required:
            errors.append(f"{where} has no `Executor`; add `agent` or `human`")
        elif value is not None and value not in ("agent", "human"):
            errors.append(f"{where} has `Executor: {value}`; write agent or human")
    return errors


def line_errors(
    wave_file: Path, text: str, briefs: Mapping[str, dict[str, Any]]
) -> list[str]:
    """Each required line that a `todo` brief lacks. Only a wave file of
    version 4.5.0 or later or a ready wave must have these lines."""
    front = front_matter(text)
    if version_of(front) < (4, 5) and front.get("status") != "ready":
        return []
    errors: list[str] = []
    for brief_id, brief in briefs.items():
        if brief["state"] != "todo":
            continue
        kind = "demo" if brief["wave"] else "qa" if brief["qa"] else "task"
        where = f"{wave_file}:{brief['line']}: {brief_id}"
        for name in REQUIRED_LINES[kind]:
            if name not in brief["lines"] or (
                name == "Verify"
                and version_of(front) >= (4, 8)
                and not brief.get("Verify")
            ):
                errors.append(
                    f"{where} has no `- {name}:` line; add it as the template "
                    "of references/wave-file.md shows"
                )
            elif name in LIST_LINES and not brief["lines"][name]:
                errors.append(
                    f"{where} has no `- [ ]` item below `- {name}:`; add one "
                    "command or exact steps, with the expected result"
                )
    return errors


def executor_errors(
    wave_file: Path,
    text: str,
    briefs: Mapping[str, dict[str, Any]],
    before: Mapping[str, set[str]],
) -> list[str]:
    """The declaration errors, then, in a ready wave, what makes a declared
    `Executor` disagree with its tasks or a human task wait for agent work."""
    errors = declaration_errors(wave_file, text, briefs)
    front = front_matter(text)
    epics = epics_in(text)
    wave = front.get("executor")
    if front.get("status") not in ("ready", "active"):
        return errors

    human = {
        brief_id
        for brief_id, brief in briefs.items()
        if brief.get("executor") == "human"
        and (brief["state"] in ("todo", "done") or is_carried(brief))
    }
    declared = [("the wave", f"{wave_file}:1", wave, human)]
    declared += [
        (
            epic_id,
            f"{wave_file}:{epic['line']}",
            epic.get("executor"),
            {brief_id for brief_id in human if epic_of(brief_id) == epic_id},
        )
        for epic_id, epic in epics.items()
    ]
    human_epics = {
        epic_id for epic_id, epic in epics.items() if epic.get("executor") == "human"
    }
    for name, where, value, own in declared:
        if value == "agent" and own:
            errors.append(
                f"{where}: {name} declares `agent` but has the human tasks "
                f"{sorted(own)}; declare `human`"
            )
        if value == "human" and not own:
            errors.append(
                f"{where}: {name} declares `human` but has no human task that is "
                "todo or done; add the human task or declare `agent`"
            )
    if wave == "agent" and human_epics:
        errors.append(
            f"{wave_file}:1: the wave declares `agent` but has the human epics "
            f"{sorted(human_epics)}; declare `human`"
        )
    for brief_id in sorted(human):
        if briefs[brief_id]["state"] != "todo":
            continue
        waiting = sorted(
            blocker
            for blocker in before.get(brief_id, set())
            if briefs[blocker]["state"] not in FINISHED
            and (briefs[blocker]["qa"] or briefs[blocker].get("executor") == "agent")
        )
        if waiting:
            errors.append(
                f"{wave_file}:{briefs[brief_id]['line']}: {brief_id} is a human task "
                f"that waits for the unfinished agent or QA tasks {waiting} of the "
                "same wave, and agents start the wave only after its human tasks; "
                "move it to a later wave"
            )
    return errors


def wave_files(folder: Path) -> list[Path]:
    """Each wave file of a waves folder. The folder is flat."""
    return sorted(folder.glob("*.md"))


def table_rows(text: str) -> tuple[list[tuple[int, str, str]], set[int]]:
    """Find the wave table without relying on the language of its headings."""
    tables: list[list[tuple[int, str, list[str]]]] = [[]]
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.lstrip().startswith("|"):
            tables.append([])
            continue
        cells = [cell.strip() for cell in CELL.split(line.strip().strip("|"))]
        if wave := TABLE_ID.fullmatch(cells[0]):
            tables[-1].append((number, wave["id"], cells))

    def word(cells: Sequence[str], column: int) -> str:
        """The status of a cell: one status word, then at most a note in
        brackets, as in `dropped (D004)`. A goal such as `active users` has none."""
        found = STATUS_CELL.fullmatch(cells[column]) if column < len(cells) else None
        return found["status"] if found else ""

    marked: set[int] = set()
    rows: list[tuple[int, str, str]] = []
    for table in tables:
        width = max((len(cells) for _, _, cells in table), default=0)
        columns = [
            column
            for column in range(1, width)
            if all(word(cells, column) in STATUSES for _, _, cells in table)
        ]
        if table and columns:
            column = columns[-1]
            rows = [(n, wave, word(cells, column)) for n, wave, cells in table]
            marked = {
                n
                for n, _, cells in table
                if cells[column].rstrip("`*").endswith("(active)")
            }
            break
    return rows, marked


def table_errors(
    index: "WaveIndex", statuses: Mapping[str, str], active: set[str]
) -> list[str]:
    project, folder = index.table, index.folder
    if index.table_text is None:
        return []
    rows, marked = index.rows, index.marked
    errors: list[str] = []
    if len(index.rank) != len(rows):
        errors.append(f"{project}: list each wave only once")
    if not rows:
        missing = (
            f"{project}: no table gives each wave one status; add the wave table, "
            "with one row for each wave file and draft, ready, implemented "
            "or dropped in its status column"
        )
        return [missing]
    for number, wave, status in rows:
        actual = statuses.get(wave)
        if actual is None:
            errors.append(
                f"{project}:{number}: the wave table has {wave}, which no wave "
                f"file in {folder} defines; add the wave file or correct the row"
            )
        elif actual != status:
            errors.append(
                f"{project}:{number}: the wave table gives {wave} the status "
                f"`{status}`, and its wave file says `{actual}`; write one status "
                "in the two places"
            )
    listed = {wave for _, wave, _ in rows}
    errors += [
        f"{project}: the wave table has no row for {wave}; add the row"
        for wave in sorted(set(statuses) - listed)
    ]
    for number, wave, status in rows:
        if (number in marked) != (wave in active and status == "ready"):
            errors.append(
                f"{project}:{number}: match {wave}'s active flag with `ready (active)` in the table"
            )
    waiting: list[str] = []
    for _, wave, status in rows:
        if PARKED.fullmatch(wave):
            continue
        if wave in active and waiting:
            errors.append(
                f"{project}: {wave} is `active` after {waiting}, which are not "
                "closed; waves execute in the row order of the wave table"
            )
        if LEGACY.get(status, status) in ("draft", "ready"):
            waiting.append(wave)
        elif status in ("implemented", "done") and waiting:
            errors.append(
                f"{project}: {wave} is implemented after {waiting}; close waves in table order"
            )
    return errors


def next_id_errors(folder: Path, epics: set[int]) -> list[str]:
    """Where the `Next IDs` line of `01-project.md` gives an ID that the plan
    already uses (ID rule 3). `epics` has the number of each epic ID of the
    wave files; the decisions are the headings of `decisions.md`."""
    project = folder.parent / "01-project.md"
    if not project.is_file():
        return []
    line = NEXT_IDS.search(project.read_text(encoding="utf-8"))
    decisions = folder.parent / "decisions.md"
    logged = decisions.read_text(encoding="utf-8") if decisions.is_file() else ""
    highest = {
        "E": max(epics, default=0),
        "D": max((int(n) for n in DECISION.findall(logged)), default=0),
    }
    free = f"E{highest['E'] + 1:02d}, D{highest['D'] + 1:03d}"
    if line is None:
        return [f"{project}: no `Next IDs:` line; add `Next IDs: {free}`"]
    errors: list[str] = []
    for letter, used in highest.items():
        given = re.search(rf"\b{letter}(\d+)\b", line["ids"])
        if given is None:
            errors.append(
                f"{project}: `Next IDs` gives no next {letter} ID; write "
                f"`Next IDs: {free}`"
            )
        elif int(given[1]) <= used:
            errors.append(
                f"{project}: `Next IDs` gives {given[0]}, and the plan already "
                f"uses {letter}{used:0{len(given[1])}d}; write `Next IDs: {free}`"
            )
    return errors


def hitl(
    folder: Path, *, validating: Path | None = None, index: "WaveIndex | None" = None
) -> Mapping[str, Any]:
    """The unresolved human and `tbd` items of each wave file in a folder."""
    if not folder.is_dir():
        raise UsageError(
            f"{folder} is not a folder; with --hitl, give the waves folder, "
            "such as plan/waves"
        )
    index = index or WaveIndex(folder)
    waves = []
    errors = index.errors.copy()
    statuses: dict[str, str] = {}
    epic_numbers: set[int] = set()
    project_epics: set[str] = set()
    upcoming: set[str] = set()
    drafts: list[str] = []
    for path, front in index.fronts.items():
        text = index.texts[path]
        briefs = index.briefs[path]
        epics = {} if path in index.incompatible else epics_in(text)
        ids = epic_ids(epics, briefs)
        epic_numbers.update(int(name[1:]) for name in ids)
        unresolved: list[dict[str, str]] = []
        wave = front.get("executor", "unknown")
        status = front.get("status", "unknown")
        wave_id = front.get("id", path.stem)
        normalized = LEGACY.get(status, status)
        if normalized != "dropped" and not PARKED.fullmatch(wave_id):
            project_epics.update(ids)
            if normalized == "draft":
                drafts.append(wave_id)
            if normalized in ("ready", "draft"):
                upcoming.update(ids)
        validation = validation_state(text)
        graph_path = path.with_suffix(".graph.json")
        graph_version = None
        problems: list[str] = []
        try:
            provenance = history(front)
        except IncompatibleRelease as error:
            provenance = {key: front.get(key) for key in HISTORY}
            provenance["created_with"] = front.get(
                "created_with", front.get("skill_version")
            )
            validation = "incompatible"
            problems.extend(error.args)
        if validating is None and graph_path.is_file():
            try:
                graph_version = read_graph(graph_path).get("schema_version", 1)
            except IncompatibleRelease as error:
                graph_version = error.report["schema_version"]
                validation = "incompatible"
                problems.extend(error.args)
            except ScriptError:
                if path not in index.incompatible:
                    raise
        # During a multi-wave sync the other snapshots may still be pending.
        # Check the queue now and all published snapshots on the final readback.
        if (
            validating is None
            and not problems
            and (
                status == "ready"
                or (status == "active" and front.get("validated_with") == release())
            )
        ):
            # Rebuild in memory so stale or missing graphs cannot authorize hand-off.
            try:
                result = check(path, verify=True, accept_legacy=True, index=index)
                validation = result["validation"]
            except IncompatibleRelease as error:
                validation = "incompatible"
                problems.extend(error.args)
            except ScriptError as error:
                validation = "invalid"
                errors.extend(error.args)
        elif path != validating and not problems:
            errors += wave_errors(path, front, briefs)
            errors += executor_errors(path, text, briefs, {})
        statuses[wave_id] = status
        if wave == "tbd":
            unresolved.append({"id": front.get("id", path.stem), "executor": "tbd"})
        for epic_id, epic in epics.items():
            if epic.get("executor") == "tbd":
                unresolved.append({"id": epic_id, "executor": "tbd"})
        for brief_id, brief in briefs.items():
            value = brief.get("executor")
            state = brief["state"]
            if brief["qa"] or is_carried(brief):
                continue
            if value == "human" and state not in FINISHED:
                unresolved.append({"id": brief_id, "executor": value, "state": state})
        waves.append(
            {
                "wave": front.get("id", path.stem),
                "file": str(path),
                "status": normalized,
                **provenance,
                "schema_version": graph_version,
                "validation": validation,
                **({"version_errors": problems} if problems else {}),
                "epic_count": len(ids),
                "active": is_active(front),
                "executor": wave,
                "epics": {
                    name: epics.get(name, {}).get("executor", "unknown")
                    for name in sorted(ids)
                },
                "unresolved": unresolved,
                # Agents start only the active wave
                "agent_ready": is_active(front)
                and validation == "current"
                and not unresolved,
            }
        )
    if not waves and not errors:
        raise UsageError(f"{folder} has no wave file; give the waves folder")
    active = {wave["wave"] for wave in waves if wave["active"]}
    if len(active) > 1:
        errors.append(
            f"{folder}: the waves {sorted(active)} are all `active`; keep one active wave"
        )
    errors += table_errors(index, statuses, active)
    errors += next_id_errors(folder, epic_numbers)
    report = {
        "version": release(),
        "upcoming_epic_count": len(upcoming),
        "epic_count": len(project_epics),
        "draft_waves": drafts,
        "waves": waves,
    }
    if errors:
        for row in waves:
            row["agent_ready"] = False
        raise ScriptError(*errors, report=report)
    return report


def is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def pairs_problem(value: object, first: str, second: str) -> str | None:
    """Why `value` is not a list of objects with two non-empty text keys."""
    if not isinstance(value, list):
        return "must be a list"
    for item in value:
        if (
            not isinstance(item, dict)
            or set(item) != {first, second}
            or not all(is_text(part) for part in item.values())
        ):
            return f'each item must be {{"{first}": "...", "{second}": "..."}}'
    return None


def texts_problem(value: object) -> str | None:
    if not isinstance(value, list) or not all(is_text(item) for item in value):
        return "must be a list of non-empty strings"
    return None


def touches_problem(value: object) -> str | None:
    if problem := texts_problem(value):
        return problem
    assert isinstance(value, list)
    wrong = [
        path
        for path in value
        if WILDCARD.search(path.removesuffix("/**"))
        or path != path.strip()
        or path.endswith("/")
        or PurePosixPath(path).is_absolute()
        or "\\" in path
        or re.match(r"^[A-Za-z]:", path)
        or ".." in PurePosixPath(path).parts
        or not PurePosixPath(path.removesuffix("/**")).parts
        or "\x00" in path
    ]
    if wrong:
        return f"has {wrong}; write each entry as a path or as `dir/**` from the repository root without `..`"
    return None


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}; keep one value")
        result[key] = value
    return result


def graph_of(brief_id: str, brief: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """The parsed json block of one brief, and what is wrong with it."""
    if len(brief["blocks"]) != 1:
        return {}, [f"has {len(brief['blocks'])} json blocks; give it exactly one"]
    if "after" in brief:
        return {}, [f"has text after its json block, at line {brief['after']}; move it"]
    if not STATES.fullmatch(brief["state"]):
        return {}, [
            f"has the state {brief['state']!r}; write todo, done, dropped or carried→WNN"
        ]
    try:
        data = json.loads(brief["blocks"][0], object_pairs_hook=unique_object)
    except ValueError as error:
        return {}, [f"json block is invalid: {error}"]
    if not isinstance(data, dict):
        return {}, ["json block must be an object"]
    keys = QA_KEYS if brief["qa"] else TASK_KEYS
    problems = []
    if set(data) != keys:
        problems.append(f"json block must have exactly the keys {sorted(keys)}")
        return {}, problems
    if data["id"] != brief_id:
        problems.append(f'"id" is {data["id"]!r}; it must equal the heading')
    checks = [("needs", pairs_problem(data["needs"], "what", "check"))]
    if brief["qa"]:
        checks.append(("verifies", texts_problem(data["verifies"])))
        if data["verifies"] == []:
            checks.append(("verifies", "must name at least one task"))
    else:
        checks.append(("blocked_by", pairs_problem(data["blocked_by"], "id", "why")))
        checks.append(("touches", touches_problem(data["touches"])))
    problems += [f'"{key}" {problem}' for key, problem in checks if problem]
    if not problems:
        links = prerequisites(data)
        if len(set(links)) != len(links):
            problems.append("has duplicate dependencies; name each blocker once")
    return (data if not problems else {}), problems


class WaveIndex:
    """Resolve current briefs and transfer chains across wave files."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.texts = {p: p.read_text(encoding="utf-8") for p in wave_files(folder)}
        self.decisions = folder.parent / "decisions.md"
        self.decision_text = (
            self.decisions.read_text(encoding="utf-8")
            if self.decisions.is_file()
            else None
        )
        self.table = folder.parent / "01-project.md"
        self.table_text = (
            self.table.read_text(encoding="utf-8") if self.table.is_file() else None
        )
        self.rows, self.marked = table_rows(self.table_text or "")
        self.rank = {wave: n for n, wave, _ in self.rows}
        self.briefs: dict[Path, dict[str, dict[str, Any]]] = {}
        self.copies: dict[str, list[dict[str, Any]]] = {}
        self.errors: list[str] = []
        self.fronts: dict[Path, dict[str, str]] = {}
        self.incompatible: dict[Path, str] = {}
        self.unsupported_ids: dict[str, Path] = {}
        self.current: dict[str, dict[str, Any]] = {}
        issues: dict[int, str] = {}
        ids: set[str] = set()
        for path, text in self.texts.items():
            try:
                front = front_matter(text)
            except ScriptError as error:
                self.errors.append(f"{path}: {error}")
                continue
            self.fronts[path] = front
            wave = front.get("id", path.stem.split("-")[0])
            if wave in ids:
                self.errors.append(
                    f"{path}:1: `id: {wave}` is also the ID of another wave file; an ID names one wave"
                )
            ids.add(wave)
            self.briefs[path] = {}
            try:
                history(front)
                briefs, malformed = briefs_in(
                    text,
                    outline=front.get("status") in ("draft", "proposed", "planned"),
                )
            except IncompatibleRelease as error:
                self.incompatible[path] = f"{path}: {error}"
                # Use recognizable IDs only to diagnose a dependency on an opaque file.
                for line in text.splitlines():
                    if match := BRIEF.match(line):
                        self.unsupported_ids[match["id"]] = path
                continue
            except ScriptError as error:
                self.errors.append(f"{path}: {error}")
                del self.fronts[path]
                continue
            self.briefs[path] = briefs
            for line in malformed:
                self.errors.append(
                    f"{path}:{line}: this line is not a brief heading such as "
                    "`#### E04-T01: <title>`, or opens a fence that never closes; correct it"
                )
            for name, brief in briefs.items():
                if brief["duplicate"]:
                    self.errors.append(
                        f"{path}:{brief['line']}: {name} has more than one brief; keep one"
                    )
                brief.update(
                    wave_id=wave,
                    file=path.name,
                    active=is_active(front),
                    status=front.get("status"),
                )
                self.copies.setdefault(name, []).append(brief)
            epics = epics_in(text) if version_of(front, creation=True) >= (5,) else {}
            for name, entry in (briefs | epics).items():
                number = entry.get("issue")
                if number is not None and issues.setdefault(number, name) != name:
                    self.errors.append(
                        f"{path}:{entry['line']}: issue #{number} names both {issues[number]} and {name}; give each ID its own issue"
                    )
        for name, copies in self.copies.items():
            owners = [b for b in copies if not is_carried(b)]
            if len(owners) > 1:
                self.errors.append(
                    f"{owners[-1]['file']}: {name} is also a brief of {[b['file'] for b in owners[:-1]]}; keep one current copy"
                )
            if len(owners) != len(copies):
                self.check_transfers(name, copies)
            # During active review a brief can be marked carried before the copy exists.
            self.current[name] = (
                owners[0]
                if owners
                else next((b for b in copies if b["active"]), copies[0])
            )

    def check_transfers(self, name: str, copies: list[dict[str, Any]]) -> None:
        by_wave = {b["wave_id"]: b for b in copies}
        targets: set[str] = set()
        for src, brief in by_wave.items():
            if not is_carried(brief):
                continue
            if not STATES.fullmatch(brief["state"]):
                self.errors.append(
                    f"{brief['file']}:{brief['line']}: {name} has invalid state {brief['state']!r}; write carried→WNN"
                )
                return
            dst = brief["state"].removeprefix("carried→")
            if dst in targets or (
                src in self.rank
                and dst in self.rank
                and self.rank[dst] <= self.rank[src]
            ):
                self.errors.append(
                    f"{name}: invalid transfer {src} → {dst}; carry once to a later wave"
                )
            targets.add(dst)
            if dst not in by_wave and not brief["active"]:
                self.errors.append(
                    f"{name}: no wave file with `id: {dst}` has a brief for it; add the receiving copy"
                )
        starts = set(by_wave) - targets
        seen: set[str] = set()
        if len(starts) == 1:
            current = starts.pop()
            while current in by_wave and current not in seen:
                seen.add(current)
                if not is_carried(by_wave[current]):
                    break
                current = by_wave[current]["state"].removeprefix("carried→")
        if seen != set(by_wave) or len(by_wave) != len(copies):
            self.errors.append(
                f"{name}: broken or circular transfer; keep one chain with one current copy"
            )

    def scope(self, path: Path, graphs: Mapping[str, dict[str, Any]]) -> Scope:
        """Follow current prerequisites only. Leave unrelated draft blocks unread."""
        root_active = is_active(self.fronts[path])
        pending = [k for k, b in self.briefs[path].items() if not is_carried(b)]
        deps: dict[str, list[str]] = {}
        external = []
        later = []
        while pending:
            name = pending.pop()
            if name in deps:
                continue
            brief = self.current[name]
            wave = brief["wave_id"]
            if is_carried(brief):
                if brief["file"] != path.name:
                    raise ScriptError(
                        f"{name}: missing current copy; complete the transfer"
                    )
                deps[name] = []
                continue
            if brief["file"] == path.name:
                graph = graphs[name]
            else:
                graph, problems = graph_of(name, brief)
                if problems:
                    raise ScriptError(
                        *(
                            f"{brief['file']}:{brief['line']}: {name} {p}"
                            for p in problems
                        )
                    )
                external.append((name, wave, brief["source"]))
            deps[name] = prerequisites(graph)
            for parent in deps[name]:
                owner = self.current.get(parent)
                if not owner:
                    if parent in self.unsupported_ids:
                        raise IncompatibleRelease(
                            f"{name} needs {parent} in {self.incompatible[self.unsupported_ids[parent]]}"
                        )
                    raise ScriptError(
                        f"{brief['file']}:{brief['line']}: {name} names {parent}, which no wave file in {self.folder} defines; correct the ID"
                    )
                other = owner["wave_id"]
                if other != wave and (
                    PARKED.fullmatch(other)
                    or (
                        (brief["active"] or root_active)
                        and owner["status"] in ("ready", "draft", "planned", "proposed")
                    )
                    or (
                        wave in self.rank
                        and other in self.rank
                        and self.rank[other] > self.rank[wave]
                    )
                ):
                    later.append(
                        f"{name} in {wave} depends on {parent} in later or parked wave {other}; reorder the work"
                    )
                pending.append(parent)
        if cycle := cycle_in(deps):
            raise ScriptError(f"{path}: cycle {' → '.join(cycle)}; remove a dependency")
        if later:
            raise ScriptError(*later)
        if self.decision_text:
            targets = (
                set(deps)
                | {epic_of(k) for k in deps}
                | {self.current[k]["wave_id"] for k in deps}
            )
            texts = [self.texts[path], *(source for _, _, source in external)]
            referenced = {
                key for text in texts for key in re.findall(r"\bD[0-9]+\b", text)
            }
            for decision in DECISION.finditer(self.decision_text):
                key = "D" + decision["number"]
                depth = decision[0].index(" ")
                end = re.compile(rf"^#{{1,{depth}}} ", re.MULTILINE).search(
                    self.decision_text, decision.end()
                )
                section = self.decision_text[
                    decision.start() : end.start() if end else None
                ].rstrip()
                affects = re.findall(r"(?m)^- Affects: (.*)$", section)
                if key in referenced or targets.intersection(
                    re.findall(
                        r"\b(?:W[0-9]+[A-Z]?|E[0-9]+(?:-(?:T|QA)[0-9]+)?)\b",
                        " ".join(affects),
                    )
                ):
                    external.append((key, "decision", section))
        return sorted(external)

    def unchanged(self) -> bool:
        return (
            wave_files(self.folder) == list(self.texts)
            and (
                self.decisions.read_text(encoding="utf-8")
                if self.decisions.is_file()
                else None
            )
            == self.decision_text
            and all(
                p.read_text(encoding="utf-8") == text for p, text in self.texts.items()
            )
            and (
                self.table.read_text(encoding="utf-8") if self.table.is_file() else None
            )
            == self.table_text
        )


def prerequisites(graph: Mapping[str, Any]) -> list[str]:
    return (
        graph["verifies"]
        if "verifies" in graph
        else [edge["id"] for edge in graph["blocked_by"]]
    )


def overlap(first: str, second: str) -> bool:
    """Whether two `touches` entries, each a path or `dir/**`, share a path."""
    first, second = str(PurePosixPath(first)), str(PurePosixPath(second))
    if not first.endswith("/**") and not second.endswith("/**"):
        return first == second
    a, b = first.removesuffix("**"), second.removesuffix("**")
    if first.endswith("/**") and second.endswith("/**"):
        return a.startswith(b) or b.startswith(a)
    folder, path = (a, b) if first.endswith("/**") else (b, a)
    return path.startswith(folder)


def cycle_in(blockers: Mapping[str, list[str]]) -> list[str] | None:
    """One cycle of the graph as a list of IDs, or None."""
    done: set[str] = set()
    for start in blockers:
        path: list[str] = []
        stack = [(start, iter(blockers[start]))]
        path.append(start)
        while stack:
            node, rest = stack[-1]
            following = next(rest, None)
            if following is None:
                done.add(node)
                stack.pop()
                path.pop()
            elif following in path:
                return [*path[path.index(following) :], following]
            elif following not in done:
                path.append(following)
                stack.append((following, iter(blockers[following])))
    return None


def local_order(
    wave_file: Path, blockers: Mapping[str, list[str]]
) -> tuple[list[list[str]], dict[str, set[str]]]:
    """Keep local depths independent of the length of earlier waves."""
    if cycle := cycle_in(blockers):
        raise ScriptError(
            f"{wave_file}: cycle {' → '.join(cycle)}; remove one `blocked_by` of it"
        )

    depth: dict[str, int] = {}

    def depth_of(brief_id: str) -> int:
        if brief_id not in depth:
            depth[brief_id] = 1 + max(map(depth_of, blockers[brief_id]), default=-1)
        return depth[brief_id]

    before: dict[str, set[str]] = {}

    def before_of(brief_id: str) -> set[str]:
        if brief_id not in before:
            before[brief_id] = set(blockers[brief_id]).union(
                *(before_of(blocker) for blocker in blockers[brief_id])
            )
        return before[brief_id]

    for brief_id in sorted(blockers, key=depth_of):
        before_of(brief_id)
    batches: list[list[str]] = [[] for _ in range(max(depth.values()) + 1)]
    for brief_id in blockers:
        batches[depth[brief_id]].append(brief_id)
    return batches, before


def state_errors(
    wave_file: Path,
    text: str,
    briefs: Mapping[str, dict[str, Any]],
) -> list[str]:
    """A completed QA has one verdict. Earlier formats can omit the field."""
    errors: list[str] = []
    front = front_matter(text)
    strict = version_of(front) >= (4,) or front.get("status") == "ready"
    for brief_id, brief in briefs.items():
        where = f"{wave_file}:{brief['line']}: {brief_id}"
        state = brief["state"]
        if not brief["qa"]:
            continue
        verdict = brief.get("verdict")
        if verdict is None:
            if strict:
                errors.append(f"{where} has no `Verdict:`; write a verdict or `—`")
            continue
        # A `done` QA task has one verdict, and no other QA task has one
        if state == "done" and verdict not in VERDICTS:
            errors.append(
                f"{where} is `done` with the verdict {verdict!r}; write accepted, "
                "accepted-with-findings or rejected"
            )
        if state != "done" and verdict != "—":
            errors.append(
                f"{where} is `{state}` with the verdict {verdict!r}; only a `done` "
                "QA task has a verdict: write `State: done` or `Verdict: —`"
            )
    return errors


def graph_errors(
    wave_file: Path,
    text: str,
    briefs: Mapping[str, dict[str, Any]],
    graphs: Mapping[str, dict[str, Any]],
    current: Mapping[str, dict[str, Any]],
    before: Mapping[str, set[str]],
) -> list[str]:
    """What breaks an invariant of references/state-machines.md in the
    blockers of one wave file: finished work, QA gates and the demo task."""
    errors: list[str] = []
    front = front_matter(text)
    planned_in_full = front.get("status") in ("ready", "active")

    for brief_id, brief in briefs.items():
        where = f"{wave_file}:{brief['line']}: {brief_id}"
        # A final verdict can release downstream work only after the entire
        # candidate lands. An earlier gate must use a separate intermediate QA.
        if (
            planned_in_full
            and version_of(front) >= (4, 8)
            and brief["qa"]
            and brief["state"] == "todo"
            and brief.get("Final epic QA")
        ):
            missing = sorted(
                name
                for name, task in briefs.items()
                if epic_of(name) == epic_of(brief_id)
                and not task["qa"]
                and task["state"] in ("todo", "done")
                and name not in graphs[brief_id]["verifies"]
            )
            if missing:
                errors.append(
                    f"{where}: add {missing} to final QA `verifies`; use a separate "
                    "intermediate QA for a gate inside this epic"
                )
        for blocker in prerequisites(graphs[brief_id]):
            other = current.get(blocker)
            if other is None:
                continue
            # S02: a task never finishes before its blockers. A fix task can
            # open again after the work that followed it, and a QA task keeps
            # the tasks that it tested
            if (
                brief["state"] == "done"
                and other["state"] == "todo"
                and not brief["qa"]
                and not other.get("fix")
            ):
                errors.append(
                    f"{where} is `done` and its blocker {blocker} is `todo`; read "
                    "the issue states again, or remove the blocker"
                )
            # A verdict covers the tasks that the QA task tested
            if (
                brief["qa"]
                and brief.get("verdict") in VERDICTS
                and other["state"] == "todo"
                and not other.get("fix")
            ):
                errors.append(
                    f"{where} has a verdict and tests {blocker}, which is `todo`; "
                    "a QA task that has a verdict or an assignee gets no new "
                    "task: give the task to the next QA task"
                )
            # S04: a task waits only for a QA task that can still pass
            if (
                brief["state"] in ("todo", "done")
                and not brief["qa"]
                and other["qa"]
                and other.get("verdict") == "rejected"
            ):
                errors.append(
                    f"{where} waits for {blocker}, which is `rejected`; name the "
                    "re-QA task that replaces it"
                )
        # S09: the demo task is never carried
        if brief["wave"] and is_carried(brief):
            errors.append(
                f"{where} is `{brief['state']}`; the demo task is never carried: "
                "remove each unfinished task from its `blocked_by` and wait for it"
            )
        # S09: the demo task waits for no QA task
        gates = sorted(
            blocker
            for blocker in prerequisites(graphs[brief_id])
            if (current.get(blocker) or {}).get("qa")
        )
        if brief["wave"] and gates:
            errors.append(
                f"{where} names the QA tasks {gates} in `blocked_by`; the demo "
                "does not wait for QA verdicts: remove them"
            )
        if not brief["wave"] or brief["state"] != "todo" or not planned_in_full:
            continue
        # S09: the demo task waits for each task of the wave
        waits = before.get(brief_id, set())
        missing = sorted(
            other_id
            for other_id, other in briefs.items()
            if not other["qa"]
            and other_id != brief_id
            and other["state"] in ("todo", "done")
            and other_id not in waits
        )
        if missing:
            errors.append(
                f"{where} does not wait for {missing}; the demo shows the work of "
                "the wave: add each one to its `blocked_by`"
            )
    return errors


def epic_index(
    epics: Mapping[str, dict[str, Any]],
    briefs: Mapping[str, dict[str, Any]],
    batches: list[list[str]],
) -> dict[str, dict[str, Any]]:
    """Index local work in graph order. A demo belongs only to its wave."""
    index: dict[str, dict[str, Any]] = {}
    for name in sorted(epic_ids(epics, briefs)):
        entry = epics.get(name, {})
        index[name] = {
            **{key: entry[key] for key in ("title", "full_check") if key in entry},
            "executor": entry.get("executor", "unknown"),
            "tasks": [],
            "qa": [],
            "final_qa": [],
        }
        if entry.get("continued"):
            index[name]["continued_from"] = entry["continued"]
    for batch in batches:
        for name in batch:
            brief = briefs[name]
            if brief["wave"]:
                continue
            epic = index[epic_of(name)]
            epic["qa" if brief["qa"] else "tasks"].append(name)
            if brief["qa"] and "Final epic QA" in brief:
                epic["final_qa"].append(name)
    return index


def graph_text(graph: Mapping[str, Any]) -> str:
    return json.dumps(graph, indent=2, ensure_ascii=False) + "\n"


def check(
    wave_file: Path,
    *,
    verify: bool,
    dry_run: bool = False,
    accept_legacy: bool = False,
    validate: bool = False,
    prepare: bool = False,
    repair: bool = False,
    index: WaveIndex | None = None,
) -> Mapping[str, Any]:
    if not wave_file.is_file():
        raise UsageError(f"{wave_file} is not a file; give the path of a wave file")
    index = index or WaveIndex(wave_file.parent)
    if wave_file in index.incompatible:
        raise IncompatibleRelease(index.incompatible[wave_file])
    if index.errors:
        raise ScriptError(*index.errors)
    if wave_file not in index.texts:
        raise UsageError(f"{wave_file}: give a Markdown wave file with a .md extension")
    original = index.texts[wave_file]
    briefs = index.briefs[wave_file]
    graphs = {}
    for name, brief in briefs.items():
        graph, problems = graph_of(name, brief)
        if problems:
            raise ScriptError(
                *(f"{wave_file}:{brief['line']}: {name} {p}" for p in problems)
            )
        graphs[name] = graph
    scope = index.scope(wave_file, graphs)
    text = stamped(original, prepare=prepare, scope=scope) if validate else original
    provenance = history(front_matter(text))
    front = front_matter(text)
    errors = wave_errors(wave_file, front, briefs)
    if not briefs:
        raise ScriptError(
            *errors,
            f"{wave_file} has no brief; a brief starts with a heading such as "
            "`#### E04-T01: <title>`",
        )
    wave_id = front.get("id")
    epics = epics_in(text)
    if front.get("status") == "ready" or (
        is_active(front) and front.get("validated_with")
    ):
        if not wave_id or f"{wave_id}-DEMO" not in briefs:
            errors.append(f"{wave_file}: add the wave ID and its demo brief")
        if not epics:
            errors.append(f"{wave_file}: add an epic with its tasks and QA")
        for epic, entry in epics.items():
            own = [b for name, b in briefs.items() if epic_of(name) == epic]
            if not entry["continued"] and not any(not b["qa"] for b in own):
                errors.append(f"{wave_file}: add a task for {epic}")
            if version_of(front) >= (4, 8) and not entry.get("full_check"):
                errors.append(f"{wave_file}: add the Full check for {epic}")
            if own and all(b["state"] == "dropped" or is_carried(b) for b in own):
                continue
            if any(b["qa"] for b in own):
                finals = [b for b in own if b["qa"] and b.get("Final epic QA")]
                if version_of(front) < (4, 8) or any(
                    b["state"] == "todo" for b in finals
                ):
                    continue
                pending = [b for b in own if not b["qa"] and b["state"] == "todo"]
                if not pending and any(
                    b.get("verdict") in PASSING or (is_active(front) and is_carried(b))
                    for b in finals
                ):
                    continue
                if all(b.get("fix") for b in pending) and any(
                    b.get("verdict") == "accepted-with-findings" for b in finals
                ):
                    continue
                errors.append(f"{wave_file}: identify the Final epic QA for {epic}")
                continue
            # A carried fix after accepted-with-findings needs only a reproduction check.
            if not (
                entry["continued"]
                and own
                and all(b.get("fix") for b in own)
                and any(
                    epic_of(name) == epic
                    and copy.get("verdict") == "accepted-with-findings"
                    for name, copies in index.copies.items()
                    for copy in copies
                    if copy["file"] != wave_file.name
                )
            ):
                errors.append(f"{wave_file}: add final QA for {epic}")
        for name, brief in briefs.items():
            if not brief["wave"] and epic_of(name) not in epics:
                errors.append(f"{wave_file}: add the epic for {name}")
    for brief_id, brief in briefs.items():
        where = f"{wave_file}:{brief['line']}: {brief_id}"
        # Legacy active waves can list all epic headings before the first brief.
        if (
            not brief["wave"]
            and (
                front.get("status") == "ready"
                or version_of(front, creation=True) >= (5,)
            )
            and brief["parent"] != epic_of(brief_id)
        ):
            errors.append(f"{where}: place the brief under ### {epic_of(brief_id)}")
        if brief["wave"] and wave_id and brief["wave"] != wave_id:
            errors.append(
                f"{where} is the demo of another wave; name it {wave_id}-DEMO"
            )
    if errors:
        raise ScriptError(*errors)

    blockers: dict[str, list[str]] = {}
    gates: dict[str, list[str]] = {}
    for brief_id, graph in graphs.items():
        where = f"{wave_file}:{briefs[brief_id]['line']}: {brief_id}"
        named = prerequisites(graph)
        blockers[brief_id] = []
        for blocker in named:
            if blocker == brief_id:
                errors.append(f"{where} names itself as a blocker; remove it")
                continue
            other = index.current.get(blocker)
            if other is None:
                errors.append(
                    f"{where} names {blocker}, which no wave file in "
                    f"{wave_file.parent} defines; correct the ID"
                )
                continue
            if briefs[brief_id]["state"] == "todo" and other["state"] == "dropped":
                errors.append(
                    f"{where} is blocked by {blocker}, which is dropped; "
                    "remove the blocker or name the task that replaces it"
                )
            if briefs[brief_id]["qa"] and other["wave"]:
                errors.append(f"{where} verifies the demo {blocker}; name tasks only")
            elif other["wave"]:
                errors.append(f"{where} cannot depend on demo {blocker}")
            if (
                briefs[brief_id]["qa"]
                and not other["qa"]
                and epic_of(blocker) != epic_of(brief_id)
            ):
                errors.append(f"{where} verifies {blocker} outside its epic")
            if briefs[brief_id]["qa"] and other["qa"]:
                errors.append(f"{where} verifies {blocker}, a QA task; name tasks only")
            elif other["qa"]:
                gates.setdefault(blocker, []).append(brief_id)
            if blocker in briefs:
                blockers[brief_id].append(blocker)
    if errors:
        raise ScriptError(*errors)
    batches, before = local_order(wave_file, blockers)
    open_tasks = [
        brief_id
        for brief_id, brief in briefs.items()
        if not brief["qa"] and brief["state"] == "todo"
    ]
    for pos, first in enumerate(open_tasks):
        for second in open_tasks[pos + 1 :]:
            if first in before[second] or second in before[first]:
                continue
            shared = sorted(
                {
                    f"`{a}` and `{b}`" if a != b else f"`{a}`"
                    for a in graphs[first]["touches"]
                    for b in graphs[second]["touches"]
                    if overlap(a, b)
                }
            )
            if shared:
                errors.append(
                    f"{wave_file}: {first} and {second} can run at the same time "
                    f"and both touch {', '.join(shared)}; add {first} to the "
                    f"`blocked_by` of {second}, or correct `touches`"
                )
    errors += line_errors(wave_file, text, briefs)
    errors += executor_errors(wave_file, text, briefs, before)
    errors += state_errors(wave_file, text, briefs)
    errors += graph_errors(wave_file, text, briefs, graphs, index.current, before)
    if errors:
        raise ScriptError(*errors)

    log.info("%d briefs, %d batches", len(briefs), len(batches))

    nodes = [
        {
            **graphs[brief_id],
            "kind": "qa" if brief["qa"] else "task",
            "state": brief["state"],
            **(
                {"executor": brief["executor"]}
                if "executor" in brief and not brief["qa"]
                else {}
            ),
        }
        for brief_id, brief in briefs.items()
    ]
    edges = [
        {"from": blocker, "to": brief_id, "why": why}
        for brief_id, graph in graphs.items()
        for blocker, why in (
            [(verified, "verifies") for verified in graph["verifies"]]
            if briefs[brief_id]["qa"]
            else [(edge["id"], edge["why"]) for edge in graph["blocked_by"]]
        )
    ]
    # The issue of each ID of the wave and of each blocker in another wave file
    numbers = {
        brief_id: found["issue"]
        for brief_id in dict.fromkeys([*briefs, *(edge["from"] for edge in edges)])
        if (found := index.current.get(brief_id)) and found["issue"] is not None
    }
    # A plan uses the issues of its own repository, written `→ #57`
    unread = {
        brief_id: found["unread"]
        for brief_id in dict.fromkeys([*briefs, *(edge["from"] for edge in edges)])
        if (found := index.current.get(brief_id)) and found.get("unread")
    }
    tbd = [wave_id or wave_file.stem] if front.get("executor") == "tbd" else []
    tbd += [name for name, entry in epics.items() if entry.get("executor") == "tbd"]
    base = {
        "wave_file": wave_file.name,
        "status": front.get("status", "unknown"),
        **({"active": is_active(front)} if front.get("status") == "ready" else {}),
        "tbd": tbd,
        "issues": numbers,
        "unread": unread,
        "nodes": nodes,
        "edges": edges,
        "batches": batches,
        "gates": gates,
    }
    graph_file = wave_file.with_suffix(".graph.json")
    prior = None
    existing = {}
    if graph_file.is_file():
        try:
            existing = read_graph(graph_file)
            prior = graph_file.read_text(encoding="utf-8")
        except IncompatibleRelease:
            raise
        except ScriptError:
            if not repair:
                raise
    # Compare historical snapshots before enriching their shared dictionaries.
    legacy = accept_legacy and version_of(front) < (4, 8) and prior == graph_text(base)
    entries = epic_index(epics, briefs, batches)
    for name, entry in epics.items():
        if "issue" in entry:
            numbers[name] = entry["issue"]
        if "unread" in entry:
            unread[name] = entry["unread"]
    for node in nodes:
        brief = briefs[node["id"]]
        if not brief["qa"] and "Verify" in brief:
            node["verify"] = brief["Verify"]
    details = {
        "wave": wave_id or "unknown",
        "executor": front.get("executor", "unknown"),
        "epic_count": len(entries),
        "epics": entries,
        **base,
    }
    if accept_legacy and prior == graph_text({"schema_version": 2, **details}):
        legacy = True
    previous = existing.get("schema_version")
    if accept_legacy and isinstance(previous, str) and previous != release():
        # An unchanged graph from an earlier release still describes its own snapshot.
        prior_state = validation_state(
            text, previous, scope=None if previous == "5.0.0" else scope
        )
        legacy = prior == graph_text(
            {
                "schema_version": previous,
                **provenance,
                "validation": prior_state,
                **details,
            }
        )
    state = "revalidate" if legacy else validation_state(text, scope=scope)
    content = graph_text(
        {"schema_version": release(), **provenance, "validation": state, **details}
    )
    report: dict[str, Any] = {
        "file": str(graph_file),
        "epic_count": len(entries),
        "version": release(),
        **provenance,
        "validation": state,
    }
    if validate:
        hitl(wave_file.parent, validating=wave_file, index=index)
    updates = {}
    if prior != content and not legacy:
        updates[graph_file] = content
    if original != text:
        updates[wave_file] = text
    if not updates:
        return report
    report["changes"] = [["write", str(path)] for path in updates]
    if verify:
        raise ScriptError(
            f"{graph_file} does not match the briefs; run "
            f"`uv run {Path(__file__).resolve()} {wave_file}` to write it",
            report=report,
        )
    if not dry_run:
        if not index.unchanged():
            raise ScriptError(
                f"inputs for {wave_file} changed during validation; read them again"
            )
        for path, body in updates.items():
            replace_text(path, body)
    return report


def names_of(values: object, key: str) -> list[str]:
    """The names in a `labels` or `assignees` list of `gh issue list --json`.
    An item without a name gives an empty text."""
    if not isinstance(values, list):
        return []
    names = [value.get(key) if isinstance(value, dict) else value for value in values]
    return [name.strip() if isinstance(name, str) else "" for name in names]


def piped_command(flag: str, target: str | Path) -> str:
    """The copy-ready piped command that feeds `gh issue list` JSON to `flag`."""
    script = shlex.quote(str(Path(__file__).resolve()))
    return f"{GH_ISSUE_LIST} | uv run {script} {flag} {shlex.quote(str(target))}"


def require_piped_stdin(stream: TextIO, *, flag: str, target: str | Path) -> None:
    """Refuse to start when stdin is a terminal, so the script never blocks
    waiting for EOF in an interactive PTY."""
    if stream.isatty():
        raise UsageError(
            f"stdin is a terminal; {flag} reads `gh issue list` JSON from a pipe. "
            f"Run: {piped_command(flag, target)}"
        )


def read_stdin(stream: TextIO, *, flag: str, target: str | Path, timeout: float) -> str:
    """Read UTF-8 text from `stream` with a deadline so a stalled pipe fails
    instead of blocking indefinitely."""
    require_piped_stdin(stream, flag=flag, target=target)
    try:
        fd = stream.fileno()
    except (AttributeError, OSError, ValueError):
        return stream.read()
    chunks: list[bytes] = []
    if stat.S_ISREG(os.fstat(fd).st_mode):
        while chunk := os.read(fd, 65536):
            chunks.append(chunk)
    else:
        deadline = time.monotonic() + timeout
        poller = select.poll()
        poller.register(fd, select.POLLIN)
        while True:
            remaining = deadline - time.monotonic()
            events = poller.poll(max(remaining, 0) * 1000) if remaining > 0 else []
            if not events:
                raise TemporaryError(
                    f"timed out after {timeout:g}s waiting for stdin; check the "
                    f"upstream command or raise --timeout. Run: "
                    f"{piped_command(flag, target)}"
                )
            try:
                chunk = os.read(fd, 65536)
            except BlockingIOError:
                continue
            if not chunk:
                break
            chunks.append(chunk)
    try:
        return b"".join(chunks).decode("utf-8")
    except UnicodeDecodeError as error:
        raise UsageError(
            f"stdin is not valid UTF-8: {error}; run: {piped_command(flag, target)}"
        ) from error


def issues_on(
    stream: TextIO,
    *,
    flag: str = "--ready",
    target: str | Path = "plan/waves",
    timeout: float = DEFAULT_STDIN_TIMEOUT,
) -> dict[int, dict[str, Any]]:
    """The issues of the `gh issue list` JSON on stdin, by number."""
    text = read_stdin(stream, flag=flag, target=target, timeout=timeout)
    try:
        listed = json.loads(text)
    except json.JSONDecodeError as error:
        raise UsageError(
            f"stdin is not JSON: {error}; run: {piped_command(flag, target)}"
        ) from error
    if not isinstance(listed, list) or not all(
        isinstance(issue, dict) and isinstance(issue.get("number"), int)
        for issue in listed
    ):
        raise UsageError(
            "stdin must be a JSON list of issues, each with `number`; "
            f"run: {piped_command(flag, target)}"
        )
    for issue in listed:
        if (
            str(issue.get("state", "")).upper() not in ("OPEN", "CLOSED")
            or not isinstance(issue.get("labels"), list)
            or not isinstance(issue.get("assignees"), list)
            or not all(names_of(issue["labels"], "name"))
            or not all(names_of(issue["assignees"], "login"))
        ):
            raise UsageError(
                f"issue #{issue['number']} on stdin has no valid `state`, `labels` "
                f"or `assignees`; run: {piped_command(flag, target)}"
            )
    return {
        issue["number"]: {
            "closed": str(issue.get("state", "")).upper() == "CLOSED",
            # `gh` gives COMPLETED, NOT_PLANNED or DUPLICATE; no reason counts
            # as completed, since the reason is optional in the input
            "dropped": str(issue.get("stateReason") or "COMPLETED").upper()
            != "COMPLETED",
            "labels": names_of(issue.get("labels"), "name"),
            "assignees": names_of(issue.get("assignees"), "login"),
        }
        for issue in listed
    }


def ready(args: argparse.Namespace) -> Mapping[str, Any]:
    require_piped_stdin(sys.stdin, flag="--ready", target=args.path)
    return readiness(Path(args.path), timeout=args.timeout)


def read_graph(path: Path) -> dict[str, Any]:
    try:
        graph = json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=unique_object
        )
        if not isinstance(graph, dict):
            raise TypeError("expected an object")
        if "schema_version" in graph:
            version = graph["schema_version"]
            supported = (
                isinstance(version, str)
                and RELEASE.fullmatch(version)
                and (5, 0, 0)
                <= tuple(map(int, version.split(".")))
                <= tuple(map(int, release().split(".")))
            )
            if not ((type(version) is int and version == 2) or supported):
                raise IncompatibleRelease(
                    f"{path}: unsupported schema_version {version!r}; use a compatible reader",
                    report={"schema_version": version},
                )
            count = graph.get("epic_count")
            if (
                not isinstance(graph.get("epics"), dict)
                or type(count) is not int
                or count != len(graph["epics"])
            ):
                raise ValueError("epic_count must match epics")
        elif "epics" in graph or "epic_count" in graph:
            raise ValueError("missing schema_version")
        return graph
    except (ValueError, TypeError) as error:
        raise ScriptError(
            f"{path} is not a current graph file ({error}); run "
            f"`uv run {Path(__file__).resolve()} --repair {path.with_suffix('').with_suffix('.md')}`"
        ) from error


def readiness(
    graph_file: Path,
    listed: Mapping[int, dict[str, Any]] | None = None,
    *,
    timeout: float = DEFAULT_STDIN_TIMEOUT,
) -> Mapping[str, Any]:
    """Whether each ID of a graph file is ready, blocked, in impediment, taken
    or closed, from the issue states on stdin, or from `listed`. Each guard is
    a rule of references/state-machines.md, read from the live issue states."""
    if not graph_file.is_file():
        raise UsageError(
            f"{graph_file} is not a file; with --ready, give the graph file, such "
            "as plan/waves/W02-user-onboarding.graph.json"
        )
    try:
        graph = read_graph(graph_file)
        nodes = {node["id"]: node for node in graph["nodes"]}
        numbers: dict[str, int] = graph["issues"]
        unread: dict[str, str] = graph["unread"]
        status: str = graph["status"]
        tbd: list[str] = graph["tbd"]
        edges: list[dict[str, str]] = graph["edges"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise ScriptError(
            f"{graph_file} is not a current graph file ({type(error).__name__}: "
            f"{error}); write it again with `uv run {Path(__file__).resolve()} "
            f"{graph_file.with_suffix('').with_suffix('.md')}`"
        ) from error
    validation = graph.get("validation", "revalidate")
    if status == "active" or (status == "ready" and graph.get("active") is True):
        if not graph_file.name.endswith(".graph.json"):
            raise ScriptError(
                f"{graph_file}: select the generated .graph.json beside its wave"
            )
        if listed is None:
            # --next already checked the project before passing its issue list.
            hitl(graph_file.parent)
        verified = check(
            graph_file.with_suffix("").with_suffix(".md"),
            verify=True,
            accept_legacy=True,
        )
        validation = verified["validation"]
    issues = (
        issues_on(sys.stdin, flag="--ready", target=graph_file, timeout=timeout)
        if listed is None
        else listed
    )

    def issue_of(brief_id: str) -> tuple[str, dict[str, Any] | None]:
        """How to name an ID in a reason, and its issue when stdin has it."""
        number = numbers.get(brief_id)
        if number is None:
            return brief_id, None
        return f"{brief_id} (#{number})", issues.get(number)

    def missing(brief_id: str) -> str:
        if brief_id in unread:
            return (
                f"the heading of {brief_id} gives its issue as `{unread[brief_id]}`: "
                "the script reads only `→ #57`, an issue of the repository of the plan"
            )
        if brief_id not in numbers:
            return (
                f"the graph file has no issue number for {brief_id}: sync the "
                "plan to GitHub, then write the graph file again"
            )
        return (
            f"stdin has no issue #{numbers[brief_id]} for {brief_id}: list the "
            "issues with `--state all` and without a label filter"
        )

    def carried(node: Mapping[str, Any]) -> str:
        """The wave that received a task of this wave file, or an empty text."""
        return str(node.get("state", "")).removeprefix("carried→") * (
            str(node.get("state", "")).startswith("carried→")
        )

    def is_qa(brief_id: str) -> bool:
        return nodes.get(brief_id, {}).get("kind") == "qa" or "-QA" in brief_id

    # S03: agents start a wave only when each human task is done or dropped
    humans = {
        brief_id: (
            f"the wave waits for the human task {name}" if issue else missing(brief_id)
        )
        for brief_id, node in nodes.items()
        if node.get("executor") == "human" and not carried(node)
        for name, issue in [issue_of(brief_id)]
        if issue is None or not issue["closed"]
    }

    def verdict(brief_id: str) -> tuple[str, list[str], list[str]]:
        """The status of an ID, each reason, and each ID that holds it."""
        node = nodes[brief_id]
        name, issue = issue_of(brief_id)
        if issue is None:
            return "blocked", [missing(brief_id)], []
        if issue["closed"]:
            return "closed", ["not completed" if issue["dropped"] else "completed"], []
        # S08: the receiving wave has the brief of a carried task
        if receiving := carried(node):
            reason = f"carried to {receiving}: its brief is in that wave"
            return "blocked", [reason], []
        # V05: a stop label holds the task until who resolves it removes it
        stops = [label for label in STOP_LABELS if label in issue["labels"]]
        if stops:
            reasons = [f"the issue has the label `{label}`" for label in stops]
            return "impediment", reasons, []
        # S01: one executor works on a task
        holders = [f"assigned to {login}" for login in issue["assignees"]]
        holders += [
            f"label `{label}`"
            for label in issue["labels"]
            if label.startswith(WIP_PREFIX)
        ]
        if holders:
            return "taken", holders, []
        # A verdict never changes: a QA issue that stays open after `rejected`
        # waits for the Coordinator, and its re-QA task is the one to do
        given = [label for label in issue["labels"] if label in VERDICT_LABELS]
        if node["kind"] == "qa" and given:
            reasons = [
                f"the QA task already has the verdict label `{label}`"
                for label in given
            ]
            return "blocked", reasons, []
        reasons = []
        waits_for: list[str] = []
        if status != "active" and not (
            status == "ready" and graph.get("active") is True
        ):
            reasons.append(f"the wave is `{status}`, not `active`")
        if node.get("executor") != "human":
            reasons += [f"{item} has the executor `tbd`" for item in tbd]
            reasons += humans.values()
            waits_for += [*tbd, *humans]
        for edge in edges:
            if edge["to"] != brief_id:
                continue
            blocker = edge["from"]
            name, other = issue_of(blocker)
            held = len(reasons)
            if other is None:
                reasons.append(missing(blocker))
            elif not other["closed"]:
                # S02: a task never starts while one of its blockers is open
                reasons.append(f"waits for {name}")
            elif other["dropped"]:
                reasons.append(
                    f"{name} is closed, but not as completed: wait for the plan "
                    "commit that removes or replaces this blocker"
                )
            elif is_qa(blocker) and node["kind"] != "qa":
                # S04: a task waits for the one passing verdict of its QA task
                given = VERDICT_LABELS.intersection(other["labels"])
                if len(given) != 1 or not given <= PASSING_LABELS:
                    reasons.append(
                        f"{name} is closed without one passing verdict label"
                    )
            if len(reasons) > held:
                waits_for.append(blocker)
        return ("blocked", reasons, waits_for) if reasons else ("ready", [], [])

    answers = []
    for brief_id, node in nodes.items():
        outcome, reasons, waits_for = verdict(brief_id)
        if outcome == "ready" and validation != "current":
            outcome = "blocked"
            reasons = ["run --revalidate on the wave before starting work"]
        answer: dict[str, Any] = {"id": brief_id, "status": outcome}
        if brief_id in numbers:
            answer["issue"] = numbers[brief_id]
        if "executor" in node:
            answer["executor"] = node["executor"]
        if reasons:
            answer["reason"] = "; ".join(reasons)
        if waits_for:
            answer["waits_for"] = waits_for
        answers.append(answer)
    return {
        "file": str(graph_file),
        "validation": validation,
        "ready": [answer["id"] for answer in answers if answer["status"] == "ready"],
        "ids": answers,
    }


def recorded_issues(text: str) -> tuple[set[int], set[int]]:
    """The issues that a wave file already has in the plan: each finding of a
    `Fixes finding` line, then each issue of a line of `## Discoveries`."""
    fixed: set[int] = set()
    listed: set[int] = set()
    inside = False
    for line in text.splitlines():
        if HEADING.match(line):
            inside = line.strip() == "## Discoveries"
        elif line.startswith("- Fixes finding:"):
            fixed.update(int(number) for number in ISSUE_NUMBER.findall(line))
        elif inside:
            listed.update(int(number) for number in ISSUE_NUMBER.findall(line))
    return fixed, listed


def drift_of(
    waves: Sequence[Mapping[str, Any]], issues: Mapping[int, dict[str, Any]]
) -> tuple[list[dict[str, Any]], set[int], set[int]]:
    """Each open issue whose brief has a final state in the plan. Then the
    issues that a `Fixes finding` line names, and the issues that
    `## Discoveries` names, in each wave file: the plan has them. Last, the
    issues that `## Discoveries` of the active wave file names: a triage of
    this wave deferred them, or gave them a task."""
    drift: list[dict[str, Any]] = []
    fixed: set[int] = set()
    listed: set[int] = set()
    deferred: set[int] = set()
    for wave in waves:
        if wave["validation"] == "incompatible":
            continue
        text = Path(wave["file"]).read_text(encoding="utf-8")
        found = recorded_issues(text)
        fixed |= found[0]
        listed |= found[1]
        if wave["active"]:
            deferred |= found[1]
        for brief_id, brief in briefs_in(text)[0].items():
            issue = issues.get(brief["issue"])
            if issue is None or issue["closed"] or is_carried(brief):
                continue
            if brief["state"] == "dropped":
                # T7 and Q6: the issue of a dropped task closes as not planned
                why = "the task is `dropped`: close the issue as not planned"
            elif wave["status"] in ("implemented", "dropped") and not (
                brief["qa"] and "qa:rejected" in issue["labels"]
            ):
                # Closed waves have no open work. A blocking QA issue
                # stays open after `rejected` until its chain passes (Q4, Q5).
                # Its re-QA task replaces it in each `blocked_by`, so no file
                # says which rejected QA issue was blocking: none is listed
                why = (
                    f"the issue is open, and {wave['wave']} is `{wave['status']}`: "
                    "close it again, and give new work a task in a triage"
                )
            else:
                continue
            drift.append({"id": brief_id, "issue": brief["issue"], "why": why})
    return drift, fixed | listed, deferred


def next_step(args: argparse.Namespace) -> Mapping[str, Any]:
    """The procedures that are due for the Coordinator, in the order to do
    them, from the wave files and the issue states on stdin. `Pick the
    procedure` of SKILL.md gives each condition."""
    require_piped_stdin(sys.stdin, flag="--next", target=args.path)
    plan = hitl(Path(args.path))
    issues = issues_on(sys.stdin, flag="--next", target=args.path, timeout=args.timeout)
    waves = plan["waves"]
    due: list[dict[str, Any]] = []
    waits: list[dict[str, Any]] = []
    drift, recorded, deferred = drift_of(waves, issues)

    active = next((wave for wave in waves if wave["active"]), None)
    nodes: dict[str, dict[str, Any]] = {}
    answers: dict[str, dict[str, Any]] = {}
    unread: dict[str, str] = {}
    if active is not None:
        graph_file = Path(active["file"]).with_suffix(".graph.json")
        if not graph_file.is_file():
            raise ScriptError(
                f"{graph_file} does not exist; write it with "
                f"`uv run {Path(__file__).resolve()} {active['file']}`"
            )
        answers = {a["id"]: a for a in readiness(graph_file, issues)["ids"]}
        graph = read_graph(graph_file)
        nodes = {node["id"]: node for node in graph["nodes"]}
        unread = graph["unread"]
    # What the wave still has to finish, from the live issue states. The wave
    # file gives the state of an ID whose issue the script cannot read
    open_ids = [
        brief_id
        for brief_id, node in nodes.items()
        if not is_carried(node)
        and node["state"] != "dropped"
        and answers[brief_id]["status"] != "closed"
        and ("issue" in answers[brief_id] or node["state"] != "done")
    ]
    for brief_id in open_ids:
        if "issue" in answers[brief_id]:
            continue
        item = {"id": brief_id, "why": answers[brief_id]["reason"]}
        # A plan uses the issues of its own repository: the Coordinator
        # reads a heading that names a different one
        (waits if brief_id in unread else drift).append(item)
    if drift:
        why = "GitHub does not have a state that the plan gives"
        due.append({"procedure": "sync", "why": why, "items": drift})

    triage = []
    for number, issue in sorted(issues.items()):
        labels = issue["labels"]
        if issue["closed"] or not TRIAGE_LABELS.intersection(labels):
            continue
        if EPIC_LABEL in labels:
            # E3: the Coordinator set the label and asked the PM
            why = "the epic has `needs-replan`: the PM answers (finding rule 6)"
            waits.append({"issue": number, "why": why})
        elif "needs-replan" in labels:
            # A record of an earlier wave does not answer this request (F7)
            triage += [number] * (number not in deferred)
        elif "qa-recheck" not in labels and number not in recorded:
            triage.append(number)
    if triage:
        why = "the plan does not have these open issues: triage each one"
        due.append({"procedure": "C", "why": why, "issues": triage})

    # Procedure B is due when each task is finished, stopped, or blocked,
    # directly or through other tasks, by a stopped task or by a QA task
    tasks = [brief_id for brief_id in open_ids if nodes[brief_id]["kind"] != "qa"]
    held = {
        brief_id
        for brief_id in open_ids
        if nodes[brief_id]["kind"] == "qa"
        or answers[brief_id]["status"] == "impediment"
    }
    changed = True
    while changed:
        changed = False
        for brief_id in tasks:
            waits_for = answers[brief_id].get("waits_for", [])
            if brief_id not in held and waits_for and held.issuperset(waits_for):
                held.add(brief_id)
                changed = True
    if active is not None and held.issuperset(tasks):
        why = (
            f"each task of {active['wave']} is finished, stopped, or blocked "
            "by a stopped task or by a QA task"
        )
        due.append({"procedure": "B", "why": why})
    elif active is not None and active["unresolved"]:
        # Hand off again when GitHub closed each human task of the wave
        still = [
            item
            for item in active["unresolved"]
            if item["executor"] == "tbd"
            or answers.get(item["id"], {}).get("status") != "closed"
        ]
        waits += [
            {
                "id": item["id"],
                "why": f"the wave starts after this {item['executor']} item",
            }
            for item in still
        ]
        if not still:
            why = "each human task of the wave is closed on GitHub"
            due.append({"procedure": "hand-off", "why": why})
    working = [a["id"] for a in answers.values() if a["status"] in ("ready", "taken")]
    if not due and not waits and not working:
        # Nothing is due and nobody can work: say what holds each open ID
        waits += [
            {"id": brief_id, "why": answers[brief_id].get("reason", "")}
            for brief_id in open_ids
        ]
    complete = all(
        wave["status"] in ("implemented", "dropped") or PARKED.fullmatch(wave["wave"])
        for wave in waves
    )
    if active is None and not complete:
        due.append(
            {
                "procedure": "plan",
                "why": "prepare or activate the first open non-parked wave in table order",
            }
        )
    return {
        "active": active["wave"] if active else None,
        "version": release(),
        "validation": active["validation"] if active else None,
        "complete": complete,
        "due": due,
        "waits": waits,
        "ready": [a["id"] for a in answers.values() if a["status"] == "ready"],
        # T10: the Coordinator releases the task of a session that ended
        "taken": [
            {"id": a["id"], "issue": a["issue"], "why": a["reason"]}
            for a in answers.values()
            if a["status"] == "taken"
        ],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = Parser(exit_codes=EXIT_CODES, description=__doc__, epilog=EPILOG)
    parser.add_argument(
        "path",
        nargs="?",
        metavar="path",
        help="the wave file, such as plan/waves/W02-x.md; with --hitl or --next, "
        "the waves folder; with --ready, the graph file",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--release",
        action="store_true",
        help="check installed planning versions and report the common release",
    )
    mode.add_argument(
        "--sync-version",
        action="store_true",
        help="maintainers only: derive the Brigade and graph versions from Rolling Wave Planning in authoring",
    )
    mode.add_argument(
        "--prepare",
        action="store_true",
        help="after full planning checks, record planning and validation on a ready wave",
    )
    mode.add_argument(
        "--revalidate",
        action="store_true",
        help="apply current rules to a ready wave and record validation without changing planning history",
    )
    parser.add_argument(
        "--brigade-version",
        help="require this version from the running Brigade Mode before hand-off",
    )
    mode.add_argument(
        "--hitl",
        action="store_true",
        help="write nothing; report project and upcoming epic counts, draft waves, and each wave’s epic count and unresolved human and tbd items",
    )
    mode.add_argument(
        "--ready",
        action="store_true",
        help="write nothing; read `gh issue list` JSON on stdin and say which IDs "
        "of the graph file are ready, blocked, in impediment, taken or closed",
    )
    mode.add_argument(
        "--next",
        action="store_true",
        help="write nothing; read `gh issue list` JSON on stdin and say which "
        "procedure is due for the Coordinator, and what the plan waits for",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="preview the same changes without writing any file",
    )
    mode.add_argument(
        "--repair",
        action="store_true",
        help="regenerate a damaged graph from its wave file, preserving unsupported versions",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="write nothing, and fail when the graph file does not match the briefs",
    )
    parser.add_argument(
        "--timeout",
        type=duration,
        default=DEFAULT_STDIN_TIMEOUT,
        metavar="duration",
        help="how long --ready and --next wait for stdin before failing, such as 30s or 5m (default: 30s)",
    )

    def work(args: argparse.Namespace) -> Mapping[str, Any]:
        if args.brigade_version is not None and args.brigade_version != release():
            raise ScriptError(
                f"Brigade Mode {args.brigade_version} differs from planning {release()}; install matching skills"
            )
        if (args.sync_version or args.release) == bool(args.path):
            raise UsageError("give a path except with --release or --sync-version")
        if args.dry_run and (
            args.check or args.hitl or args.ready or args.next or args.release
        ):
            raise UsageError("--dry-run applies only to writing commands")
        versions = release_files(
            release(), sync=args.sync_version, dry_run=args.dry_run
        )
        if args.sync_version or args.release:
            return versions
        if args.next:
            return next_step(args)
        if args.hitl:
            return hitl(Path(args.path))
        if args.ready:
            return ready(args)
        return check(
            Path(args.path),
            verify=args.check,
            dry_run=args.dry_run,
            validate=args.revalidate or args.prepare,
            prepare=args.prepare,
            repair=args.repair,
        )

    return run_script(parser, work, argv)


if __name__ == "__main__":
    raise SystemExit(main())
