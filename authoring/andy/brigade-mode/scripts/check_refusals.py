#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown-it-py==4.3.0"]
# [tool.uv]
# exclude-newer = "1 week"
# ///
"""Run the refusal and success cases of the command blocks in a Markdown file.

A role writes a command block for Pascal to run, with its cases, then runs this
checker before it publishes the block, so a guard that refuses always says why.
`--help` gives the case format and the rule each case must pass.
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
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from markdown_it import MarkdownIt

PROG = "check_refusals.py"
KINDS = ("refusal", "success")
SHELLS = ("bash", "sh")
NAME = re.compile(r"[A-Za-z0-9_.-]+")
VARIABLE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
COMMENT = re.compile(r"<!--\s*(refusal|success|privileged):(.*?)-->")
# The start of a case comment, closed on its line or not, even with a line
# break after `<!--`, so one that runs past its line is refused, not dropped
OPENER = re.compile(r"<!--\s*(refusal|success|privileged):")
# CommonMark decides where each container and fence starts and ends
# (https://spec.commonmark.org/0.31.2/#fenced-code-blocks), so an unclosed
# fence in a list item or quote ends with its container
MARKDOWN = MarkdownIt("commonmark")
# The line breaks the parser splits on, so line numbers match its token maps
NEWLINE = re.compile(r"\r\n?|\n")
# A fence opener at the start of an indented code block: a fence indented by
# four spaces or more, which CommonMark reads as code, not as a fence
FENCE = re.compile(r"(?:`{3,}|~{3,})[ \t]*(?P<info>[^\s`]*)")
# The case variable that holds a refusal's expected explanation
EXPECT = "expect"
# Variables the runner sets for each case, or that change how bash and the
# stubs start, so a case may not set them
RESERVED = (
    "PATH",
    "HOME",
    "TMPDIR",
    "LANG",
    "BASH_ENV",
    "ENV",
    "SHELLOPTS",
    "BASHOPTS",
)
# Output kept per stream in the answer, from its end
KEPT = 2000
# Seconds between SIGTERM and SIGKILL for a case's processes
GRACE = 2.0

EXIT_CODES = exit_codes(
    {
        1: "a case failed, or a file has no checkable block or a malformed case",
    }
)

EPILOG = """\
Each fenced bash or sh block is a user block. HTML comments on the lines
before it name its cases and the commands its stubs replace:

  <!-- privileged: sudo systemctl -->
  <!-- refusal: changed expect="Stop: revision changed" REVISION=newer -->
  <!-- success: same REVISION=reviewed -->

A case sets each VAR=value in the environment, once per variable; quote a
value with spaces as in a shell. A case may not set PATH, HOME, TMPDIR,
LANG, BASH_ENV, ENV, SHELLOPTS or BASHOPTS, which the runner owns. Each
refusal case names, with expect=, the explanation the block must print,
which may not be blank; a success case takes no expect. Each case runs the
block with bash in its own sandbox: an empty work folder, its own HOME and
TMPDIR, and a stub in front of PATH for sudo and for each privileged command
the block names. A stub records its call and exits 0. A refusal case
passes when the block exits non-zero, prints its expect text on stdout or
stderr and calls no stub. A success case passes when the block calls a stub
and exits 0. Each block needs at least one case of each kind. Start each
bash or sh fence at the beginning of its line: one inside a block quote, a
list or an indent is refused, and so is a case comment there. Call each
privileged command by name, never by path. The block runs for real apart
from its privileged commands: check only a block you wrote. The answer
counts the cases; on a failure, failed lists each failed case with its exit
code, its output and the stub calls.

