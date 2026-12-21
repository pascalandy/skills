# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Write index.html, the gallery of one qa-loop round, from the qa.json of its run folder.

The gallery shows each scenario with its result and its evidence: images inline,
videos with controls, transcripts as links. It cites only files that exist in
the run folder.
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

import html
from pathlib import Path, PurePosixPath
from urllib.parse import quote

log = logging.getLogger("gallery")
EXIT_CODES = exit_codes(
    {0: "the gallery is written", 1: "qa.json or an evidence file is invalid"}
)
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
VIDEOS = {".mp4", ".webm", ".mov"}
EPILOG = """examples:
  gallery.py ~/qa-runs/app/2026-12-06-1a2b3c4-r1
  gallery.py --dry-run ~/qa-runs/app/2026-12-06-1a2b3c4-r1
  gallery.py --help"""


def text(value: Any) -> str:
    return html.escape("" if value is None else str(value))


def evidence_paths(
    run: Path, item: Mapping[str, Any], label: str, errors: list[str]
) -> list[str]:
    paths = item.get("evidence", [])
    if not isinstance(paths, list):
        errors.append(f"{label}: evidence must be a list of paths")
        return []
    kept: list[str] = []
    for each in paths:
        rel = PurePosixPath(str(each))
        if rel.is_absolute() or ".." in rel.parts:
            errors.append(
                f"{label}: evidence {each} must be a path inside the run folder"
            )
        elif not (run / rel).is_file():
            errors.append(f"{label}: evidence {each} is missing from {run}")
        else:
            kept.append(rel.as_posix())
    return kept


def show(path: str) -> str:
    suffix = PurePosixPath(path).suffix.lower()
    src = text(quote(path))
    name = text(path)
    if suffix in IMAGES:
        return f'<figure><a href="{src}"><img src="{src}" alt="{name}" loading="lazy"></a><figcaption>{name}</figcaption></figure>'
    if suffix in VIDEOS:
        return f'<figure><video src="{src}" controls preload="metadata"></video><figcaption>{name}</figcaption></figure>'
    return f'<p><a href="{src}">{name}</a></p>'


def load(run: Path) -> dict[str, Any]:
    source = run / "qa.json"
    try:
        record = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ScriptError(
            f"{source} is missing: write qa.json first, as qa-agent.md step 5 says"
        ) from None
    except (OSError, ValueError) as error:
        raise ScriptError(f"cannot read {source}: {error}") from None
    if not isinstance(record, dict):
        raise ScriptError(f"{source} must hold one JSON object")
    missing = [
        key
        for key in ("run", "commit", "machine", "verdict", "scenarios")
        if key not in record
    ]
    if missing:
        raise ScriptError(f"{source} lacks {', '.join(missing)}")
    if not isinstance(record["scenarios"], list) or not record["scenarios"]:
        raise ScriptError(f"{source}: scenarios must be a non-empty list")
    return record


def render(run: Path, record: Mapping[str, Any]) -> str:
    errors: list[str] = []
    sections: list[str] = []
    for kind, key in (("scenario", "scenarios"), ("finding", "findings")):
        items = record.get(key, [])
        if not isinstance(items, list):
            errors.append(f"qa.json: {key} must be a list")
            continue
        for item in items:
            if not isinstance(item, dict):
                errors.append(f"qa.json: each of {key} must be an object")
                continue
            label = f"{kind} {item.get('id', '?')}"
            files = evidence_paths(run, item, label, errors)
            if kind == "scenario":
                head = f"{text(item.get('id'))} · {text(item.get('surface'))} · <b>{text(item.get('result'))}</b>"
                body = f"<p>Expected: {text(item.get('expected'))}</p><p>Observed: {text(item.get('observed'))}</p>"
            else:
                head = f"{text(item.get('id'))} · {text(item.get('severity'))} · {text(item.get('scenario'))}"
                body = (
                    f"<p>{text(item.get('claim'))}</p><p>Steps: {text(item.get('steps'))}</p>"
                    f"<p>Expected: {text(item.get('expected'))}</p><p>Observed: {text(item.get('observed'))}</p>"
                )
            sections.append(
                f'<section class="{kind}"><h2>{head}</h2>{body}{"".join(show(f) for f in files)}</section>'
            )
    if errors:
        raise ScriptError(*errors)
    untested = record.get("untested") or []
    if isinstance(untested, str):
        untested = [untested]
    facts = " · ".join(
        f"{name}: {text(record.get(name))}"
        for name in ("commit", "machine", "target", "drivers", "model", "effort")
        if record.get(name)
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>QA {text(record["run"])}</title>
<style>
:root {{ color-scheme: light dark; --bg: #fff; --fg: #1d1d1f; --muted: #6e6e73; --line: #d2d2d7; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg: #111; --fg: #f5f5f7; --muted: #a1a1a6; --line: #333; }} }}
body {{ background: var(--bg); color: var(--fg); font: 16px/1.5 system-ui, sans-serif; margin: 0 auto; max-width: 1100px; padding: 16px; }}
section {{ border-top: 1px solid var(--line); padding: 8px 0 16px; }}
figure {{ margin: 12px 0; }} figcaption, .facts {{ color: var(--muted); font-size: 14px; }}
img, video {{ max-width: 100%; height: auto; border: 1px solid var(--line); }}
</style></head><body>
<h1>QA {text(record["run"])}: {text(record["verdict"])}</h1>
<p class="facts">{facts}</p>
{"".join(sections)}
<section><h2>Untested</h2><p>{text("; ".join(map(str, untested)) or "nothing")}</p></section>
</body></html>
"""


def write(args: argparse.Namespace) -> dict[str, Any]:
    run = args.run.expanduser().absolute()
    if not run.is_dir():
        raise ScriptError(
            f"{run} is not a run folder: pass the run folder of the brief"
        )
    page = render(run, load(run))
    target = run / "index.html"
    if not args.dry_run:
        target.write_text(page, encoding="utf-8")
    log.info("gallery: %s", target)
    return {"changes": [["write", str(target)]]}


def main(argv: Sequence[str] | None = None) -> int:
    parser = Parser(
        prog="gallery.py", description=__doc__, exit_codes=EXIT_CODES, epilog=EPILOG
    )
    parser.add_argument(
        "run", type=Path, metavar="RUN", help="the run folder that holds qa.json"
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="check qa.json and the evidence, write nothing",
    )
    return run_script(parser, write, argv)


if __name__ == "__main__":
    raise SystemExit(main())
