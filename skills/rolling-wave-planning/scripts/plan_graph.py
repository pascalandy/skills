# /// script
# requires-python = ">=3.11"
# dependencies = ["jsonschema==4.23.0"]
# ///
"""Check a rolling-wave plan, derive its dependency graph, and report what is due.

The plan folder holds `project.json`, `waves/<id>-<slug>.json` and the journal
`events.jsonl`. The JSON Schemas in references/ define each file. The plan
files say what to build and how QA tests it. The journal says what happened.
This script never calls the network.

Commands:
  check    validate every file, its references and the graph; write nothing
  status   report each wave, the HITL gate, what waits for the PM and what is due
  ready    list the work of the active wave that an executor can start now
  show     print the full card of one task, QA task or demo, for its executor
  log      validate one event, give it its time and ID, and append it
  render   write the graph and the Markdown views under plan/views/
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


import difflib
from datetime import datetime, timezone
from fnmatch import fnmatchcase
from pathlib import Path

import jsonschema
from jsonschema.exceptions import best_match

SKILL = Path(__file__).resolve().parents[1]
SCHEMAS = SKILL / "references"
EXIT_CODES = exit_codes({1: "the plan breaks a rule; errors name each fix"})
COMMANDS = ("check", "status", "ready", "show", "log", "render")
EPILOG = """examples:
  plan_graph.py check
  plan_graph.py status --plan ~/projects/acme/plan
  plan_graph.py ready --by cook-2
  plan_graph.py show E04-T01
  plan_graph.py log '{"type":"done","task":"E04-T01","pr":"#57"}'
  plan_graph.py help render"""

PASSING = {"accepted", "accepted-with-findings"}
EPIC_ID = re.compile(r"E\d{2,}(?=-|$)")
OPEN_FINDING = {"blocker", "should"}
SOURCE_EXT = (
    "rs|py|pyi|ts|tsx|js|jsx|mjs|cjs|go|rb|java|kt|kts|swift|c|h|cc|cpp|hpp|cs|php|"
    "md|toml|yaml|yml|json|jsonl|sh|bash|zsh|fish|sql|css|scss|html|vue|svelte|ex|"
    "exs|zig|lua|dart|scala|tf|nix|just|qml|tla|xml|lock|ini|cfg|conf|gradle|properties"
)
# Extensions that no common host name ends with, for dotted names such as auth.service.ts
DOTTED_EXT = (
    "ts|tsx|js|jsx|mjs|cjs|py|pyi|rb|go|java|kt|kts|swift|cpp|hpp|vue|svelte|css|"
    "scss|html|json|jsonl|yaml|yml|toml|sql|lua|dart|scala|exs|zig|qml|gradle"
)
URL = re.compile(r"\b[a-z][a-z0-9+.-]*://\S+", re.IGNORECASE)
URL_LINE = re.compile(r"\b[a-z][a-z0-9+.-]*://\S+#L\d+", re.IGNORECASE)
CITATION = re.compile(
    r"(?:[\w.-]+/)+[\w.-]+\.[A-Za-z]\w*:\d+"
    rf"|(?<![\w.])[\w-]+\.(?:{SOURCE_EXT}):\d+\b"
    rf"|(?<![\w.])[\w-]+(?:\.[\w-]+)+\.(?:{DOTTED_EXT}):\d+\b"
    r"|\b(?:Makefile|Dockerfile|Containerfile|Justfile|justfile|Rakefile|Gemfile):\d+\b"
    r"|[\w./-]+#L\d+",
    re.IGNORECASE,
)
ID_PATTERNS = {
    "question": ("Q", 3),
    "decision": ("D", 3),
    "discovery": ("X", 3),
    "finding": ("F", 3),
}
DELIVERY = {"verifies", "demo"}
LOGGER = logging.getLogger(__name__)


def load_schema(name: str) -> dict[str, Any]:
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))


def validator(schema: Mapping[str, Any]) -> jsonschema.Draft202012Validator:
    return jsonschema.Draft202012Validator(
        schema, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER
    )


def schema_errors(
    check: jsonschema.Draft202012Validator, data: Any, where: str
) -> list[str]:
    found: list[str] = []
    for error in sorted(check.iter_errors(data), key=lambda e: list(e.path)):
        if error.context:
            # anyOf/oneOf: name the branch that came closest, not the whole schema
            error = best_match(error.context) or error
        path = "/".join(str(part) for part in error.absolute_path)
        found.append(f"{where}{'/' + path if path else ''}: {error.message}")
    return found


class RepeatedKey(ValueError):
    """A JSON object names one key twice; ordinary decoding keeps only the last."""


def unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for key, value in pairs:
        if key in found:
            raise RepeatedKey(key)
        found[key] = value
    return found


def loads(text: str) -> Any:
    """JSON text, refusing an object that repeats a key."""
    return json.loads(text, object_pairs_hook=unique_keys)


def utf8(data: Any) -> bool:
    """Whether JSON data encodes as UTF-8: an escaped lone surrogate does not."""
    try:
        json.dumps(data, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def read_json(path: Path) -> Any:
    try:
        data = loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ScriptError(f"{path} is missing; create it from references/") from None
    except OSError as error:
        raise ScriptError(f"{path} is unreadable: {error.strerror}") from None
    except RepeatedKey as error:
        raise ScriptError(f"{path} repeats the key `{error}`; keep one") from None
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ScriptError(f"{path} is not valid JSON: {error}") from None
    if not utf8(data):
        raise ScriptError(f"{path} holds text that is not UTF-8, such as `\\ud800`")
    return data


def instant(text: str) -> datetime | None:
    """An RFC 3339 time with its offset, or None."""
    if not re.fullmatch(
        r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|[+-]\d\d:\d\d)", text
    ):
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def overlap(first: str, second: str) -> bool:
    """Whether two `touches` entries can name the same file."""
    first, second = tidy_path(first), tidy_path(second)

    def folder(path: str) -> str | None:
        return path[:-3] if path.endswith("/**") else None

    one, two = folder(first), folder(second)
    if one is not None and two is not None:
        return one == two or one.startswith(two + "/") or two.startswith(one + "/")
    if one is not None:
        return second == one or second.startswith(one + "/")
    if two is not None:
        return first == two or first.startswith(two + "/")
    return first == second or fnmatchcase(first, second) or fnmatchcase(second, first)


def tidy_path(path: str) -> str:
    """`./src/` and `src/**` name the same folder."""
    while path.startswith("./"):
        path = path[2:]
    if path.endswith("/") and not path.endswith("**/"):
        path = path.rstrip("/") + "/**"
    return path


def citation(text: str) -> str | None:
    match = URL_LINE.search(text) or CITATION.search(URL.sub(" ", text))
    return match.group(0) if match else None


class Plan:
    """The plan files and the journal of one plan folder, with derived state."""

    def __init__(self, root: Path, extra: Sequence[Mapping[str, Any]] = ()) -> None:
        """`extra` holds events to check as if they ended the journal."""
        self.root = root
        if not root.is_dir():
            raise ScriptError(f"{root} is not a plan folder; pass --plan <folder>")
        self.errors: list[str] = []
        self.overlaps: list[str] = []
        self.project: dict[str, Any] = read_json(root / "project.json")
        self.errors += schema_errors(
            validator(load_schema("project")), self.project, "project.json"
        )
        self.waves: dict[str, dict[str, Any]] = {}
        self.files: dict[str, Path] = {}
        wave_check = validator(load_schema("wave"))
        for path in sorted((root / "waves").glob("*.json")):
            if path.name.endswith(".graph.json"):
                continue
            data = read_json(path)
            self.errors += schema_errors(wave_check, data, f"waves/{path.name}")
            wave_id = data.get("id") if isinstance(data, dict) else None
            if not isinstance(wave_id, str):
                continue
            if not path.stem.startswith(f"{wave_id}-"):
                self.errors.append(
                    f"waves/{path.name}: rename it to {wave_id}-<slug>.json"
                )
            if wave_id in self.waves:
                self.errors.append(f"{wave_id}: two wave files; keep one")
            self.waves[wave_id] = data
            self.files[wave_id] = path
        self.events: list[dict[str, Any]] = []
        self.replayed = False
        self.read_journal(extra)
        if self.errors:
            return
        self.index()
        if self.errors:
            return
        self.replay()
        self.replayed = True
        self.check_plan()

    def read_journal(self, extra: Sequence[Mapping[str, Any]]) -> None:
        journal = self.root / "events.jsonl"
        try:
            raw = journal.read_bytes().decode("utf-8") if journal.exists() else ""
        except OSError as error:
            raise ScriptError(f"{journal} is unreadable: {error.strerror}") from None
        except UnicodeDecodeError as error:
            raise ScriptError(f"{journal} is not UTF-8: {error}") from None
        # Split on LF only: JSON text may hold U+2028, which splitlines() breaks on
        lines = raw.split("\n")
        if lines[-1] == "":
            lines.pop()
        known = len(lines)
        lines += [json.dumps(event, ensure_ascii=False) for event in extra]
        schema = load_schema("event")
        kinds = {
            name: validator(
                {
                    "$schema": schema["$schema"],
                    "$defs": schema["$defs"],
                    "$ref": f"#/$defs/{name}",
                }
            )
            for name in (ref["$ref"].rsplit("/", 1)[1] for ref in schema["oneOf"])
        }
        for number, line in enumerate(lines, 1):
            where = f"events.jsonl:{number}"
            if not line.strip():
                self.errors.append(f"{where}: empty line; remove it")
                continue
            try:
                event = loads(line)
            except RepeatedKey as error:
                self.errors.append(f"{where}: repeats the key `{error}`; keep one")
                continue
            except json.JSONDecodeError as error:
                self.errors.append(f"{where}: not JSON ({error})")
                continue
            if not utf8(event):
                self.errors.append(f"{where}: holds text that is not UTF-8")
                continue
            kind = event.get("type") if isinstance(event, dict) else None
            if not isinstance(kind, str) or kind not in kinds:
                self.errors.append(
                    f"{where}: unknown event type {kind!r}; use one of {', '.join(kinds)}"
                )
                continue
            found = schema_errors(kinds[kind], event, where)
            if found:
                self.errors += found
                continue
            if instant(event["at"]) is None:
                self.errors.append(
                    f"{where}: `at` is {event['at']!r}; use RFC 3339, such as 2026-12-15T14:00:00Z"
                )
                continue
            event["_line"] = number
            event["_new"] = number > known
            self.events.append(event)

    # ---- plan structure ------------------------------------------------

    @property
    def queue(self) -> list[str]:
        return list(self.project.get("waves", []))

    def position(self, wave_id: str) -> int:
        return self.queue.index(wave_id)

    def index(self) -> None:
        """Map each ID to its wave, epic and object, in queue order."""
        self.tasks: dict[str, dict[str, Any]] = {}
        self.qa: dict[str, dict[str, Any]] = {}
        self.epics: dict[str, dict[str, Any]] = {}
        self.wave_of: dict[str, str] = {}
        self.epic_of: dict[str, str] = {}
        self.epic_parts: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        listed = set(self.queue)
        for wave_id in self.waves:
            if wave_id not in listed:
                self.errors.append(
                    f"{wave_id}: add it to `waves` of project.json, in queue order"
                )
        for wave_id in self.queue:
            if wave_id not in self.waves:
                self.errors.append(
                    f"project.json lists {wave_id}; add waves/{wave_id}-<slug>.json or remove it"
                )
                continue
            for epic in self.waves[wave_id].get("epics", []):
                epic_id = epic["id"]
                parts = self.epic_parts.setdefault(epic_id, [])
                earlier = [part[0] for part in parts]
                if wave_id in earlier:
                    self.errors.append(
                        f"{wave_id}/{epic_id}: {epic_id} appears twice in {wave_id}; keep one entry"
                    )
                    continue
                if parts and epic.get("continued_from") not in earlier:
                    self.errors.append(
                        f"{wave_id}/{epic_id}: the epic started in {earlier[0]}; set "
                        f'"continued_from" to {earlier[0]}'
                    )
                if not parts:
                    if "continued_from" in epic:
                        self.errors.append(
                            f"{wave_id}/{epic_id}: no earlier wave has this epic; remove `continued_from`"
                        )
                    self.epics[epic_id] = epic
                parts.append((wave_id, epic))
                for task in epic.get("tasks", []):
                    self.add_id(task["id"], wave_id, epic_id)
                    self.tasks[task["id"]] = task
                for qa in epic.get("qa", []):
                    self.add_id(qa["id"], wave_id, epic_id)
                    self.qa[qa["id"]] = qa

    def add_id(self, item_id: str, wave_id: str, epic_id: str) -> None:
        if item_id in self.wave_of:
            self.errors.append(
                f"{item_id}: in {self.wave_of[item_id]} and {wave_id}; an ID lives in one wave file"
            )
        if not item_id.startswith(f"{epic_id}-"):
            self.errors.append(f"{item_id}: move it under epic {item_id.split('-')[0]}")
        self.wave_of[item_id] = wave_id
        self.epic_of[item_id] = epic_id

    def live_parts(self, epic_id: str) -> list[tuple[str, dict[str, Any]]]:
        """The parts of an epic outside dropped waves."""
        return [
            (wave_id, epic)
            for wave_id, epic in self.epic_parts.get(epic_id, [])
            if self.waves[wave_id]["status"] != "dropped"
        ]

    def epic_tasks(self, epic_id: str, until: str | None = None) -> list[str]:
        """The tasks of an epic in every live wave, or up to wave `until`."""
        limit = len(self.queue) if until is None else self.position(until)
        return [
            task["id"]
            for wave_id, epic in self.live_parts(epic_id)
            if self.position(wave_id) <= limit
            for task in epic.get("tasks", [])
        ]

    def wave_tasks(self, wave_id: str) -> list[str]:
        return [
            task["id"]
            for epic in self.waves[wave_id].get("epics", [])
            for task in epic.get("tasks", [])
        ]

    def wave_qa(self, wave_id: str) -> list[str]:
        return [
            qa["id"]
            for epic in self.waves[wave_id].get("epics", [])
            for qa in epic.get("qa", [])
        ]

    def final_qa(self, epic_id: str, until: str | None = None) -> str | None:
        limit = len(self.queue) if until is None else self.position(until)
        finals = [
            qa["id"]
            for wave_id, epic in self.live_parts(epic_id)
            if self.position(wave_id) <= limit
            for qa in epic.get("qa", [])
            if qa.get("final", True) and self.live(qa["id"])
        ]
        return finals[-1] if finals else None

    def live_wave_tasks(self, wave_id: str) -> list[str]:
        return [t for t in self.wave_tasks(wave_id) if self.state.get(t) != "dropped"]

    def epic_closure(self, epic_id: str, wave_id: str) -> dict[str, Any]:
        limit = self.position(wave_id)
        closed_verified: set[str] = set()
        for part_wave, epic in self.live_parts(epic_id):
            if part_wave in self.closed and self.position(part_wave) < limit:
                part_has_passing_final = False
                for qa in epic.get("qa", []):
                    if (
                        qa.get("final", True)
                        and self.live(qa["id"])
                        and self.qa_passed(qa["id"])
                    ):
                        part_has_passing_final = True
                        closed_verified.update(self.verified(self.current_qa(qa["id"])))
                if part_has_passing_final:
                    closed_verified.update(
                        task["id"]
                        for task in epic.get("tasks", [])
                        if "fixes" in task and self.live(task["id"])
                    )
        tasks = self.epic_tasks(epic_id, until=wave_id)
        agent_tasks = [t for t in tasks if self.tasks[t].get("executor") != "human"]
        if wave_id in self.closed:
            closure_final = self.final_qa(epic_id, until=wave_id)
        else:
            open_finals = [
                qa["id"]
                for part_wave, epic in self.live_parts(epic_id)
                if part_wave not in self.closed and self.position(part_wave) <= limit
                for qa in epic.get("qa", [])
                if qa.get("final", True) and self.live(qa["id"])
            ]
            closure_final = open_finals[-1] if open_finals else None
        return {
            "remaining_tasks": [t for t in agent_tasks if not self.finished(t)],
            "merged_prs": [
                {"task": t, "pr": self.merged_pr[t]}
                for t in agent_tasks
                if self.state.get(t) == "done"
                and t in self.merged_pr
                and t not in closed_verified
            ],
            "final_qa": closure_final,
        }

    def verified(self, qa_id: str) -> list[str]:
        """The tasks a QA task tests: those its verdict covered, once it has one."""
        if qa_id in self.covers and self.state.get(qa_id) in PASSING | {"rejected"}:
            return list(self.covers[qa_id])
        return self.planned(qa_id)

    def planned(self, qa_id: str) -> list[str]:
        """The tasks the plan gives a QA task to test now."""
        qa = self.qa[qa_id]
        if qa.get("final", True):
            epic_id = self.epic_of[qa_id]
            return self.needs_qa(self.epic_tasks(epic_id, until=self.wave_of[qa_id]))
        return [t for t in qa.get("verifies", []) if self.state.get(t) != "dropped"]

    def current_qa(self, qa_id: str) -> str:
        """The QA task that replaces `qa_id`, through every re-QA."""
        replaced = {
            qa["replaces"]: other
            for other, qa in self.qa.items()
            if "replaces" in qa and self.live(other)
        }
        seen = {qa_id}
        while qa_id in replaced and replaced[qa_id] not in seen:
            qa_id = replaced[qa_id]
            seen.add(qa_id)
        return qa_id

    def demo_id(self, wave_id: str) -> str:
        return f"{wave_id}-DEMO"

    def kind(self, item_id: str) -> str:
        if item_id in self.tasks:
            return "task"
        if item_id in self.qa:
            return "qa"
        if item_id.endswith("-DEMO") and item_id[:-5] in self.waves:
            return "demo"
        return "unknown"

    def wave_of_item(self, item_id: str) -> str | None:
        if item_id.endswith("-DEMO"):
            return item_id[:-5] if item_id[:-5] in self.waves else None
        return self.wave_of.get(item_id)

    def edges(self) -> list[dict[str, str]]:
        """Every dependency, derived from contracts, waits_for, QA and the demo."""
        found: list[dict[str, str]] = []
        definer = self.definers()
        for task_id, task in self.tasks.items():
            for contract in task.get("uses", []):
                if contract in definer and definer[contract] != task_id:
                    found.append(
                        {
                            "from": definer[contract],
                            "to": task_id,
                            "why": f"contract {contract}",
                        }
                    )
            for wait in task.get("waits_for", []):
                if wait["id"] in self.epic_parts:
                    until = self.wave_of[task_id]
                    for other in self.epic_tasks(wait["id"], until=until):
                        if other != task_id:
                            found.append(
                                {
                                    "from": other,
                                    "to": task_id,
                                    "why": f"result of {wait['id']}",
                                }
                            )
                else:
                    source = wait["id"]
                    if source in self.qa:
                        source = self.current_qa(source)
                    found.append({"from": source, "to": task_id, "why": wait["why"]})
        for qa_id in self.qa:
            for task_id in self.verified(qa_id):
                found.append({"from": task_id, "to": qa_id, "why": "verifies"})
        for wave_id, wave in self.waves.items():
            if "demo" in wave:
                excluded = set(wave["demo"].get("excludes", []))
                for task_id in self.live_wave_tasks(wave_id):
                    if task_id not in excluded:
                        found.append(
                            {
                                "from": task_id,
                                "to": self.demo_id(wave_id),
                                "why": "demo",
                            }
                        )
        unique: dict[tuple[str, str], dict[str, str]] = {}
        for edge in found:
            # Work that never happens waits for nothing
            if self.live(edge["to"]):
                unique.setdefault((edge["from"], edge["to"]), edge)
        return list(unique.values())

    def definers(self) -> dict[str, str]:
        """The task that defines each contract: a live task wins over a dropped one."""
        found: dict[str, str] = {}
        for live in (True, False):
            for task_id, task in self.tasks.items():
                if self.live(task_id) == live:
                    for contract in task.get("defines", []):
                        found.setdefault(contract, task_id)
        return found

    def check_plan(self) -> None:
        if self.errors:
            return
        limits = self.project["limits"]
        seen: set[str] = set()
        for criterion in self.project["success_criteria"]:
            if criterion["id"] in seen:
                self.errors.append(
                    f"project.json: success criterion {criterion['id']} appears twice"
                )
            seen.add(criterion["id"])
        for wave_id in self.closed:
            if self.waves[wave_id]["status"] != "ready":
                self.errors.append(f"{wave_id} is implemented; keep its status `ready`")
        owners: dict[str, list[str]] = {}
        for task_id, task in self.tasks.items():
            if self.live(task_id):
                for contract in task.get("defines", []):
                    owners.setdefault(contract, []).append(task_id)
        for contract, ids in owners.items():
            if len(ids) > 1:
                self.errors.append(
                    f"contract {contract}: defined by {', '.join(ids)}; one task defines a contract"
                )
        definer = self.definers()
        for task_id, task in self.tasks.items():
            if not self.live(task_id):
                continue  # work that never happens waits for nothing
            here = self.position(self.wave_of[task_id])
            for contract in task.get("uses", []):
                owner = definer.get(contract)
                if contract in task.get("defines", []):
                    self.errors.append(
                        f"{task_id}: defines and uses {contract}; keep it in `defines` only"
                    )
                elif owner is None:
                    self.errors.append(
                        f"{task_id}: no task defines contract {contract}; add it to `defines` of the task that makes it"
                    )
                elif self.live(owner) and self.position(self.wave_of[owner]) > here:
                    self.errors.append(
                        f"{task_id}: uses {contract} from {owner} in a later wave; move one of them"
                    )
            for wait in task.get("waits_for", []):
                self.check_wait(task_id, wait, here)
        for qa_id, qa in self.qa.items():
            epic_id = self.epic_of[qa_id]
            final = qa.get("final", True)
            if final and "verifies" in qa:
                self.errors.append(
                    f"{qa_id}: a final QA verifies every task of its epic; remove `verifies`"
                )
            if not final and not qa.get("verifies"):
                self.errors.append(
                    f"{qa_id}: an intermediate QA names the tasks it `verifies`"
                )
            for task_id in qa.get("verifies", []):
                if self.epic_of.get(task_id) != epic_id or task_id not in self.tasks:
                    self.errors.append(
                        f"{qa_id}: verifies {task_id}, which is not a task of {epic_id}"
                    )
                elif (
                    self.live(qa_id)
                    and qa_id not in self.waived
                    and self.position(self.wave_of[task_id])
                    > self.position(self.wave_of[qa_id])
                ):
                    self.errors.append(f"{qa_id}: verifies {task_id} of a later wave")
                elif (
                    self.live(qa_id)
                    and self.waves[self.wave_of[task_id]]["status"] == "dropped"
                ):
                    self.errors.append(
                        f"{qa_id}: verifies {task_id} of dropped wave "
                        f"{self.wave_of[task_id]}; remove it"
                    )
            if qa.get("replaces") == qa_id:
                self.errors.append(f"{qa_id}: a QA task cannot replace itself")
            elif "replaces" in qa:
                old = self.qa.get(qa["replaces"])
                if old is None or self.epic_of[qa["replaces"]] != epic_id:
                    self.errors.append(
                        f"{qa_id}: replaces {qa['replaces']}, which is not a QA task of {epic_id}"
                    )
                elif self.position(self.wave_of[qa_id]) < self.position(
                    self.wave_of[qa["replaces"]]
                ):
                    self.errors.append(
                        f"{qa_id}: a re-QA sits in a wave before {qa['replaces']}; move it"
                    )
                elif old.get("final", True) != final:
                    self.errors.append(
                        f"{qa_id}: a re-QA keeps the `final` value of {qa['replaces']}"
                    )
                elif self.state.get(qa["replaces"]) != "rejected":
                    self.errors.append(
                        f"{qa_id}: replaces {qa['replaces']}, which has no `rejected` verdict"
                    )
                elif not final:
                    lost = [
                        t
                        for t in old.get("verifies", [])
                        if self.live(t) and t not in qa.get("verifies", [])
                    ]
                    if lost:
                        self.errors.append(
                            f"{qa_id}: a re-QA still verifies {', '.join(lost)}, "
                            f"as {qa['replaces']} did"
                        )
        twins: dict[str, list[str]] = {}
        for qa_id, qa in self.qa.items():
            if "replaces" in qa and self.live(qa_id):
                twins.setdefault(qa["replaces"], []).append(qa_id)
        for qa_id, qa in self.qa.items():
            seen, current = {qa_id}, qa.get("replaces")
            while current in self.qa and current not in seen:
                seen.add(current)
                current = self.qa[current].get("replaces")
            if current == qa_id and qa.get("replaces") != qa_id:
                self.errors.append(f"{qa_id}: `replaces` forms a cycle")
        for epic_id in self.epic_parts:
            for part_wave, part in self.live_parts(epic_id):
                if self.carried_final(epic_id, part_wave):
                    continue
                finals = [
                    qa["id"]
                    for qa in part.get("qa", [])
                    if qa.get("final", True) and self.live(qa["id"])
                ]
                current = self.current_qa(finals[-1]) if finals else None
                if current and self.wave_of[current] == part_wave:
                    self.check_coverage(current)
        for old_id, new_ids in twins.items():
            if len(new_ids) > 1:
                self.errors.append(
                    f"{old_id} has more than one live re-QA: {', '.join(new_ids)}; drop the extra"
                )
        for edge in self.edges():
            # Work that never happens waits for nothing
            if (
                edge["why"] in DELIVERY
                or self.finished(edge["to"])
                or not self.live(edge["to"])
            ):
                continue
            source_wave = self.wave_of_item(edge["from"])
            if source_wave and self.waves[source_wave]["status"] == "dropped":
                self.errors.append(
                    f"{edge['to']} waits for {edge['from']} of dropped wave {source_wave}; change the plan"
                )
            elif self.state.get(edge["from"]) == "dropped" and not edge[
                "why"
            ].startswith("result of "):
                self.errors.append(
                    f"{edge['to']} waits for dropped {edge['from']} ({edge['why']}); change the plan"
                )
        self.check_cycles()
        ready_open = [
            w
            for w in self.queue
            if self.waves[w]["status"] == "ready" and w not in self.closed
        ]
        if self.active and self.waves[self.active]["status"] != "ready":
            self.errors.append(
                f"{self.active} is active; keep its status `ready` until it closes"
            )
        for wave_id in ready_open:
            self.check_ready_wave(wave_id, limits)
        waiting = [w for w in ready_open if w != self.active]
        if len(waiting) > 1:
            self.errors.append(
                f"{', '.join(waiting)} are ready and not active; keep one ready wave after the "
                "active one and return the others to draft"
            )
        for wave_id, wave in self.waves.items():
            named = [change["decision"] for change in wave.get("changes", [])]
            named += [wave["dropped"]["decision"]] if "dropped" in wave else []
            for decision in named:
                if decision not in self.decisions:
                    self.errors.append(
                        f"{wave_id}: names {decision}, which the journal lacks"
                    )
            if "dropped" in wave:
                held = [
                    q
                    for q in self.wave_qa(wave_id)
                    if not self.finished(q)
                    and q not in self.verdict_of
                    and q not in self.waived
                ]
                held += [
                    t
                    for t in self.wave_tasks(wave_id)
                    if self.tasks[t].get("executor") == "human" and not self.finished(t)
                ]
                decision = self.decisions.get(wave["dropped"]["decision"], {})
                if held and decision and decision.get("by", "pm") != "pm":
                    self.errors.append(
                        f"{wave_id} holds {', '.join(held)}; only a PM decision drops it"
                    )

    def carried_final(self, epic_id: str, wave_id: str) -> bool:
        """Whether a final QA task of this epic part was carried to a later wave."""
        return any(
            qa.get("final", True)
            and qa["id"] in self.carried
            and self.live(qa["id"])
            and self.position(w) > self.position(wave_id)
            for w, part in self.live_parts(epic_id)
            for qa in part.get("qa", [])
        )

    def check_coverage(self, qa_id: str) -> None:
        """A passing final QA tested each task of its part, except later fixes."""
        if qa_id not in self.covers or self.state.get(qa_id) not in PASSING:
            return
        later = [
            t
            for t in self.planned(qa_id)
            if t not in self.covers[qa_id]
            and self.live(t)
            and "fixes" not in self.tasks[t]
        ]
        if later:
            self.errors.append(
                f"{', '.join(later)} came after the verdict of {qa_id}; "
                "add a final QA task that tests it"
            )

    def check_wait(self, task_id: str, wait: Mapping[str, str], here: int) -> None:
        target = wait["id"]
        if target == task_id:
            self.errors.append(f"{task_id}: waits for itself; remove that entry")
            return
        if target in self.epic_parts:
            if target == self.epic_of[task_id]:
                self.errors.append(
                    f"{task_id}: waits for its own epic; name the tasks instead"
                )
            elif wait["why"] != "result":
                self.errors.append(
                    f"{task_id}: waiting for epic {target} takes why `result`"
                )
            elif not any(self.position(w) <= here for w, _ in self.live_parts(target)):
                self.errors.append(
                    f"{task_id}: waits for {target}, which has no live part in this "
                    "wave or before; change the plan"
                )
            elif self.live(task_id) and not any(
                self.live(t)
                for t in self.epic_tasks(target, until=self.wave_of[task_id])
            ):
                self.errors.append(
                    f"{task_id}: waits for {target}, which has no task left in this "
                    "wave or before; change the plan"
                )
            return
        if self.kind(target) == "unknown":
            self.errors.append(f"{task_id}: waits for unknown {target}")
        elif self.position(self.wave_of[target]) > here:
            self.errors.append(
                f"{task_id}: waits for {target} of a later wave; move one of them"
            )
        elif (
            target in self.qa
            and self.position(self.wave_of[self.current_qa(target)]) > here
        ):
            self.errors.append(
                f"{task_id}: waits for {target}, whose re-QA {self.current_qa(target)} "
                "is in a later wave; move one of them"
            )
        elif wait["why"] == "qa" and target not in self.qa:
            self.errors.append(f"{task_id}: why `qa` needs a QA task, not {target}")
        elif (
            wait["why"] == "human"
            and self.tasks.get(target, {}).get("executor") != "human"
        ):
            self.errors.append(
                f"{task_id}: why `human` needs a human task, not {target}"
            )
        elif target in self.qa and wait["why"] != "qa":
            self.errors.append(f"{task_id}: a QA task in waits_for takes why `qa`")

    def check_ready_wave(self, wave_id: str, limits: Mapping[str, int]) -> None:
        wave = self.waves[wave_id]
        tasks = [t for t in self.wave_tasks(wave_id) if self.state.get(t) != "dropped"]
        if len(tasks) > limits["wave_tasks"]:
            self.errors.append(
                f"{wave_id}: {len(tasks)} tasks exceed limits.wave_tasks ({limits['wave_tasks']}). "
                "Review the goal and adjust limits.wave_tasks in project.json if needed, then rerun check"
            )
        demo = wave.get("demo", {})
        wave_task_set = set(self.wave_tasks(wave_id))
        for excluded in demo.get("excludes", []):
            if excluded not in wave_task_set:
                self.errors.append(
                    f"{self.demo_id(wave_id)}: excludes unknown task {excluded} in {wave_id}"
                )
        self.check_text(
            wave_id,
            " ".join(
                [
                    wave["goal"],
                    *wave.get("exit_criteria", []),
                    *wave.get("scope", []),
                    *demo.get("after", []),
                    demo.get("none", ""),
                ]
            ),
        )
        for epic in wave["epics"]:
            if "continued_from" not in epic and not self.epic_tasks(epic["id"]):
                self.errors.append(f"{epic['id']}: no task; add one or remove the epic")
            first_wave, first = self.epic_parts[epic["id"]][0]
            missing = [k for k in ("outcome", "problem", "traces") if not first.get(k)]
            if missing:
                self.errors.append(
                    f"{epic['id']}: its first part in {first_wave} lacks "
                    f"{', '.join(missing)}; add them there"
                )
            count = sum(1 for t in epic.get("tasks", []) if t["id"] in tasks)
            if count > limits["epic_tasks"]:
                self.errors.append(
                    f"{wave_id}/{epic['id']}: {count} tasks exceed limits.epic_tasks ({limits['epic_tasks']}). "
                    "Review the outcome and adjust limits.epic_tasks in project.json if needed, then rerun check"
                )
            carried_final = self.carried_final(epic["id"], wave_id)
            if (
                any(
                    t.get("executor") != "human" and self.live(t["id"])
                    for t in epic.get("tasks", [])
                )
                and not carried_final
                and not any(
                    qa.get("final", True) and self.live(qa["id"])
                    for qa in epic.get("qa", [])
                )
            ):
                self.errors.append(
                    f"{wave_id}/{epic['id']}: add a final QA task in this wave"
                )
            self.check_text(
                epic["id"], f"{epic.get('outcome', '')} {epic.get('problem', '')}"
            )
            for qa in epic.get("qa", []):
                if len(qa.get("scenarios", [])) > limits["qa_scenarios"]:
                    self.errors.append(
                        f"{qa['id']}: more than {limits['qa_scenarios']} scenarios; split the QA task"
                    )
                texts = [qa.get("context", "")]
                texts += [
                    f"{s['steps']} {s['expect']}" for s in qa.get("scenarios", [])
                ]
                self.check_text(qa["id"], " ".join(texts))
        for task_id in tasks:
            task = self.tasks[task_id]
            if len(task.get("acceptance", [])) > limits["task_acceptance"]:
                self.errors.append(
                    f"{task_id}: more than {limits['task_acceptance']} acceptance items; split the task"
                )
            budget_words = " ".join(task_budget_text(task))
            if len(budget_words.split()) > limits["task_words"]:
                self.errors.append(
                    f"{task_id}: {len(budget_words.split())} words; say what to build, not how (limit {limits['task_words']})"
                )
            self.check_text(task_id, " ".join(task_text(task)))
            if task.get("executor") == "human":
                inside = [
                    b["id"]
                    for b in self.blockers(task_id)
                    if self.wave_of_item(b["id"]) == wave_id
                    and self.tasks.get(b["id"], {}).get("executor") != "human"
                ]
                if inside:
                    self.errors.append(
                        f"{task_id}: a human task holds the gate of {wave_id}, so it cannot wait "
                        f"for {', '.join(inside)}; move it to the next wave"
                    )
        self.check_touches(tasks)

    def check_text(self, item_id: str, text: str) -> None:
        found = citation(text)
        if found:
            self.errors.append(
                f"{item_id}: cites `{found}`; describe the behavior, the agent finds the code"
            )

    def check_touches(self, tasks: list[str]) -> None:
        for task_id in tasks:
            task = self.tasks[task_id]
            if (
                self.live(task_id)
                and not self.finished(task_id)
                and task.get("executor", "agent") != "human"
                and not task.get("touches")
            ):
                self.overlaps.append(
                    f"{task_id} has no `touches`; add folder or module globs to surface parallel overlaps"
                )
        reach = self.reachability()
        for index, first in enumerate(tasks):
            for second in tasks[index + 1 :]:
                if second in reach[first] or first in reach[second]:
                    continue
                common = [
                    f"{a} and {b}" if a != b else a
                    for a in self.tasks[first].get("touches", [])
                    for b in self.tasks[second].get("touches", [])
                    if overlap(a, b)
                ]
                if common:
                    self.overlaps.append(
                        f"{first} and {second} can run together and both touch {common[0]}; "
                        "one executor can stack them"
                    )

    def reachability(self) -> dict[str, set[str]]:
        after: dict[str, set[str]] = {}
        for edge in self.edges():
            after.setdefault(edge["from"], set()).add(edge["to"])
        reach: dict[str, set[str]] = {}

        def visit(node: str) -> set[str]:
            if node not in reach:
                reach[node] = set()
                for nxt in after.get(node, ()):
                    reach[node] |= {nxt} | visit(nxt)
            return reach[node]

        for node in list(self.tasks) + list(self.qa):
            visit(node)
        return reach

    def check_cycles(self) -> None:
        after: dict[str, list[str]] = {}
        for edge in self.edges():
            if self.live(edge["from"]):
                after.setdefault(edge["from"], []).append(edge["to"])
        state: dict[str, int] = {}

        def visit(node: str, path: list[str]) -> None:
            state[node] = 1
            for nxt in after.get(node, []):
                if state.get(nxt) == 1:
                    cycle = (
                        path[path.index(nxt) :] + [nxt] if nxt in path else [node, nxt]
                    )
                    self.errors.append(
                        f"cycle {' → '.join(cycle)}; remove one dependency"
                    )
                elif nxt not in state:
                    visit(nxt, path + [nxt])
            state[node] = 2

        for node in sorted(after):
            if node not in state:
                visit(node, [node])

    # ---- journal -------------------------------------------------------

    def replay(self) -> None:
        """Derive the state of each item from the journal, and check each event."""
        self.state: dict[str, str] = {}
        self.holder: dict[str, str] = {}
        self.stopped: dict[str, str] = {}
        self.findings: dict[str, dict[str, Any]] = {}
        self.closed_findings: set[str] = set()
        self.questions: dict[str, dict[str, Any]] = {}
        self.discoveries: dict[str, dict[str, Any]] = {}
        self.decisions: dict[str, dict[str, Any]] = {}
        self.resolved: set[str] = set()
        self.waived: set[str] = set()
        self.active: str | None = None
        self.activated: dict[str, int] = {}
        self.closed: dict[str, dict[str, Any]] = {}
        self.carried: dict[str, str] = {}
        self.started_in: dict[str, str] = {}
        self.settled_at: dict[str, int] = {}
        self.covers: dict[str, list[str]] = {}
        self.merged_pr: dict[str, str] = {}
        self.qa_attempts: dict[str, list[dict[str, Any]]] = {}
        self.rejections: dict[str, int] = {}
        self.journal_index = 0
        self.checking = False
        previous: datetime | None = None
        for number, event in enumerate(self.events):
            self.journal_index = number
            # The journal is history: `log` checks the rules of a transition when the
            # event arrives; a later plan change never makes a past event invalid.
            # Rules that read only the journal hold for every event
            self.checking = bool(event["_new"])
            where = f"events.jsonl:{event['_line']}"
            moment = instant(event["at"])
            if previous is not None and moment is not None and moment < previous:
                self.errors.append(
                    f"{where}: `at` goes back in time; append events in order"
                )
            previous = moment
            handler = getattr(self, f"on_{event['type']}")
            problem = handler(event)
            if problem:
                self.errors.append(f"{where}: {problem}")
        for item, wave_id in self.started_in.items():
            if self.wave_of_item(item) != wave_id:
                self.errors.append(
                    f"{item} started in {wave_id}; log `carry` to "
                    f"{self.wave_of_item(item)}, or move it back"
                )
        for item, wave_id in self.carried.items():
            if self.wave_of[item] != wave_id:
                self.errors.append(
                    f"{item}: its last carry went to {wave_id}; move it into that wave file"
                )
        for discovery_id in self.discoveries:
            # Only a task that can still happen answers a discovery
            if any(
                task.get("from") == discovery_id and self.live(task_id)
                for task_id, task in self.tasks.items()
            ):
                self.resolved.add(discovery_id)
        for task_id, task in self.tasks.items():
            for key, known in (("fixes", self.findings), ("from", self.discoveries)):
                if key in task and task[key] not in known:
                    self.errors.append(
                        f"{task_id}: `{key}` names {task[key]}, which the journal lacks"
                    )

    def known_scope(self, scope: str) -> bool:
        return (
            scope == "project"
            or scope in self.waves
            or scope in self.epic_parts
            or scope in self.tasks
            or scope in self.qa
        )

    def on_question(self, event: dict[str, Any]) -> str | None:
        if event["id"] in self.questions:
            return f"{event['id']} is used; take the next ID"
        if self.checking and not self.known_scope(event["scope"]):
            return f"unknown scope {event['scope']}; use project, a wave, an epic or a task"
        if self.checking:
            event.pop("wave", None)
            if self.active and self.in_scope(event["scope"], self.active):
                event["wave"] = self.active
        self.questions[event["id"]] = event
        return None

    def on_decision(self, event: dict[str, Any]) -> str | None:
        if event["id"] in self.decisions:
            return f"{event['id']} is used; take the next ID"
        if self.checking and "scope" in event and not self.known_scope(event["scope"]):
            return f"unknown scope {event['scope']}"
        event["_index"] = self.journal_index
        self.decisions[event["id"]] = event
        by_pm = event.get("by", "pm") == "pm"
        if event.get("scope") in self.epic_parts and by_pm:
            self.rejections[event["scope"]] = 0
        for item in event.get("resolves", []):
            if item in self.questions and not by_pm:
                return f"{event['id']}: only the PM answers {item}"
            if item in self.resolved:
                return f"{event['id']}: {item} is already answered"
            if item in self.questions or item in self.discoveries:
                self.resolved.add(item)
            elif item in self.stopped:
                del self.stopped[item]
            else:
                return f"{event['id']} resolves {item}, which is not an open question, discovery or stop"
        for item in event.get("waives", []):
            if event.get("by", "pm") != "pm":
                return f"{event['id']}: only the PM waives QA"
            if item not in self.qa and item not in self.findings:
                return f"{event['id']} waives unknown {item}"
            self.waived.add(item)
            if item in self.qa:
                self.rejections[self.epic_of[item]] = 0
            # A waived QA task is settled: nobody holds it and it waits for nothing
            self.holder.pop(item, None)
            self.stopped.pop(item, None)
        return None

    def on_activate(self, event: dict[str, Any]) -> str | None:
        wave_id = event["wave"]
        if wave_id not in self.waves:
            return f"unknown wave {wave_id}"
        problem = self.activation_problem(wave_id)
        if problem:
            return problem
        self.active = wave_id
        self.activated[wave_id] = self.journal_index
        return None

    def activation_problem(self, wave_id: str) -> str | None:
        if wave_id in self.closed:
            return f"{wave_id} is implemented; it never starts again"
        if self.active is not None:
            return f"{self.active} is active; close it before activating {wave_id}"
        if not self.checking:
            return None  # the rest reads the plan, which may have changed since
        if self.waves[wave_id]["status"] != "ready":
            return f"{wave_id} is {self.waves[wave_id]['status']}; only a ready wave starts"
        for earlier in self.queue[: self.position(wave_id)]:
            if (
                earlier not in self.closed
                and self.waves[earlier]["status"] != "dropped"
            ):
                return f"{earlier} comes first in the queue; plan, run or drop it first"
        open_questions = [q["id"] for q in self.open_questions(wave_id)]
        if open_questions:
            return f"{wave_id} has open PM questions {', '.join(open_questions)}; answer them first"
        return None

    def on_close(self, event: dict[str, Any]) -> str | None:
        wave_id = event["wave"]
        if wave_id not in self.waves:
            return f"unknown wave {wave_id}"
        problem = self.closing_problem(event)
        if problem:
            return problem
        self.closed[wave_id] = event
        if self.active == wave_id:
            self.active = None
        return None

    def closing_problem(self, event: dict[str, Any]) -> str | None:
        wave_id = event["wave"]
        if wave_id != self.active:
            return f"{wave_id} is not the active wave"
        decision = self.decisions.get(event["decision"])
        if (
            decision is None
            or decision.get("by", "pm") != "pm"
            or decision["_index"] < self.activated.get(wave_id, 0)
            or decision.get("scope", wave_id) not in {wave_id, "project"}
        ):
            return (
                f"log the PM's review decision on {wave_id} after its activation, "
                f"then close with it; {event['decision']} is not one"
            )
        if not self.checking:
            return None  # the rest reads the plan, which may have changed since
        wave_work = self.wave_tasks(wave_id) + self.wave_qa(wave_id)
        wave_work += [self.demo_id(wave_id)]
        wave_work += [
            f for f, x in self.findings.items() if x["qa"] in self.wave_qa(wave_id)
        ]
        last = max((self.settled_at.get(item, -1) for item in wave_work), default=-1)
        if decision["_index"] < last:
            return (
                f"log the PM's review decision on {wave_id} after the demo, the last "
                f"verdict and the last fix, then close with it; {event['decision']} "
                "came before"
            )
        waiting = [q["id"] for q in self.open_questions(wave_id)]
        if waiting:
            return f"{wave_id} has open PM questions {', '.join(waiting)}; answer them first"
        wave = self.waves[wave_id]
        unfinished = [t for t in self.wave_tasks(wave_id) if not self.finished(t)]
        unfinished += [
            q
            for q in self.wave_qa(wave_id)
            if not self.finished(q)
            and q not in self.waived
            and q not in self.verdict_of
        ]
        if "demo" in wave and not self.finished(self.demo_id(wave_id)):
            unfinished.append(self.demo_id(wave_id))
        if unfinished:
            return f"{', '.join(unfinished)} of {wave_id} are open; finish, drop or carry them first"
        criteria = sorted(wave.get("exit_criteria", []))
        if sorted(entry["criterion"] for entry in event.get("exit", [])) != criteria:
            return "give one `exit` entry for each exit criterion, with its exact text"
        unplanned = self.unplanned_rejections()
        pending = {
            task["fixes"]
            for task_id, task in self.tasks.items()
            if "fixes" in task and self.live(task_id) and not self.finished(task_id)
        }
        merged = self.live_fixes() - pending
        open_ = [
            f
            for f in self.open_findings()
            if self.findings[f]["severity"] in OPEN_FINDING and f not in pending
        ]
        fixed = [f for f in open_ if f in merged]
        if fixed:
            return (
                f"{', '.join(fixed)} has a merged fix; QA closes it with `finding_closed` "
                "after its reproduction passes, or the PM waives it"
            )
        unplanned += open_
        if unplanned:
            return f"plan a re-QA or a fix for {', '.join(unplanned)}, or ask the PM to waive it"
        return None

    def unplanned_rejections(self) -> list[str]:
        """Rejected QA tasks of any wave with no live re-QA and no waiver."""
        replaced = self.live_replacements()
        return [
            q
            for q in self.qa
            if self.state.get(q) == "rejected"
            and q not in replaced
            and q not in self.waived
        ]

    def live(self, item_id: str) -> bool:
        """Whether an item can still happen: not dropped, not in a dropped wave."""
        wave_id = self.wave_of_item(item_id)
        return (
            self.state.get(item_id) != "dropped"
            and wave_id is not None
            and self.waves[wave_id]["status"] != "dropped"
        )

    def live_fixes(self) -> set[str]:
        """Findings with a fix task that can still happen or merged in an open wave."""
        return {
            task["fixes"]
            for task_id, task in self.tasks.items()
            if "fixes" in task
            and self.live(task_id)
            and self.wave_of[task_id] not in self.closed
        }

    def live_replacements(self) -> set[str]:
        return {
            qa["replaces"]
            for qa_id, qa in self.qa.items()
            if "replaces" in qa and self.live(qa_id)
        }

    @property
    def verdict_of(self) -> set[str]:
        return {
            qa_id
            for qa_id in self.qa
            if self.state.get(qa_id) in PASSING | {"rejected"}
        }

    def work_problem(self, item: str, *, gate: bool) -> str | None:
        """Why `item` cannot start (gate=True) or finish now, or None.

        Only a start passes the HITL gate: work already started may finish
        while a late PM question is open."""
        wave_id = self.wave_of_item(item)
        human = self.tasks.get(item, {}).get("executor") == "human"
        if wave_id is not None and self.waves[wave_id]["status"] == "dropped":
            return f"{wave_id} is dropped"
        if wave_id in self.closed:
            return f"{wave_id} is implemented"
        if wave_id != self.active and not human:
            return f"{wave_id} is not the active wave"
        if gate and not human and wave_id is not None:
            waiting = self.gate_items(wave_id)
            if waiting:
                return f"{wave_id} waits for {', '.join(waiting)}"
        return None

    def on_start(self, event: dict[str, Any]) -> str | None:
        item, by = event["task"], event["by"]
        if self.kind(item) == "unknown":
            return f"unknown {item}"
        problem = (
            self.idle_problem(item)
            or self.held_problem(item, by)
            or (self.start_problem(item, by) if self.checking else None)
        )
        if problem:
            return problem
        self.holder[item] = by
        self.state[item] = "started"
        if self.checking:
            event["wave"] = self.wave_of_item(item)
        human = self.tasks.get(item, {}).get("executor") == "human"
        started_in = event.get("wave") or (None if human else self.active)
        if started_in:
            self.started_in[item] = started_in
        return None

    def idle_problem(self, item: str) -> str | None:
        """Agent work happens only in an active wave."""
        if self.active is None and self.tasks.get(item, {}).get("executor") != "human":
            return f"{item}: no wave is active"
        return None

    def held_problem(self, item: str, by: str) -> str | None:
        """Why `by` cannot start `item`, from the journal alone."""
        if item in self.holder and self.holder[item] != by:
            return f"{self.holder[item]} holds {item}; one executor at a time"
        if self.finished(item) or item in self.verdict_of or item in self.waived:
            return f"{item} is finished or waived"
        if item in self.stopped:
            return f"{item} is stopped; resume it first"
        return None

    def start_problem(self, item: str, by: str) -> str | None:
        problem = self.work_problem(item, gate=True)
        if problem:
            return problem
        waiting = self.blockers(item)
        if item in self.qa:
            return self.qa_problem(item)
        stacked = [
            b
            for b in waiting
            if item in self.tasks
            and b["id"] in self.tasks
            and b["state"] == "started"
            and self.holder.get(b["id"]) == by
        ]
        if len(stacked) != len(waiting):
            names = ", ".join(b["id"] for b in waiting if b not in stacked)
            return f"{item} waits for {names}"
        return None

    def qa_problem(self, qa_id: str) -> str | None:
        """Why QA cannot test `qa_id` now: final QA can test a candidate."""
        need = {"started", "done"} if self.qa[qa_id].get("final", True) else {"done"}
        missing = [
            t
            for t in self.verified(qa_id)
            if self.state.get(t) not in need or t in self.stopped
        ]
        if missing:
            return f"{qa_id} cannot test {', '.join(missing)} yet"
        if not any(self.live(t) for t in self.verified(qa_id)):
            return f"{qa_id} has no task left to test; carry or drop it"
        return None

    def on_release(self, event: dict[str, Any]) -> str | None:
        item = event["task"]
        if self.kind(item) == "unknown":
            return f"unknown {item}"
        if item not in self.holder:
            return f"nobody holds {item}"
        self.holder.pop(item, None)
        self.started_in.pop(item, None)
        self.state[item] = "todo"
        return None

    def on_done(self, event: dict[str, Any]) -> str | None:
        item = event["task"]
        if self.kind(item) == "unknown":
            return f"unknown {item}"
        if self.finished(item):
            return f"{item} is already {self.state[item]}"
        if item in self.stopped:
            return f"{item} is stopped; resume it first"
        problem = self.idle_problem(item) or (
            self.done_problem(item) if self.checking else None
        )
        if problem:
            return problem
        self.state[item] = "done"
        if "pr" in event:
            self.merged_pr[item] = event["pr"]
        self.settled_at[item] = self.journal_index
        self.holder.pop(item, None)
        self.started_in.pop(item, None)
        self.stopped.pop(item, None)
        return None

    def done_problem(self, item: str) -> str | None:
        started = self.state.get(item) == "started"
        problem = self.work_problem(item, gate=not started)
        if problem:
            return problem
        waiting = self.blockers(item)
        if waiting:
            return f"{item} merges after {', '.join(b['id'] for b in waiting)}"
        return None

    def on_drop(self, event: dict[str, Any]) -> str | None:
        item = event["task"]
        if self.kind(item) == "unknown":
            return f"unknown {item}"
        if self.kind(item) not in {"task", "qa"}:
            return f"never drop the demo {item}; trim its `after` or give `none`"
        if event["decision"] not in self.decisions:
            return f"log {event['decision']} before dropping {item}"
        if self.finished(item) or item in self.verdict_of or item in self.waived:
            return f"{item} is finished or waived; a past result stays"
        by = self.decisions[event["decision"]].get("by", "pm")
        if item in self.qa and by != "pm":
            return f"only the PM drops or waives QA task {item}"
        if self.tasks.get(item, {}).get("executor") == "human" and by != "pm":
            return f"only the PM drops human task {item}"
        self.state[item] = "dropped"
        self.holder.pop(item, None)
        self.started_in.pop(item, None)
        self.stopped.pop(item, None)
        return None

    def on_stop(self, event: dict[str, Any]) -> str | None:
        item = event["task"]
        if self.kind(item) == "unknown":
            return f"unknown {item}"
        if self.finished(item) or item in self.verdict_of or item in self.waived:
            return f"{item} is finished or waived; stop only open work"
        self.stopped[item] = event["kind"]
        return None

    def on_resume(self, event: dict[str, Any]) -> str | None:
        if event["task"] not in self.stopped:
            return f"{event['task']} is not stopped"
        if "decision" in event and event["decision"] not in self.decisions:
            return f"log {event['decision']} before resuming"
        self.stopped.pop(event["task"], None)
        return None

    def on_discovery(self, event: dict[str, Any]) -> str | None:
        if event["id"] in self.discoveries:
            return f"{event['id']} is used; take the next ID"
        if self.kind(event["from"]) == "unknown":
            return f"unknown {event['from']}"
        self.discoveries[event["id"]] = event
        return None

    def on_verdict(self, event: dict[str, Any]) -> str | None:
        qa_id = event["qa"]
        if qa_id not in self.qa:
            return f"unknown {qa_id}"
        if self.finished(qa_id) or qa_id in self.waived:
            return f"{qa_id} is dropped or waived"
        if qa_id in self.verdict_of:
            return f"{qa_id} has its verdict; add a re-QA task for a new test"
        if qa_id in self.stopped:
            return f"{qa_id} is stopped; resume it first"
        if self.active is None:
            return f"{qa_id}: no wave is active"
        if self.checking:
            started = self.state.get(qa_id) == "started"
            problem = self.work_problem(qa_id, gate=not started) or self.qa_problem(
                qa_id
            )
            if problem:
                return problem
        if self.checking:
            event["covers"] = self.planned(qa_id)
        if "covers" in event:
            self.covers[qa_id] = event["covers"]
        self.state[qa_id] = event["verdict"]
        self.settled_at[qa_id] = self.journal_index
        self.holder.pop(qa_id, None)
        self.started_in.pop(qa_id, None)
        epic_id = self.epic_of[qa_id]
        streak = self.rejections.get(epic_id, 0)
        self.rejections[epic_id] = streak + 1 if event["verdict"] == "rejected" else 0
        return None

    def on_qa_attempt(self, event: dict[str, Any]) -> str | None:
        qa_id = event["qa"]
        if qa_id not in self.qa:
            return f"unknown {qa_id}"
        if not self.qa[qa_id].get("final", True):
            return (
                f"{qa_id} is not final QA; log a verdict and add a re-QA task instead"
            )
        if self.finished(qa_id) or qa_id in self.waived:
            return f"{qa_id} is dropped or waived"
        if qa_id in self.verdict_of:
            return f"{qa_id} already has its final verdict"
        if qa_id in self.stopped:
            return f"{qa_id} is stopped; resume it first"
        if self.active is None:
            return f"{qa_id}: no wave is active"
        if self.checking:
            started = self.state.get(qa_id) == "started"
            problem = self.work_problem(qa_id, gate=not started) or self.qa_problem(
                qa_id
            )
            if problem:
                return problem
        self.qa_attempts.setdefault(qa_id, []).append(event)
        epic_id = self.epic_of[qa_id]
        if event["verdict"] == "rejected":
            self.rejections[epic_id] = self.rejections.get(epic_id, 0) + 1
        else:
            self.rejections[epic_id] = 0
        return None

    def on_finding(self, event: dict[str, Any]) -> str | None:
        if event["id"] in self.findings:
            return f"{event['id']} is used; take the next ID"
        if event["qa"] not in self.qa:
            return f"unknown {event['qa']}"
        self.findings[event["id"]] = event
        return None

    def on_finding_closed(self, event: dict[str, Any]) -> str | None:
        if event["finding"] not in self.findings:
            return f"unknown {event['finding']}"
        self.closed_findings.add(event["finding"])
        self.settled_at[event["finding"]] = self.journal_index
        return None

    def on_carry(self, event: dict[str, Any]) -> str | None:
        item = event["task"]
        if self.kind(item) not in {"task", "qa"}:
            return f"carry a task or a QA task, not {item}; never carry the demo"
        if event["to"] not in self.waves:
            return f"unknown wave {event['to']}"
        if self.finished(item) or item in self.verdict_of or item in self.waived:
            return f"{item} is finished or waived; carry only open work"
        if self.active is None and item not in self.carried:
            return "carry open work out of the active wave, at its review"
        if event["to"] in self.closed:
            return f"{event['to']} is implemented; carry to a later wave"
        if self.checking:
            if self.waves[event["to"]]["status"] == "dropped":
                return f"{event['to']} is dropped; carry to a live wave"
            if self.active and self.position(event["to"]) <= self.position(self.active):
                return f"carry {item} to a wave after {self.active}"
        self.carried[item] = event["to"]
        # The executor lets go; the item starts again in its new wave
        self.holder.pop(item, None)
        self.stopped.pop(item, None)
        self.started_in.pop(item, None)
        self.state[item] = "todo"
        return None

    # ---- derived state ---------------------------------------------------

    def task_state(self, item_id: str) -> str:
        if item_id in self.stopped:
            return f"stopped ({self.stopped[item_id]})"
        if item_id in self.waived:
            return "waived"
        return self.state.get(item_id, "todo")

    def finished(self, item_id: str) -> bool:
        return self.state.get(item_id) in {"done", "dropped"}

    def qa_passed(self, qa_id: str) -> bool:
        current = self.current_qa(qa_id)
        return current in self.waived or self.state.get(current) in PASSING

    def open_findings(self, qa_ids: list[str] | None = None) -> list[str]:
        return [
            finding_id
            for finding_id, finding in self.findings.items()
            if finding_id not in self.closed_findings
            and finding_id not in self.waived
            and (qa_ids is None or finding["qa"] in qa_ids)
        ]

    def wave_status(self, wave_id: str) -> str:
        if wave_id in self.closed:
            return "implemented"
        if wave_id == self.active:
            return "active"
        return self.waves[wave_id]["status"]

    def in_scope(self, scope: str, wave_id: str) -> bool:
        if scope in {"project", wave_id}:
            return True
        epic_ids = {epic["id"] for epic in self.waves[wave_id].get("epics", [])}
        return scope in epic_ids or self.wave_of.get(scope) == wave_id

    def open_questions(self, wave_id: str | None = None) -> list[dict[str, Any]]:
        return [
            question
            for question_id, question in self.questions.items()
            if question_id not in self.resolved
            and (wave_id is None or self.in_scope(question["scope"], wave_id))
        ]

    def late_questions(self, wave_id: str) -> list[str]:
        return [
            question_id
            for question_id, question in self.questions.items()
            if question.get("wave") == wave_id
        ]

    def open_human(self, wave_id: str) -> list[str]:
        return [
            task_id
            for task_id in self.wave_tasks(wave_id)
            if self.tasks[task_id].get("executor") == "human"
            and not self.finished(task_id)
        ]

    def gate_items(self, wave_id: str) -> list[str]:
        return [q["id"] for q in self.open_questions(wave_id)] + self.open_human(
            wave_id
        )

    def needs_qa(self, tasks: list[str]) -> list[str]:
        """The agent tasks that a final QA task has to test."""
        return [
            t
            for t in tasks
            if self.tasks[t].get("executor") != "human"
            and self.state.get(t) != "dropped"
        ]

    def epic_done(self, epic_id: str, until: str | None = None) -> bool:
        limit = len(self.queue) if until is None else self.position(until)
        tasks = self.epic_tasks(epic_id, until=until)
        final = self.final_qa(epic_id, until=until)
        qa_ids = [
            qa["id"]
            for wave_id, epic in self.epic_parts[epic_id]
            if self.position(wave_id) <= limit
            for qa in epic.get("qa", [])
        ]
        blocking = [
            f
            for f in self.open_findings(qa_ids)
            if self.findings[f]["severity"] in OPEN_FINDING
        ]
        required = self.needs_qa(tasks)
        if required:
            if final is None or not self.qa_passed(final):
                qa_ok = False
            else:
                current = self.current_qa(final)
                covered = set(self.verified(current))
                qa_pos = self.position(self.wave_of[current])
                qa_ok = all(
                    t in covered
                    or (
                        "fixes" in self.tasks[t]
                        and self.position(self.wave_of[t]) <= qa_pos
                    )
                    for t in required
                )
        else:
            qa_ok = True
        return all(self.finished(task) for task in tasks) and qa_ok and not blocking

    def gate(self, wave_id: str) -> dict[str, Any]:
        unresolved = [
            {"id": question["id"], "kind": "pm question", "text": question["text"]}
            for question in self.open_questions(wave_id)
        ] + [
            {"id": task_id, "kind": "human task", "text": self.tasks[task_id]["title"]}
            for task_id in self.open_human(wave_id)
        ]
        status = self.wave_status(wave_id)
        return {
            "agent_ready": status == "active" and not unresolved and not self.errors,
            "unresolved": unresolved,
        }

    def blockers(self, item_id: str) -> list[dict[str, str]]:
        found: list[dict[str, str]] = []
        for edge in self.edges():
            if edge["to"] != item_id:
                continue
            source = edge["from"]
            if source in self.qa:
                # A verdict on a candidate counts once the tested work is merged
                current = self.current_qa(source)
                satisfied = self.qa_passed(source) and all(
                    self.state.get(t) == "done" for t in self.verified(current)
                )
                source = current
            elif edge["why"] in DELIVERY or edge["why"].startswith("result of "):
                satisfied = self.finished(source)
            else:
                satisfied = self.state.get(source) == "done"
            if not satisfied:
                found.append(
                    {"id": source, "why": edge["why"], "state": self.task_state(source)}
                )
        return found

    def ready(self, by: str | None) -> dict[str, Any]:
        wave_id = self.active
        if wave_id is None:
            return {
                "wave": None,
                "ready": [],
                "note": "no wave is active; run `status`",
            }
        gate = self.gate(wave_id)
        result: dict[str, Any] = {"wave": wave_id, "agent_ready": gate["agent_ready"]}
        if not gate["agent_ready"]:
            result["unresolved"] = gate["unresolved"]
            result["ready"] = []
            return result
        ready: list[str] = []
        stackable: list[str] = []
        candidate: list[str] = []
        taken: dict[str, str] = {}
        blocked: dict[str, list[dict[str, str]]] = {}
        work = self.wave_tasks(wave_id) + self.wave_qa(wave_id)
        if "demo" in self.waves[wave_id]:
            work.append(self.demo_id(wave_id))
        for item in work:
            if (
                self.finished(item)
                or item in self.stopped
                or item in self.waived
                or item in self.verdict_of
            ):
                continue
            if item in self.holder:
                taken[item] = self.holder[item]
                continue
            if item in self.qa and not any(self.live(t) for t in self.verified(item)):
                left = {"id": item, "why": "no task left to test; carry or drop it"}
                blocked[item] = [{**left, "state": self.task_state(item)}]
                continue
            waiting = self.blockers(item)
            if not waiting:
                ready.append(item)
                continue
            started = all(
                b["id"] in self.tasks and b["state"] == "started" for b in waiting
            )
            if item in self.qa and self.qa[item].get("final", True) and started:
                candidate.append(item)
            elif (
                by is not None
                and item in self.tasks
                and started
                and all(self.holder.get(b["id"]) == by for b in waiting)
            ):
                stackable.append(item)
            else:
                blocked[item] = waiting
        epics = list(
            dict.fromkeys(epic["id"] for epic in self.waves[wave_id].get("epics", []))
        )
        result.update(
            {
                "ready": ready,
                "taken": taken,
                "blocked": blocked,
                "epics": {
                    epic_id: self.epic_closure(epic_id, wave_id) for epic_id in epics
                },
            }
        )
        if candidate:
            result["candidate"] = candidate
        if by is not None:
            result["stackable"] = stackable
        return result

    def next_ids(self) -> dict[str, str]:
        def following(prefix: str, used: list[str], width: int) -> str:
            numbers = [
                int(item[len(prefix) :])
                for item in used
                if item[len(prefix) :].isdigit()
            ]
            return f"{prefix}{max(numbers, default=0) + 1:0{width}d}"

        # An epic ID that the journal names stays taken after the plan drops it
        named = list(self.epic_parts)
        for event in self.events:
            for key in ("scope", "task", "qa", "from"):
                named.append(str(event.get(key, "")))
            named += [str(item) for item in event.get("resolves", [])]
        epics = [m.group(0) for m in map(EPIC_ID.match, named) if m]
        return {
            "epic": following("E", epics, 2),
            "question": following("Q", list(self.questions), 3),
            "decision": following("D", list(self.decisions), 3),
            "discovery": following("X", list(self.discoveries), 3),
            "finding": following("F", list(self.findings), 3),
        }

    def stuck_epics(self, wave_id: str) -> list[str]:
        epics = {epic["id"] for epic in self.waves[wave_id].get("epics", [])}
        return sorted(e for e in epics if self.rejections.get(e, 0) >= 2)

    def due(self) -> tuple[str, str]:
        """What the Coordinator does next, and why."""
        open_waves = [
            w
            for w in self.queue
            if w not in self.closed and self.waves[w]["status"] != "dropped"
        ]
        if self.active is None:
            if not open_waves:
                left = [q for q in self.questions if q not in self.resolved]
                left += [d for d in self.discoveries if d not in self.resolved]
                left += self.unplanned_rejections()
                left += [
                    f
                    for f in self.open_findings()
                    if self.findings[f]["severity"] in OPEN_FINDING
                ]
                if left:
                    return "pm", (
                        f"{', '.join(left)} stays open; ask the PM to answer or waive "
                        "it, or plan a wave for it"
                    )
                return "done", "every wave is implemented or dropped"
            first = open_waves[0]
            if self.waves[first]["status"] == "ready":
                waiting = [q["id"] for q in self.open_questions(first)]
                if waiting:
                    return (
                        "pm",
                        f"{first} waits for {', '.join(waiting)} before it starts",
                    )
                return (
                    "activate",
                    f"{first} is ready and first in the queue; ask the PM to start it",
                )
            return "plan", f"{first} is the first open wave; plan it with the PM"
        wave_id = self.active
        stuck = self.stuck_epics(wave_id)
        if stuck:
            reason = (
                f"{', '.join(stuck)} got two rejected verdicts in a row; ask the PM and log "
                "a decision with that epic as scope"
            )
            return "pm", reason
        triage = [d for d in self.discoveries if d not in self.resolved]
        triage += [
            s for s, kind in self.stopped.items() if kind == "replan" and self.live(s)
        ]
        fixes = self.live_fixes()
        triage += [
            f
            for f in self.open_findings()
            if f not in fixes and self.findings[f]["severity"] in OPEN_FINDING
        ]
        triage += self.unplanned_rejections()
        if triage:
            return "triage", f"settle {', '.join(sorted(triage))}"
        gate = self.gate(wave_id)
        if not gate["agent_ready"]:
            return "pm", "the wave waits for " + ", ".join(
                u["id"] for u in gate["unresolved"]
            )
        progress = self.ready(None)
        moving = progress["ready"] or progress["taken"] or progress.get("candidate")
        if not moving:
            blocked = [
                item
                for item, kind in self.stopped.items()
                if kind == "impediment" and self.wave_of_item(item) == wave_id
            ]
            if blocked:
                return "pm", (
                    f"{', '.join(sorted(blocked))} stopped on an impediment; "
                    "remove it, then log `resume`"
                )
            return "review", f"nothing in {wave_id} can move; review the wave"
        return "execute", f"{len(progress['ready'])} items of {wave_id} are ready"

    def status(self) -> dict[str, Any]:
        waves: list[dict[str, Any]] = []
        planned_fixes = {
            task["fixes"]
            for task_id, task in self.tasks.items()
            if "fixes" in task and self.live(task_id)
        }
        for wave_id in self.queue:
            wave = self.waves[wave_id]
            epics = list(dict.fromkeys(epic["id"] for epic in wave.get("epics", [])))
            tasks = self.live_wave_tasks(wave_id)
            row: dict[str, Any] = {
                "id": wave_id,
                "title": wave["title"],
                "status": self.wave_status(wave_id),
                "epics": len(epics),
                "epics_done": sum(
                    1 for epic in epics if self.epic_done(epic, until=wave_id)
                ),
                "tasks": len(tasks),
                "tasks_finished": sum(
                    1 for task in tasks if self.state.get(task) == "done"
                ),
            }
            if row["status"] in {"ready", "active"}:
                row.update(self.gate(wave_id))
            late = self.late_questions(wave_id)
            if late:
                row["late_questions"] = late
            waves.append(row)
        action, reason = self.due()
        return {
            "project": self.project["id"],
            "active": self.active,
            "next": action,
            "reason": reason,
            "waves": waves,
            "pm": {
                "questions": [
                    {"id": q["id"], "scope": q["scope"], "text": q["text"]}
                    for q in self.open_questions()
                ],
                "stopped": dict(self.stopped),
                "discoveries": [d for d in self.discoveries if d not in self.resolved],
                "findings": [
                    f
                    for f in self.open_findings()
                    if not (
                        self.findings[f]["severity"] == "nit" and f in planned_fixes
                    )
                ],
            },
            "next_ids": self.next_ids(),
        }

    def card(self, item_id: str) -> dict[str, Any]:
        """Everything an executor needs, besides the agent file."""
        checks = self.project["checks"]
        if item_id.endswith("-DEMO"):
            wave_id = item_id[:-5]
            if wave_id not in self.waves or "demo" not in self.waves[wave_id]:
                raise UsageError(f"{wave_id} has no demo")
            return {
                "id": item_id,
                "kind": "demo",
                "wave": {"id": wave_id, "goal": self.waves[wave_id]["goal"]},
                "demo": self.waves[wave_id]["demo"],
                "procedure": str(SCHEMAS / "demo-task.md"),
                "verify": checks["fast"],
                "state": self.task_state(item_id),
                "blocked_by": self.blockers(item_id),
            }
        if item_id not in self.tasks and item_id not in self.qa:
            raise UsageError(f"unknown ID {item_id}; run `status` for the plan")
        epic = next(
            part
            for wave_id, part in self.epic_parts[self.epic_of[item_id]]
            if wave_id == self.wave_of[item_id]
        )
        epic = {**self.epics[self.epic_of[item_id]], **epic}
        item_wave = self.wave_of[item_id]
        context: dict[str, Any] = {
            "id": epic["id"],
            "wave_goal": self.waves[item_wave]["goal"],
            "outcome": epic.get("outcome"),
            "full_check": epic.get("full_check", checks["full"]),
        }
        if "problem" in epic:
            context["problem"] = epic["problem"]
        if epic.get("traces"):
            context["traces"] = epic["traces"]
        if item_id in self.qa:
            qa = self.qa[item_id]
            verified = self.verified(item_id)
            needs = {
                json.dumps(need, sort_keys=True): need
                for task_id in verified
                for need in self.tasks[task_id].get("needs", [])
            }
            verifies_items: list[dict[str, Any]] = []
            for task_id in verified:
                t = self.tasks[task_id]
                entry: dict[str, Any] = {
                    "id": task_id,
                    "title": t["title"],
                    "acceptance": t.get("acceptance", []),
                    "verify": t.get("verify", checks["fast"]),
                }
                if "after" in t:
                    entry["after"] = t["after"]
                if "traps" in t:
                    entry["traps"] = t["traps"]
                if t.get("out_of_scope"):
                    entry["out_of_scope"] = t["out_of_scope"]
                verifies_items.append(entry)
            qa_card: dict[str, Any] = {
                "id": item_id,
                "kind": "qa",
                "epic": context,
                "final": qa.get("final", True),
                "context": qa.get("context"),
                "scenarios": qa.get("scenarios", []),
                "verifies": verifies_items,
                "needs": list(needs.values()),
                "qa_machine": self.project["qa_machine"],
                **({"qa_target": qa["qa_target"]} if "qa_target" in qa else {}),
                "procedure": str(SCHEMAS / "qa-task.md"),
                "state": self.task_state(item_id),
            }
            decisions = self.resolve_decisions(
                epic, qa, *(self.tasks[t] for t in verified)
            )
            if decisions:
                qa_card["decisions"] = decisions
            if self.qa_attempts.get(item_id):
                qa_card["qa_attempts"] = [
                    {k: v for k, v in attempt.items() if not k.startswith("_")}
                    for attempt in self.qa_attempts[item_id]
                ]
            return qa_card
        task = dict(self.tasks[item_id])
        task.setdefault("kind", "feature")
        task.setdefault("executor", "agent")
        task["verify"] = task.get("verify", checks["fast"])
        task_card: dict[str, Any] = {
            **task,
            "epic": {**context, **self.epic_closure(epic["id"], item_wave)},
            "state": self.task_state(item_id),
            "blocked_by": self.blockers(item_id),
        }
        decisions = self.resolve_decisions(epic, task)
        if decisions:
            task_card["decisions"] = decisions
        return task_card

    def resolve_decisions(self, *sources: Mapping[str, Any]) -> list[dict[str, Any]]:
        """Decisions named by `Dnnn` in `sources`, from the journal or archive."""
        fields = (
            "traces",
            "problem",
            "outcome",
            "context",
            "today",
            "after",
            "acceptance",
            "traps",
            "out_of_scope",
        )
        found: list[str] = []
        for source in sources:
            for key in fields:
                value = source.get(key)
                texts = (
                    [value]
                    if isinstance(value, str)
                    else [x for x in value if isinstance(x, str)]
                    if isinstance(value, list)
                    else []
                )
                for text in texts:
                    for match in re.findall(r"\bD[0-9]{3,}\b", text):
                        if match not in found:
                            found.append(match)
            for scenario in source.get("scenarios", []) or []:
                if not isinstance(scenario, Mapping):
                    continue
                for val in scenario.values():
                    texts = (
                        [val]
                        if isinstance(val, str)
                        else [x for x in val if isinstance(x, str)]
                        if isinstance(val, list)
                        else []
                    )
                    for text in texts:
                        for match in re.findall(r"\bD[0-9]{3,}\b", text):
                            if match not in found:
                                found.append(match)
        archive = self.root / "archive" / "decisions.md"
        archive_text = archive.read_text(encoding="utf-8") if archive.is_file() else ""
        resolved: list[dict[str, Any]] = []
        for decision_id in found:
            if decision_id in self.decisions:
                decision = self.decisions[decision_id]
                resolved.append(
                    {
                        "id": decision_id,
                        "text": decision["text"],
                        "why": decision["why"],
                    }
                )
            elif archive_text and re.search(
                rf"\b{re.escape(decision_id)}\b", archive_text
            ):
                resolved.append(
                    {
                        "id": decision_id,
                        "archived": "archive/decisions.md",
                    }
                )
        return resolved

    def batches(self, wave_id: str) -> list[list[str]]:
        nodes = [
            node
            for node in self.wave_tasks(wave_id) + self.wave_qa(wave_id)
            if self.state.get(node) != "dropped"
        ]
        if "demo" in self.waves[wave_id]:
            nodes.append(self.demo_id(wave_id))
        inside = set(nodes)
        before: dict[str, set[str]] = {node: set() for node in nodes}
        for edge in self.edges():
            if edge["to"] in inside and edge["from"] in inside:
                before[edge["to"]].add(edge["from"])
        depth: dict[str, int] = {}

        def level(node: str) -> int:
            if node not in depth:
                depth[node] = 1 + max(
                    (level(prev) for prev in before[node]), default=-1
                )
            return depth[node]

        layers: dict[int, list[str]] = {}
        for node in nodes:
            layers.setdefault(level(node), []).append(node)
        return [layers[key] for key in sorted(layers)]


def task_budget_text(task: Mapping[str, Any]) -> list[str]:
    parts = [
        task.get("title", ""),
        task.get("today", ""),
        task.get("after", ""),
    ]
    parts += task.get("acceptance", [])
    return [part for part in parts if part]


def task_text(task: Mapping[str, Any]) -> list[str]:
    parts = [
        task.get("title", ""),
        task.get("today", ""),
        task.get("after", ""),
        task.get("traps", ""),
    ]
    parts += task.get("acceptance", []) + task.get("out_of_scope", [])
    parts += task.get("traces", [])
    parts += [wait["note"] for wait in task.get("waits_for", []) if "note" in wait]
    parts += [task.get("verify", "")]
    parts += [f"{need['what']} {need['check']}" for need in task.get("needs", [])]
    return [part for part in parts if part]


# ---- views ---------------------------------------------------------------


def slug(path: Path) -> str:
    return path.stem


def render_views(plan: Plan) -> dict[str, str]:
    """The content of each generated file under plan/views/, by relative path."""
    files: dict[str, str] = {}
    status = plan.status()
    files["README.md"] = render_overview(plan, status)
    files["decisions.md"] = render_decisions(plan)
    for wave_id in plan.queue:
        name = slug(plan.files[wave_id])
        files[f"{name}.md"] = render_wave(plan, wave_id)
        if plan.waves[wave_id].get("epics"):
            nodes, edges = wave_graph(plan, wave_id)
            graph = {
                "schema": "rwp/graph@6.1",
                "wave": wave_id,
                "nodes": nodes,
                "edges": edges,
                "batches": plan.batches(wave_id),
            }
            files[f"{name}.graph.json"] = (
                json.dumps(graph, indent=2, ensure_ascii=False) + "\n"
            )
    return files


def wave_graph(
    plan: Plan, wave_id: str
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """The nodes of a wave, then the earlier nodes it waits for, and the edges into the wave."""
    edges = [e for e in plan.edges() if plan.wave_of_item(e["to"]) == wave_id]
    inside = [node for batch in plan.batches(wave_id) for node in batch]
    outside = list(dict.fromkeys(e["from"] for e in edges if e["from"] not in inside))
    nodes = [
        {
            "id": node,
            "kind": plan.kind(node),
            "wave": plan.wave_of_item(node) or "",
            "title": node_title(plan, node),
        }
        for node in inside + outside
    ]
    return nodes, edges


def node_title(plan: Plan, node: str) -> str:
    if node in plan.tasks:
        return plan.tasks[node]["title"]
    if node in plan.qa:
        return (
            f"QA: {plan.epics[plan.epic_of[node]].get('outcome', plan.epic_of[node])}"
        )
    return "Demo"


GENERATED = "<!-- Generated by plan_graph.py render. Edit the JSON files, not this view. -->\n\n"


def render_overview(plan: Plan, status: Mapping[str, Any]) -> str:
    project = plan.project
    lines = [
        GENERATED + f"# {project['id']}: {project['title']}",
        "",
        project["objective"],
        "",
    ]
    lines += ["## Success criteria", ""]
    lines += [f"- **{sc['id']}** {sc['text']}" for sc in project["success_criteria"]]
    lines += [
        "",
        "## Waves",
        "",
        "| Wave | Title | Status | Epics done | Tasks finished |",
        "|---|---|---|---|---|",
    ]
    for row in status["waves"]:
        name = slug(plan.files[row["id"]])
        lines.append(
            f"| [{row['id']}]({name}.md) | {row['title']} | {row['status']} | "
            f"{row['epics_done']}/{row['epics']} | {row['tasks_finished']}/{row['tasks']} |"
        )
    lines += ["", "## Waits for the PM", ""]
    waiting = [
        f"- {q['id']} ({q['scope']}): {q['text']}" for q in status["pm"]["questions"]
    ]
    for row in status["waves"]:
        waiting += [
            f"- {u['id']} ({row['id']}): {u['text']}"
            for u in row.get("unresolved", [])
            if u["kind"] == "human task"
        ]
    lines += waiting or ["Nothing."]
    lines += ["", f"Next: **{status['next']}**, {status['reason']}.", ""]
    return "\n".join(lines)


def render_decisions(plan: Plan) -> str:
    lines = [GENERATED + "# Decisions", ""]
    for decision in plan.decisions.values():
        lines += [
            f"## {decision['id']}: {decision['text']}",
            "",
            f"- Date: {decision['at'][:10]}",
            f"- By: {decision.get('by', 'pm')}",
            f"- Why: {decision['why']}",
        ]
        for question_id in decision.get("resolves", []):
            if question_id in plan.questions:
                lines.append(
                    f"- Answers {question_id}: {plan.questions[question_id]['text']}"
                )
        if decision.get("waives"):
            lines.append(f"- Waives: {', '.join(decision['waives'])}")
        lines.append("")
    return "\n".join(lines)


def render_wave(plan: Plan, wave_id: str) -> str:
    wave = plan.waves[wave_id]
    lines = [
        GENERATED + f"# {wave_id}: {wave['title']}",
        "",
        f"Status: {plan.wave_status(wave_id)}",
        "",
        f"**Goal.** {wave['goal']}",
        "",
    ]
    if wave.get("exit_criteria"):
        lines += (
            ["## Exit criteria", ""]
            + [f"- {item}" for item in wave["exit_criteria"]]
            + [""]
        )
    if wave.get("scope"):
        lines += ["## Known scope", ""] + [f"- {item}" for item in wave["scope"]] + [""]
    for epic in wave.get("epics", []):
        head = plan.epics[epic["id"]]
        lines += [f"## {epic['id']}: {head.get('outcome', '')}", ""]
        if "continued_from" in epic:
            lines += [f"Continued from {epic['continued_from']}.", ""]
        for label, key in (("Problem (CMO)", "problem"), ("Outcome (FMO)", "outcome")):
            if key in epic:
                lines.append(f"- {label}: {epic[key]}")
        if epic.get("traces"):
            lines.append(f"- Traces: {', '.join(epic['traces'])}")
        lines.append("")
        for task in epic.get("tasks", []):
            lines += [
                f"### {task['id']}: {task['title']}",
                "",
                f"- State: {plan.task_state(task['id'])} · Kind: {task.get('kind', 'feature')} · Executor: {task.get('executor', 'agent')}",
            ]
            for label, key in (
                ("Today", "today"),
                ("After", "after"),
                ("Traps", "traps"),
            ):
                if key in task:
                    lines.append(f"- {label}: {task[key]}")
            for label, key in (
                ("Acceptance", "acceptance"),
                ("Out of scope", "out_of_scope"),
            ):
                if task.get(key):
                    lines.append(f"- {label}:")
                    lines += [f"  - {item}" for item in task[key]]
            lines.append("")
        for qa in epic.get("qa", []):
            final = "final" if qa.get("final", True) else "intermediate"
            lines += [
                f"### {qa['id']}: QA ({final})",
                "",
                f"- State: {plan.task_state(qa['id'])}",
            ]
            attempts = plan.qa_attempts.get(qa["id"], [])
            if attempts:
                summary = ", ".join(f"{a['verdict']}@{a['revision']}" for a in attempts)
                lines.append(f"- QA attempts: {len(attempts)} ({summary})")
            lines += [
                f"- {s['steps']} → {s['expect']}" for s in qa.get("scenarios", [])
            ]
            lines.append("")
    if "demo" in wave:
        demo = wave["demo"]
        lines += [f"## {plan.demo_id(wave_id)}: Demo", ""]
        lines += [f"- {item}" for item in demo.get("after", [])] or [
            f"No demo: {demo['none']}"
        ]
        lines.append("")
    if wave.get("epics"):
        nodes, edges = wave_graph(plan, wave_id)
        lines += ["## Graph", "", "```mermaid", "flowchart LR"]
        for node in nodes:
            label = (
                node["id"]
                if node["wave"] == wave_id
                else f"{node['id']} ({node['wave']})"
            )
            lines.append(f'  {node["id"].replace("-", "_")}["{label}"]')
        for edge in edges:
            lines.append(
                f"  {edge['from'].replace('-', '_')} --> {edge['to'].replace('-', '_')}"
            )
        lines += ["```", ""]
    for label, key in (
        ("Changes since the plan was ready", "changes"),
        ("Learnings", "learnings"),
    ):
        if wave.get(key):
            lines += [f"## {label}", ""]
            lines += [
                f"- {item['text']} ({item['decision']})"
                if isinstance(item, dict)
                else f"- {item}"
                for item in wave[key]
            ]
            lines.append("")
    return "\n".join(lines)


# ---- commands ------------------------------------------------------------


def loaded(args: argparse.Namespace) -> Plan:
    plan = Plan(Path(args.plan).expanduser())
    if plan.errors:
        raise ScriptError(*plan.errors)
    for line in plan.overlaps:
        LOGGER.info(line)
    return plan


def command_check(args: argparse.Namespace) -> Mapping[str, Any]:
    plan = loaded(args)
    return {"waves": len(plan.waves), "events": len(plan.events)}


def command_status(args: argparse.Namespace) -> Mapping[str, Any]:
    return loaded(args).status()


def command_ready(args: argparse.Namespace) -> Mapping[str, Any]:
    return loaded(args).ready(args.by)


def command_show(args: argparse.Namespace) -> Mapping[str, Any]:
    return loaded(args).card(args.id)


def command_log(args: argparse.Namespace) -> Mapping[str, Any]:
    text = args.event
    if text == "-":
        try:
            text = sys.stdin.buffer.read().decode("utf-8")
        except UnicodeDecodeError as error:
            raise UsageError(f"the event is not UTF-8: {error}") from None
    try:
        event = loads(text)
    except RepeatedKey as error:
        raise UsageError(f"the event repeats the key `{error}`; keep one") from None
    except json.JSONDecodeError as error:
        raise UsageError(f"the event is not JSON: {error}") from None
    if not isinstance(event, dict):
        raise UsageError("the event is one JSON object")
    try:
        json.dumps(event, ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:
        raise UsageError("the event holds text that is not UTF-8") from None
    # The plan can be invalid until this event lands, such as a task moved for a carry
    plan = Plan(Path(args.plan).expanduser())
    now = datetime.now(timezone.utc).replace(microsecond=0)
    event.setdefault("at", now.isoformat())
    moment = instant(event["at"]) if isinstance(event["at"], str) else None
    if moment is not None and (moment - now).total_seconds() > 300:
        raise UsageError(f"`at` {event['at']} is in the future; omit it to log now")
    kind = event.get("type")
    if isinstance(kind, str) and kind in ID_PATTERNS and "id" not in event:
        if not plan.replayed:
            raise ScriptError(*plan.errors)
        event["id"] = plan.next_ids()[kind]
    after = Plan(plan.root, extra=[event])
    if after.errors:
        raise ScriptError(*after.errors)
    event = {k: v for k, v in after.events[-1].items() if not k.startswith("_")}
    changes: list[list[str]] = [["append", "events.jsonl", event["type"]]]
    changes += write_views(after, dry_run=True)
    if not args.dry_run:
        journal = plan.root / "events.jsonl"
        line = json.dumps(event, ensure_ascii=False, separators=(",", ":"))
        separator = ""
        if journal.exists() and journal.stat().st_size:
            with journal.open("rb") as existing:
                existing.seek(-1, 2)
                separator = "" if existing.read(1) == b"\n" else "\n"
        with journal.open("a", encoding="utf-8") as output:
            output.write(separator + line + "\n")
        try:
            write_views(Plan(plan.root), dry_run=False)
        except ViewError as error:
            raise ScriptError(
                f"the event is in the journal, but a view failed: {error}; "
                "do not log the event again",
                report={"changes": changes[:1] + error.done, "event": event},
            ) from None
    result: dict[str, Any] = {"event": event, "changes": changes}
    if event["type"] == "close":
        result["note"] = (
            "Review project.json limits against wave learnings and QA rejections, "
            "and either adjust limits or note why current limits hold."
        )
    return result


class ViewError(ScriptError):
    """A view write failed; `done` lists the writes and deletions before it."""

    def __init__(self, error: OSError, done: list[list[str]]) -> None:
        name = Path(error.filename).name if error.filename else "views/"
        super().__init__(
            f"{name}: {error.strerror}; fix it, then run `plan_graph.py render`",
            report={"changes": done},
        )
        self.done = done


VIEW_NAME = re.compile(r"(?:README|decisions)\.md|W\d{2}[A-Z]?-.+\.(?:md|graph\.json)")


def generated(path: Path) -> bool:
    """Whether `render` wrote this file: its marker or its graph schema."""
    try:
        text = path.read_bytes().decode("utf-8")
        if path.name.endswith(".graph.json"):
            data = json.loads(text)
            return isinstance(data, dict) and data.get("schema") in (
                "rwp/graph@6",
                "rwp/graph@6.1",
            )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return text.startswith(GENERATED)


def write_views(plan: Plan, dry_run: bool) -> list[list[str]]:
    folder = plan.root / "views"
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise ScriptError(
            "views/ must be a plain folder inside the plan; replace the link or file with one"
        )
    wanted = render_views(plan)
    changes: list[list[str]] = []
    for name in wanted:
        path = folder / name
        if path.is_symlink():
            raise ScriptError(f"views/{name} is a link; remove it, then run `render`")
        if path.exists() and not generated(path):
            raise ScriptError(
                f"views/{name} was not written by render; move it out of views/, "
                "then run `render`"
            )
    for name, content in wanted.items():
        path = folder / name
        try:
            current = path.read_bytes().decode("utf-8") if path.exists() else None
        except (OSError, UnicodeDecodeError):
            current = None
        if current != content:
            changes.append(["write", f"views/{name}"])
    if folder.is_dir():
        for path in sorted(folder.iterdir()):
            # Only a view this script made goes stale; other files stay
            if (
                path.name not in wanted
                and path.is_file()
                and not path.is_symlink()
                and VIEW_NAME.fullmatch(path.name)
                and generated(path)
            ):
                changes.append(["delete", f"views/{path.name}"])
    if dry_run:
        return changes
    done: list[list[str]] = []
    try:
        for action, name in changes:
            path = plan.root / name
            if action == "write":
                folder.mkdir(parents=True, exist_ok=True)
                path.write_bytes(wanted[path.name].encode("utf-8"))
            else:
                path.unlink()
            done.append([action, name])
    except OSError as error:
        raise ViewError(error, done) from None
    return changes


def command_render(args: argparse.Namespace) -> Mapping[str, Any]:
    plan = loaded(args)
    changes = write_views(plan, dry_run=args.dry_run or args.check)
    if args.check and changes:
        raise ScriptError(
            "views are out of date; run `plan_graph.py render`",
            report={"changes": changes},
        )
    return {"changes": changes} if changes else {}


def command_word(argv: list[str]) -> tuple[int, str] | None:
    """The position and text of the command in `argv`, skipping global options."""
    index = 0
    while index < len(argv):
        word = argv[index]
        if word == "--":
            return None
        if word == "--plan":
            index += 2
            continue
        if not word.startswith("-"):
            return index, word
        index += 1
    return None


def help_asked(argv: Sequence[str]) -> bool:
    """`-h` or `--help` before `--` wins over every other argument."""
    head = argv[: argv.index("--")] if "--" in argv else argv
    return any(
        arg == "--help" or (re.fullmatch(r"-[A-Za-z]+", arg) and "h" in arg)
        for arg in head
    )


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    found = command_word(argv)
    if found is not None:
        index, word = found
        topic = argv[index + 1] if index + 1 < len(argv) else None
        words = 1
        if (
            word == "help"
            and topic is not None
            and not topic.startswith("-")
            and topic not in COMMANDS
        ):
            word, words = topic, 2  # `help <typo>` gets the same answer as `<typo>`
        if word == "help":
            topics = [topic] if topic in COMMANDS else []
            argv = argv[:index] + topics + ["--help"]
        elif word not in COMMANDS and help_asked(argv):
            argv = argv[:index] + argv[index + words :]
        elif word not in COMMANDS:
            close = difflib.get_close_matches(word, COMMANDS, n=1)
            hint = f"; did you mean `{close[0]}`?" if close else ""
            return answer(
                USAGE,
                {
                    "errors": [f"unknown command `{word}`{hint}"],
                    "help": "plan_graph.py --help",
                },
            )
    parser = Parser(
        exit_codes=EXIT_CODES, description=__doc__, epilog=EPILOG, prog="plan_graph.py"
    )
    parser.add_argument(
        "--plan", default="plan", help="the plan folder (default: plan)"
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(
        name: str, handler: Callable[[argparse.Namespace], Mapping[str, Any]], text: str
    ) -> argparse.ArgumentParser:
        command = commands.add_parser(
            name, help=text, description=text, exit_codes=EXIT_CODES
        )
        command.add_argument(
            "--plan", default=argparse.SUPPRESS, help="the plan folder (default: plan)"
        )
        command.set_defaults(handler=handler)
        return command

    add(
        "check",
        command_check,
        "validate every plan file, the journal and the graph; write nothing; -v lists "
        "parallel tasks that touch the same files",
    )
    add(
        "status",
        command_status,
        "report the waves, the HITL gate, what waits for the PM and what is due",
    )
    ready = add(
        "ready", command_ready, "list what an executor can start now in the active wave"
    )
    ready.add_argument(
        "--by",
        help="the executor; adds `stackable`: tasks that wait only on tasks it holds open",
    )
    show = add(
        "show",
        command_show,
        "print the card of one task, QA task or demo for its executor",
    )
    show.add_argument("id", help="such as E04-T01, E04-QA1 or W02-DEMO")
    log_command = add(
        "log",
        command_log,
        "validate one event, add `at` and its ID, append it and refresh the views",
    )
    log_command.add_argument("event", help="one JSON object, or - for stdin")
    log_command.add_argument(
        "-n", "--dry-run", action="store_true", help="validate without writing"
    )
    render = add(
        "render",
        command_render,
        "write the graph and the Markdown views under plan/views/",
    )
    render.add_argument(
        "-n", "--dry-run", action="store_true", help="list the changes without writing"
    )
    render.add_argument(
        "--check", action="store_true", help="fail when a view is out of date"
    )

    def work(args: argparse.Namespace) -> Mapping[str, Any]:
        return args.handler(args)

    return run_script(parser, work, argv)


if __name__ == "__main__":
    raise SystemExit(main())
