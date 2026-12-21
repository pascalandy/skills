#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["tomlkit==0.15.3"]
# [tool.uv]
# exclude-newer = "1 week"
# ///
"""Manage a Head Chef's watch.toml and validate T3 review delivery and RWP QA coverage.

The `set` command edits only the current record of a logical slot: the
`[[slots]]` record whose `slot` matches and which has no `replacedBy`. It holds
an exclusive lock on the sibling `<file>.lock` across the whole read, edit and
write, so parallel writers never lose an update, and replaces the file through
a temporary file in the same folder. A refusal leaves the file byte-identical.

It edits with tomlkit, a format-preserving TOML library, instead of a text
edit: comments, blank lines, key order and the other records keep their bytes,
and quoting a value with `"` or `#` needs no hand-written escape. When another
table splits the `[[slots]]` records, tomlkit writes them back together, so
records and comments move while the data stays the same. After the
edit, the standard library's tomllib parses the result and must find the
original data with only the requested fields changed; any other difference
refuses the write.
"""

from __future__ import annotations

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

import contextlib
import copy
import datetime
import difflib
import fcntl
import hashlib
import math
import stat
import tempfile
import time
from pathlib import Path

import tomlkit
import tomllib
from tomlkit.exceptions import ParseError
from tomlkit.items import Item

PROG = "watch.py"
KEY = re.compile(r"[A-Za-z0-9_-]+")
COMMANDS = ("set", "active", "replace", "review", "coverage")
TERMINAL_PHASES = frozenset({"⛳", "⏹️", "done", "delivered", "stopped", "handed-off"})
POLL = 0.05

EXIT_CODES = exit_codes(
    {
        1: "failure: invalid result or incomplete coverage, the file is missing, unreadable, not regular, empty or not valid watch.toml, the slot has no single current record, or the folder flush after a write failed (the answer still lists changes)",
        2: "bad usage, or a slot no record names",
        TEMPORARY: "another writer held the lock past --timeout; safe to retry",
    }
)

EPILOG = """\
A value is read as a TOML value when it parses as one, such as true, 3 or
"x", and as a plain string otherwise, so lastReceivedPhase=done sets the
string "done" and reportReceived=true the boolean true. Quote a value to keep
it a string, such as threadId='"123"', and quote a timestamp, which TOML
would read as a datetime. A new key is added to the record.
The answer lists each changed field under changes; a value already equal
changes nothing. Writers that bypass this command do not take the lock.

examples:
  uv run scripts/watch.py set watch.toml qa-7 lastReceivedPhase=done
  uv run scripts/watch.py set watch.toml cook-2.1 reportReceived=true hold=false
  uv run scripts/watch.py set watch.toml head-chef 'planRevision="abc123"'
  uv run scripts/watch.py set --dry-run watch.toml cook-2.1 'progressSince="2026-12-07T10:00:00Z"'
  uv run scripts/watch.py set --timeout 30s watch.toml head-chef reportReceived=true"""

ACTIVE_EPILOG = """\
List every current [[slots]] record (no replacedBy) that still needs a
Watchdog check: a non-empty threadId and not already settled (reportReceived =
true with a terminal phase: ⛳, ⏹️, done, delivered, stopped or handed-off).

examples:
  uv run scripts/watch.py active watch.toml
  uv run scripts/watch.py active -- -watch.toml"""

REPLACE_EPILOG = """\
Atomically mark the current [[slots]] record of SLOT as replaced
(replacedBy = NEW_THREAD, handoffComplete = true) and append a new current
[[slots]] record with threadId = NEW_THREAD under the sibling lock file.

examples:
  uv run scripts/watch.py replace watch.toml cook-2.1 --new-thread thread-ec-02
  uv run scripts/watch.py replace --dry-run watch.toml cook-2.1 --new-thread thread-ec-02 lastReceivedPhase=🍳"""

log = logging.getLogger("watch")


