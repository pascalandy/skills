#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Run the CI verdict: the checks in CHECKS, side by side, answered in one JSON line."""

from __future__ import annotations

import argparse
import fcntl
import importlib.util
import logging
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from contextlib import contextmanager, nullcontext, suppress
from pathlib import Path, PurePosixPath
from typing import IO, Any, NamedTuple

from _cli import Parser, ScriptError, exit_codes, run_script
from _common import replay, run_git, send

ROOT = Path(__file__).resolve().parent.parent

EPILOG = """\
Each check is one row of CHECKS in scripts/check.py; add a row to add a check.
A check that names a path under authoring/ runs only when this branch, compared
with origin/main, or the working tree changes that skill, or scripts/check.py.
A row that declares its inputs runs only when one of them changes.
Checks run side by side; -v runs them one at a time and streams their output.
A failing check does not stop the others; its output is replayed on stderr.
The answer is one JSON line: {"ok":true} on stdout, or {"ok":false,...} at the
end of stderr; docs/reference/script-output.md explains how to read it.

examples:
  just check
  just check --sweep
  just check --list
  just check --only lint --only tavily
  just check --only test-check --verbose"""

EXIT_CODES = exit_codes({0: "every selected check passed", 1: "a check failed"})

RUFF = "ruff@0.16.9"
# Its own Node: without one on PATH, two pyrights at once break the install they share
PYRIGHT = "pyright[nodejs]@1.1.414"
NODE = "nodejs-wheel-binaries==24.19.0"
# The requires-python minimum of scripts/: a bug only an older Python shows fails here (#508).
# A test suite whose scripts declare no minimum runs under it too
PYTHON = "3.11"
PYTEST = "9.1.1"
XDIST = "pytest-xdist==3.8.0"
# pnpm dlx runs this Bun without a global install on any machine or runner
BUN = "bun@1.4.2"

log = logging.getLogger("check")

Command = tuple[str, ...]


class Suite(tuple[str, ...]):
    """A test command whose fixtures must not inherit the caller's Git context."""


class Check:
    """A named step whose commands run in order and stop at the first failure.

    `reads` names files or directories outside the check's skill package that it
    depends on, so a change there runs it too. `inputs` names every path the
    commands read when that is less than the package: only a change there runs the
    check, in a copy that holds nothing else, so an undeclared input fails it.
    `alone` runs it before the others start, because it measures time.
    """

    def __init__(
        self,
        name: str,
        *commands: Command,
        reads: tuple[str, ...] = (),
        inputs: tuple[str, ...] = (),
        test_path: str | None = None,
        cheap: bool = False,
        alone: bool = False,
    ) -> None:
        self.name = name
        self.commands = commands
        self.reads = reads
        self.inputs = inputs
        self.test_path = test_path
        self.cheap = cheap
        self.alone = alone

    def skills(self) -> set[str]:
        """The skill packages the commands name; none means the check covers the repository."""
        found: set[str] = set()
        for arg in (arg for command in self.commands for arg in command):
            if not arg.startswith("authoring/"):
                continue
            path = ROOT / arg
            package = next(
                (p for p in (path, *path.parents) if (p / "SKILL.md").is_file()), None
            )
            if package is None:
                raise ScriptError(f"{self.name}: {arg} is not inside a skill package")
            found.add(package.relative_to(ROOT).as_posix())
        return found


def uv_run(script: str, *args: str) -> Command:
    return ("uv", "run", script, *args)


def with_deps(deps: tuple[str, ...]) -> list[str]:
    return [flag for dep in deps for flag in ("--with", dep)]


def ruff(path: str) -> tuple[Command, Command]:
    # The repository has no ruff config; --isolated keeps a pyproject.toml above
    # the checkout from setting the target Python and changing the verdict
    return (
        ("uvx", RUFF, "check", "--isolated", "--quiet", path),
        ("uvx", RUFF, "format", "--isolated", "--quiet", "--check", path),
    )


def pyright(
    path: str, *deps: str, python: str | None = None, system: str | None = None
) -> Command:
    if python is None:
        target = ROOT / path
        scripts = target.rglob("*.py") if target.is_dir() else (target,)
        minimum = max(
            (
                found
                for script in scripts
                if script.is_file() and (found := declared_minimum(script))
            ),
            default=None,
        )
        python = f"{minimum[0]}.{minimum[1]}" if minimum else PYTHON
    return (
        "uvx",
        *with_deps((NODE, f"pytest=={PYTEST}", *deps)),
        PYRIGHT,
        "--warnings",
        "--pythonversion",
        python,
        *(("--pythonplatform", system) if system else ()),
        path,
    )


# PEP 723's pattern for a script metadata block, its requires-python line, and
# each >= bound in that line
SCRIPT_BLOCK = re.compile(r"(?m)^# /// script$\s(?P<content>(^#(| .*)$\s)+)^# ///$")
REQUIRES_PYTHON = re.compile(r"""(?m)^#\s*requires-python\s*=\s*["']([^"']*)["']""")
MINIMUM = re.compile(r">=\s*(\d+)\.(\d+)")


