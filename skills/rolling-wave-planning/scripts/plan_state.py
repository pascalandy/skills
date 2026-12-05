# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check the full plan against references/state-machines.md, and say what comes next.

It reads 01-project.md, decisions.md and each wave file of a plan folder, and
fails when an invariant `INV_NN` of references/state-machines.md is broken: the
statuses of the waves, where open tasks can be, carried tasks, QA verdicts and
re-QA tasks, `Next IDs`, and each `Executor`. With --issues, it also reads a
`gh issue list` snapshot and fails on an open issue that no transition permits.

With --next, it answers the next Product Owner procedure (`sync`, `C`, `B`,
`hand-off`), the briefs of the active wave that an agent can take now, the
unresolved items of each wave, and the next free IDs. It writes nothing.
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

from pathlib import Path

from plan_graph import (
    FINISHED,
    briefs_in,
    epics_in,
    executor_errors,
    front_matter,
    version_of,
)

EPILOG = """\
examples:
  uv run scripts/plan_state.py plan
  gh issue list --state all --limit 500 --json number,title,state,stateReason,labels,assignees > issues.json
  uv run scripts/plan_state.py --issues issues.json plan
  uv run scripts/plan_state.py --next --issues issues.json plan"""

EXIT_CODES = exit_codes({1: "an invariant of references/state-machines.md is broken"})

ROW = re.compile(r"^\|\s*(?P<id>W\d+[A-Z]?)\s*\|(?P<cells>.*)\|\s*$")
NEXT_IDS = re.compile(r"^Next IDs:(?P<rest>.*)$", re.MULTILINE)
DECISION_HEADING = re.compile(r"^## D(?P<n>\d+)\b", re.MULTILINE)
ID_NUMBER = re.compile(r"\d+")
TASK_NUMBER = re.compile(r"^E\d+-(?:T|QA)(?P<n>\d+)$")
CARRIED = re.compile(r"^carried→(?P<wave>W\d+[A-Z]?)$")
VERDICTS = {"accepted", "accepted-with-findings", "rejected"}
PASSING = {"accepted", "accepted-with-findings"}
TRIAGE_LABELS = {"discovery", "qa-finding", "needs-replan"}
STOP_LABELS = {"0-impediment", "needs-replan"}
OPEN_WAVE = {"proposed", "planned", "active"}
FORMAT_5 = (5,)


def table_of(project: str) -> list[dict[str, str]]:
    """The rows of the wave table of 01-project.md, in their order."""
    rows = []
    for line in project.splitlines():
        if row := ROW.match(line):
            cells = [cell.strip() for cell in row["cells"].split("|")]
            status = cells[2].split()[0] if len(cells) > 2 and cells[2] else ""
            rows.append({"id": row["id"], "status": status})
    return rows