def assignment(text: str) -> tuple[str, str]:
    """`key=value` split at its first `=`; the key must be a bare TOML key."""
    key, sep, value = text.partition("=")
    if not sep or not KEY.fullmatch(key):
        raise argparse.ArgumentTypeError(
            f"invalid field {text!r}; use KEY=VALUE with a bare key of letters, digits, _ or -"
        )
    if key == "slot":
        raise argparse.ArgumentTypeError(
            "the slot key names the record; register a new record instead of renaming one"
        )
    return key, value


def typed(raw: str) -> Item:
    """`raw` as a TOML value when it parses as exactly one, else as a string."""
    try:
        parsed = tomlkit.parse(f"v = {raw}\n")
    except ParseError:
        return tomlkit.item(raw)
    value = parsed.item("v") if list(parsed) == ["v"] else None
    return value if isinstance(value, Item) else tomlkit.item(raw)


def same(left: object, right: object) -> bool:
    """Whether two values tomllib parsed are the same TOML value.

    Python's `==` calls true equal to 1 and nan unequal to itself; here a type
    difference at any depth counts, and nan equals nan, so arrays and tables
    compare by TOML type as well as value.
    """
    if type(left) is not type(right):
        return False
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            same(value, right[key]) for key, value in left.items()
        )
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(map(same, left, right))
    if isinstance(left, float) and isinstance(right, float):
        if math.isnan(left) or math.isnan(right):
            return math.isnan(left) and math.isnan(right)
        return left == right and math.copysign(1, left) == math.copysign(1, right)
    if isinstance(left, (datetime.datetime, datetime.time)) and isinstance(
        right, (datetime.datetime, datetime.time)
    ):
        return left == right and left.utcoffset() == right.utcoffset()
    return left == right


def read(path: Path) -> str:
    """The text of `path`, refused unless it is a regular UTF-8 file.

    The type is checked with stat before the open, so a FIFO or a device never
    blocks the read, and again on the open descriptor, in case the path was
    swapped in between.
    """
    data = b""
    try:
        mode = path.stat().st_mode
        if stat.S_ISREG(mode):
            descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            with os.fdopen(descriptor, "rb") as handle:
                mode = os.fstat(handle.fileno()).st_mode
                if stat.S_ISREG(mode):
                    data = handle.read()
    except FileNotFoundError:
        raise ScriptError(
            f"{path} does not exist; create it as watchdog.md, section Files, shows"
        ) from None
    except PermissionError:
        raise ScriptError(f"{path} is not readable; run: chmod u+rw {path}") from None
    if stat.S_ISDIR(mode):
        raise ScriptError(f"{path} is a folder; pass the watch.toml file")
    if not stat.S_ISREG(mode):
        raise ScriptError(f"{path} is not a regular file; pass the watch.toml file")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ScriptError(
            f"{path} is not UTF-8 at byte {error.start}; rebuild it from the thread history"
        ) from None
    if not text.strip():
        raise ScriptError(f"{path} is empty; rebuild it from the thread history")
    return text


def parse_slots(path: Path, data: dict[str, Any]) -> list[dict[str, Any]]:
    records = data.get("slots", [])
    if not isinstance(records, list) or not all(
        isinstance(record, dict) for record in records
    ):
        raise ScriptError(
            f"{path}: slots is not an array of tables; write each record as [[slots]]"
        )
    for number, record in enumerate(records, start=1):
        if not isinstance(record.get("slot"), str):
            raise ScriptError(
                f'{path}: [[slots]] record {number} has no string slot; give it slot = "<name>"'
            )
    return records


def current_record(path: Path, data: dict[str, Any], slot: str) -> int:
    """The index in `slots` of the one current record of `slot`."""
    records = parse_slots(path, data)
    names = [str(record["slot"]) for record in records]
    matches = [
        index
        for index, record in enumerate(records)
        if names[index] == slot and "replacedBy" not in record
    ]
    if len(matches) == 1:
        return matches[0]
    if slot not in names:
        known = ", ".join(dict.fromkeys(names)) or "none"
        raise UsageError(
            f"{path}: no [[slots]] record has slot {slot!r}; slots: {known}"
        )
    if not matches:
        raise ScriptError(
            f"{path}: every record of slot {slot!r} has replacedBy; append its current record first"
        )
    raise ScriptError(
        f"{path}: slot {slot!r} has {len(matches)} records without replacedBy; "
        "keep one current record and set replacedBy on the others by hand"
    )