def declared_minimum(script: Path) -> tuple[int, int] | None:
    block = SCRIPT_BLOCK.search(script.read_text(encoding="utf-8"))
    spec = block and REQUIRES_PYTHON.search(block["content"])
    bounds = MINIMUM.findall(spec[1]) if spec else []
    return max(((int(major), int(minor)) for major, minor in bounds), default=None)


def requires_python(suite: str | tuple[str, ...]) -> str:
    """The Python a test suite runs under: the highest requires-python minimum
    its scripts declare, else PYTHON (#692).

    A suite's scripts are the *.py files under the folder that holds its tests
    folder. A subfolder with its own tests folder holds another suite, so its
    scripts count there instead.
    """
    minimums: list[tuple[int, int]] = []
    for each in suite if isinstance(suite, tuple) else (suite,):
        path = Path(each)
        tests = next((p for p in (path, *path.parents) if p.name == "tests"), None)
        if tests is None:
            continue
        for folder, subfolders, files in os.walk(ROOT / tests.parent):
            subfolders[:] = [
                name for name in subfolders if not Path(folder, name, "tests").is_dir()
            ]
            for name in files:
                if name.endswith(".py") and (
                    found := declared_minimum(Path(folder, name))
                ):
                    minimums.append(found)
    if not minimums:
        return PYTHON
    major, minor = max(minimums)
    return f"{major}.{minor}"


def pytest(path: str | tuple[str, ...], *deps: str, parallel: bool = True) -> Suite:
    # uv prefers a Python it manages, so without --python a suite runs under
    # whichever one a machine holds, and the verdict differs between machines
    return Suite(
        (
            "uvx",
            "--python",
            requires_python(path),
            "--from",
            f"pytest@{PYTEST}",
            *with_deps(((XDIST,) if parallel else ()) + deps),
            "pytest",
            "-W",
            "error",
            # The rerun reads the FAILED and ERROR summary lines, whatever PYTEST_ADDOPTS says
            "-r",
            "fE",
            *(("-n", "auto") if parallel else ()),
            *(path if isinstance(path, tuple) else (path,)),
        )
    )


def bun(command: str, cwd: str, *args: str) -> Command:
    return ("pnpm", "dlx", BUN, command, "--cwd", cwd, *args)


def repo_test(stem: str, *reads: str, cheap: bool = False) -> Check:
    return Check(
        f"test-{stem.replace('_', '-')}",
        test_path=f"scripts/tests/test_{stem}.py",
        reads=reads,
        cheap=cheap,
    )


VIDEO_ARCHIVE = "authoring/verify-loops/verify-video-archive/scripts"
TRANSCRIPT = "authoring/andy/transcript"
VERIFY_TRANSCRIPT = "authoring/verify-loops/verify-transcript"
HTML_MODE = "authoring/andy/html-mode/scripts"
# html-mode's browsers side by side, or one at a time when other work fills every core
BROWSERS = 6
# Keep these pins equal to the dependencies of check_page.py and pele's render_pages.py
PLAYWRIGHT = "playwright==1.63.0"
PILLOW = "pillow==12.3.0"

HTTPX = "httpx==0.29.0"
RESPX = "respx==0.23.1"
RICH = "rich==15.0.0"
IMAGE_CREATOR = "authoring/andy/image-creator/scripts"
PELE = "authoring/andy/pele/scripts"
POTETO_MODE = "authoring/poteto/poteto-mode/scripts"
HEADLESS = "authoring/andy/headless/scripts"
ANDY_MODE = "authoring/andy/andy-mode"
QA_LOOP = "authoring/andy/qa-loop/scripts"
BRIGADE_REPLAY = "authoring/andy/brigade-mode/scripts/replay"
BRIGADE_SCRIPTS = "authoring/andy/brigade-mode/scripts"
# Each tool of brigade-mode's scripts/ folder, tested by tests/test_<stem>.py
BRIGADE_TOOLS = ("watch", "check_refusals")
# Keep this pin equal to the dependency of brigade-mode's watch.py
TOMLKIT = "tomlkit==0.15.3"
# Keep this pin equal to the dependency of brigade-mode's check_refusals.py
MARKDOWN_IT = "markdown-it-py==4.3.0"
# Keep these pins equal to the dependencies of rolling-wave-planning's plan_graph.py and scripts/check_docs.py
JSONSCHEMA = "jsonschema==4.23.0"
PYYAML = "pyyaml==6.0.2"
TYPES_PYYAML = "types-PyYAML==6.0.12.20250915"
COREY_MODE = "authoring/corey-mode/scripts"
GIT_LOCAL = "authoring/andy/git-local/scripts"
RUST = "authoring/andy/rust/scripts"
ROLLING_WAVE = "authoring/andy/rolling-wave-planning/scripts"
WRITING_FOR_AGENTS = "authoring/matt/writing-for-agents"
EVAL_RUNNER = f"{WRITING_FOR_AGENTS}/scripts/run_evals.py"
# Every compiled skill, so a new skill is validated without a new row
SKILLS = tuple(
    sorted(
        path.parent.relative_to(ROOT).as_posix()
        for path in ROOT.glob("skills/*/SKILL.md")
    )
)

