#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Build and update the Head Chefs dashboard from local T3 runs."""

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

import fcntl
import math
import sqlite3
import subprocess
from contextlib import closing, nullcontext
from pathlib import Path
from tempfile import NamedTemporaryFile

from headchefs import snapshot

ARTIFACT = Path(
    "~/.local/share/html-publish/artifacts/dashboard-headchefs/dashboard.html"
)
DATABASE = Path("~/.t3/userdata/statev2.sqlite")
NAME = "dashboard-headchefs"


class DatabaseError(Exception):
    """The T3 database cannot be read; `temporary` says whether a retry may fix it."""

    def __init__(self, message: str, temporary: bool = False) -> None:
        super().__init__(message)
        self.temporary = temporary


def connect(path: str | Path, timeout: float) -> sqlite3.Connection:
    """A read-only connection that never writes T3's live database.

    Each query fetches its rows at once, so no read transaction stays open
    between reads and T3's WAL can checkpoint.
    """
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise DatabaseError(
            f"No T3 database at {source}; rerun with --db PATH pointing to statev2.sqlite"
        )
    try:
        con = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=timeout)
        con.execute("pragma query_only=on")
    except sqlite3.OperationalError as error:
        raise DatabaseError(
            f"Cannot open T3 database read-only: {source}; rerun with --db PATH pointing to statev2.sqlite"
        ) from error
    return con


def database_files(path: str | Path) -> set[Path]:
    """T3's database and the files SQLite keeps beside it: no output may name one."""
    source = Path(path).expanduser().resolve()
    return {source} | {
        source.with_name(source.name + end) for end in ("-wal", "-shm", "-journal")
    }


def atomic_write(path: Path, contents: str) -> None:
    with NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.name}.",
        delete=False,
    ) as staged:
        temporary = Path(staged.name)
        try:
            staged.write(contents)
            staged.flush()
            os.fsync(staged.fileno())
            staged.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


@contextmanager
def publication_lock(artifact: Path) -> Iterator[None]:
    with artifact.with_name(f".{artifact.name}.refresh.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise TemporaryError(
                "Another Head Chefs update is running. Try again when it finishes."
            ) from error
        yield


def read_dashboard(path: Path) -> snapshot.Snapshot:
    try:
        return snapshot.read_snapshot(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        raise ScriptError(
            f"Cannot read the snapshot in {path}: {error}. Run just build-headchefs to generate a preview."
        ) from error


def capture(args: argparse.Namespace, artifact: Path) -> snapshot.Snapshot:
    previous = read_dashboard(artifact) if artifact.exists() else None
    try:
        with closing(connect(args.db, timeout=min(args.timeout, 5))) as db:
            return snapshot.capture(db, previous)
    except DatabaseError as error:
        raise ScriptError(str(error)) from error
    except sqlite3.Error as error:
        code = getattr(error, "sqlite_errorcode", 0) & 255
        if code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            raise TemporaryError(
                f"T3 is busy: {error}. Rerun the same command."
            ) from error
        raise ScriptError(
            f"Cannot read T3 runs: {error}. Rerun with --db PATH pointing to statev2.sqlite."
        ) from error
    except ValueError as error:
        raise ScriptError(
            f"Cannot generate a valid snapshot: {error}. Run just refresh-headchefs --debug."
        ) from error


def publisher(args: argparse.Namespace, *words: str) -> dict[str, Any]:
    command = [
        "html-publish",
        "artifact",
        "--json",
        "--command-seconds",
        str(math.ceil(args.timeout)),
    ]
    if args.config is not None:
        command.extend(("--config", str(args.config.expanduser())))
    command.extend(words)
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)
    except FileNotFoundError as error:
        raise ScriptError(
            "html-publish is missing. Install the html-publish CLI, then run html-publish artifact --help."
        ) from error
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        payload = None
    if result.returncode or not isinstance(payload, dict):
        detail = (
            payload.get("message")
            if isinstance(payload, dict)
            else result.stderr.strip()
        )
        recovery = "Run just status-headchefs to inspect the receipt, or html-publish skills get recovery."
        if isinstance(payload, dict) and payload.get("pending_state") == "conflict":
            recovery = "Run html-publish skills get recovery to review the conflicting revision."
        elif isinstance(payload, dict) and payload.get("pending_state") is not None:
            recovery = "Run just retry-headchefs to resume the saved attempt."
        error_type = (
            TemporaryError
            if result.returncode == TEMPORARY and words[0] != "publish"
            else ScriptError
        )
        raise error_type(
            f"html-publish {words[0]} failed: {detail or 'missing result'}. {recovery}",
            report={"publication": payload} if isinstance(payload, dict) else None,
        )
    return payload


def local_status(args: argparse.Namespace, receipt: Path) -> dict[str, Any]:
    status = publisher(args, "status", "--receipt", str(receipt), "--local-only")
    if status.get("name") != NAME or "pending_state" not in status:
        raise ScriptError(
            f"{receipt} is not a receipt for {NAME}. Rerun with --artifact PATH for the existing dashboard."
        )
    return status


def record_publication(artifact: Path, result: dict[str, Any]) -> None:
    if not (
        result.get("verification") == "passed"
        and result.get("receipt_persisted") is True
        and isinstance(result.get("url"), str)
    ):
        raise ScriptError(
            "Publication could not be verified. Run just status-headchefs to inspect the receipt.",
            report={"publication": result},
        )
    try:
        atomic_write(
            artifact.with_name("publication-result.json"),
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        )
    except OSError as error:
        raise ScriptError(
            f"The page was published, but saving its local result failed: {error}. Run just status-headchefs.",
            report={"publication": result, "changes": [["publish", result["url"]]]},
        ) from error