def edit(
    path: Path, text: str, slot: str, fields: list[tuple[str, str]]
) -> tuple[str, list[list[str]]]:
    """The new file text and its changes; the text is unchanged on a no-op."""
    try:
        data = tomllib.loads(text)
        document = tomlkit.parse(text)
    except (tomllib.TOMLDecodeError, ParseError) as error:
        raise ScriptError(
            f"{path} is not valid TOML: {error}; rebuild it from the thread history"
        ) from None
    index = current_record(path, data, slot)
    record = document["slots"][index]
    expected = copy.deepcopy(data)
    target = expected["slots"][index]
    changes: list[list[str]] = []
    for key, raw in fields:
        value = typed(raw)
        # The value as tomllib will read it back from the file, so the
        # comparisons below see the type the file will hold
        plain = tomllib.loads(f"v = {value.as_string()}\n")["v"]
        old = target.get(key)
        if isinstance(old, dict) or (
            isinstance(old, list) and any(isinstance(each, dict) for each in old)
        ):
            raise ScriptError(
                f"{path}: {slot}.{key} is a table; set only plain fields of a record"
            )
        if key in target and same(old, plain):
            continue
        changes.append(
            ["set" if key in target else "add", f"{slot}.{key}", value.as_string()]
        )
        record[key] = value
        target[key] = plain
    if not changes:
        return text, []
    result = tomlkit.dumps(document)
    try:
        written = tomllib.loads(result)
    except tomllib.TOMLDecodeError as error:
        raise ScriptError(
            f"the edit of {path} would not parse: {error}; report it with the command you ran"
        ) from None
    if not same(written, expected):
        raise ScriptError(
            f"the edit of {path} would change more than the named fields; "
            "report it with the command you ran"
        )
    return result, changes


@contextmanager
def locked(path: Path, timeout: float) -> Iterator[None]:
    """Hold an exclusive lock on `path`, waiting up to `timeout` seconds."""
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        deadline = time.monotonic() + timeout
        waiting = False
        while True:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TemporaryError(
                        f"{path} is held by another writer after {timeout:g}s; "
                        "retry, or pass a longer --timeout"
                    ) from None
                if not waiting:
                    log.info("waiting for %s", path)
                    waiting = True
                time.sleep(POLL)
        log.info("locked %s", path)
        yield
    finally:
        os.close(descriptor)


def replace(path: Path, text: str) -> None:
    """Write `text` to a temporary file beside `path`, then rename it over `path`.

    The rename is the commit point: once it returns, `path` holds `text`.
    """
    mode = stat.S_IMODE(path.stat().st_mode)
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temporary)
        raise


def sync_folder(folder: Path) -> None:
    """Flush `folder`'s entries to disk, so a rename in it survives a power loss."""
    descriptor = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def set_fields(args: argparse.Namespace) -> dict[str, Any]:
    keys = [key for key, _ in args.fields]
    repeated = sorted({key for key in keys if keys.count(key) > 1})
    if repeated:
        raise UsageError(f"field {', '.join(repeated)} given twice; pass each key once")
    path = Path(args.file).resolve()
    # Read once before the lock, so a missing or invalid file leaves no lock file
    text = read(path)
    if args.dry_run:
        _, changes = edit(path, text, args.slot, args.fields)
        pending = [f"the lock on {path.name}.lock, which only a real run takes"]
        return (
            {"changes": changes, "pending_checks": pending}
            if changes
            else {"pending_checks": pending}
        )
    with locked(path.with_name(f"{path.name}.lock"), args.timeout):
        text = read(path)
        result, changes = edit(path, text, args.slot, args.fields)
        if not changes:
            return {}
        replace(path, result)
        log.info("wrote %s", path)
        try:
            sync_folder(path.parent)
        except OSError as error:
            # The rename landed, so the answer still lists the changes it made
            raise ScriptError(
                f"{path} changed, but flushing its folder to disk failed: "
                f"{error.strerror or error}; the change may not survive a power loss, "
                "so run: sync",
                report={"changes": changes},
            ) from None
    return {"changes": changes}