CHECKS = [
    Check("frontmatter", uv_run("scripts/check_frontmatter.py")),
    Check("compile", uv_run("scripts/compile_skills.py", "--check")),
    Check("remote-skills", uv_run("scripts/remote_skills.py", "--check")),
    Check("skill-navigation", uv_run("scripts/skill_navigation.py", "--check")),
    Check("docs-index", uv_run("scripts/docs_index.py", "--check")),
    Check("docs", uv_run("scripts/check_docs.py")),
    Check("cli-block", uv_run("scripts/check_cli_block.py")),
    # The compiled validator names no package, so this runs on every change.
    # Warnings the skills already carry were accepted, so only errors fail here.
    # corey-mode's playbooks are Corey Haines' text, pinned by its upstream lock
    Check(
        "skills",
        uv_run(
            "skills/writing-for-agents/scripts/validate_skill.py",
            "--errors-only",
            "--exclude",
            "skills/corey-mode/playbooks",
            *SKILLS,
        ),
    ),
    Check("lint", *ruff("scripts")),
    # Skill scripts paste the block in _cli.py, and some run on Python 3.10
    Check(
        "typecheck",
        # By default pyright knows only the system it runs on, and `os` differs between them
        pyright("scripts", JSONSCHEMA, PYYAML, TYPES_PYYAML, system="Linux"),
        pyright("scripts", JSONSCHEMA, PYYAML, TYPES_PYYAML, system="Darwin"),
        pyright("scripts/_cli.py", python="3.10"),
    ),
    repo_test(
        "api_keys_validation",
        "scripts/api_keys_validation.py",
        "scripts/sync_private.py",
    ),
    repo_test("check"),
    repo_test("check_cli_block", "scripts/check_cli_block.py"),
    repo_test("check_frontmatter", "scripts/check_frontmatter.py"),
    repo_test("cli"),
    repo_test(
        "cli_contract",
        "scripts",
        "docs",
        "authoring",
        "commands",
        "justfile",
        "README.md",
        "AGENTS.md",
        "CHANGELOG.md",
        "lefthook.yml",
    ),
    repo_test("commands", "commands", "authoring", cheap=True),
    repo_test("common"),
    # A docs link can point at any file, so a deletion anywhere can break one
    repo_test("docs", "scripts/docs_index.py", "scripts/check_docs.py", cheap=True),
    repo_test(
        "discover_skills",
        "scripts/discover_skills.py",
        "scripts/compile_skills.py",
        "scripts/install_skills.py",
        "scripts/sync_private.py",
    ),
    repo_test("compile_skills", "scripts/compile_skills.py"),
    repo_test(
        "fleet_model_clients",
        f"{HEADLESS}/headless.py",
        f"{ANDY_MODE}/scripts/distill/distill.py",
        f"{IMAGE_CREATOR}/image_creator.py",
        f"{TRANSCRIPT}/scripts/transcript.py",
        f"{WRITING_FOR_AGENTS}/scripts/run_evals.py",
    ),
    repo_test(
        "install_skills",
        "scripts/install_skills.py",
        "scripts/compile_skills.py",
        "scripts/sync_private.py",
    ),
    repo_test("justfile", "justfile"),
    repo_test("release_check", "scripts/release_check.py"),
    repo_test("remote_skills", "scripts/remote_skills.py"),
    repo_test(
        "skill_navigation",
        "scripts/skill_navigation.py",
        "scripts/remote_skills.py",
        "docs/ontology",
        "docs/marketing",
        "authoring/andy/qa-loop/docs/glossary",
        "authoring/andy/schema-designer/docs/glossary",
        "skills",
    ),
    repo_test(
        "replay_routing",
        "scripts/replay_routing.py",
        "authoring/corey-mode/SKILL.md",
        "authoring/corey-mode/references/routing-cases.md",
        "authoring/andy/andy-mode/SKILL.md",
        "authoring/andy/andy-mode/references/routing-cases.md",
    ),
    repo_test("signoff", "scripts/signoff.py"),
    repo_test("skill_invocation", "authoring", cheap=True),
    repo_test(
        "sync",
        "scripts/sync.py",
        "scripts/compile_skills.py",
        "scripts/install_skills.py",
        "scripts/sync_private.py",
    ),
    repo_test("sync_private", "scripts/sync_private.py"),
    repo_test("check_mermaid_sequence", "scripts/check_mermaid_sequence.py"),
    Check("mermaid-sequence", uv_run("scripts/check_mermaid_sequence.py")),
    Check(
        "html-mode",
        (
            "uvx",
            "--from",
            PLAYWRIGHT,
            "playwright",
            "install",
            "chromium-headless-shell",
        ),
        uv_run(f"{HTML_MODE}/check_html_mode.py"),
        *ruff(f"{HTML_MODE}/check_page.py"),
        *ruff(f"{HTML_MODE}/tests"),
        pyright(f"{HTML_MODE}/check_page.py", PLAYWRIGHT, PILLOW),
        pytest(f"{HTML_MODE}/tests", PLAYWRIGHT, PILLOW),
        # Its page checks read frame timings, which a busy machine distorts
        alone=True,
    ),
    Check(
        "matt-mode",
        uv_run("authoring/matt/matt-mode/scripts/check_matt_mode.py"),
        pytest("authoring/matt/matt-mode/scripts/tests"),
        uv_run("authoring/matt/matt-mode/scripts/update_matt_mode.py", "check"),
        # It validates the upstream imports of every package in the bucket
        reads=("authoring/matt",),
    ),
    Check(
        "andy-mode",
        uv_run(f"{ANDY_MODE}/scripts/check_andy_mode.py"),
        pytest(f"{ANDY_MODE}/scripts/tests"),
        # A shared route links to its sibling package
        reads=("authoring/andy/2nd-pass",),
    ),
    Check(
        "grooming-mode",
        *ruff("authoring/andy/grooming-mode/scripts"),
        pyright("authoring/andy/grooming-mode/scripts/readback.py"),
        # Keep process pressure bounded for this small subprocess-heavy suite
        pytest("authoring/andy/grooming-mode/scripts/tests", parallel=False),
    ),
    Check(
        "corey-mode",
        *ruff(COREY_MODE),
        pyright(COREY_MODE),
        pytest(f"{COREY_MODE}/tests"),
        uv_run(f"{COREY_MODE}/update_corey_mode.py", "check"),
    ),
    Check(
        "git-local",
        *ruff(GIT_LOCAL),
        pyright(GIT_LOCAL),
        pytest(f"{GIT_LOCAL}/tests"),
    ),
    Check(
        "rust",
        *ruff(RUST),
        pyright(RUST),
        pytest(f"{RUST}/tests"),
    ),
    Check(
        "rolling-wave-planning",
        *ruff(ROLLING_WAVE),
        pyright(ROLLING_WAVE, JSONSCHEMA),
        pytest(f"{ROLLING_WAVE}/tests", JSONSCHEMA),
    ),
    Check(
        "brigade-replay",
        *ruff(BRIGADE_REPLAY),
        pyright(BRIGADE_REPLAY, PLAYWRIGHT),
        # test_headchefs_dashboard.py drives the dashboard in Chromium through Playwright
        pytest(f"{BRIGADE_REPLAY}/tests", PLAYWRIGHT, parallel=False),
        inputs=(BRIGADE_REPLAY, "pytest.ini"),
    ),
    Check(
        "brigade-scripts",
        *(
            command
            for tool in BRIGADE_TOOLS
            for path in (
                f"{BRIGADE_SCRIPTS}/{tool}.py",
                f"{BRIGADE_SCRIPTS}/tests/test_{tool}.py",
            )
            for command in (*ruff(path), pyright(path, TOMLKIT, MARKDOWN_IT))
        ),
        pytest(
            tuple(f"{BRIGADE_SCRIPTS}/tests/test_{tool}.py" for tool in BRIGADE_TOOLS)
        ),
        inputs=(
            *(f"{BRIGADE_SCRIPTS}/{tool}.py" for tool in BRIGADE_TOOLS),
            f"{BRIGADE_SCRIPTS}/tests",
            "pytest.ini",
        ),
    ),
    Check(
        "qa-loop",
        *ruff(QA_LOOP),
        pyright(QA_LOOP),
        pytest(f"{QA_LOOP}/tests", parallel=False),
    ),
    Check(
        "distill",
        *ruff(f"{ANDY_MODE}/scripts/distill"),
        pytest(f"{ANDY_MODE}/scripts/distill/tests"),
    ),
    Check(
        "tavily",
        pytest("authoring/andy/tavily/scripts/tests", HTTPX, RESPX),
    ),
    Check(
        "transcript",
        pytest(
            f"{TRANSCRIPT}/scripts/tests",
            HTTPX,
            "yt-dlp==2026.7.4",
            RICH,
        ),
        # Its doc test checks the flags these files pass to transcript
        reads=("justfile", "authoring/verify-loops/verify-transcript/SKILL.md"),
    ),
    Check(
        "verify-transcript",
        pytest(f"{VERIFY_TRANSCRIPT}/scripts/tests"),
    ),
    # The free features run the branch's transcript CLI, so a contract change
    # its verifier missed fails here; the paid real summary stays out of the default run
    Check(
        "verify-transcript-free",
        uv_run(f"{VERIFY_TRANSCRIPT}/scripts/verify_transcript.py", "verify"),
        reads=(TRANSCRIPT,),
    ),
    Check(
        "poteto-mode",
        pytest(f"{POTETO_MODE}/tests"),
    ),
    Check(
        "poteto-mode-ts",
        bun("install", POTETO_MODE, "--frozen-lockfile"),
        Suite(bun("run", POTETO_MODE, "test")),
        bun("run", POTETO_MODE, "typecheck"),
    ),
    Check(
        "verify-video-archive",
        *ruff(VIDEO_ARCHIVE),
        pyright(VIDEO_ARCHIVE),
        pytest(f"{VIDEO_ARCHIVE}/tests"),
    ),
    Check("storytelling", pytest(f"{ANDY_MODE}/scripts/storytelling/tests")),
    Check(
        "headless",
        *ruff(HEADLESS),
        pyright(HEADLESS),
        pytest(f"{HEADLESS}/tests"),
    ),
    Check(
        "writing-for-agents",
        *ruff(f"{WRITING_FOR_AGENTS}/scripts"),
        pyright(f"{WRITING_FOR_AGENTS}/scripts"),
        pytest(f"{WRITING_FOR_AGENTS}/scripts/tests"),
        uv_run(f"{WRITING_FOR_AGENTS}/scripts/validate_skill.py", WRITING_FOR_AGENTS),
    ),
    Check("evals"),
    Check(
        "image-creator",
        *ruff(IMAGE_CREATOR),
        pyright(IMAGE_CREATOR, PILLOW),
        pytest(f"{IMAGE_CREATOR}/tests", PILLOW),
    ),
    Check("mermaid", pytest("authoring/andy/mermaid/scripts/tests")),
    Check(
        "pele",
        *ruff(PELE),
        pyright(PELE, PLAYWRIGHT, PILLOW),
        pytest(f"{PELE}/tests", PLAYWRIGHT, PILLOW),
    ),
]