examples:
  uv run scripts/check_refusals.py fiche.md
  uv run scripts/check_refusals.py --timeout 30s fiche.md
  uv run scripts/check_refusals.py -v fiche-1.md fiche-2.md
  cat fiche.md | uv run scripts/check_refusals.py -"""

log = logging.getLogger("check-refusals")


@dataclass
class Case:
    kind: str
    name: str
    variables: dict[str, str]
    line: int
    expect: str = ""


@dataclass
class Block:
    source: str
    line: int
    text: str
    cases: list[Case] = field(default_factory=list)
    privileged: list[str] = field(default_factory=list)


def read(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    path = Path(source)
    try:
        return path.read_bytes().decode("utf-8")
    except FileNotFoundError:
        raise ScriptError(f"{source} does not exist; pass the Markdown file") from None
    except IsADirectoryError:
        raise ScriptError(f"{source} is a folder; pass the Markdown file") from None
    except PermissionError:
        raise ScriptError(
            f"{source} is not readable; run: chmod u+r {source}"
        ) from None
    except UnicodeDecodeError as error:
        raise ScriptError(
            f"{source} is not UTF-8 at byte {error.start}; save it as UTF-8"
        ) from None


def comment(source: str, number: int, kind: str, body: str) -> Case | list[str]:
    where = f"{source}:{number}"
    try:
        words = shlex.split(body)
    except ValueError as error:
        raise ScriptError(f"{where}: {kind} comment does not parse: {error}") from None
    if kind == "privileged":
        if not words or not all(NAME.fullmatch(word) for word in words):
            raise ScriptError(
                f"{where}: name each privileged command by its bare name, such as sudo"
            )
        return words
    if not words or not NAME.fullmatch(words[0]) or "=" in words[0]:
        expect = ' expect="Stop: why"' if kind == "refusal" else ""
        raise ScriptError(
            f"{where}: a {kind} case starts with its name, "
            f"such as <!-- {kind}: changed{expect} VAR=value -->"
        )
    name = words[0]
    variables: dict[str, str] = {}
    expect: str | None = None
    for word in words[1:]:
        key, sep, value = word.partition("=")
        if not sep or not VARIABLE.fullmatch(key):
            raise ScriptError(
                f"{where}: {word!r} is not VAR=value; name a shell variable before ="
            )
        if key in variables or (key == EXPECT and expect is not None):
            raise ScriptError(
                f"{where}: case {name!r} sets {key} twice; set each variable once"
            )
        if key in RESERVED:
            raise ScriptError(
                f"{where}: case {name!r} sets {key}, which the runner owns; "
                "use another variable name"
            )
        if key == EXPECT:
            expect = value
        else:
            variables[key] = value
    if kind == "refusal" and not expect:
        raise ScriptError(
            f"{where}: refusal case {name!r} has no expect; name the explanation "
            f'the block prints, such as <!-- refusal: {name} expect="Stop: why" -->'
        )
    # A blank expect matches any output with a space or a newline, so a silent
    # refusal would pass; the text stays as given for matching
    if kind == "refusal" and expect is not None and not expect.strip():
        raise ScriptError(
            f"{where}: refusal case {name!r} has a blank expect; name the explanation "
            f'the block prints, such as <!-- refusal: {name} expect="Stop: why" -->'
        )
    if kind == "success" and expect is not None:
        raise ScriptError(
            f"{where}: success case {name!r} sets expect, which only a refusal case takes"
        )
    return Case(kind, name, variables, number, expect or "")


def nested_fence(source: str, number: int, info: str) -> ScriptError:
    return ScriptError(
        f"{source}:{number}: the ```{info} fence sits inside a block quote, a list "
        "or an indent, so it is not checked; start the fence at the beginning of "
        "its line"
    )


def language(info: str) -> str:
    """The first word of a fence's info string, such as bash for ```bash title."""
    words = info.split()
    return words[0] if words else ""


