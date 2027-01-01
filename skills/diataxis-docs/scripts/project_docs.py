#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "pyyaml==6.0.2"]
# [tool.uv]
# exclude-newer = "1 week"
# ///
"""Check project documentation or create missing placeholders."""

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
    diagnostics, and leaves stdout empty (docs/reference/script-output.md).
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
    its exit code, as docs/reference/script-output.md describes.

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

from collections import Counter
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

REFERENCES = Path(__file__).resolve().parents[1] / "references"
PROGRAM = f"uv run {shlex.quote(sys.argv[0])}"

TYPES = ("how-to", "reference", "tutorial")
QA = Path("docs/qa")
QA_DETAIL_LIMIT = 6
SCHEMA = "qa.schema.json"
INDEX = "INDEX.md"
LOG = logging.getLogger(__name__)


def read(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeError as error:
        raise ValueError(f"{path}: expected UTF-8") from error


def placeholders(
    contract: dict, language: str, subjects: list[str]
) -> dict[Path, str | None]:
    """A directory has no body. Derive both languages from the same contract."""
    words = json.loads(read(REFERENCES / "placeholders.json"))[language]
    root = Path(contract["root"])
    decisions = contract["decisions"]
    register = root / decisions["folder"] / decisions["index"]
    files: dict[Path, str | None] = {
        register: f"# {words['decisions']}\n\n<!-- {words['register']} -->\n",
        QA / SCHEMA: read(REFERENCES / SCHEMA),
        QA / INDEX: f"# {words['qa']}\n\n[{words['schema']}]({SCHEMA})\n\n"
        + "\n\n".join(f"## {words[key]}" for key in ("machines", "setup", "goals"))
        + "\n",
    }
    links = []
    for page in contract["pages"]:
        path = root / page["file"]
        title = words[path.name]
        links.append((title, path))
        body = f"---\nstatus: placeholder\n---\n\n# {title}\n"
        for section in page["sections"]:
            body += f"\n## {section[language]}\n\n<!-- {words[section['id']]} -->\n"
        for _ in range(page.get("min_sections", 0)):
            body += f"\n## {words['principle']}\n\n<!-- {words['tradeoff']} -->\n"
        files[path] = body
    links.extend([(words["decisions"], register), (words["qa"], QA / INDEX)])
    sections = "".join(f"\n## {words[kind]}\n" for kind in TYPES)
    for subject in subjects or [""]:
        base = Path("docs") / subject
        for kind in TYPES:
            files[base / kind] = None
        if subject:
            files[base / INDEX] = f"# {subject}\n{sections}"
            links.append((subject, base / INDEX))
    index = f"# {words['docs']}\n\n"
    index += "".join(
        f"- [{title}]({path.relative_to('docs').as_posix()})\n" for title, path in links
    )
    files[Path("docs") / INDEX] = index if subjects else index + sections
    return files


def initialize(root: Path, files: dict[Path, str | None], dry: bool) -> dict:
    changes = []
    try:
        # Check all existing components first, even late collisions in the manifest.
        parents = {parent: None for target in files for parent in target.parents}
        for target, body in (parents | files).items():
            path = root / target
            if path.is_symlink():
                raise ValueError(f"refusing symlink: {target}")
            if path.exists() and not (
                path.is_dir() if body is None else path.is_file()
            ):
                raise ValueError(f"unexpected file type: {target}")
        for target, body in files.items():
            path = root / target
            if path.exists():
                continue
            LOG.info("create %s", target)
            if not dry:
                if body is None:
                    path.mkdir(parents=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("x", encoding="utf-8", newline="\n") as stream:
                        stream.write(body)
            changes.append(["mkdir" if body is None else "create", target.as_posix()])
    except (OSError, ValueError) as error:
        raise ScriptError(
            f"{error}. Inspect paths with ls -la {shlex.quote(str(root))}",
            report={"changes": changes},
        ) from error
    return {"changes": changes}


def sections(text: str) -> tuple[str | None, dict[str, list[str]]]:
    """Keep real section text for requirement links. Fenced examples count only as content."""
    lines = text.replace("\r\n", "\n").split("\n")
    status = None
    if lines[:1] == ["---"] and "---" in lines[1:]:
        end = lines.index("---", 1)
        fields = [line for line in lines[1:end] if line.startswith("status:")]
        if len(fields) == 1:
            status = fields[0].removeprefix("status:").strip(" \t")
        lines = lines[end + 1 :]
    found: dict[str, list[str]] = {}
    body: list[str] = []
    fence = ""
    comment = False
    for line in lines:
        if fence:
            if re.fullmatch(r" {0,3}" + fence + fence[0] + r"*[ \t]*", line):
                fence = ""
            elif line.strip() and not body:
                # Count content without exposing sample requirement IDs.
                body.append("")
            continue
        visible = ""
        while line:
            chunk, marker, line = line.partition("-->" if comment else "<!--")
            if not comment:
                visible += chunk
            if marker:
                comment = not comment
        if match := re.match(r" {0,3}(`{3,}(?=[^`]*$)|~{3,})", visible):
            fence = match[1]
        elif match := re.fullmatch(
            r" {0,3}(#{1,6})(?:[ \t]+(.*?)[ \t]*#*[ \t]*)?", visible
        ):
            if match[1] == "#":
                body = []
            elif match[1] == "##":
                body = found.setdefault(match[2], []) if match[2] else []
        elif visible.strip():
            body.append(visible)
    return status, found


def north_star(root: Path, contract: dict) -> tuple[dict, Counter[str]]:
    problems = []
    statuses = {}
    requirements: Counter[str] = Counter()
    # A period or colon may sit inside or outside the ID's Markdown delimiters.
    bullet = re.compile(
        r"\s*[-*+]\s+(\*\*|`|)([A-Za-z0-9][A-Za-z0-9_.-]*?)"
        r"(?:\s*[.:])?\1(?:\s*[.:])?(?=\s|$)"
    )

    def inspect(file: str, spec: dict, allowed: list[str]) -> str | None:
        status, content = sections(read(root / file))
        if status not in allowed:
            problems.append(["invalid-status", file, ""])
        for section in spec["sections"]:
            names = {section["en"], section["fr"]} & content.keys()
            key = section["id"]
            if not names:
                problems.append(["missing-section", file, key])
            elif status != "placeholder" and not any(content[name] for name in names):
                problems.append(["empty-section", file, key])
            if key == "requirements":
                requirements.update(
                    match[2]
                    for name in sorted(names)
                    for line in content[name]
                    if (match := bullet.match(line))
                    # "1.1" is an ID only when marked. Plain, it reads as a quantity.
                    and re.search(r"[A-Za-z_.-]" if match[1] else r"[A-Za-z]", match[2])
                    and re.search(r"[0-9]", match[2])
                )
        if minimum := spec.get("min_sections"):
            if len(content) < minimum:
                problems.append(["missing-section", file, ""])
            if status != "placeholder":
                for title, body in content.items():
                    if not body:
                        problems.append(["empty-section", file, title])
        return status

    if root.is_symlink():
        return {
            "problems": [["symlink", ".", ""]],
            "approved": False,
            "statuses": {},
        }, requirements
    for page in contract["pages"]:
        file = page["file"]
        if (root / file).is_symlink():
            problems.append(["symlink", file, ""])
        elif (root / file).is_file():
            statuses[file] = inspect(file, page, contract["page_statuses"])
        else:
            problems.append(["missing-page", file, ""])
    decisions = contract["decisions"]
    folder = root / decisions["folder"]
    seen = set()
    entries = []
    if folder.is_symlink():
        problems.append(["symlink", decisions["folder"], ""])
    elif folder.is_dir():
        entries = sorted(folder.iterdir())
    elif folder.exists():
        problems.append(["not-directory", decisions["folder"], ""])
    for path in entries:
        if path.name == decisions["index"] or path.name.startswith("."):
            continue
        file = path.relative_to(root).as_posix()
        if path.is_symlink():
            problems.append(["symlink", file, ""])
            continue
        if not path.is_file() or not re.fullmatch(decisions["name"], path.name):
            problems.append(["invalid-name", file, ""])
            continue
        number = path.name.split("-")[0]
        if number in seen:
            problems.append(["duplicate-id", file, number])
        seen.add(number)
        inspect(file, decisions, decisions["statuses"])
    approved = not problems and all(value == "approved" for value in statuses.values())
    return {
        "problems": problems,
        "approved": approved,
        "statuses": statuses,
    }, requirements


class ProcedureLoader(yaml.SafeLoader):
    """Reject duplicate keys before a later value can hide an earlier one."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node)
            if not isinstance(key, str) or key in result:
                raise ValueError(
                    f"line {key_node.start_mark.line + 1}: invalid or duplicate key {key!r}"
                )
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def procedure_errors(
    path: Path,
    validator: Draft202012Validator,
    requirements: set[str],
    seen: dict[str, Path],
) -> Iterator[str]:
    try:
        procedure = yaml.load(read(path), Loader=ProcedureLoader)
    except (ValueError, yaml.YAMLError) as error:
        yield str(error)
        return
    errors = list(validator.iter_errors(procedure))
    if errors:
        for issue in errors:
            yield f"{issue.json_path}: {issue.message}"
        return
    graph = {}
    for test in procedure["tests"]:
        name = test["id"]
        if name in seen:
            yield f"duplicate test {name} (first in {seen[name]})"
        seen[name] = path
        graph[name] = test.get("after", [])
        if (requirement := test.get("requirement")) and requirement not in requirements:
            yield (
                f"{name}: unknown requirement {requirement}. Check the ID in "
                "1-business-case.md under Requirements or Exigences, "
                "e.g. - **R-01** Export the chosen sales"
            )
    for name, dependencies in graph.items():
        for dep in dependencies:
            if dep not in graph:
                yield f"{name}: unknown predecessor {dep}"
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        yield "cycle: " + " -> ".join(error.args[1])


def qa_errors(root: Path, requirements: set[str]) -> Iterator[tuple[Path, str]]:
    folder = root / QA
    if folder.is_symlink():
        yield QA, "symlink"
        return
    schema = json.loads(read(REFERENCES / SCHEMA))
    validator = Draft202012Validator(schema)
    for name in (INDEX, SCHEMA):
        path = folder / name
        if path.is_symlink():
            yield QA / name, "symlink"
        elif not path.is_file():
            yield QA / name, "missing file"
        elif name == SCHEMA:
            try:
                if json.loads(read(path)) != schema:
                    yield (
                        QA / SCHEMA,
                        "schema differs from the supplied procedure schema",
                    )
            except ValueError as error:
                yield QA / SCHEMA, str(error)
    seen = {}
    files = []
    for path in sorted(folder.rglob("*")):
        target = path.relative_to(root)
        if any(part.startswith(".") for part in target.parts):
            continue
        if target in {QA / INDEX, QA / SCHEMA}:
            continue
        if path.is_symlink():
            yield target, "symlink"
        elif path.is_file():
            if path.suffix != ".yml" or len(target.parts) > 4:
                yield target, "expected <goal>.yml or <area>/<goal>.yml"
                continue
            files.append(path)
            for issue in procedure_errors(path, validator, requirements, seen):
                yield target, issue
    if len(files) > 12 and any(path.parent == folder for path in files):
        yield QA, "group more than 12 procedures by product area"


def check(root: Path, contract: dict) -> dict:
    LOG.info("checking %s", root)
    docs = root / "docs"
    if docs.is_symlink():
        raise ScriptError(
            f"docs: symlink. Inspect with ls -ld {shlex.quote(str(docs))}",
            report={
                "problems": [["symlink", "docs", ""]],
                "approved": False,
                "statuses": {},
            },
        )
    try:
        star = Path(contract["root"])
        report, requirements = north_star(root / star, contract)
        problems = [
            (star / file, f"{code} {detail}".strip())
            for code, file, detail in report["problems"]
        ]
        # Requirement links are a project check, separate from Brigade's approval rule.
        for requirement, count in requirements.items():
            if count > 1:
                problems.append(
                    (
                        star / "1-business-case.md",
                        f"duplicate requirement {requirement}",
                    )
                )
        if (docs / INDEX).is_symlink():
            problems.append((Path("docs") / INDEX, "symlink"))
        elif not (docs / INDEX).is_file():
            problems.append((Path("docs") / INDEX, "missing file"))
        omitted = 0
        for index, (target, issue) in enumerate(qa_errors(root, set(requirements))):
            if index < QA_DETAIL_LIMIT:
                problems.append((target, issue))
            else:
                LOG.info("%s: %s", target, issue)
                omitted += 1
        decisions = root / star / contract["decisions"]["folder"]
        for folder, directories, _ in docs.walk():
            if folder == decisions or folder.is_relative_to(root / QA):
                directories[:] = [
                    name for name in directories if not name.startswith(".")
                ]
            directories.sort()
            for name in directories:
                if name in {"explanation", "ideas", "archive"}:
                    problems.append(
                        ((folder / name).relative_to(root), "retired directory")
                    )
        if not (root / "plan").is_symlink() and (root / "plan").is_dir():
            problems.append((Path("plan"), "retired directory"))
    except (OSError, ValueError) as error:
        raise ScriptError(
            f"{error}. Inspect paths with ls -la {shlex.quote(str(root))}"
        ) from error
    if problems:
        errors = []
        for path, message in problems:
            fix = f"${{EDITOR:-vi}} {shlex.quote(str(root / path))}"
            if message in {"missing-page", "missing file"}:
                fix = f"Preview setup if authorized with {PROGRAM} --init --dry-run -- {shlex.quote(str(root))}"
            if message == "retired directory":
                fix = f"review before migration with ls -la {shlex.quote(str(root / path))}"
            if message in {"symlink", "not-directory"}:
                fix = f"Inspect with ls -ld {shlex.quote(str(root / path))}"
            errors.append(f"{path.as_posix()}: {message}. {fix}")
        if omitted:
            errors.append(
                f"{QA}: {omitted} more errors. Inspect with {PROGRAM} --verbose -- {shlex.quote(str(root))}"
            )
        raise ScriptError(*errors, report=report)
    return report


def work(args: argparse.Namespace) -> dict:
    if not args.init and (args.language or args.subject or args.dry_run):
        raise UsageError("--language, --subject and --dry-run require --init")
    if len(args.subject) == 1 or len(set(args.subject)) != len(args.subject):
        raise UsageError("provide at least two distinct subjects or omit --subject")
    for name in args.subject:
        if not re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", name) or name in {
            *TYPES,
            "plan",
            "north-star",
            "qa",
            "glossary",
            "ideas",
            "archive",
            "explanation",
        }:
            raise UsageError(f"invalid or reserved subject: {name!r}")
    root = args.project
    if not root.is_dir():
        raise ScriptError(
            f"{root} is not a project directory. Choose an existing directory with {PROGRAM} --help"
        )
    contract = json.loads(read(REFERENCES / "north-star.json"))
    if args.init:
        return initialize(
            root,
            placeholders(contract, args.language or "en", args.subject),
            args.dry_run,
        )
    return check(root, contract)


def main() -> int:
    parser = Parser(
        prog=PROGRAM,
        description="Check a project read-only. Report north-star approval separately from structural validity.",
        exit_codes=exit_codes({1: "documentation problems or file error"}),
        epilog=f"""examples:
  {PROGRAM} .
  {PROGRAM} --init --dry-run ../project
  {PROGRAM} --init --language fr --subject billing --subject search .""",
    )
    parser.add_argument("project", type=Path, help="existing project root")
    parser.add_argument(
        "--init", action="store_true", help="create missing files and directories only"
    )
    parser.add_argument(
        "-n", "--dry-run", action="store_true", help="preview --init without writing"
    )
    parser.add_argument(
        "--language",
        choices=["en", "fr"],
        help="placeholder language for --init (default: en)",
    )
    parser.add_argument(
        "--subject",
        action="append",
        default=[],
        help="repeat for each subject with --init (default: one subject directly under docs/)",
    )
    return run_script(parser, work, debug="PROJECT_DOCS_DEBUG")


if __name__ == "__main__":
    raise SystemExit(main())