# The one batch that runs every selected repository test module
REPO_TESTS = "repository-tests"

SHARED_TEST_READS = {
    "scripts/_cli.py",
    "scripts/_common.py",
    "pytest.ini",
    "scripts/tests/conftest.py",
}


def is_plain(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return bool(parts) and not {"..", "/"} & set(parts) and "/".join(parts) == path


def validate_registry(checks: list[Check]) -> None:
    """Refuse a registry that would pass without checking what it should: an empty
    one, a row with nothing or two things to run, a declared path that
    is gone, two rows with one name, or a repository test module without its one row."""
    if not checks:
        raise ScriptError("CHECKS names no check; restore its rows")
    for check in checks:
        kinds = (check.commands, check.test_path, check.name == "evals")
        if sum(map(bool, kinds)) != 1:
            raise ScriptError(
                f"{check.name} needs either commands or a test module; fix its row"
            )
        if check.inputs and (check.reads or not check.commands):
            raise ScriptError(
                f"{check.name}: only a row of commands without reads= can have inputs="
            )
        # Git names a changed file by its plain path from the root, and in_scope()
        # compares the text: a renamed path or a trailing slash never matches one
        declared = (*check.inputs, *check.reads)
        if odd := [p for p in declared if not is_plain(p)]:
            raise ScriptError(
                f"{check.name} declares {', '.join(map(repr, odd))}; "
                "write each path from the root, without ./, .., or a trailing slash"
            )
        if gone := [p for p in declared if not (ROOT / p).exists()]:
            raise ScriptError(
                f"{check.name} declares paths that are gone: {', '.join(gone)}; "
                "update its row in scripts/check.py"
            )
    names = Counter([REPO_TESTS, *(check.name for check in checks)])
    if shared := sorted(name for name, count in names.items() if count > 1):
        raise ScriptError(f"two checks share a name: {', '.join(shared)}; rename one")
    discovered = {
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "scripts/tests").glob("test_*.py")
    }
    registered = Counter(check.test_path for check in checks if check.test_path)
    missing = sorted(discovered - registered.keys())
    stale = sorted(registered.keys() - discovered)
    duplicate = sorted(path for path, count in registered.items() if count != 1)
    if missing or stale or duplicate:
        details = "; ".join(
            f"{label}: {', '.join(paths)}"
            for label, paths in (
                ("unregistered repository tests", missing),
                ("missing repository tests", stale),
                ("duplicate repository tests", duplicate),
            )
            if paths
        )
        raise ScriptError(f"test check registry is incomplete; {details}")