def blocks(source: str, text: str) -> list[Block]:
    """Each fenced bash or sh block with the comments since the previous block.

    A CommonMark parser finds the blocks, so a fence inside a list item or a
    block quote ends with its container, and a line inside a fence of another
    language stays text.
    """
    found: list[Block] = []
    cases: list[Case] = []
    privileged: list[str] = []
    lines = NEWLINE.split(text)
    if lines[-1] == "":
        lines.pop()
    for token in MARKDOWN.parse(text):
        start = token.map[0] + 1 if token.map else len(lines)
        if token.type == "html_block":
            for opener in OPENER.finditer(token.content):
                whole = COMMENT.match(token.content, opener.start())
                if whole is None or NEWLINE.search(whole[0]):
                    number = start + len(
                        NEWLINE.findall(token.content, 0, opener.start())
                    )
                    raise ScriptError(
                        f"{source}:{number}: the {opener[1]} comment sits on more "
                        "than one line, so it is not read; write it on one line"
                    )
            for offset, line in enumerate(NEWLINE.split(token.content)):
                for match in COMMENT.finditer(line):
                    if token.level > 0:
                        raise ScriptError(
                            f"{source}:{start + offset}: the {match[1]} comment sits "
                            "inside a block quote or a list, so it is not read; put "
                            "it on its own line before the block"
                        )
                    parsed = comment(source, start + offset, match[1], match[2])
                    if isinstance(parsed, Case):
                        cases.append(parsed)
                    else:
                        privileged.extend(parsed)
        elif token.type == "inline":
            for child in token.children or []:
                if child.type == "html_inline" and (
                    match := OPENER.search(child.content)
                ):
                    # The comment's own line, not the paragraph's first one
                    at = token.content.find(child.content)
                    number = start + token.content[: max(at, 0)].count("\n")
                    raise ScriptError(
                        f"{source}:{number}: the {match[1]} comment sits inside a "
                        "paragraph, so it is not read; put it on its own line "
                        "before the block"
                    )
        elif token.type == "code_block":
            # Four spaces or more make a fence an indented code block
            opening = FENCE.match(token.content)
            if opening is not None and opening["info"] in SHELLS:
                raise nested_fence(source, start, opening["info"])
            # An indented case comment is code to the parser, so it would be
            # dropped without a word
            if match := OPENER.search(token.content):
                number = start + len(NEWLINE.findall(token.content, 0, match.start()))
                raise ScriptError(
                    f"{source}:{number}: the {match[1]} comment sits in an indented "
                    "code block, so it is not read; start it at the beginning of "
                    "its line"
                )
        elif token.type == "fence":
            info = language(token.info)
            indented = token.map is not None and lines[token.map[0]][:1] in (" ", "\t")
            if info in SHELLS and (token.level > 0 or indented):
                raise nested_fence(source, start, info)
            if token.level > 0:
                continue
            if info in SHELLS:
                body = (
                    token.content
                    if token.content.endswith("\n")
                    else token.content + "\n"
                )
                found.append(Block(source, start, body, cases, privileged))
            elif cases or privileged:
                raise ScriptError(
                    f"{source}:{start}: cases apply to a ```bash or ```sh block, "
                    f"not ```{info or 'text'}"
                )
            cases, privileged = [], []
    if cases or privileged:
        line = cases[0].line if cases else len(lines)
        raise ScriptError(
            f"{source}:{line}: a case comment has no ```bash block after it"
        )
    return found


def problems(block: Block) -> list[str]:
    where = f"{block.source}:{block.line}"
    found: list[str] = []
    for kind in KINDS:
        if not any(case.kind == kind for case in block.cases):
            expect = ' expect="Stop: why"' if kind == "refusal" else ""
            found.append(
                f"{where}: the block has no {kind} case; "
                f"add <!-- {kind}: NAME{expect} VAR=value --> above it"
            )
    names = [case.name for case in block.cases]
    found += [
        f"{where}: case {name!r} is named twice; give each case its own name"
        for name in sorted({name for name in names if names.count(name) > 1})
    ]
    for name in dict.fromkeys(["sudo", *block.privileged]):
        if re.search(rf"/{re.escape(name)}\b", block.text):
            found.append(
                f"{where}: the block calls {name} by path; call it by name so its stub replaces it"
            )
    return found


def tail(text: str) -> str:
    return text if len(text) <= KEPT else text[-KEPT:]