def active_slots(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file).resolve()
    text = read(path)
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ScriptError(
            f"{path} is not valid TOML: {error}; rebuild it from the thread history"
        ) from None
    records = parse_slots(path, data)
    current = [record for record in records if "replacedBy" not in record]
    default_project = data.get("projectId", "")
    watched: list[dict[str, Any]] = []
    settled_count = 0
    for record in current:
        phase = record.get("lastReceivedPhase", "")
        reported = record.get("reportReceived") is True
        is_terminal = reported and isinstance(phase, str) and phase in TERMINAL_PHASES
        if is_terminal:
            settled_count += 1
            continue
        thread_id = record.get("threadId", "")
        if not isinstance(thread_id, str) or not thread_id:
            continue
        watched.append(
            {
                "slot": record["slot"],
                "threadId": thread_id,
                "projectId": record.get("projectId", default_project),
                "lastReceivedPhase": phase if isinstance(phase, str) else "",
                "hold": bool(record.get("hold", False)),
                "reportReceived": reported,
            }
        )
    return {
        "parentThreadId": data.get("parentThreadId", ""),
        "watched": watched,
        "allTerminal": bool(current) and settled_count == len(current),
    }


REPLACE_RESET_KEYS = frozenset(
    {
        "slot",
        "threadId",
        "replacedBy",
        "handoffComplete",
        "lastReceivedPhase",
        "hold",
        "reportReceived",
        "outcome",
    }
)


def replaceable_record(path: Path, data: dict[str, Any], slot: str) -> int:
    """The index in `slots` of the one current or pending-replacement record of `slot`."""
    records = parse_slots(path, data)
    names = [str(record["slot"]) for record in records]
    if slot not in names:
        known = ", ".join(dict.fromkeys(names)) or "none"
        raise UsageError(
            f"{path}: no [[slots]] record has slot {slot!r}; slots: {known}"
        )
    unreplaced = [
        index
        for index, record in enumerate(records)
        if names[index] == slot and "replacedBy" not in record
    ]
    pending = [
        index
        for index, record in enumerate(records)
        if names[index] == slot and record.get("replacedBy") == "pending"
    ]
    if unreplaced and pending:
        raise ScriptError(
            f"{path}: slot {slot!r} has both an active record and a replacedBy='pending' record; "
            "reconcile it by hand before replacing"
        )
    if len(unreplaced) == 1:
        return unreplaced[0]
    if len(unreplaced) > 1:
        raise ScriptError(
            f"{path}: slot {slot!r} has {len(unreplaced)} records without replacedBy; "
            "keep one current record and set replacedBy on the others by hand"
        )
    if len(pending) == 1:
        return pending[0]
    if len(pending) > 1:
        raise ScriptError(
            f"{path}: slot {slot!r} has {len(pending)} records with replacedBy='pending'; "
            "reconcile them by hand before replacing"
        )
    raise ScriptError(
        f"{path}: every record of slot {slot!r} has replacedBy; append its current record first"
    )