def work(args: argparse.Namespace) -> dict[str, Any]:
    artifact = args.artifact.expanduser().resolve()
    preview = artifact.with_name(f"{artifact.stem}.preview.html")
    receipt = artifact.with_name(f"{artifact.name}.publish")
    operation = args.operation
    log = logging.getLogger(__name__)
    if operation == "check":
        candidate = args.input.expanduser().resolve() if args.input else preview
        return {"file": str(candidate), **snapshot.summary(read_dashboard(candidate))}
    if operation == "status":
        return {"publication": local_status(args, receipt)}
    if operation == "build":
        output = args.output.expanduser().resolve() if args.output else preview
        if (
            output == artifact
            or output.is_relative_to(receipt)
            or output in database_files(args.db)
        ):
            raise UsageError(
                "Choose a preview file with --output outside the artifact, receipt, and T3 database."
            )
        if output == artifact.with_name(
            "publication-result.json"
        ) or output == artifact.with_name(f".{artifact.name}.refresh.lock"):
            raise UsageError(
                "Choose a preview file with --output outside the publication state files."
            )
        data = capture(args, artifact)
        contents = snapshot.render(data)
        if not args.dry_run:
            output.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(output, contents)
        return {
            "changes": [["build", str(output)]],
            **snapshot.summary(data),
            **({} if args.dry_run else {"file": str(output)}),
        }
    with nullcontext() if args.dry_run else publication_lock(artifact):
        status = local_status(args, receipt)
        pending = status["pending_state"]
        if pending == "conflict":
            raise ScriptError(
                "A pending publication conflicts with the site. Run html-publish skills get recovery."
            )
        if operation == "retry":
            if pending is None or args.dry_run:
                return {"publication": status}
            result = publisher(args, "retry", "--receipt", str(receipt))
            record_publication(artifact, result)
            return {"publication": result, "changes": [["publish", result["url"]]]}
        if pending is not None:
            raise ScriptError(
                "A publication is still pending. Run just retry-headchefs before generating a new capture."
            )
        if artifact in database_files(args.db):
            raise UsageError("Choose an --artifact path outside the T3 database files.")
        log.info("Reading T3 runs and validating the new dashboard.")
        data = capture(args, artifact)
        contents = snapshot.render(data)
        if args.dry_run:
            return {
                "publication": status,
                **snapshot.summary(data),
                "changes": [["build", str(artifact)], ["publish", status["url"]]],
            }
        atomic_write(artifact, contents)
        log.info("Publishing %s with the saved receipt.", artifact)
        changes = [["build", str(artifact)]]
        try:
            result = publisher(args, "publish", str(artifact))
            record_publication(artifact, result)
        except ScriptError as error:
            error.report["file"] = str(artifact)
            error.report["changes"] = changes + error.report.get("changes", [])
            raise
        return {
            "file": str(artifact),
            "publication": result,
            **snapshot.summary(data),
            "changes": changes + [["publish", result["url"]]],
        }


def main(argv: Sequence[str] | None = None) -> int:
    codes = exit_codes({TEMPORARY: "temporary failure"})
    parser = Parser(
        prog="headchefs-dashboard",
        description=__doc__,
        exit_codes=codes,
        epilog="Examples:\n  just build-headchefs\n  just check-headchefs\n  just refresh-headchefs",
    )
    commands = parser.add_subparsers(dest="operation", required=True)
    descriptions = {
        "build": "Generate a local HTML preview from T3.",
        "check": "Check the intervals and time totals in a dashboard.",
        "refresh": "Generate, check, and publish to the existing dashboard URL.",
        "status": "Read the local publication receipt.",
        "retry": "Resume a saved publication attempt.",
    }
    for name, description in descriptions.items():
        command = commands.add_parser(
            name,
            description=description,
            help=description,
            exit_codes=codes,
            epilog=f"Examples:\n  just {name}-headchefs\n  just {name}-headchefs --help",
        )
        command.add_argument(
            "--artifact",
            type=Path,
            default=ARTIFACT,
            help=f"dashboard source (default: {ARTIFACT})",
        )
        if name in ("build", "refresh"):
            command.add_argument(
                "--db",
                type=Path,
                default=DATABASE,
                help=f"read-only T3 database (default: {DATABASE})",
            )
        if name != "check":
            command.add_argument(
                "--timeout",
                type=duration,
                default=150,
                help="publisher time budget (default: 150s), with T3 lock waits capped at 5s",
            )
        if name in ("refresh", "status", "retry"):
            command.add_argument(
                "-c",
                "--config",
                type=Path,
                help="use this html-publish client configuration",
            )
        if name in ("build", "refresh", "retry"):
            command.add_argument(
                "-n",
                "--dry-run",
                action="store_true",
                help="check inputs without writing files or publishing",
            )
        if name == "build":
            command.add_argument(
                "-o",
                "--output",
                type=Path,
                help="preview HTML (default: dashboard.preview.html beside the artifact)",
            )
        if name == "check":
            command.add_argument(
                "--input",
                type=Path,
                help="HTML to check (default: dashboard.preview.html beside the artifact)",
            )
    return run_script(parser, work, argv, debug="HEADCHEFS_DASHBOARD_DEBUG")


if __name__ == "__main__":
    raise SystemExit(main())
