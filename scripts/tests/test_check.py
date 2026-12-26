"""Behavior checks for the CI verdict runner."""

from __future__ import annotations

import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

import _common
import check
import pytest
import skill_navigation
from check import Check
from conftest import commit, skill

FAIL = (sys.executable, "-c", "print('boom'); raise SystemExit(3)")
MARK = (sys.executable, "-c", "open('ran', 'w').close()")
TALK = (sys.executable, "-c", "print('child says hi')")
OK = '{"ok":true}\n'


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(check, "ROOT", tmp_path)
    return tmp_path


def verdict(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    checks: list[Check],
    *argv: str,
) -> tuple[int, str, str]:
    """Run main() over `checks`; children write straight to the captured descriptors."""
    monkeypatch.setattr(check, "CHECKS", checks)
    code = check.main(list(argv))
    stdout, stderr = capfd.readouterr()
    return code, stdout, stderr


def test_a_failure_reports_its_output_and_rerun_without_stopping_later_checks(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    code, stdout, stderr = verdict(
        monkeypatch, capfd, [Check("broken", FAIL, MARK), Check("later", MARK)]
    )

    assert (code, stdout) == (1, "")
    assert "boom" in stderr
    assert stderr.endswith(
        '{"ok":false,"errors":["broken failed; rerun: just check --only broken"]}\n'
    )
    assert (root / "ran").exists(), "the later check must still run"


def test_only_runs_the_named_checks_and_success_answers_ok(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    checks = [Check("broken", FAIL), Check("fine", MARK)]

    assert verdict(monkeypatch, capfd, checks, "--only", "fine") == (0, OK, "")


def test_a_missing_tool_keeps_prior_failures_and_runs_later_checks(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    missing = str(root / "absent-tool")
    code, stdout, stderr = verdict(
        monkeypatch,
        capfd,
        [
            Check("broken", (sys.executable, "-c", "raise SystemExit(1)")),
            Check("missing", (missing,)),
            Check("later", MARK),
        ],
    )

    assert (code, stdout) == (1, "")
    errors = json.loads(stderr.splitlines()[-1])["errors"]
    assert len(errors) == 2
    assert errors[0] == "broken failed; rerun: just check --only broken"
    assert errors[1].startswith(f"missing failed: {missing} could not start:")
    assert errors[1].endswith(
        "; check the tool is installed and executable; rerun: just check --only missing"
    )
    assert (root / "ran").exists(), "a missing tool must not stop later checks"


def test_verbose_streams_each_command_on_stderr_and_keeps_stdout_for_the_answer(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    code, stdout, stderr = verdict(monkeypatch, capfd, [Check("talk", TALK)], "-v")

    assert (code, stdout) == (0, OK)
    assert stderr.startswith("==> talk: ")
    assert "child says hi\n" in stderr


@pytest.mark.parametrize(
    ("args", "tail"),
    [((), False), (("--verbose",), False), (("--verbose",), True)],
    ids=["quiet", "verbose", "verbose-passing-tail"],
)
def test_a_failed_checks_unterminated_output_leaves_the_answer_on_its_own_line(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    args: tuple[str, ...],
    tail: bool,
) -> None:
    broken = (
        sys.executable,
        "-c",
        "import sys; sys.stdout.write('fatal: broken'); raise SystemExit(1)",
    )
    checks = [Check("broken", broken)]
    if tail:
        checks.append(
            Check("passing", (sys.executable, "-c", "print('passing tail', end='')"))
        )
    code, stdout, stderr = verdict(monkeypatch, capfd, checks, *args)

    assert (code, stdout) == (1, "")
    assert json.loads(stderr.splitlines()[-1]) == {
        "ok": False,
        "errors": ["broken failed; rerun: just check --only broken"],
    }
    assert "fatal: broken" in stderr


def test_a_successful_verbose_run_keeps_its_answer_after_an_unterminated_child(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    passing = (sys.executable, "-c", "print('passing tail', end='')")
    code, stdout, stderr = verdict(
        monkeypatch, capfd, [Check("passing", passing)], "-v"
    )

    assert (code, stdout) == (0, OK)
    assert stderr.endswith("passing tail\n")


def test_list_answers_the_names_and_verbose_adds_commands_on_stderr(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    checks = [Check("fine", MARK), Check("talk", TALK)]

    code, stdout, stderr = verdict(monkeypatch, capfd, checks, "--list", "-v")

    assert (code, stdout) == (0, '{"ok":true,"checks":["fine","talk"]}\n')
    assert stderr.splitlines()[0].startswith(f"fine: {sys.executable} -c ")


def touch(marker: str, *paths: str) -> tuple[str, ...]:
    """A command that leaves `marker` behind and names `paths` the way a check names its skill."""
    return (sys.executable, "-c", f"open({marker!r}, 'w').close()", *paths)


def test_a_skill_check_runs_only_when_the_change_touches_its_skill(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    for name in ("alpha", "beta", "gamma"):
        skill(root / "authoring/content", name)
    commit(root)
    subprocess.run(
        ["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=root, check=True
    )
    (root / "authoring/content/alpha/SKILL.md").write_text("# alpha\n\nnew\n")
    (root / "authoring/content/gamma/résumé.md").write_text("new\n")
    checks = [
        Check("repo", touch("repo-ran")),
        Check("alpha", touch("alpha-ran", "authoring/content/alpha/scripts/tests")),
        Check("beta", touch("beta-ran", "authoring/content/beta")),
        Check("gamma", touch("gamma-ran", "authoring/content/gamma")),
        Check(
            "reader",
            touch("reader-ran", "authoring/content/beta"),
            reads=("authoring/content/alpha",),
        ),
    ]

    assert verdict(monkeypatch, capfd, checks) == (0, OK, "")
    assert sorted(p.name for p in root.glob("*-ran")) == [
        "alpha-ran",
        "gamma-ran",
        "reader-ran",
        "repo-ran",
    ]

    assert verdict(monkeypatch, capfd, checks, "--sweep") == (0, OK, "")
    assert (root / "beta-ran").exists()


@pytest.fixture
def evals_repo(root: Path) -> Path:
    """A private repository using the real scenario loader and no agent CLIs."""
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    runner = "authoring/matt/writing-for-agents/scripts/run_evals.py"
    target = root / runner
    target.parent.mkdir(parents=True)
    shutil.copyfile(Path(check.__file__).resolve().parent.parent / runner, target)
    for name in ("alpha", "beta"):
        package = skill(root / "authoring/content", name)
        (package / "evals").mkdir()
        (package / "evals/evals.json").write_text(
            json.dumps([{"query": "Go.", "setup": ["touch setup-must-not-run"]}]),
            encoding="utf-8",
        )
    publish_base(root, "notes.txt")
    return root


def test_evals_check_uses_the_real_loader_without_prerequisites_or_execution(
    evals_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    path = evals_repo / "authoring/content/alpha/evals/evals.json"
    path.write_text(
        json.dumps([{"query": "Valid."}, {"query": "Bad.", "setup": "copy a fixture"}]),
        encoding="utf-8",
    )

    def forbidden(*args, **kwargs):
        raise AssertionError("validation must not probe CLIs or start any process")

    monkeypatch.setattr(shutil, "which", forbidden)
    monkeypatch.setattr(subprocess.Popen, "__init__", forbidden)
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    before = set(evals_repo.rglob("*"))
    code, stdout, stderr = verdict(
        monkeypatch, capfd, [Check("evals")], "--only", "evals"
    )

    assert (code, stdout) == (1, "")
    errors = json.loads(stderr.splitlines()[-1])["errors"]
    assert "scenario 2" in str(errors) and str(path) in str(errors)
    assert "setup must be a list of shell commands" in str(errors)
    assert set(evals_repo.rglob("*")) == before

    path.write_text(json.dumps([{"query": "Go.", "setup": ["touch forbidden"]}]))
    assert verdict(monkeypatch, capfd, [Check("evals")], "--only", "evals") == (
        0,
        OK,
        "",
    )
    assert set(evals_repo.rglob("*")) == before


@pytest.mark.parametrize(
    "case", ["utf8", "latin1", "missing", "syntax", "missing-loader"]
)
def test_evals_failures_preserve_prior_errors_and_run_later_checks(
    evals_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    case: str,
) -> None:
    alpha = evals_repo / "authoring/content/alpha/evals/evals.json"
    beta = evals_repo / "authoring/content/beta/evals/evals.json"
    alpha.write_bytes(
        json.dumps([{"query": "café"}], ensure_ascii=False).encode(
            "latin1" if case == "latin1" else "utf8"
        )
    )
    beta.write_text('[{"query":"Go.","setup":"prose"}]', encoding="utf-8")
    runner = evals_repo / check.EVAL_RUNNER
    if case == "missing":
        runner.unlink()
    elif case == "syntax":
        runner.write_text("invalid Python!\n", encoding="utf-8")
    elif case == "missing-loader":
        runner.write_text(
            runner.read_text(encoding="utf-8").replace(
                "def load_scenarios(", "def absent_scenarios(", 1
            ),
            encoding="utf-8",
        )
    code, stdout, stderr = verdict(
        monkeypatch,
        capfd,
        [Check("before", FAIL), Check("evals"), Check("after", MARK)],
        "--sweep",
    )

    assert (code, stdout) == (1, "")
    errors = json.loads(stderr.splitlines()[-1])["errors"]
    assert "before failed; rerun: just check --only before" in errors
    assert (evals_repo / "ran").is_file()
    if case in ("utf8", "latin1"):
        assert str(beta) in str(errors)
        assert (str(alpha) in str(errors)) is (case == "latin1")
    else:
        assert check.EVAL_RUNNER in str(errors)


@pytest.mark.parametrize(
    ("change", "args", "expected"),
    [
        ("fixture", (), ("alpha",)),
        ("unrelated", (), ()),
        ("runner", (), ("alpha", "beta")),
        ("sweep", ("--sweep",), ("alpha", "beta", "new-skill")),
        ("only", ("--only", "evals"), ("alpha", "beta")),
        ("deleted", (), ()),
        ("renamed", (), ("renamed",)),
    ],
)
def test_evals_routing_reads_changed_inputs_and_discovers_all_when_requested(
    evals_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    change: str,
    args: tuple[str, ...],
    expected: tuple[str, ...],
) -> None:
    authoring = evals_repo / "authoring/content"
    for name in ("alpha", "beta"):
        (authoring / name / "evals/evals.json").write_text(
            json.dumps([{"query": "Go.", "setup": "prose"}]), encoding="utf-8"
        )
    commit(evals_repo)
    subprocess.run(
        ["git", "update-ref", "refs/remotes/origin/main", "HEAD"],
        cwd=evals_repo,
        check=True,
    )
    if change == "fixture":
        (authoring / "alpha/evals/fixture.txt").write_text(
            "changed\n", encoding="utf-8"
        )
    elif change == "runner":
        runner = evals_repo / "authoring/matt/writing-for-agents/scripts/run_evals.py"
        runner.write_text(
            runner.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8"
        )
    elif change == "sweep":
        target = skill(authoring, "new-skill") / "evals"
        target.mkdir()
        (target / "evals.json").write_text('[{"query":"Go.","setup":"prose"}]')
    elif change == "deleted":
        (authoring / "alpha/evals/evals.json").unlink()
    elif change == "renamed":
        (authoring / "alpha").rename(authoring / "renamed")
    else:
        (evals_repo / "notes.txt").write_text("changed\n", encoding="utf-8")

    code, stdout, stderr = verdict(monkeypatch, capfd, [Check("evals")], *args)

    assert (code, stdout) == ((1, "") if expected else (0, OK)), stderr
    if expected:
        errors = json.loads(stderr.splitlines()[-1])["errors"]
        for name in expected:
            assert str(authoring / name / "evals/evals.json") in str(errors)
        for name in {"alpha", "beta", "renamed", "new-skill"} - set(expected):
            assert str(authoring / name / "evals/evals.json") not in str(errors)


def test_evals_registry_row_follows_writing_for_agents() -> None:
    names = [row.name for row in check.CHECKS]
    assert names.index("evals") == names.index("writing-for-agents") + 1


@pytest.fixture
def routing_repo(root: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    tests = root / "scripts/tests"
    tests.mkdir(parents=True)
    bin_dir = root / "bin"
    bin_dir.mkdir()
    fake_uvx = bin_dir / "uvx"
    fake_uvx.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "with Path('pytest-calls').open('a', encoding='utf-8') as log:\n"
        "    log.write(json.dumps(sys.argv[1:]) + '\\n')\n"
        "with Path('child-environments').open('a', encoding='utf-8') as log:\n"
        "    log.write(json.dumps({k: v for k, v in os.environ.items() "
        "if k.startswith('GIT_') or k == 'CHECK_KEEP'}) + '\\n')\n"
        "if os.environ.get('FAKE_PYTEST_EXIT'):\n"
        "    print(os.environ.get('FAKE_PYTEST_OUTPUT', 'batch boom'))\n"
        "    raise SystemExit(1)\n",
        encoding="utf-8",
    )
    fake_uvx.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    return root


def repository_checks(root: Path, *names: str) -> list[Check]:
    checks = []
    for name in names:
        path = f"scripts/tests/test_{name.replace('-', '_')}.py"
        (root / path).write_text("", encoding="utf-8")
        checks.append(Check(f"test-{name}", test_path=path))
    return checks


def registered_checks(root: Path, *names: str) -> list[Check]:
    checks = [
        row
        for row in check.CHECKS
        if row.test_path and (not names or row.name in names)
    ]
    for row in checks:
        assert row.test_path is not None
        target = root / row.test_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("", encoding="utf-8")
        for path in row.reads:
            if Path(path).suffix or path == "justfile":
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).touch()
            else:
                (root / path).mkdir(parents=True, exist_ok=True)
    return checks


def pytest_calls(root: Path) -> list[list[str]]:
    return [
        json.loads(line)
        for line in (root / "pytest-calls").read_text(encoding="utf-8").splitlines()
    ]


@pytest.mark.parametrize("runner", ["pytest", "bun"])
@pytest.mark.parametrize("no_replace", [None, "1"])
def test_suites_drop_inherited_git_context_but_keep_exact_history_and_validators_index(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    runner: str,
    no_replace: str | None,
) -> None:
    index = routing_repo / "alternate-index"
    (routing_repo / "staged-only.txt").write_text("staged\n", encoding="utf-8")
    subprocess.run(
        ["git", "add", "staged-only.txt"],
        cwd=routing_repo,
        env={**os.environ, "GIT_INDEX_FILE": str(index)},
        check=True,
    )
    inherited = {
        "GIT_DIR": str(routing_repo / ".git"),
        "GIT_INDEX_FILE": str(index),
        "GIT_AUTHOR_NAME": "inherited author",
        "GIT_TEST_SENTINEL": "inherited",
    }
    for name, value in inherited.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("GIT_NO_REPLACE_OBJECTS", raising=False)
    if no_replace is not None:
        inherited["GIT_NO_REPLACE_OBJECTS"] = no_replace
        monkeypatch.setenv("GIT_NO_REPLACE_OBJECTS", no_replace)
    monkeypatch.setenv("CHECK_KEEP", "kept")
    if runner == "bun":
        shutil.copyfile(routing_repo / "bin/uvx", routing_repo / "bin/pnpm")
        (routing_repo / "bin/pnpm").chmod(0o755)
        row = next(row for row in check.CHECKS if row.name == "poteto-mode-ts")
        suite = next(command for command in row.commands if command[-1] == "test")
    else:
        suite = check.pytest("scripts/tests")
    validator = (
        sys.executable,
        "-c",
        (
            "import pathlib, subprocess; pathlib.Path('staged-files').write_text("
            "subprocess.check_output(['git', 'ls-files', '--cached'], text=True))"
        ),
    )

    assert verdict(
        monkeypatch,
        capfd,
        [Check("validator", validator), Check("suite", suite)],
        "--sweep",
    ) == (0, OK, "")
    assert (routing_repo / "staged-files").read_text(
        encoding="utf-8"
    ) == "staged-only.txt\n"
    expected = {"CHECK_KEEP": "kept"}
    if no_replace is not None:
        expected["GIT_NO_REPLACE_OBJECTS"] = no_replace
    assert (
        json.loads((routing_repo / "child-environments").read_text(encoding="utf-8"))
        == expected
    )
    assert all(os.environ[name] == value for name, value in inherited.items())


def test_selected_html_mode_installs_its_pinned_browser_before_other_commands(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    shutil.copyfile(routing_repo / "bin/uvx", routing_repo / "bin/uv")
    (routing_repo / "bin/uv").chmod(0o755)
    html = next(row for row in check.CHECKS if row.name == "html-mode")

    assert verdict(monkeypatch, capfd, [html], "--only", "html-mode") == (0, OK, "")
    assert pytest_calls(routing_repo)[0] == [
        "--from",
        check.PLAYWRIGHT,
        "playwright",
        "install",
        "chromium-headless-shell",
    ]


@pytest.mark.parametrize("args", [(), ("--only", "other"), ("--list",)])
def test_unselected_or_listed_html_mode_runs_no_browser_install(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    args: tuple[str, ...],
) -> None:
    skill(routing_repo / "authoring/andy", "html-mode")
    html = next(row for row in check.CHECKS if row.name == "html-mode")
    publish_base(routing_repo, "notes.txt")

    code, stdout, stderr = verdict(
        monkeypatch, capfd, [html, Check("other", MARK)], *args
    )

    assert (code, stderr) == (0, "")
    assert json.loads(stdout)["ok"] is True
    assert not (routing_repo / "pytest-calls").exists()
    assert (routing_repo / "ran").exists() is (args != ("--list",))


def publish_base(root: Path, path: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("old\n", encoding="utf-8")
    commit(root)
    subprocess.run(
        ["git", "update-ref", "refs/remotes/origin/main", "HEAD"],
        cwd=root,
        check=True,
    )
    target.write_text("new\n", encoding="utf-8")


def test_selected_repository_modules_run_in_one_pytest_batch(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    checks = repository_checks(routing_repo, "alpha", "beta")
    code, stdout, stderr = verdict(
        monkeypatch, capfd, checks, "--only", "test-alpha", "--only", "test-beta"
    )

    assert (code, stdout, stderr) == (0, OK, "")
    assert pytest_calls(routing_repo) == [
        [
            "--python",
            "3.11",
            "--from",
            "pytest@9.1.1",
            "--with",
            "pytest-xdist==3.8.0",
            "pytest",
            "-W",
            "error",
            "-r",
            "fE",
            "-n",
            "auto",
            "scripts/tests/test_alpha.py",
            "scripts/tests/test_beta.py",
        ]
    ]


def script(path: Path, requires: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# /// script\n# {requires}\n# ///\n", encoding="utf-8")


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("scripts", "3.13"),
        ("scripts/alpha.py", "3.10"),
        ("scripts/undeclared", "3.11"),
    ],
    ids=["highest-in-folder", "single-file", "no-minimum"],
)
def test_pyright_targets_the_highest_declared_minimum_under_its_path(
    root: Path, path: str, expected: str
) -> None:
    script(root / "scripts/alpha.py", 'requires-python = ">=3.10"')
    script(root / "scripts/nested/helper.py", 'requires-python = ">=3.12, >=3.13"')
    script(root / "scripts/undeclared/helper.py", 'requires-python = "~=3.10"')

    command = check.pyright(path)

    assert command[command.index("--pythonversion") + 1] == expected
    assert command[-1] == path


def test_the_typecheck_row_keeps_the_shared_cli_blocks_python_3_10_floor() -> None:
    row = next(row for row in check.CHECKS if row.name == "typecheck")
    command = next(
        command for command in row.commands if command[-1] == "scripts/_cli.py"
    )

    assert command[command.index("--pythonversion") + 1] == "3.10"


@pytest.mark.parametrize("system", ["Linux", "Darwin"])
def test_the_typecheck_row_reads_the_scripts_as_each_system_does(system: str) -> None:
    row = next(row for row in check.CHECKS if row.name == "typecheck")

    assert any(
        command[-3:] == ("--pythonplatform", system, "scripts")
        for command in row.commands
    )


@pytest.mark.parametrize(
    "requires",
    [
        'requires-python = ">=3.13"',
        '  requires-python = ">=3.13"',
        'requires-python = ">=3.13, >=3.11"',
    ],
    ids=["plain", "indented", "two-bounds"],
)
def test_a_skill_suite_runs_under_the_highest_minimum_its_own_scripts_declare(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    requires: str,
) -> None:
    scripts = routing_repo / "authoring/content/alpha/scripts"
    (scripts / "tests").mkdir(parents=True)
    script(scripts / "alpha.py", 'requires-python = ">=3.12"')
    script(scripts / "lib/helper.py", requires)
    (scripts / "nested/tests").mkdir(parents=True)
    script(scripts / "nested/nested.py", 'requires-python = ">=3.14"')
    checks = [
        Check("alpha", check.pytest("authoring/content/alpha/scripts/tests")),
        Check("nested", check.pytest("authoring/content/alpha/scripts/nested/tests")),
    ]

    assert verdict(
        monkeypatch, capfd, checks, "--only", "alpha", "--only", "nested"
    ) == (
        0,
        OK,
        "",
    )
    assert sorted(call[:2] for call in pytest_calls(routing_repo)) == [
        ["--python", "3.13"],
        ["--python", "3.14"],
    ]


@pytest.mark.parametrize("name", ["matt-mode", "poteto-mode", "verify-video-archive"])
def test_a_skill_suite_whose_scripts_declare_no_minimum_runs_under_python_3_11(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str], name: str
) -> None:
    code, stdout, stderr = verdict(
        monkeypatch, capfd, check.CHECKS, "--only", name, "--list", "-v"
    )

    assert (code, stdout) == (0, f'{{"ok":true,"checks":["{name}"]}}\n')
    assert [
        line.split(" --from ")[0] for line in stderr.splitlines() if "pytest@" in line
    ] == [f"{name}: uvx --python 3.11"]


def test_cheap_project_rules_run_on_every_default_check_without_xdist(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    checks = registered_checks(routing_repo)
    publish_base(routing_repo, "notes.txt")

    assert verdict(monkeypatch, capfd, checks) == (0, OK, "")
    assert pytest_calls(routing_repo) == [
        [
            "--python",
            "3.11",
            "--from",
            "pytest@9.1.1",
            "pytest",
            "-W",
            "error",
            "-r",
            "fE",
            "scripts/tests/test_commands.py",
            "scripts/tests/test_docs.py",
            "scripts/tests/test_skill_invocation.py",
        ]
    ]


@pytest.mark.parametrize(
    ("changed_path", "expected"),
    [
        (
            "scripts/compile_skills.py",
            [
                "scripts/tests/test_cli_contract.py",
                "scripts/tests/test_commands.py",
                "scripts/tests/test_docs.py",
                "scripts/tests/test_discover_skills.py",
                "scripts/tests/test_compile_skills.py",
                "scripts/tests/test_install_skills.py",
                "scripts/tests/test_skill_invocation.py",
                "scripts/tests/test_sync.py",
            ],
        ),
        (
            "scripts/install_skills.py",
            [
                "scripts/tests/test_cli_contract.py",
                "scripts/tests/test_commands.py",
                "scripts/tests/test_docs.py",
                "scripts/tests/test_discover_skills.py",
                "scripts/tests/test_install_skills.py",
                "scripts/tests/test_skill_invocation.py",
                "scripts/tests/test_sync.py",
            ],
        ),
        (
            "scripts/sync_private.py",
            [
                "scripts/tests/test_api_keys_validation.py",
                "scripts/tests/test_cli_contract.py",
                "scripts/tests/test_commands.py",
                "scripts/tests/test_docs.py",
                "scripts/tests/test_discover_skills.py",
                "scripts/tests/test_install_skills.py",
                "scripts/tests/test_skill_invocation.py",
                "scripts/tests/test_sync.py",
                "scripts/tests/test_sync_private.py",
            ],
        ),
        (
            "scripts/tests/test_sync.py",
            [
                "scripts/tests/test_cli_contract.py",
                "scripts/tests/test_commands.py",
                "scripts/tests/test_docs.py",
                "scripts/tests/test_skill_invocation.py",
                "scripts/tests/test_sync.py",
            ],
        ),
    ],
)
def test_repository_dependency_changes_select_their_test_modules(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    changed_path: str,
    expected: list[str],
) -> None:
    checks = registered_checks(routing_repo)
    publish_base(routing_repo, changed_path)

    assert verdict(monkeypatch, capfd, checks) == (0, OK, "")
    assert [
        arg for arg in pytest_calls(routing_repo)[0] if arg.startswith("scripts/tests/")
    ] == expected


@pytest.mark.parametrize(
    ("changed_path", "selected"),
    [
        ("authoring/andy/brigade-mode/playbooks/onigiri/onigiri.md", False),
        ("authoring/andy/brigade-mode/scripts/watch.py", True),
        ("authoring/andy/brigade-mode/scripts/tests/test_watch.py", True),
        ("authoring/andy/headless/SKILL.md", False),
        ("scripts/check.py", True),
        (None, True),
    ],
    ids=["playbook", "script", "test", "other-skill", "check-py", "no-origin-main"],
)
def test_brigade_scripts_runs_when_its_declared_inputs_change(
    routing_repo: Path, changed_path: str | None, selected: bool
) -> None:
    row = next(row for row in check.CHECKS if row.name == "brigade-scripts")
    skill(routing_repo / "authoring/andy", "brigade-mode")
    skill(routing_repo / "authoring/andy", "headless")
    if changed_path:
        publish_base(routing_repo, changed_path)

    assert (check.in_scope([row]) == [row]) is selected


@pytest.mark.parametrize("directory", skill_navigation.GLOSSARIES)
def test_navigation_runs_on_glossary_changes(
    monkeypatch: pytest.MonkeyPatch, directory: str
) -> None:
    row = next(row for row in check.CHECKS if row.name == "test-skill-navigation")
    monkeypatch.setattr(check, "changed", lambda: [f"{directory}/01-taxonomy.md"])
    assert check.in_scope([row]) == [row]


@pytest.mark.parametrize("args", [("--list",), ("--only", "test-known"), ()])
def test_unregistered_repository_test_fails_before_running_or_listing(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    args: tuple[str, ...],
) -> None:
    checks = repository_checks(routing_repo, "known")
    (routing_repo / "scripts/tests/test_new.py").write_text("", encoding="utf-8")

    assert verdict(monkeypatch, capfd, checks, *args) == (
        1,
        "",
        '{"ok":false,"errors":["test check registry is incomplete; unregistered repository tests: scripts/tests/test_new.py"]}\n',
    )


def test_duplicate_and_stale_registry_entries_fail_before_listing(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    checks = repository_checks(routing_repo, "known")
    checks.append(Check("test-copy", test_path="scripts/tests/test_known.py"))
    assert verdict(monkeypatch, capfd, checks, "--list") == (
        1,
        "",
        '{"ok":false,"errors":["test check registry is incomplete; duplicate repository tests: scripts/tests/test_known.py"]}\n',
    )

    checks.pop()
    (routing_repo / "scripts/tests/test_known.py").unlink()
    assert verdict(monkeypatch, capfd, checks, "--list") == (
        1,
        "",
        '{"ok":false,"errors":["test check registry is incomplete; missing repository tests: scripts/tests/test_known.py"]}\n',
    )


@pytest.mark.parametrize(
    "changed_path",
    [
        "scripts/_cli.py",
        "scripts/_common.py",
        "pytest.ini",
        "scripts/tests/conftest.py",
        "scripts/tests/helper.py",
    ],
)
def test_shared_test_dependencies_run_every_repository_module(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    changed_path: str,
) -> None:
    checks = registered_checks(routing_repo)
    publish_base(routing_repo, changed_path)

    assert verdict(monkeypatch, capfd, checks) == (0, OK, "")
    assert [
        arg for arg in pytest_calls(routing_repo)[0] if arg.startswith("scripts/tests/")
    ] == [row.test_path for row in checks]


def test_missing_origin_main_runs_every_repository_module(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    checks = registered_checks(routing_repo)

    assert verdict(monkeypatch, capfd, checks) == (0, OK, "")
    assert [
        arg for arg in pytest_calls(routing_repo)[0] if arg.startswith("scripts/tests/")
    ] == [row.test_path for row in checks]


def test_verbose_list_shows_the_actual_cheap_test_command(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    checks = registered_checks(routing_repo, "test-commands")

    assert verdict(
        monkeypatch, capfd, checks, "--only", "test-commands", "--list", "-v"
    ) == (
        0,
        '{"ok":true,"checks":["test-commands"]}\n',
        "repository-tests: uvx --python 3.11 --from pytest@9.1.1 pytest -W error -r fE scripts/tests/test_commands.py\n",
    )
    assert not (routing_repo / "pytest-calls").exists()


def test_failed_batch_names_an_executable_rerun_and_continues(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    checks = repository_checks(routing_repo, "alpha", "beta")
    checks.append(Check("later", MARK))
    monkeypatch.setenv("FAKE_PYTEST_EXIT", "1")

    code, stdout, stderr = verdict(monkeypatch, capfd, checks, "--sweep")

    assert (code, stdout) == (1, "")
    assert "batch boom" in stderr
    assert stderr.endswith(
        '{"ok":false,"errors":["repository-tests failed; rerun: just check --only test-alpha --only test-beta"]}\n'
    )
    assert (routing_repo / "ran").exists()


@pytest.mark.parametrize(
    ("summary", "rerun"),
    [
        (
            "FAILED scripts/tests/test_beta.py::test_one - assert 1 == 2",
            "--only test-beta",
        ),
        (
            "ERROR scripts/tests/test_alpha.py::test_one - OSError\n"
            + "FAILED scripts/tests/test_gamma.py::test_two - assert 1 == 2",
            "--only test-alpha --only test-gamma",
        ),
        (
            "ERROR scripts/tests/test_beta.py - ImportError\n"
            + "Interrupted: 1 error during collection",
            "--only test-alpha --only test-beta --only test-gamma",
        ),
        (
            "FAILED scripts/tests/test_alpha.py::test_one - assert False\n"
            + "ERROR scripts/tests/test_beta.py - ImportError\n"
            + "1 failed, 1 passed, 1 error",
            "--only test-alpha --only test-beta --only test-gamma",
        ),
        (
            "FAILED scripts/tests/test_beta.py::test_one - assert 1 == 2\n"
            + "FAILED scripts/tests/test_unknown.py::test_two - assert 1 == 2",
            "--only test-alpha --only test-beta --only test-gamma",
        ),
    ],
    ids=[
        "one",
        "error-and-failure",
        "collection-error",
        "failure-and-collection-error",
        "unknown-module",
    ],
)
def test_failed_batch_reruns_only_the_modules_pytest_names(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    summary: str,
    rerun: str,
) -> None:
    checks = repository_checks(routing_repo, "alpha", "beta", "gamma")
    monkeypatch.setenv("FAKE_PYTEST_EXIT", "1")
    monkeypatch.setenv("FAKE_PYTEST_OUTPUT", summary)

    code, stdout, stderr = verdict(monkeypatch, capfd, checks, "--sweep")

    assert (code, stdout) == (1, "")
    assert stderr.endswith(
        f'{{"ok":false,"errors":["repository-tests failed; rerun: just check {rerun}"]}}\n'
    )


def test_ambiguous_test_alias_is_rejected(
    routing_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    checks = repository_checks(routing_repo, "known")

    code, stdout, stderr = verdict(monkeypatch, capfd, checks, "--only", "test")

    assert (code, stdout) == (2, "")
    assert "invalid choice: 'test'" in stderr
    assert not (routing_repo / "pytest-calls").exists()


def test_a_test_that_warns_fails_its_check(tmp_path: Path) -> None:
    (tmp_path / "test_warns.py").write_text(
        "import warnings\n\ndef test_warns():\n    warnings.warn('stale call')\n",
        encoding="utf-8",
    )
    command = check.pytest("test_warns.py", parallel=False)
    flags = command[command.index("pytest") + 1 :]

    ran = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *flags],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert ran.returncode == 1
    assert "UserWarning: stale call" in ran.stdout


def test_checks_run_side_by_side(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(check, "cores", lambda: 8)
    meet = (
        "import sys, time, pathlib\n"
        "pathlib.Path(sys.argv[1]).touch()\n"
        "end = time.monotonic() + 30\n"
        "while not pathlib.Path(sys.argv[2]).exists():\n"
        "    assert time.monotonic() < end, 'the other check never started'\n"
        "    time.sleep(0.01)\n"
    )
    checks = [
        Check("one", (sys.executable, "-c", meet, "a", "b")),
        Check("two", (sys.executable, "-c", meet, "b", "a")),
    ]

    assert verdict(monkeypatch, capfd, checks) == (0, OK, "")


@pytest.mark.parametrize(("running", "browsers"), [(7.9, check.BROWSERS), (8.0, 1)])
def test_a_check_that_measures_time_runs_alone_with_one_browser_on_a_busy_machine(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    running: float,
    browsers: int,
) -> None:
    monkeypatch.setattr(check, "cores", lambda: 8)
    monkeypatch.setattr(check, "running_threads", lambda: running)
    monkeypatch.delenv("PYTEST_XDIST_AUTO_NUM_WORKERS", raising=False)
    timed = (
        "import os, pathlib, time\n"
        "time.sleep(0.5)\n"
        "assert not pathlib.Path('ran').exists(), 'another check ran meanwhile'\n"
        "pathlib.Path('browsers').write_text(os.environ['PYTEST_XDIST_AUTO_NUM_WORKERS'])\n"
    )
    checks = [
        Check("other", MARK),
        Check("timed", (sys.executable, "-c", timed), alone=True),
    ]

    assert verdict(monkeypatch, capfd, checks) == (0, OK, "")
    assert (root / "browsers").read_text() == str(browsers)
    assert (root / "ran").exists()


def test_no_check_leaves_a_temporary_file(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    outside = root / "outside"
    outside.mkdir()
    monkeypatch.setenv("TMPDIR", str(outside))
    monkeypatch.setattr(check.tempfile, "tempdir", None)
    leave = (
        "import pathlib, tempfile; pathlib.Path('ran').touch(); tempfile.mkdtemp(); "
    )
    checks = [
        Check(name, (sys.executable, "-c", leave + end))
        for name, end in (("passes", ""), ("fails", "raise SystemExit(3)"))
    ]

    assert verdict(monkeypatch, capfd, checks)[0] == 1
    assert (root / "ran").exists()
    assert list(outside.iterdir()) == []


# Starts a child of its own, then outlives the polite signals with it
STUBBORN = """\
import os, signal, subprocess, sys, time
for number in (signal.SIGINT, signal.SIGTERM):
    signal.signal(number, signal.SIG_IGN)
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
with open(sys.argv[1] + ".tmp", "w") as file:
    file.write(f"{os.getpid()} {child.pid}")
os.rename(sys.argv[1] + ".tmp", sys.argv[1])
time.sleep(60)
"""
DRIVER = """\
import signal, sys
signal.signal(signal.SIGHUP, signal.SIG_DFL)  # nohup hands down an ignored one
sys.path.insert(0, sys.argv[1])
import check
from pathlib import Path
check.ROOT = Path.cwd()
check.cores = lambda: 8
check.STOP_STEPS = [(number, wait / 10) for number, wait in check.STOP_STEPS]
row = lambda name: check.Check(name, (sys.executable, "-c", sys.argv[2], name + "-pids"))
check.CHECKS = [row(name) for name in ("one", "two", "queued")]
raise SystemExit(check.main(sys.argv[3:]))
"""


def wait_until(ready: Callable[[], bool], what: str) -> None:
    deadline = time.monotonic() + 30
    while not ready():
        assert time.monotonic() < deadline, what
        time.sleep(0.05)


def driven(repo: Path, *argv: str) -> subprocess.Popen[str]:
    """main() over three stubborn checks on an eight-core machine, so on two places."""
    return subprocess.Popen(
        [
            sys.executable,
            "-c",
            DRIVER,
            str(Path(check.__file__).parent),
            STUBBORN,
            *argv,
        ],
        cwd=repo,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def ended(process: subprocess.Popen[str]) -> tuple[str, str]:
    try:
        return process.communicate(timeout=30)
    finally:
        process.kill()


@pytest.mark.parametrize(
    ("number", "code"), [("SIGINT", 130), ("SIGTERM", 143), ("SIGHUP", 143)]
)
def test_an_interrupt_ends_every_running_check_and_starts_no_other(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, number: str, code: int
) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("TMPDIR", str(outside))
    process = driven(tmp_path)
    wait_until(lambda: len(list(tmp_path.glob("*-pids"))) == 2, "two checks never ran")

    # uv relays a Ctrl-C that the terminal already sent, so the signal comes twice
    process.send_signal(getattr(signal, number))
    process.send_signal(getattr(signal, number))
    stdout, stderr = ended(process)

    assert (process.returncode, stdout) == (code, "")
    assert json.loads(stderr.splitlines()[-1])["ok"] is False
    started = sorted(tmp_path.glob("*-pids"))
    assert [path.name for path in started] == ["one-pids", "two-pids"]
    for pid in " ".join(path.read_text() for path in started).split():
        wait_until(lambda pid=int(pid): not alive(pid), f"{pid} outlived the check")
    assert list(outside.iterdir()) == []


def test_an_interrupt_ends_a_run_that_waits_for_a_place(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path)], check=True)
    places = tmp_path / ".git/check-places"
    places.mkdir()
    with (places / "0").open("w") as first, (places / "1").open("w") as second:
        for place in (first, second):
            fcntl.flock(place, fcntl.LOCK_EX)
        process = driven(tmp_path, "-v")
        assert process.stderr is not None
        assert "wait for a place" in process.stderr.readline()
        process.send_signal(signal.SIGINT)
        _, stderr = ended(process)

    assert process.returncode == 130
    assert json.loads(stderr.splitlines()[-1])["ok"] is False
    assert not list(tmp_path.glob("*-pids"))


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


HOLDER = """\
import fcntl, sys, time
place = open(sys.argv[1], "w")
fcntl.flock(place, fcntl.LOCK_EX)
print("held", flush=True)
time.sleep(60)
"""


def test_a_run_waits_for_a_place_and_gets_that_of_a_killed_run(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    monkeypatch.setattr(check, "cores", lambda: 4)
    places = root / ".git/check-places"
    places.mkdir()
    holder = subprocess.Popen(
        [
            sys.executable,
            "-c",
            HOLDER,
            str(places / "0"),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    assert holder.stdout is not None and holder.stdout.readline() == "held\n"
    seen: list[bool] = []
    killer = threading.Timer(
        0.5, lambda: (seen.append((root / "ran").exists()), holder.kill())
    )
    killer.start()

    assert verdict(monkeypatch, capfd, [Check("waits", MARK)]) == (0, OK, "")
    holder.communicate(timeout=30)
    assert seen == [False], "the check ran while another run held the only place"


@pytest.mark.parametrize(
    "checks",
    [
        [],
        [Check("hollow")],
        [Check("both", FAIL, test_path="scripts/tests/test_both.py")],
    ],
    ids=["none", "no-command", "command-and-module"],
)
def test_a_registry_that_checks_nothing_is_refused(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    checks: list[Check],
) -> None:
    code, stdout, stderr = verdict(monkeypatch, capfd, checks)

    assert (code, stdout) == (1, "")
    assert "needs either commands" in stderr or "names no check" in stderr


def test_a_sandbox_that_forbids_the_shared_folder_still_runs_the_checks(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    (root / ".git/check-places").write_text("not a folder")

    assert verdict(monkeypatch, capfd, [Check("runs", MARK)]) == (0, OK, "")
    assert (root / "ran").exists()


@pytest.mark.parametrize("names", [("same", "same"), ("repository-tests", "other")])
def test_two_checks_with_one_name_are_refused(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    names: tuple[str, str],
) -> None:
    checks = [Check(names[0], FAIL), Check(names[1], MARK)]

    code, stdout, stderr = verdict(monkeypatch, capfd, checks)

    assert (code, stdout) == (1, "")
    assert f"two checks share a name: {names[0]}" in stderr
    assert not (root / "ran").exists()


def test_verbose_runs_one_check_at_a_time(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(check, "cores", lambda: 8)
    exclusive = "import os, time; os.mkdir('busy'); time.sleep(0.3); os.rmdir('busy')"
    checks = [Check(name, (sys.executable, "-c", exclusive)) for name in ("one", "two")]

    assert verdict(monkeypatch, capfd, checks, "-v")[:2] == (0, OK)


def test_a_crew_told_to_stop_starts_nothing(root: Path) -> None:
    crew = check.Crew()
    crew.stop()

    with pytest.raises(InterruptedError):
        crew.run(MARK, root, dict(os.environ), stream=False)
    assert not (root / "ran").exists()


def test_stopping_ends_before_signoff_kills_the_run() -> None:
    assert sum(wait for _, wait in check.STOP_STEPS) < _common.GRACE


def test_an_interrupt_gets_through_a_reader_that_stopped_reading(
    tmp_path: Path,
) -> None:
    program = """\
import sys
sys.path.insert(0, sys.argv[1])
import check
from pathlib import Path
check.ROOT = Path.cwd()
check.cores = lambda: 8
loud = "print('x' * 1_000_000); raise SystemExit(1)"
slow = "import os, time; open('pid', 'w').write(str(os.getpid())); time.sleep(60)"
check.CHECKS = [
    check.Check("loud", (sys.executable, "-c", loud)),
    check.Check("slow", (sys.executable, "-c", slow)),
]
raise SystemExit(check.main([]))
"""
    process = subprocess.Popen(
        [sys.executable, "-c", program, str(Path(check.__file__).parent)],
        cwd=tmp_path,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    pid = tmp_path / "pid"
    wait_until(lambda: pid.exists() and pid.read_text() != "", "slow never ran")
    # The first bytes prove that the replay started; the pipe then fills up
    assert process.stderr is not None and process.stderr.read(1) == "="

    def interrupted() -> bool:
        # A signal that lands just before the write blocks waits for the next one
        process.send_signal(signal.SIGINT)
        return not alive(int(pid.read_text()))

    wait_until(interrupted, "slow outlived the interrupt")
    ended(process)
    assert process.returncode == 130


@pytest.mark.parametrize("cores", [1, 2, 4, 8, 10, 20, 64])
def test_the_suites_that_run_together_share_the_cores(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    cores: int,
) -> None:
    monkeypatch.setattr(check, "cores", lambda: cores)
    monkeypatch.delenv("PYTEST_XDIST_AUTO_NUM_WORKERS", raising=False)
    tell = "import os; print(os.environ['PYTEST_XDIST_AUTO_NUM_WORKERS']); raise SystemExit(1)"
    checks = [Check("suite", (sys.executable, "-c", tell))]

    _, _, stderr = verdict(monkeypatch, capfd, checks)

    workers = int(stderr.splitlines()[-2])
    side_by_side = max(1, cores // 4)
    assert cores <= workers * side_by_side <= cores * 1.25 + 1


@pytest.mark.parametrize("args", [(), ("--sweep",), ("--only", "other"), ("--list",)])
@pytest.mark.parametrize("kind", ["inputs", "reads"])
def test_a_declared_path_that_is_gone_fails_every_run(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    kind: str,
    args: tuple[str, ...],
) -> None:
    paths = ("kept.py", "renamed.py")
    checks = [
        Check("other", MARK),
        Check("suite", MARK, inputs=paths)
        if kind == "inputs"
        else Check("suite", MARK, reads=paths),
    ]
    (root / "kept.py").touch()
    (root / "renamed.py").touch()
    assert verdict(monkeypatch, capfd, checks, *args)[0] == 0

    (root / "renamed.py").rename(root / "new-name.py")

    assert verdict(monkeypatch, capfd, checks, *args) == (
        1,
        "",
        '{"ok":false,"errors":["suite declares paths that are gone: renamed.py; update its row in scripts/check.py"]}\n',
    )


def test_a_check_with_declared_inputs_sees_nothing_else(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    (root / "tool/tests").mkdir(parents=True)
    (root / "tool/tests/data.txt").write_text("declared")
    (root / "forgotten.txt").write_text("undeclared")

    def reading(path: str) -> Check:
        program = f"print(open({path!r}).read()); open('written', 'w').close()"
        return Check("suite", (sys.executable, "-c", program), inputs=("tool",))

    assert verdict(monkeypatch, capfd, [reading("tool/tests/data.txt")]) == (0, OK, "")
    assert not (root / "written").exists(), "the check ran in the repository"
    code, _, stderr = verdict(monkeypatch, capfd, [reading("forgotten.txt")])
    assert code == 1
    assert "FileNotFoundError" in stderr
    assert json.loads(stderr.splitlines()[-1])["errors"] == [
        "suite failed in a copy of its declared inputs; rerun: just check --only suite"
    ]


def downloads(command: tuple[str, ...]) -> list[str]:
    """Every package a command names for uvx or pnpm dlx to fetch."""
    if command[:2] == ("pnpm", "dlx"):
        return [command[2]]
    if command[0] != "uvx":
        return []
    named: list[str] = []
    rest = iter(command[1:])
    for word in rest:
        if not word.startswith("-"):
            return named if "--from" in command else [*named, word]
        value = next(rest)
        named += [value] if word in ("--with", "--from") else []
    return named


def test_every_package_a_row_names_has_an_exact_version() -> None:
    found = {
        package
        for row in check.CHECKS
        for command in row.commands
        for package in downloads(command)
    }
    assert {check.RUFF, check.PYRIGHT, check.BUN, check.HTTPX} <= found
    assert [each for each in found if not re.search(r"(==|@)\d", each)] == []


def test_a_copy_that_fails_fails_its_check_alone(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    (root / "tool").mkdir()

    def full(*_args: object, **_options: object) -> None:
        raise OSError("no space left")

    monkeypatch.setattr(shutil, "copytree", full)
    checks = [Check("suite", MARK, inputs=("tool",)), Check("broken", FAIL)]

    code, _, stderr = verdict(monkeypatch, capfd, checks)
    assert code == 1
    assert json.loads(stderr.splitlines()[-1])["errors"] == [
        "suite failed: cannot copy its declared inputs: no space left; rerun: just check --only suite",
        "broken failed; rerun: just check --only broken",
    ]


def test_a_link_out_of_the_declared_inputs_fails(
    root: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    (root / "tool").mkdir()
    (root / "outside.txt").write_text("undeclared")
    (root / "tool/link.txt").symlink_to("../outside.txt")
    read = (sys.executable, "-c", "print(open('tool/link.txt').read())")

    assert verdict(monkeypatch, capfd, [Check("whole", read)])[0] == 0
    assert verdict(monkeypatch, capfd, [Check("suite", read, inputs=("tool",))])[0] == 1


@pytest.mark.parametrize("path", ["tool/", "./tool", "tool/../tool", ".", "", "/"])
@pytest.mark.parametrize("kind", ["inputs", "reads"])
def test_a_declared_path_that_no_change_can_match_is_refused(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    kind: str,
    path: str,
) -> None:
    (root / "tool").mkdir()
    row = (
        Check("suite", MARK, inputs=(path,))
        if kind == "inputs"
        else Check("suite", MARK, reads=(path,))
    )

    code, _, stderr = verdict(monkeypatch, capfd, [row])

    assert code == 1
    assert f"suite declares {path!r}" in json.loads(stderr)["errors"][0]


@pytest.mark.parametrize(
    "row",
    [
        Check("suite", MARK, inputs=("tool",), reads=("tool",)),
        Check("suite", inputs=("tool",), test_path="scripts/tests/test_suite.py"),
        Check("evals", inputs=("tool",)),
    ],
    ids=["reads", "test-module", "evals"],
)
def test_inputs_that_would_be_ignored_are_refused(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    row: Check,
) -> None:
    (root / "tool").mkdir()

    code, _, stderr = verdict(monkeypatch, capfd, [row])

    assert code == 1
    assert "can have inputs=" in stderr


def test_inputs_select_a_row_that_names_no_skill(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    row = Check("suite", MARK, inputs=("tool",))

    monkeypatch.setattr(check, "changed", lambda: ["notes.txt"])
    assert check.in_scope([row]) == []
    monkeypatch.setattr(check, "changed", lambda: ["tool/main.py"])
    assert check.in_scope([row]) == [row]