class Failure(NamedTuple):
    output: str
    cause: str = ""
    command: Command = ()


# SIGINT first, like Ctrl-C: pytest then removes its folders and closes its browsers.
# The sum stays under _common.GRACE, after which signoff kills this script
STOP_STEPS = ((signal.SIGINT, 5.0), (signal.SIGTERM, 3.0), (signal.SIGKILL, 0.0))


class Crew:
    """The commands running now, each in a process group of its own, so an
    interrupt ends all of them with what they started."""

    def __init__(self) -> None:
        self.live: set[subprocess.Popen[str]] = set()
        self.lock = threading.Lock()
        self.stopping = threading.Event()

    def run(
        self, command: Command, cwd: Path, env: dict[str, str], stream: bool
    ) -> tuple[int, str]:
        """Exit code and output of one command; a streamed one returns no output."""
        # A file, not a pipe: a process the command leaves behind cannot hold it open
        with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as output:
            # stop() sees every process this starts, or this sees stop()
            with self.lock:
                if self.stopping.is_set():
                    raise InterruptedError(f"stopped before {command[0]}")
                process = subprocess.Popen(
                    command,
                    cwd=cwd,
                    env=env,
                    # Reading the terminal from a background group would suspend it
                    stdin=subprocess.DEVNULL,
                    stdout=sys.stderr if stream else output,
                    stderr=None if stream else subprocess.STDOUT,
                    text=True,
                    process_group=0,
                )
                self.live.add(process)
            process.wait()
            with self.lock:
                self.live.discard(process)
            output.seek(0)
            return process.returncode, output.read()

    def stop(self) -> None:
        with self.lock:
            self.stopping.set()
            left = list(self.live)
        for number, patience in STOP_STEPS:
            for process in left:
                send(process, number, group=True)
            deadline = time.monotonic() + patience
            while left and time.monotonic() < deadline:
                time.sleep(0.05)
                left = [process for process in left if group_lives(process.pid)]

    def place(self, folder: Path, count: int) -> IO[str] | None:
        """Wait for one of the `count` places in `folder`, held until the file closes
        or its holder dies; None where a sandbox forbids writing there."""
        waited = False
        while not self.stopping.is_set():
            for index in range(count):
                try:
                    place = (folder / str(index)).open("w")
                except OSError:
                    return None
                try:
                    fcntl.flock(place, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    return place
                except BlockingIOError:
                    place.close()
            if not waited:
                log.info("wait for a place: other checks of this clone are running")
                waited = True
            self.stopping.wait(0.2)
        raise InterruptedError("stopped while it waited for a place")


def group_lives(leader: int) -> bool:
    try:
        os.killpg(leader, 0)
    except (ProcessLookupError, PermissionError):  # macOS: only zombies are left
        return False
    return True


def cores() -> int:
    if sys.platform == "linux":
        return len(os.sched_getaffinity(0))
    return os.cpu_count() or 1


def places() -> Path:
    """The folder every worktree of this clone shares, so that checks started in
    several of them add up to the load of one run."""
    git = run_git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=ROOT)
    folder = Path(git.stdout.strip() or ROOT / ".git") / "check-places"
    with suppress(OSError):
        folder.mkdir(exist_ok=True)
    return folder