def load(folder: Path) -> dict[str, Any]:
    """The plan: the wave table, each wave file in table order, and the IDs."""
    project_file = folder / "01-project.md"
    waves_folder = folder / "waves"
    if not project_file.is_file() or not waves_folder.is_dir():
        raise UsageError(
            f"{folder} has no 01-project.md or waves/; give the plan folder, such as plan"
        )
    project = project_file.read_text(encoding="utf-8")
    table = table_of(project)
    order = {row["id"]: index for index, row in enumerate(table)}
    waves = []
    for path in sorted(waves_folder.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        front = front_matter(text)
        waves.append(
            {
                "id": front.get("id", path.stem),
                "path": path,
                "text": text,
                "status": front.get("status", "unknown"),
                "executor": front.get("executor", "unknown"),
                "version": version_of(text),
                "briefs": briefs_in(text)[0],
                "epics": epics_in(text),
            }
        )
    waves.sort(key=lambda wave: (order.get(wave["id"], len(order)), wave["id"]))
    decisions_file = folder / "decisions.md"
    decisions = (
        decisions_file.read_text(encoding="utf-8") if decisions_file.is_file() else ""
    )
    return {
        "folder": folder,
        "project": project,
        "table": table,
        "order": order,
        "waves": waves,
        "decisions": decisions,
    }


def where(wave: dict[str, Any], brief_id: str | None = None) -> str:
    if brief_id is None:
        return f"{wave['path']}:1"
    return f"{wave['path']}:{wave['briefs'][brief_id]['line']}: {brief_id}"


def latest_briefs(
    plan: dict[str, Any],
) -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    """Each brief ID with its wave and brief. A carried task counts in the
    wave that received it; otherwise a later wave in table order wins."""
    found: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for wave in plan["waves"]:
        for brief_id, brief in wave["briefs"].items():
            if brief_id in found and brief["state"].startswith("carried"):
                continue
            found[brief_id] = (wave, brief)
    return found


def wave_errors(plan: dict[str, Any]) -> list[str]:
    """INV_01 to INV_04: the statuses of the waves and where tasks can be."""
    errors = []
    table = {row["id"]: row["status"] for row in plan["table"]}
    files = {wave["id"] for wave in plan["waves"]}
    for wave in plan["waves"]:
        listed = table.get(wave["id"])
        if listed is None:
            errors.append(
                f"{where(wave)}: INV_01 {wave['id']} has no row in the wave table "
                "of 01-project.md; add the row"
            )
        elif listed != wave["status"]:
            errors.append(
                f"{where(wave)}: INV_01 the front matter says `{wave['status']}` and "
                f"the wave table says `{listed}`; write the same status in both"
            )
    for row in plan["table"]:
        if row["id"] not in files:
            errors.append(
                f"{plan['folder']}/01-project.md: INV_01 the wave table names "
                f"{row['id']}, which has no wave file; add the file or the correct ID"
            )
    active = [wave for wave in plan["waves"] if wave["status"] == "active"]
    planned = [wave for wave in plan["waves"] if wave["status"] == "planned"]
    if len(active) > 1:
        errors.append(
            f"{plan['folder']}: INV_02 {[wave['id'] for wave in active]} are active; "
            "keep one, and carry the open tasks of the other (ID rule 5)"
        )
    if not active and any(wave["status"] in OPEN_WAVE for wave in plan["waves"]):
        errors.append(
            f"{plan['folder']}: INV_02 no wave is active, but some waves are not "
            "done or dropped; set the next wave in table order to `active`"
        )
    if len(planned) > 1:
        errors.append(
            f"{plan['folder']}: INV_02 {[wave['id'] for wave in planned]} are "
            "planned; keep one, and set the others to `proposed`"
        )
    if (
        active
        and planned
        and plan["order"].get(planned[0]["id"], 0)
        < plan["order"].get(active[0]["id"], 0)
    ):
        errors.append(
            f"{where(planned[0])}: INV_02 the planned wave comes before the active "
            "wave in the wave table; move its row or correct the statuses"
        )
    for wave in plan["waves"]:
        if wave["status"] in ("proposed", "planned") and wave["briefs"]:
            first = next(iter(wave["briefs"]))
            errors.append(
                f"{where(wave, first)} INV_03 is a brief in a {wave['status']} wave; "
                "write briefs only when the wave becomes active"
            )
        if wave["status"] in ("done", "dropped"):
            for brief_id, brief in wave["briefs"].items():
                if brief["state"] == "todo":
                    errors.append(
                        f"{where(wave, brief_id)} INV_04 is todo in a "
                        f"{wave['status']} wave; set it to done, dropped or "
                        "carried→WNN (ID rule 5)"
                    )
    return errors


def task_errors(plan: dict[str, Any]) -> list[str]:
    """INV_05 to INV_07: carried tasks, QA verdicts and re-QA tasks."""
    errors = []
    by_id = {wave["id"]: wave for wave in plan["waves"]}
    reqa: dict[str, list[str]] = {}
    for wave in plan["waves"]:
        for brief_id, brief in wave["briefs"].items():
            if "reqa_of" in brief:
                reqa.setdefault(brief["reqa_of"], []).append(brief_id)
    for wave in plan["waves"]:
        for brief_id, brief in wave["briefs"].items():
            at = where(wave, brief_id)
            if carried := CARRIED.match(brief["state"]):
                target = by_id.get(carried["wave"])
                if target is None or brief_id not in target["briefs"]:
                    errors.append(
                        f"{at} INV_05 is carried→{carried['wave']}, but that wave file "
                        "has no brief with this ID; add the copy under "
                        f"`### {brief_id.split('-')[0]} (continued from {wave['id']})`"
                    )
                elif plan["order"].get(target["id"], -1) <= plan["order"].get(
                    wave["id"], -1
                ):
                    errors.append(
                        f"{at} INV_05 is carried to {target['id']}, which does not "
                        "come later in the wave table; carry it to a later wave"
                    )
            if not brief["qa"]:
                if brief["state"] == "waived":
                    errors.append(
                        f"{at} INV_06 is `waived`, but only a QA task can be waived; "
                        "write done or dropped"
                    )
                continue
            verdict = brief.get("verdict")
            state = brief["state"]
            if state == "done" and verdict not in VERDICTS:
                errors.append(
                    f"{at} INV_06 is done with the verdict {verdict!r}; write "
                    "accepted, accepted-with-findings or rejected"
                )
            elif state != "done" and verdict in VERDICTS:
                errors.append(
                    f"{at} INV_06 has the verdict {verdict} but the state {state}; "
                    "set the state to done"
                )
            if state == "waived" and not brief.get("decision"):
                errors.append(
                    f"{at} INV_06 is waived without a decision; write the D### that "
                    "logs the waiver of the PM on the `Kind` line"
                )
            if verdict == "rejected" and wave["version"] >= FORMAT_5:
                followers = reqa.get(brief_id, [])
                if len(followers) != 1:
                    errors.append(
                        f"{at} INV_07 is rejected and has {len(followers)} re-QA "
                        "tasks; add exactly one QA brief with the line "
                        f"`- Re-QA of: {brief_id}`"
                    )
    return errors


def numbers(text: str, prefix: str) -> list[int]:
    return [int(n) for n in re.findall(rf"\b{prefix}(\d+)\b", text)]


def next_ids(plan: dict[str, Any]) -> dict[str, Any]:
    """The next free epic, decision, task and QA IDs, from every ID in use."""
    epics: set[int] = set()
    tasks: dict[str, dict[str, int]] = {}
    for wave in plan["waves"]:
        epics.update(int(epic_id[1:]) for epic_id in wave["epics"])
        for brief_id, brief in wave["briefs"].items():
            if brief["wave"]:
                continue
            epic_id, rest = brief_id.split("-")
            epics.add(int(epic_id[1:]))
            kind = "qa" if brief["qa"] else "task"
            number = int(ID_NUMBER.findall(rest)[0])
            counters = tasks.setdefault(epic_id, {"task": 0, "qa": 0})
            counters[kind] = max(counters[kind], number)
    decisions = [int(n) for n in DECISION_HEADING.findall(plan["decisions"])]
    return {
        "epic": f"E{max(epics, default=0) + 1:02d}",
        "decision": f"D{max(decisions, default=0) + 1:03d}",
        "tasks": {
            epic_id: {
                "task": f"{epic_id}-T{counters['task'] + 1:02d}",
                "qa": f"{epic_id}-QA{counters['qa'] + 1}",
            }
            for epic_id, counters in sorted(tasks.items())
        },
    }


def id_errors(plan: dict[str, Any], free: dict[str, Any]) -> list[str]:
    """INV_08: the `Next IDs` line of 01-project.md is current."""
    line = NEXT_IDS.search(plan["project"])
    if line is None:
        missing = (
            f"{plan['folder']}/01-project.md: INV_08 has no `Next IDs:` line; add "
            f"`Next IDs: {free['epic']}, {free['decision']}`"
        )
        return [missing]
    errors = []
    for prefix, key in (("E", "epic"), ("D", "decision")):
        given = numbers(line["rest"], prefix)
        needed = int(free[key][1:])
        if given and given[0] < needed:
            errors.append(
                f"{plan['folder']}/01-project.md: INV_08 `Next IDs` gives "
                f"{prefix}{given[0]}, but {free[key]} is the next free ID; write it"
            )
    return errors


def github_states(issues: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    """Each issue by number: open or closed, close reason, labels, assignees."""
    found = {}
    for issue in issues:
        found[int(issue["number"])] = {
            "title": issue.get("title", ""),
            "open": str(issue.get("state", "")).upper() == "OPEN",
            "reason": str(issue.get("stateReason") or "").upper(),
            "labels": {label["name"] for label in issue.get("labels", [])},
            "assignees": [person["login"] for person in issue.get("assignees", [])],
        }
    return found


def issue_of(
    brief_id: str, brief: dict[str, Any], github: dict[int, dict[str, Any]]
) -> int | None:
    """The issue of a brief: the number in its heading, else its title prefix.
    None for an issue of another repository, which the snapshot does not hold."""
    if brief.get("repo"):
        return None
    if brief.get("issue") in github:
        return brief["issue"]
    prefix = f"[{brief_id}] "
    for number, issue in github.items():
        if issue["title"].startswith(prefix):
            return number
    return None


def github_errors(plan: dict[str, Any], github: dict[int, dict[str, Any]]) -> list[str]:
    """INV_09 and INV_10: GitHub against the transitions that the plan permits."""
    errors = []
    active = [wave for wave in plan["waves"] if wave["status"] == "active"]
    latest = latest_briefs(plan)
    for brief_id, (wave, brief) in latest.items():
        number = issue_of(brief_id, brief, github)
        if number is None:
            continue
        issue = github[number]
        if issue["open"] and wave["status"] in ("done", "dropped"):
            errors.append(
                f"{where(wave, brief_id)} INV_09 issue #{number} is open, but its "
                f"wave is {wave['status']}; close it, and add a new task in the "
                "active wave with Procedure C"
            )
        elif issue["open"] and brief["state"] == "dropped":
            errors.append(
                f"{where(wave, brief_id)} INV_09 is dropped, but issue #{number} is "
                "open; close it as not planned (GitHub sync rule 7)"
            )
    for wave in active:
        human_open = []
        agent_closed = []
        for brief_id, brief in wave["briefs"].items():
            number = issue_of(brief_id, brief, github)
            closed = number is not None and not github[number]["open"]
            if (
                brief.get("executor") == "human"
                and brief["state"] == "todo"
                and not closed
            ):
                human_open.append(brief_id)
            if (brief["qa"] or brief.get("executor") == "agent") and closed:
                agent_closed.append(brief_id)
        if human_open and agent_closed:
            errors.append(
                f"{where(wave)}: INV_10 agents closed {sorted(agent_closed)} while the "
                f"human tasks {sorted(human_open)} are open, so agents started before "
                "`agent_ready`; move each human task to the next wave"
            )
    return errors


def check_plan(
    plan: dict[str, Any], github: dict[int, dict[str, Any]] | None
) -> list[str]:
    errors = wave_errors(plan) + task_errors(plan)
    errors += id_errors(plan, next_ids(plan))
    for wave in plan["waves"]:
        errors += executor_errors(wave["path"], wave["text"], wave["briefs"], {})
    if github is not None:
        errors += github_errors(plan, github)
    return errors


def unresolved_of(wave: dict[str, Any]) -> list[dict[str, str]]:
    """The human tasks that are not finished, and each `tbd` item."""
    unresolved: list[dict[str, str]] = []
    if wave["executor"] == "tbd":
        unresolved.append({"id": wave["id"], "executor": "tbd"})
    for epic_id, epic in wave["epics"].items():
        if epic.get("executor") == "tbd":
            unresolved.append({"id": epic_id, "executor": "tbd"})
    for brief_id, brief in wave["briefs"].items():
        state = brief["state"]
        if brief["qa"] or state.startswith("carried"):
            continue
        if brief.get("executor") == "human" and state not in FINISHED:
            unresolved.append({"id": brief_id, "executor": "human", "state": state})
    return unresolved


def state_on_github(brief: dict[str, Any], issue: dict[str, Any]) -> str:
    if issue["open"]:
        return "todo"
    if issue["reason"] == "NOT_PLANNED":
        return "waived" if brief["state"] == "waived" else "dropped"
    return "done"


def blockers_of(brief: dict[str, Any]) -> list[str]:
    graph = json.loads(brief["blocks"][0]) if len(brief["blocks"]) == 1 else {}
    if brief["qa"]:
        return list(graph.get("verifies", []))
    return [edge["id"] for edge in graph.get("blocked_by", [])]


def next_actions(
    plan: dict[str, Any], github: dict[int, dict[str, Any]]
) -> dict[str, Any]:
    """What the Product Owner does next, and what agents can take now."""
    waves = [
        {
            "wave": wave["id"],
            "status": wave["status"],
            "executor": wave["executor"],
            "unresolved": unresolved_of(wave),
        }
        for wave in plan["waves"]
    ]
    free = next_ids(plan)
    active = next((wave for wave in plan["waves"] if wave["status"] == "active"), None)
    if active is None:
        return {"finished": True, "procedure": [], "waves": waves, "next_ids": free}

    latest = latest_briefs(plan)

    def closed(brief_id: str) -> bool:
        wave_brief = latest.get(brief_id)
        if wave_brief is None:
            return False
        number = issue_of(brief_id, wave_brief[1], github)
        if number is not None:
            return not github[number]["open"]
        return wave_brief[1]["state"] in FINISHED

    sync = []
    for brief_id, brief in active["briefs"].items():
        number = issue_of(brief_id, brief, github)
        if number is None or brief["state"].startswith("carried"):
            continue
        on_github = state_on_github(brief, github[number])
        verdicts = {
            label.removeprefix("qa:") for label in github[number]["labels"]
        } & VERDICTS
        if on_github != brief["state"] or (
            brief["qa"] and verdicts and brief.get("verdict") not in verdicts
        ):
            sync.append(
                {
                    "id": brief_id,
                    "issue": number,
                    "plan": brief["state"],
                    "github": on_github,
                    **({"verdict": min(verdicts)} if verdicts else {}),
                }
            )

    cited: set[int] = set()
    discussed: set[int] = set()
    for wave in plan["waves"]:
        for brief in wave["briefs"].values():
            cited |= brief["cites"]
        if "## Discoveries" in wave["text"]:
            section = wave["text"].split("## Discoveries", 1)[1].split("\n## ", 1)[0]
            discussed |= {int(n) for n in re.findall(r"#(\d+)\b", section)}
    # needs-replan stays due until the sync removes the label or a
    # Discoveries line defers it; a discovery or finding is due until cited
    triage = sorted(
        number
        for number, issue in github.items()
        if issue["open"]
        and number not in discussed
        and (
            "needs-replan" in issue["labels"]
            or (issue["labels"] & TRIAGE_LABELS and number not in cited)
        )
    )
    reqa_of = {other.get("reqa_of") for _, other in latest.values()}

    def has_reqa(brief_id: str, wave: dict[str, Any]) -> bool:
        if wave["version"] >= FORMAT_5:
            return brief_id in reqa_of
        # Before 5.0.0, a brief named no re-QA: a later QA task of the epic counts
        epic_id, rest = brief_id.split("-")
        return any(
            other_id.startswith(f"{epic_id}-QA")
            and int(other_id.split("QA")[1]) > int(rest[2:])
            for other_id in latest
        )

    rejected = sorted(
        brief_id
        for brief_id, (wave, brief) in latest.items()
        if wave is active
        and brief["qa"]
        and brief.get("verdict") == "rejected"
        and not has_reqa(brief_id, wave)
    )

    stopped = set()
    ready, human, external = [], [], []
    for brief_id, brief in active["briefs"].items():
        if brief.get("repo") and brief["state"] == "todo":
            external.append(
                {"id": brief_id, "issue": brief["issue"], "repo": brief["repo"]}
            )
            continue
        number = issue_of(brief_id, brief, github)
        issue = github.get(number) if number is not None else None
        is_open = issue["open"] if issue else brief["state"] == "todo"
        if not is_open or brief["state"].startswith("carried"):
            continue
        labels = issue["labels"] if issue else set()
        if labels & STOP_LABELS:
            stopped.add(brief_id)
            continue
        if not brief["qa"] and brief.get("executor") == "human":
            human.append(brief_id)
            continue
        taken = bool(issue and issue["assignees"])
        verdict_label = any(label.startswith("qa:") for label in labels)
        if (
            not taken
            and not verdict_label
            and all(closed(b) for b in blockers_of(brief))
        ):
            ready.append(brief_id)

    # B is due when each task is finished, stopped, or waits for a stopped task or a QA task
    waiting = set(stopped)
    changed = True
    while changed:
        changed = False
        for brief_id, brief in active["briefs"].items():
            if brief_id in waiting or brief["qa"] or brief["wave"] or closed(brief_id):
                continue
            open_blockers = [b for b in blockers_of(brief) if not closed(b)]
            if open_blockers and all(
                b in waiting or latest.get(b, ({}, {"qa": False}))[1]["qa"]
                for b in open_blockers
            ):
                waiting.add(brief_id)
                changed = True
    tasks = [
        b
        for b, brief in active["briefs"].items()
        if not brief["qa"]
        and not brief["wave"]
        and not brief["state"].startswith("carried")
    ]
    review_due = all(closed(b) or b in waiting for b in tasks)

    unresolved = unresolved_of(active)
    procedure = []
    if sync:
        procedure.append(
            {"step": "sync", "why": "write the GitHub states into the wave file"}
        )
    if triage or rejected:
        procedure.append(
            {
                "step": "C",
                "why": "triage the open issues and give each rejected QA task its re-QA task",
                "issues": triage,
                "rejected": rejected,
            }
        )
    if review_due:
        procedure.append(
            {
                "step": "B",
                "why": f"each task of {active['id']} is finished, stopped or waits for a stopped task or a QA task",
            }
        )
    if unresolved:
        procedure.append(
            {
                "step": "hand-off",
                "why": "the active wave has unresolved items",
                "unresolved": unresolved,
            }
        )
    return {
        "finished": False,
        "active": active["id"],
        "agent_ready": not unresolved,
        "procedure": procedure,
        "ready": ready if not unresolved else [],
        "human": human,
        "stopped": sorted(stopped),
        "external": external,
        "sync": sync,
        "waves": waves,
        "next_ids": free,
    }


def read_issues(path: str) -> dict[int, dict[str, Any]]:
    try:
        text = (
            sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
        )
    except OSError as error:
        raise UsageError(f"cannot read {path}: {error.strerror}") from error
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise UsageError(
            f"{path} is not JSON: {error}; give the output of `gh issue list --json …`"
        ) from error
    if not isinstance(data, list):
        raise UsageError(f"{path} must hold a JSON list of issues")
    return github_states(data)


def work(args: argparse.Namespace) -> Mapping[str, Any]:
    plan = load(Path(args.plan))
    if args.next and args.issues is None:
        raise UsageError("--next needs --issues; give the output of `gh issue list`")
    github = read_issues(args.issues) if args.issues is not None else None
    errors = check_plan(plan, github)
    if errors:
        raise ScriptError(*errors)
    if args.next:
        assert github is not None
        return next_actions(plan, github)
    active = [wave["id"] for wave in plan["waves"] if wave["status"] == "active"]
    return {"active": active[0] if active else None}


def main(argv: Sequence[str] | None = None) -> int:
    parser = Parser(exit_codes=EXIT_CODES, description=__doc__, epilog=EPILOG)
    parser.add_argument(
        "plan", help="the plan folder, which holds 01-project.md and waves/"
    )
    parser.add_argument(
        "--issues",
        metavar="FILE",
        help="the JSON of `gh issue list --state all --json "
        "number,title,state,stateReason,labels,assignees`; - reads stdin",
    )
    parser.add_argument(
        "--next",
        action="store_true",
        help="also answer the next Product Owner procedure and the tasks that agents can take",
    )
    return run_script(parser, work, argv)


if __name__ == "__main__":
    raise SystemExit(main())