def edit_replace(
    path: Path,
    text: str,
    slot: str,
    new_thread: str,
    fields: list[tuple[str, str]],
) -> tuple[str, list[list[str]]]:
    """Mark current (or pending) record of `slot` replaced and append a fresh successor record."""
    if new_thread.strip() == "pending":
        raise UsageError("--new-thread must be a real thread ID, not 'pending'")
    try:
        data = tomllib.loads(text)
        document = tomlkit.parse(text)
    except (tomllib.TOMLDecodeError, ParseError) as error:
        raise ScriptError(
            f"{path} is not valid TOML: {error}; rebuild it from the thread history"
        ) from None
    index = replaceable_record(path, data, slot)
    old_data = data["slots"][index]
    if old_data.get("threadId") == new_thread:
        raise ScriptError(
            f"{path}: slot {slot!r} already has threadId {new_thread!r}; pass the successor's threadId"
        )
    old_record = document["slots"][index]
    expected = copy.deepcopy(data)
    old_expected = expected["slots"][index]

    new_thread_item = tomlkit.string(new_thread)
    old_record["replacedBy"] = new_thread_item
    old_record["handoffComplete"] = tomlkit.boolean(True)
    old_expected["replacedBy"] = new_thread
    old_expected["handoffComplete"] = True

    successor = tomlkit.table()
    successor_expected: dict[str, Any] = {}
    successor["slot"] = tomlkit.string(slot)
    successor_expected["slot"] = slot
    successor["threadId"] = tomlkit.string(new_thread)
    successor_expected["threadId"] = new_thread

    for key, value in old_data.items():
        if key in REPLACE_RESET_KEYS:
            continue
        copied = copy.deepcopy(value)
        successor[key] = tomlkit.item(copied)
        successor_expected[key] = copied

    for key, item, plain in (
        ("lastReceivedPhase", tomlkit.string("🍳"), "🍳"),
        ("hold", tomlkit.boolean(False), False),
        ("reportReceived", tomlkit.boolean(False), False),
    ):
        successor[key] = item
        successor_expected[key] = plain

    for key, raw in fields:
        if key in ("threadId", "replacedBy"):
            raise UsageError(
                f"field {key!r} is owned by replace; pass --new-thread instead"
            )
        value = typed(raw)
        plain = tomllib.loads(f"v = {value.as_string()}\n")["v"]
        successor[key] = value
        successor_expected[key] = plain

    document["slots"].append(successor)
    expected["slots"].append(successor_expected)

    result = tomlkit.dumps(document)
    try:
        written = tomllib.loads(result)
    except tomllib.TOMLDecodeError as error:
        raise ScriptError(
            f"the edit of {path} would not parse: {error}; report it with the command you ran"
        ) from None
    if not same(written, expected):
        raise ScriptError(
            f"the replace of {path} would change unexpected fields; "
            "report it with the command you ran"
        )
    changes = [
        ["replace", slot, new_thread_item.as_string()],
        ["add", f"{slot}.threadId", new_thread_item.as_string()],
    ]
    return result, changes


def replace_slot(args: argparse.Namespace) -> dict[str, Any]:
    if not args.new_thread or not args.new_thread.strip():
        raise UsageError("--new-thread must be a non-empty thread ID")
    if args.new_thread.strip() == "pending":
        raise UsageError("--new-thread must be a real thread ID, not 'pending'")
    fields: list[tuple[str, str]] = list(args.fields or [])
    keys = [key for key, _ in fields]
    repeated = sorted({key for key in keys if keys.count(key) > 1})
    if repeated:
        raise UsageError(f"field {', '.join(repeated)} given twice; pass each key once")
    path = Path(args.file).resolve()
    text = read(path)
    if args.dry_run:
        _, changes = edit_replace(path, text, args.slot, args.new_thread, fields)
        pending = [f"the lock on {path.name}.lock, which only a real run takes"]
        return {"changes": changes, "pending_checks": pending}
    with locked(path.with_name(f"{path.name}.lock"), args.timeout):
        text = read(path)
        result, changes = edit_replace(path, text, args.slot, args.new_thread, fields)
        replace(path, result)
        log.info("replaced slot %s in %s", args.slot, path)
        try:
            sync_folder(path.parent)
        except OSError as error:
            raise ScriptError(
                f"{path} changed, but flushing its folder to disk failed: "
                f"{error.strerror or error}; the change may not survive a power loss, "
                "so run: sync",
                report={"changes": changes},
            ) from None
    return {"changes": changes}


def json_object(filename: str) -> dict[str, Any]:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate key")
        return obj

    try:
        path = Path(filename)
        if not path.is_file():
            raise ValueError("expected a regular file")
        obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
        if not isinstance(obj, dict):
            raise TypeError("expected an object")
        return obj
    except (OSError, TypeError, ValueError) as error:
        raise ScriptError(
            f"{filename}: {error}; save the original JSON object and retry"
        ) from None


def nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def review_result(args: argparse.Namespace) -> dict[str, Any]:
    """Only the owner reads task_status. A completed delivery can still say CHANGES."""
    result = json_object(args.result)
    expected = {
        "taskId": args.task,
        "childThreadId": args.child,
        "status": "completed",
        "latestTerminalStatus": "completed",
        "workState": "result_available",
        "hasPendingChildRuns": False,
        "hasPendingQuestion": False,
        "pendingApproval": None,
    }
    invalid = [
        key
        for key, value in expected.items()
        if key not in result or not same(result[key], value)
    ]
    for key in ("taskId", "childThreadId", "latestTerminalRunId", "summary"):
        if not nonempty(result.get(key)) and key not in invalid:
            invalid.append(key)
    if invalid:
        raise ScriptError(
            f"{args.result}: no completed review for this delegation ({', '.join(invalid)}); "
            "reconcile the original task in T3 before retrying"
        )
    return {"runId": result["latestTerminalRunId"]}


def coverage(args: argparse.Namespace) -> dict[str, Any]:
    """Derive the evidence keys from the assigned RWP show card, including prior waves."""
    card = json_object(args.card)
    if (
        card.get("kind") != "qa"
        or not nonempty(card.get("id"))
        or card.get("ok") is not True
        or not nonempty(args.revision)
    ):
        raise ScriptError(
            f"{args.card}: use plan_graph.py show <QA ID> and the assigned revision"
        )

    def items(obj: dict[str, Any], field: str) -> list[Any]:
        values = obj.get(field)
        if not isinstance(values, list) or (not values and field != "needs"):
            raise ScriptError(f"{args.card}: invalid {field}; restore the full QA card")
        return values

    keys = [f"need.{i}" for i, _ in enumerate(items(card, "needs"), 1)]
    keys.extend(f"scenario.{i}" for i, _ in enumerate(items(card, "scenarios"), 1))
    for task in items(card, "verifies"):
        if (
            not isinstance(task, dict)
            or not nonempty(task.get("id"))
            or not nonempty(task.get("verify"))
        ):
            raise ScriptError(
                f"{args.card}: invalid verifies entry; restore the full QA card"
            )
        keys.extend(
            f"{task['id']}.{i}" for i, _ in enumerate(items(task, "acceptance"), 1)
        )
        keys.append(f"{task['id']}.verify")
    if len(keys) != len(set(keys)):
        raise ScriptError(f"{args.card}: duplicate task; restore the original QA card")

    # Reordering two criteria keeps their keys but changes which proof belongs to each.
    scope = [card["needs"], card["scenarios"], card["verifies"]]
    if "qa_target" in card:
        if not nonempty(card["qa_target"]):
            raise ScriptError(f"{args.card}: invalid qa_target")
        scope.append(card["qa_target"])
    identity = {
        "qa": card["id"],
        "revision": args.revision,
        "scope": hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest(),
    }
    if args.report is None:
        return {"template": {**identity, "checks": dict.fromkeys(keys)}}

    report = json_object(args.report)
    checks = report.get("checks")
    if not isinstance(checks, dict) or any(
        report.get(k) != v for k, v in identity.items()
    ):
        raise ScriptError(
            f"{args.report}: use the coverage template for this QA card and revision"
        )
    invalid = sorted(checks.keys() - set(keys))
    for key in keys:
        row = checks.get(key)
        if (
            not isinstance(row, dict)
            or row.get("status") != "pass"
            or not nonempty(row.get("evidence"))
        ):
            invalid.append(key)
    if invalid:
        raise ScriptError(
            f"{args.report}: reconcile these checks before acceptance: {', '.join(invalid)}"
        )
    return {"checked": len(keys)}


def dispatch(args: argparse.Namespace) -> dict[str, Any]:
    if args.command == "review":
        return review_result(args)
    if args.command == "coverage":
        return coverage(args)
    if args.command == "active":
        return active_slots(args)
    if args.command == "replace":
        return replace_slot(args)
    return set_fields(args)