def running_threads() -> float:
    """How many threads want a core right now, on average over a second."""
    try:
        samples = []
        for _ in range(10):
            running = Path("/proc/loadavg").read_text(encoding="ascii").split()[3]
            samples.append(int(running.partition("/")[0]))
            time.sleep(0.1)
        return sum(samples) / len(samples)
    except FileNotFoundError:  # macOS: only the last minute's average
        return os.getloadavg()[0]


@contextmanager
def workspace(check: Check) -> Iterator[Path]:
    """Where a check runs: the repository, or a copy of its declared inputs alone."""
    if not check.inputs:
        yield ROOT
        return
    with tempfile.TemporaryDirectory(prefix="check-") as folder:
        for path in check.inputs:
            source, target = ROOT / path, Path(folder, path)
            target.parent.mkdir(parents=True, exist_ok=True)
            # A link out of the inputs then dangles, instead of hiding what it reads
            if source.is_dir():
                shutil.copytree(source, target, symlinks=True)
            else:
                shutil.copy2(source, target)
        yield Path(folder)


def failure(
    check: Check, cwd: Path, temporary: str, crew: Crew, workers: int, verbose: bool
) -> Failure | None:
    """Run one check in `cwd`: None when it passes, else the failing command and its
    output, or why it could not start. A verbose run streams the output instead."""
    for command in check.commands:
        log.info("==> %s: %s", check.name, shlex.join(command))
        started = time.monotonic()
        # Test suites create repositories; a hook's Git context must not
        # redirect their git calls. Validators may need GIT_INDEX_FILE.
        env = {
            k: v
            for k, v in os.environ.items()
            if not isinstance(command, Suite)
            or not k.startswith("GIT_")
            or k == "GIT_NO_REPLACE_OBJECTS"
        }
        env["TMPDIR"] = temporary
        # What pytest's `-n auto` starts
        env.setdefault("PYTEST_XDIST_AUTO_NUM_WORKERS", str(workers))
        try:
            returncode, output = crew.run(command, cwd, env, stream=verbose)
        except OSError as exc:
            return Failure(
                "",
                f": {command[0]} could not start: {exc}; "
                "check the tool is installed and executable",
            )
        log.debug(
            "%s: exited %d after %.1fs",
            check.name,
            returncode,
            time.monotonic() - started,
        )
        if returncode != 0:
            where = " in a copy of its declared inputs" if check.inputs else ""
            return Failure(output.replace(str(cwd), str(ROOT)), where, command)
    return None