def stop(process: subprocess.Popen[str]) -> None:
    """End every process left in the case's group: SIGTERM, then SIGKILL."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    with contextlib.suppress(subprocess.TimeoutExpired):
        process.wait(timeout=GRACE)
    with contextlib.suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGKILL)


def text_of(output: str | bytes | None) -> str:
    if isinstance(output, bytes):
        return output.decode("utf-8", errors="replace")
    return output or ""


def drain(process: subprocess.Popen[str]) -> tuple[str, str]:
    """The output of a stopped case, read for at most GRACE seconds.

    A process that left the case's group, such as one started with setsid, can
    keep a pipe open forever; past GRACE the pipes close and the output read so
    far is kept.
    """
    try:
        return process.communicate(timeout=GRACE)
    except subprocess.TimeoutExpired as error:
        for pipe in (process.stdout, process.stderr):
            if pipe is not None:
                pipe.close()
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(timeout=GRACE)
        return text_of(error.output), text_of(error.stderr)


def run_case(bash: str, block: Block, case: Case, timeout: float) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="check-refusals-") as folder:
        # bash reads $PWD from getcwd, which resolves links such as macOS /var,
        # so HOME, TMPDIR and the stubs take the same resolved spelling
        root = Path(folder).resolve()
        stubs, calls = root / "stubs", root / "calls.log"
        for each in ("home", "tmp", "work", "stubs"):
            (root / each).mkdir()
        for name in dict.fromkeys(["sudo", *block.privileged]):
            stub = stubs / name
            stub.write_text(
                f"#!/bin/sh\nprintf '%s\\n' \"{name} $*\" >> {shlex.quote(str(calls))}\nexit 0\n",
                encoding="utf-8",
            )
            stub.chmod(0o755)
        script = root / "block.sh"
        script.write_text(block.text, encoding="utf-8")
        # The runner's own variables come last, so no case can replace them
        env = {
            **case.variables,
            "HOME": str(root / "home"),
            "TMPDIR": str(root / "tmp"),
            "PATH": f"{stubs}{os.pathsep}{os.environ.get('PATH', '')}",
            "LANG": os.environ.get("LANG", "C.UTF-8"),
        }
        process = subprocess.Popen(
            [bash, "--noprofile", "--norc", str(script)],
            cwd=root / "work",
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        )
        timed_out = False
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            stop(process)
            stdout, stderr = drain(process)
        finally:
            stop(process)
        called = (
            calls.read_text(encoding="utf-8").splitlines() if calls.exists() else []
        )
    code = None if timed_out else process.returncode
    if timed_out:
        reason = f"timed out after {timeout:g}s"
    elif case.kind == "refusal":
        reason = (
            f"reached {called[0].split()[0]} on refusal"
            if called
            else "exited 0 instead of refusing"
            if code == 0
            else f"exited {code} without printing {case.expect!r}"
            if case.expect not in stdout and case.expect not in stderr
            else ""
        )
    else:
        reason = (
            f"exited {code}"
            if code != 0
            else "exited 0 without reaching a privileged command"
            if not called
            else ""
        )
    log.info(
        "%s %s %s of %s:%d: %s",
        "fail" if reason else "pass",
        case.kind,
        case.name,
        block.source,
        block.line,
        reason or f"exit {code}",
    )
    return {
        "file": block.source,
        "line": block.line,
        "case": case.name,
        "kind": case.kind,
        "reason": reason,
        "exit": code,
        "stdout": tail(stdout),
        "stderr": tail(stderr),
        "privileged": called,
    }


def check(args: argparse.Namespace) -> dict[str, Any]:
    if args.files.count("-") > 1:
        raise UsageError("pass - at most once; stdin holds one file")
    bash = shutil.which("bash")
    if bash is None:
        raise ScriptError("bash is not on PATH; install bash, then rerun")
    found: list[Block] = []
    for source in args.files:
        text = read(source)
        each = blocks(source, text)
        if not each:
            raise ScriptError(
                f"{source} has no ```bash or ```sh block; nothing to check"
            )
        found += each
    invalid = [problem for block in found for problem in problems(block)]
    if invalid:
        raise ScriptError(*invalid)
    failed = [
        result
        for block in found
        for case in block.cases
        if (result := run_case(bash, block, case, args.timeout))["reason"]
    ]
    if failed:
        raise ScriptError(
            *(
                f"{each['kind']} case {each['case']!r} of the block at "
                f"{each['file']}:{each['line']} {each['reason']}"
                for each in failed
            ),
            report={"failed": failed},
        )
    return {"cases": sum(len(block.cases) for block in found)}


def main(argv: Sequence[str] | None = None) -> int:
    parser = Parser(
        prog=PROG,
        description="Run the refusal and success cases of the command blocks in a Markdown file.",
        epilog=EPILOG,
        exit_codes=EXIT_CODES,
    )
    parser.add_argument(
        "files",
        nargs="+",
        metavar="FILE",
        help="a Markdown file with command blocks, or - for stdin",
    )
    parser.add_argument(
        "--timeout",
        type=duration,
        default=10.0,
        help="how long one case may run, such as 30s or 2m (default: 10s)",
    )
    return run_script(parser, check, argv, debug="CHECK_REFUSALS_DEBUG")


if __name__ == "__main__":
    raise SystemExit(main())