def build() -> Parser:
    parser = Parser(
        prog=PROG,
        description="Manage watch.toml slots and check delegated results.",
        epilog=EPILOG,
        exit_codes=EXIT_CODES,
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    command = commands.add_parser(
        "set",
        help="set fields of the current record of one slot",
        description="Set fields of the current record of one slot of watch.toml.",
        epilog=EPILOG,
        exit_codes=EXIT_CODES,
    )
    command.add_argument("file", help="the watch.toml file to edit in place")
    command.add_argument("slot", help="the logical slot, such as cook-2.1 or qa-7")
    command.add_argument(
        "fields",
        nargs="+",
        type=assignment,
        metavar="KEY=VALUE",
        help="a field to set; repeat for more",
    )
    command.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="answer the changes without taking the lock or writing",
    )
    command.add_argument(
        "--timeout",
        type=duration,
        default=10.0,
        help="how long to wait for the lock, such as 30s or 2m (default: 10s)",
    )
    active = commands.add_parser(
        "active",
        help="list current slots that still need a Watchdog check",
        description="List every current slot in watch.toml that still needs a Watchdog check.",
        epilog=ACTIVE_EPILOG,
        exit_codes=EXIT_CODES,
    )
    active.add_argument("file", help="the watch.toml file to inspect")
    review = commands.add_parser(
        "review",
        help="verify delivery of a review before reading its verdict",
        description="Match a terminal T3 task_status JSON result to the selected review delegation.",
        epilog="examples:\n  watch.py review task1 child1 status.json\n  watch.py review task2 child2 retry.json",
        exit_codes=EXIT_CODES,
    )
    review.add_argument("task", help="taskId saved at launch for this seat and subject")
    review.add_argument("child", help="childThreadId saved at launch")
    review.add_argument(
        "result", help="task_status JSON object for the returned review"
    )
    proof = commands.add_parser(
        "coverage",
        help="list or check the required evidence for an RWP QA card",
        description="Without REPORT, return a template. Fill each check with "
        '{"status":"pass","evidence":"<durable reference>"} only for a verified pass.',
        epilog="examples:\n  watch.py coverage card.json abc123\n  watch.py coverage card.json abc123 proof.json",
        exit_codes=EXIT_CODES,
    )
    proof.add_argument("card", help="JSON from plan_graph.py show <QA ID>")
    proof.add_argument(
        "revision", help="full commit SHA assigned by Head Chef, without the tree ID"
    )
    proof.add_argument("report", nargs="?", help="completed template JSON object")
    rep = commands.add_parser(
        "replace",
        help="mark a slot replaced and append its successor atomically",
        description="Mark the current record of one slot replaced and append a new current record.",
        epilog=REPLACE_EPILOG,
        exit_codes=EXIT_CODES,
    )
    rep.add_argument("file", help="the watch.toml file to edit in place")
    rep.add_argument("slot", help="the logical slot, such as cook-2.1")
    rep.add_argument(
        "--new-thread",
        required=True,
        help="the successor threadId to record in replacedBy and the new slot record",
    )
    rep.add_argument(
        "fields",
        nargs="*",
        type=assignment,
        metavar="KEY=VALUE",
        help="optional extra fields for the new successor record",
    )
    rep.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="answer the changes without taking the lock or writing",
    )
    rep.add_argument(
        "--timeout",
        type=duration,
        default=10.0,
        help="how long to wait for the lock, such as 30s or 2m (default: 10s)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build()
    argv = list(sys.argv[1:] if argv is None else argv)
    leading = 0
    while leading < len(argv) and argv[leading] in ("-v", "--verbose", "--debug"):
        leading += 1
    if argv[leading : leading + 1] == ["help"]:
        argv = [*argv[:leading], *argv[leading + 1 : leading + 2], "--help"]
    command = next((arg for arg in argv if not arg.startswith("-")), None)
    options = argv[: argv.index("--")] if "--" in argv else argv
    if (
        command is not None
        and command not in COMMANDS
        and "--" not in argv[: argv.index(command)]
        and not {"-h", "--help"} & set(options)
    ):
        close = difflib.get_close_matches(command, COMMANDS, n=1)
        hint = f"; did you mean '{close[0]}'?" if close else ""
        return answer(
            USAGE,
            {
                "errors": [f"unknown command '{command}'{hint}"],
                "help": f"{PROG} --help",
            },
        )
    return run_script(parser, dispatch, argv, debug="WATCH_DEBUG")


if __name__ == "__main__":
    raise SystemExit(main())