def run_checks(checks: list[Check], verbose: bool) -> dict[str, Failure | None]:
    """Run the checks side by side, those marked `alone` first; the outcome of each by name."""
    if not checks:
        return {}
    folder = places()
    count = max(1, cores() // 4)
    crew = Crew()
    # A closed terminal no longer reaches the commands, which left its process group
    if signal.getsignal(signal.SIGHUP) is signal.SIG_DFL:
        signal.signal(signal.SIGHUP, lambda *_: os.kill(os.getpid(), signal.SIGTERM))

    def outcome(check: Check) -> Failure | None:
        with crew.place(folder, count) or nullcontext():
            if not check.alone:
                # The suites that run together start about one worker per core. More
                # made tests with short deadlines fail, and took longer
                workers = cores() // count + 1
            else:
                workers = BROWSERS if running_threads() < cores() else 1
            try:
                with workspace(check) as cwd:
                    return failure(check, cwd, temporary, crew, workers, verbose)
            except OSError as exc:
                return Failure("", f": cannot copy its declared inputs: {exc}")

    results: dict[str, Failure | None] = {}

    def collect(names: dict[Future[Failure | None], str]) -> None:
        left = set(names)
        while left:
            # A signal that lands just before a wait is handled only once it ends
            done, left = wait(left, timeout=0.2, return_when=FIRST_COMPLETED)
            for future in done:
                name = names[future]
                found = results[name] = future.result()
                # Not in the threads: an interrupt gets through a blocked stderr
                if found and found.command and not verbose:
                    print(f"==> {name}: {shlex.join(found.command)}", file=sys.stderr)
                    replay(found.output)

    alone = [check for check in checks if check.alone]
    # Test suites first: they last longest, and none should start last on its own
    others = sorted(
        (check for check in checks if not check.alone),
        key=lambda check: not any(isinstance(c, Suite) for c in check.commands),
    )
    # pytest keeps its last runs in TMPDIR, so the checks get one that goes away with this run
    with (
        tempfile.TemporaryDirectory(
            prefix="check-", ignore_cleanup_errors=True
        ) as temporary,
        ThreadPoolExecutor(1 if verbose else count) as pool,
    ):
        try:
            for check in alone:
                collect({pool.submit(outcome, check): check.name})
            collect({pool.submit(outcome, check): check.name for check in others})
            return results
        except BaseException:
            crew.stop()
            raise


def changed() -> list[str] | None:
    """Files this branch changes against origin/main, committed or not; None when git cannot tell."""
    base = run_git("merge-base", "HEAD", "origin/main", cwd=ROOT)
    if base.returncode != 0:
        return None
    # -z keeps git from quoting names with spaces or non-ASCII characters
    diff = run_git(
        "diff", "--name-only", "--no-renames", "-z", base.stdout.strip(), cwd=ROOT
    )
    untracked = run_git("ls-files", "-z", "--others", "--exclude-standard", cwd=ROOT)
    if diff.returncode != 0 or untracked.returncode != 0:
        return None
    return [path for path in f"{diff.stdout}\0{untracked.stdout}".split("\0") if path]


def eval_files(paths: list[str] | None) -> list[Path]:
    """Existing authoring scenarios affected by any input in their evals folder."""
    files = sorted((ROOT / "authoring").rglob("evals.json"))
    if paths is None or EVAL_RUNNER in paths or "scripts/check.py" in paths:
        return files
    return [
        file
        for file in files
        if any(
            path == prefix or path.startswith(f"{prefix}/")
            for path in paths
            for prefix in (
                file.parent.relative_to(ROOT).as_posix(),
                f"skills/{file.parent.parent.name}/evals",
            )
        )
    ]


def check_evals(paths: list[str] | None) -> None:
    """Use the runner's real loader without CLI prerequisites or run setup."""
    files = eval_files(paths)
    if not files:
        return
    spec = importlib.util.spec_from_file_location(
        "_check_eval_runner", ROOT / EVAL_RUNNER
    )
    if spec is None or spec.loader is None:
        raise ScriptError(f"cannot load {EVAL_RUNNER}; restore the scenario loader")
    runner = importlib.util.module_from_spec(spec)
    previous = sys.modules.get(spec.name)
    sys.modules[spec.name] = runner
    errors: list[str] = []
    try:
        spec.loader.exec_module(runner)
        for file in files:
            try:
                runner.load_scenarios(file.parent, [])
            except runner.ScriptError as error:
                errors.extend(str(message) for message in error.args)
            except (OSError, UnicodeError) as error:
                errors.append(f"{file}: {error}; restore the scenario file")
    finally:
        if previous is None:
            sys.modules.pop(spec.name, None)
        else:
            sys.modules[spec.name] = previous
    if errors:
        raise ScriptError(*errors)


def in_scope(checks: list[Check]) -> list[Check]:
    """Every repository check, and each skill check whose skill the change touches."""
    paths = changed()
    if paths is None or "scripts/check.py" in paths:
        return checks
    all_repo_tests = bool(SHARED_TEST_READS.intersection(paths)) or any(
        path.startswith("scripts/tests/") and not Path(path).name.startswith("test_")
        for path in paths
    )
    scoped: list[Check] = []
    for check in checks:
        if check.name == "evals":
            if eval_files(paths):
                scoped.append(check)
            continue
        if check.test_path:
            watched = (check.test_path, *check.reads)
            if (
                check.cheap
                or all_repo_tests
                or any(
                    path == item or path.startswith(f"{item}/")
                    for path in paths
                    for item in watched
                )
            ):
                scoped.append(check)
            else:
                log.info("skip %s: no change under %s", check.name, ", ".join(watched))
            continue
        skills = check.skills()
        watched = sorted({*(check.inputs or skills), *check.reads})
        if not (check.inputs or skills) or any(
            path == w or path.startswith(f"{w}/") for path in paths for w in watched
        ):
            scoped.append(check)
        else:
            log.info("skip %s: no change under %s", check.name, ", ".join(watched))
    return scoped


def repo_batch(checks: list[Check]) -> Command:
    paths = tuple(check.test_path for check in checks if check.test_path)
    return pytest(paths, parallel=any(not check.cheap for check in checks))


# pytest's summary line for a failed test, or for a test whose setup failed
FAILED_TEST = re.compile(
    r"^(?:FAILED|ERROR) (scripts/tests/test_\w+\.py)::", re.MULTILINE
)


# pytest's summary line for a module it could not collect, which names no test
COLLECTION_ERROR = re.compile(r"^ERROR scripts/tests/test_\w+\.py(?!::)", re.MULTILINE)


def failed_tests(output: str, tests: list[Check]) -> list[Check]:
    """The modules pytest's summary names, or every module when it cannot tell:
    after a collection error, which its summary names without a test, or a
    verbose run."""
    if COLLECTION_ERROR.search(output):
        return tests
    named = set(FAILED_TEST.findall(output))
    found = [test for test in tests if test.test_path in named]
    return found if found and len(found) == len(named) else tests


def verdict(args: argparse.Namespace) -> dict[str, Any]:
    validate_registry(CHECKS)
    selected = [check for check in CHECKS if not args.only or check.name in args.only]
    if args.list:
        repo_tests = [check for check in selected if check.test_path]
        if repo_tests:
            log.info("repository-tests: %s", shlex.join(repo_batch(repo_tests)))
        for check in selected:
            if check.test_path:
                continue
            for command in check.commands:
                log.info("%s: %s", check.name, shlex.join(command))
        return {"checks": [check.name for check in selected]}
    if not args.only and not args.sweep:
        selected = in_scope(selected)

    failed: list[str] = []
    repo_tests = [check for check in selected if check.test_path]
    ran_repo_tests = False
    batch = Check(REPO_TESTS, repo_batch(repo_tests))
    results = run_checks(
        ([batch] if repo_tests else [])
        + [check for check in selected if check.commands],
        args.verbose,
    )
    for check in selected:
        if check.name == "evals":
            try:
                check_evals(None if args.only or args.sweep else changed())
            except ScriptError as error:
                failed.extend(
                    f"evals failed: {message}; rerun: just check --only evals"
                    for message in error.args
                )
            except Exception as error:
                log.debug("evals loader failed", exc_info=True)
                failed.append(
                    f"evals failed: {EVAL_RUNNER}: {type(error).__name__}: {error}; "
                    "restore the loader; rerun: just check --only evals"
                )
            continue
        if check.test_path:
            if ran_repo_tests:
                continue
            ran_repo_tests = True
            result = results[batch.name]
            if result is not None:
                rerun = " ".join(
                    f"--only {test.name}"
                    for test in failed_tests(result.output, repo_tests)
                )
                failed.append(
                    f"repository-tests failed{result.cause}; rerun: just check {rerun}"
                )
            continue
        result = results[check.name]
        if result is not None:
            failed.append(
                f"{check.name} failed{result.cause}; rerun: just check --only {check.name}"
            )

    if args.verbose:
        # A later passing child can also leave its streamed output unterminated.
        print(file=sys.stderr)
    if failed:
        raise ScriptError(*failed)
    return {}


def main(argv: list[str] | None = None) -> int:
    parser = Parser(
        prog="just check",
        description="Run the checks required for current changes and PR signoff",
        epilog=EPILOG,
        exit_codes=EXIT_CODES,
    )
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument(
        "--only",
        action="append",
        choices=[check.name for check in CHECKS],
        metavar="NAME",
        help="run only this named check, even when its inputs did not change; repeat for more (see --list)",
    )
    scope.add_argument(
        "--sweep",
        action="store_true",
        help="run every check, including unrelated skill and command tests; use for release or diagnosis",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="answer with the check names and exit; -v adds their commands on stderr",
    )
    return run_script(parser, verdict, argv, debug="CHECK_DEBUG")


if __name__ == "__main__":
    raise SystemExit(main())
