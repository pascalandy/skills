"""`scripts/check_refusals.py`, driven through the command on Markdown files.

The guard fixtures come from the probes of issue #1190: a revision check that
stops a block under `set -eu` without a word, and its fix that says why.
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "check_refusals.py"

CASES = """\
<!-- refusal: changed expect="Stop: revision changed" REVISION=newer -->
<!-- success: same REVISION=reviewed -->
"""

# Probe 1 of #1190: the failed test stops the block and prints nothing
SILENT = """\
```bash
set -eu
test "$REVISION" = reviewed
sudo systemctl start backup
echo launched
```
"""

# Probe 2 of #1190: the same guard says why it stops
ANNOUNCED = """\
```bash
set -eu
echo checking
test "$REVISION" = reviewed || { echo "Stop: revision changed" >&2; exit 1; }
sudo systemctl start backup
echo launched
```
"""


def command(*args: str) -> list[str]:
    return ["uv", "run", "--quiet", str(SCRIPT), *args]


def run(
    *args: str, cwd: Path | None = None, stdin: str | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command(*args),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        cwd=cwd,
        input=stdin,
        timeout=120,
    )


def answer(result: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    """The JSON answer: all of stdout on success, the last stderr line otherwise."""
    if result.returncode == 0:
        assert result.stdout.count("\n") == 1, result.stdout
        return json.loads(result.stdout)
    assert result.stdout == ""
    return json.loads(result.stderr.splitlines()[-1])


def fiche(tmp_path: Path, text: str, name: str = "fiche.md") -> Path:
    path = tmp_path / name
    path.write_text(f"# Fiche\n\nRun this block.\n\n{text}", encoding="utf-8")
    return path


def failed(result: subprocess.CompletedProcess[str]) -> dict[str, dict[str, Any]]:
    assert result.returncode == 1
    return {each["case"]: each for each in answer(result)["failed"]}


def test_a_silent_refusal_is_rejected_with_its_exit_code_and_output(
    tmp_path: Path,
) -> None:
    result = run(str(fiche(tmp_path, CASES + SILENT)))

    found = failed(result)
    assert list(found) == ["changed"]
    assert found["changed"] | {"file": None} == {
        "file": None,
        "line": 7,
        "case": "changed",
        "kind": "refusal",
        "reason": "exited 1 without printing 'Stop: revision changed'",
        "exit": 1,
        "stdout": "",
        "stderr": "",
        "privileged": [],
    }
    assert "without printing 'Stop: revision changed'" in answer(result)["errors"][0]


def test_a_refusal_that_says_why_passes_and_the_success_reaches_the_action(
    tmp_path: Path,
) -> None:
    result = run(str(fiche(tmp_path, CASES + ANNOUNCED)))

    assert answer(result) == {"ok": True, "cases": 2}


def test_a_refusal_that_prints_only_progress_fails(tmp_path: Path) -> None:
    # "checking" is a progress line, not the explanation the case expects
    block = ANNOUNCED.replace(
        '{ echo "Stop: revision changed" >&2; exit 1; }', "exit 1"
    )
    assert block != ANNOUNCED

    found = failed(run(str(fiche(tmp_path, CASES + block))))

    assert list(found) == ["changed"]
    assert found["changed"]["stdout"] == "checking\n"
    assert found["changed"]["reason"] == (
        "exited 1 without printing 'Stop: revision changed'"
    )


def test_a_refusal_whose_explanation_is_on_stdout_passes(tmp_path: Path) -> None:
    block = ANNOUNCED.replace(
        '"Stop: revision changed" >&2', '"Stop: revision changed"'
    )
    assert block != ANNOUNCED

    assert answer(run(str(fiche(tmp_path, CASES + block)))) == {"ok": True, "cases": 2}


def test_a_refusal_that_reaches_the_privileged_command_fails(tmp_path: Path) -> None:
    block = ANNOUNCED.replace("|| {", "|| true; {").replace("exit 1; }", "true; }")

    found = failed(run(str(fiche(tmp_path, CASES + block))))

    assert found["changed"]["reason"] == "reached sudo on refusal"
    assert found["changed"]["privileged"] == ["sudo systemctl start backup"]
    assert found["changed"]["exit"] == 0


def test_a_success_the_guard_blocks_fails(tmp_path: Path) -> None:
    block = ANNOUNCED.replace("= reviewed ||", "= approved ||")

    found = failed(run(str(fiche(tmp_path, CASES + block))))

    assert list(found) == ["same"]
    assert found["same"]["reason"] == "exited 1"
    assert "Stop: revision changed" in found["same"]["stderr"]


def test_a_success_that_never_reaches_the_privileged_command_fails(
    tmp_path: Path,
) -> None:
    block = ANNOUNCED.replace("sudo systemctl start backup\n", "")

    found = failed(run(str(fiche(tmp_path, CASES + block))))

    assert found["same"]["reason"] == "exited 0 without reaching a privileged command"


def test_a_named_privileged_command_gets_the_stub(tmp_path: Path) -> None:
    text = (
        "<!-- privileged: systemctl -->\n"
        + CASES
        + ANNOUNCED.replace("sudo systemctl", "systemctl")
    )

    assert answer(run(str(fiche(tmp_path, text)))) == {"ok": True, "cases": 2}


def test_a_refusal_that_says_why_but_exits_0_fails(tmp_path: Path) -> None:
    block = ANNOUNCED.replace("exit 1; }", "exit 0; }")
    assert block != ANNOUNCED

    found = failed(run(str(fiche(tmp_path, CASES + block))))

    assert list(found) == ["changed"]
    assert found["changed"]["reason"] == "exited 0 instead of refusing"


def test_sudo_keeps_its_stub_when_the_block_names_other_commands(
    tmp_path: Path,
) -> None:
    # A sudo found on PATH stands in for the machine's own sudo
    machine = tmp_path / "machine"
    machine.mkdir()
    ran = tmp_path / "machine-sudo-ran"
    sudo = machine / "sudo"
    sudo.write_text(f"#!/bin/sh\ntouch '{ran}'\n", encoding="utf-8")
    sudo.chmod(0o755)
    text = "<!-- privileged: systemctl -->\n" + CASES + ANNOUNCED

    result = subprocess.run(
        command(str(fiche(tmp_path, text))),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        env={**os.environ, "PATH": f"{machine}{os.pathsep}{os.environ['PATH']}"},
        timeout=120,
    )

    assert answer(result) == {"ok": True, "cases": 2}
    assert not ran.exists()


def test_a_block_without_a_refusal_case_is_rejected(tmp_path: Path) -> None:
    text = "<!-- success: same REVISION=reviewed -->\n" + ANNOUNCED

    result = run(str(fiche(tmp_path, text)))

    assert result.returncode == 1
    assert "has no refusal case" in answer(result)["errors"][0]


def test_a_block_without_a_success_case_is_rejected(tmp_path: Path) -> None:
    text = '<!-- refusal: changed expect="Stop" REVISION=newer -->\n' + ANNOUNCED

    result = run(str(fiche(tmp_path, text)))

    assert result.returncode == 1
    assert "has no success case" in answer(result)["errors"][0]


def test_every_block_of_a_file_needs_its_cases(tmp_path: Path) -> None:
    text = CASES + ANNOUNCED + "\nThen this one.\n\n```sh\nsudo reboot\n```\n"

    result = run(str(fiche(tmp_path, text)))

    assert result.returncode == 1
    assert [error.split(": ", 1)[1] for error in answer(result)["errors"]] == [
        (
            'the block has no refusal case; add <!-- refusal: NAME expect="Stop: why" '
            "VAR=value --> above it"
        ),
        "the block has no success case; add <!-- success: NAME VAR=value --> above it",
    ]


def test_a_file_without_a_command_block_is_rejected(tmp_path: Path) -> None:
    result = run(str(fiche(tmp_path, "```text\nnot a command\n```\n")))

    assert result.returncode == 1
    assert "has no ```bash or ```sh block" in answer(result)["errors"][0]


def test_an_empty_file_is_rejected_naming_it(tmp_path: Path) -> None:
    path = tmp_path / "empty.md"
    path.write_text("", encoding="utf-8")

    result = run(str(path))

    assert result.returncode == 1
    assert answer(result)["errors"][0].startswith(f"{path} has no")


@pytest.mark.parametrize(
    ("comment", "words"),
    [
        ("<!-- refusal: -->", "starts with its name"),
        ("<!-- refusal: changed REVISION -->", "is not VAR=value"),
        ("<!-- refusal: changed 1X=a -->", "is not VAR=value"),
        ('<!-- refusal: changed REVISION="newer -->', "does not parse"),
        ("<!-- privileged: /usr/bin/sudo -->", "bare name"),
        (
            "<!-- refusal: quiet REVISION=newer -->",
            "refusal case 'quiet' has no expect",
        ),
        ("<!-- refusal: quiet expect= -->", "refusal case 'quiet' has no expect"),
        (
            '<!-- refusal: quiet expect=" " -->',
            "refusal case 'quiet' has a blank expect",
        ),
        ("<!-- success: done expect=Stop -->", "only a refusal case takes"),
        (
            "<!-- refusal: twice expect=Stop A=1 A=2 -->",
            "case 'twice' sets A twice",
        ),
        (
            "<!-- refusal: twice expect=Stop expect=Other -->",
            "case 'twice' sets expect twice",
        ),
        ("<!-- refusal: own expect=Stop PATH=/bin -->", "sets PATH, which the runner"),
        ("<!-- refusal: own expect=Stop HOME=/root -->", "sets HOME, which the runner"),
        ("<!-- refusal: own expect=Stop TMPDIR=/tmp -->", "sets TMPDIR, which the"),
        ("<!-- success: own BASH_ENV=/x -->", "sets BASH_ENV, which the runner"),
    ],
    ids=[
        "no-name",
        "no-equals",
        "bad-variable",
        "open-quote",
        "privileged-path",
        "refusal-without-expect",
        "empty-expect",
        "blank-expect",
        "success-with-expect",
        "variable-twice",
        "expect-twice",
        "own-path",
        "own-home",
        "own-tmpdir",
        "own-bash-env",
    ],
)
def test_a_malformed_comment_is_rejected_with_its_line(
    tmp_path: Path, comment: str, words: str
) -> None:
    result = run(str(fiche(tmp_path, f"{comment}\n{CASES}{ANNOUNCED}")))

    assert result.returncode == 1
    error = answer(result)["errors"][0]
    assert ":5: " in error
    assert words in error


def test_a_case_named_twice_is_rejected(tmp_path: Path) -> None:
    text = "<!-- refusal: same expect=Stop REVISION=other -->\n" + CASES + ANNOUNCED

    result = run(str(fiche(tmp_path, text)))

    assert result.returncode == 1
    assert "case 'same' is named twice" in answer(result)["errors"][0]


def test_a_case_before_a_block_of_another_language_is_rejected(
    tmp_path: Path,
) -> None:
    result = run(str(fiche(tmp_path, CASES + "```python\nprint(1)\n```\n")))

    assert result.returncode == 1
    assert "not ```python" in answer(result)["errors"][0]


def test_a_case_after_the_last_block_is_rejected(tmp_path: Path) -> None:
    result = run(str(fiche(tmp_path, CASES + ANNOUNCED + CASES)))

    assert result.returncode == 1
    assert "has no ```bash block after it" in answer(result)["errors"][0]


@pytest.mark.parametrize(
    "fence",
    ["> ```bash", ">```sh", "- ```bash", "1. ```bash", "  ```bash", "    ```sh"],
    ids=["quote", "quote-tight", "list", "ordered-list", "indent-2", "indent-4"],
)
def test_a_shell_fence_inside_a_quote_list_or_indent_is_rejected_before_any_run(
    tmp_path: Path, fence: str
) -> None:
    marker = tmp_path / "ran"
    checked = ANNOUNCED.replace("echo checking", f"touch {marker}")
    hidden = f"\nAnd this one.\n\n{fence}\nsudo reboot\n```\n"

    result = run(str(fiche(tmp_path, CASES + checked + hidden)))

    assert result.returncode == 1
    error = answer(result)["errors"][0]
    # CASES and ANNOUNCED fill lines 5 to 13; the hidden fence is on line 17
    assert error.startswith(f"{tmp_path / 'fiche.md'}:17: ")
    assert "inside a block quote, a list or an indent" in error
    assert not marker.exists()


def test_a_blank_expect_is_rejected_before_a_silent_refusal_can_pass(
    tmp_path: Path,
) -> None:
    # The refusal prints only a space and a newline, which a blank expect matches
    marker = tmp_path / "ran"
    text = (
        '<!-- refusal: quiet expect=" " REVISION=newer -->\n'
        "<!-- success: same REVISION=reviewed -->\n"
        "```bash\n"
        f"touch {marker}\n"
        'test "$REVISION" = reviewed || { echo " "; exit 1; }\n'
        "sudo true\n"
        "```\n"
    )

    result = run(str(fiche(tmp_path, text)))

    assert result.returncode == 1
    assert answer(result)["errors"] == [
        (
            f"{tmp_path / 'fiche.md'}:5: refusal case 'quiet' has a blank expect; "
            "name the explanation the block prints, such as "
            '<!-- refusal: quiet expect="Stop: why" -->'
        )
    ]
    assert not marker.exists()


def test_an_unclosed_fence_ends_with_its_list_item_and_the_next_shell_fence_is_rejected(
    tmp_path: Path,
) -> None:
    # The text fence of the first item ends with that item, so the bash fence
    # of the second item is a real one, nested in the list
    marker = tmp_path / "ran"
    checked = ANNOUNCED.replace("echo checking", f"touch {marker}")
    hidden = (
        "\nThen:\n\n"
        "- read this\n"
        "  ```text\n"
        "  notes\n"
        "- run this\n"
        "  ```bash\n"
        "  sudo reboot\n"
        "  ```\n"
    )

    result = run(str(fiche(tmp_path, CASES + checked + hidden)))

    assert result.returncode == 1
    error = answer(result)["errors"][0]
    # CASES and ANNOUNCED fill lines 5 to 13; the bash fence is on line 21
    assert error.startswith(f"{tmp_path / 'fiche.md'}:21: the ```bash fence ")
    assert "inside a block quote, a list or an indent" in error
    assert not marker.exists()


def test_a_shell_fence_line_inside_a_quoted_text_block_is_text(tmp_path: Path) -> None:
    quoted = "> ````text\n> ```bash\n> > ```sh\n> ````\n\n"

    result = run(str(fiche(tmp_path, quoted + CASES + ANNOUNCED)))

    assert answer(result) == {"ok": True, "cases": 2}


@pytest.mark.parametrize(
    "text",
    [
        "> <!-- refusal: hidden expect=Stop -->\n",
        "- <!-- refusal: hidden expect=Stop -->\n",
        "Before <!-- refusal: hidden expect=Stop --> the block.\n",
        "    <!-- refusal: hidden expect=Stop -->\n\n",
        '    <!-- refusal: hidden expect="Stop now" -->\n\n',
        "<!-- refusal: hidden\n     expect=Stop -->\n",
        "Before <!-- refusal: hidden\nexpect=Stop --> the block.\n",
        "    <!-- refusal: hidden\n     expect=Stop -->\n\n",
        "<!--\nrefusal: hidden expect=Stop -->\n",
        "    <!--\n    refusal: hidden expect=Stop -->\n\n",
    ],
    ids=[
        "quote",
        "list",
        "paragraph",
        "indented",
        "indented-line-separator",
        "two-lines",
        "two-lines-paragraph",
        "two-lines-indented",
        "opener-alone",
        "opener-alone-indented",
    ],
)
def test_a_case_comment_the_checker_would_not_read_is_rejected(
    tmp_path: Path, text: str
) -> None:
    result = run(str(fiche(tmp_path, f"{text}\n{CASES}{ANNOUNCED}")))

    assert result.returncode == 1
    error = answer(result)["errors"][0]
    assert error.startswith(f"{tmp_path / 'fiche.md'}:5: the refusal comment sits")
    assert "so it is not read" in error


def test_a_comment_in_a_paragraph_names_its_own_line(tmp_path: Path) -> None:
    text = "Before the block,\nthen <!-- refusal: hidden expect=Stop --> here.\n\n"

    result = run(str(fiche(tmp_path, f"{text}{CASES}{ANNOUNCED}")))

    assert result.returncode == 1
    error = answer(result)["errors"][0]
    assert error.startswith(f"{tmp_path / 'fiche.md'}:6: the refusal comment sits")


@pytest.mark.parametrize(
    "named", ["", "<!-- privileged: systemctl -->\n"], ids=["default", "named"]
)
def test_a_privileged_command_called_by_path_is_rejected_before_any_run(
    tmp_path: Path, named: str
) -> None:
    marker = tmp_path / "ran"
    block = ANNOUNCED.replace("echo checking", f"touch {marker}").replace(
        "sudo systemctl", "/usr/bin/sudo systemctl"
    )

    result = run(str(fiche(tmp_path, named + CASES + block)))

    assert result.returncode == 1
    assert "calls sudo by path" in answer(result)["errors"][0]
    assert not marker.exists()


def test_a_quoted_value_with_spaces_reaches_the_block(tmp_path: Path) -> None:
    text = (
        '<!-- refusal: wrong expect="Stop: host is other host" HOST="other host" -->\n'
        "<!-- success: right HOST='backup host' -->\n"
        "```bash\n"
        'test "$HOST" = "backup host" || { echo "Stop: host is $HOST" >&2; exit 1; }\n'
        "sudo true\n"
        "```\n"
    )

    assert answer(run(str(fiche(tmp_path, text)))) == {"ok": True, "cases": 2}


def test_each_case_runs_in_its_own_sandbox(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A temporary folder behind a link, as /var is on macOS
    (tmp_path / "real").mkdir()
    (tmp_path / "link").symlink_to(tmp_path / "real")
    monkeypatch.setenv("TMPDIR", str(tmp_path / "link"))
    text = (
        CASES + "```bash\n" + 'echo "$HOME|$TMPDIR|$PWD|$(command -v sudo)"\n' + "```\n"
    )

    found = failed(run(str(fiche(tmp_path, text))))

    home, temporary, work, stub = found["same"]["stdout"].strip().split("|")
    root = Path(home).parent
    assert (home, temporary, work, stub) == (
        str(root / "home"),
        str(root / "tmp"),
        str(root / "work"),
        str(root / "stubs" / "sudo"),
    )
    assert home != os.environ["HOME"]
    assert not root.exists()
    assert found["changed"]["stdout"].strip().split("|")[0] != home


def test_a_case_past_the_timeout_fails_and_its_processes_end(tmp_path: Path) -> None:
    # The PID file stays in the case's own TMPDIR; tee shows it on stdout
    text = (
        "<!-- refusal: slow expect=Stop -->\n"
        "<!-- success: same -->\n"
        "```bash\n"
        'sleep 60 & echo "$!" | tee "$TMPDIR/pid"\n'
        "wait\n"
        "sudo true\n"
        "```\n"
    )
    started = time.monotonic()

    found = failed(run("--timeout", "1", str(fiche(tmp_path, text))))

    assert time.monotonic() - started < 30
    assert found["slow"]["reason"] == "timed out after 1s"
    assert found["slow"]["exit"] is None
    assert found["same"]["reason"] == "timed out after 1s"
    assert sorted(each.name for each in tmp_path.iterdir()) == ["fiche.md"]
    for case in found.values():
        pid = int(case["stdout"])
        with pytest.raises(ProcessLookupError):
            os.kill(pid, 0)


@pytest.mark.skipif(shutil.which("setsid") is None, reason="needs setsid")
def test_a_process_that_left_the_case_and_holds_its_output_cannot_hang_the_checker(
    tmp_path: Path,
) -> None:
    # setsid moves the sleep out of the case's process group, so the stop
    # cannot end it, and it keeps the case's stdout and stderr open
    text = (
        "<!-- refusal: escaped expect=Stop HANG=1 -->\n"
        "<!-- success: same HANG=0 -->\n"
        "```bash\n"
        'if [ "$HANG" = 1 ]; then\n'
        '  setsid sleep 30 & echo "pid $!"\n'
        "  wait\n"
        "fi\n"
        "sudo true\n"
        "```\n"
    )
    started = time.monotonic()

    found = failed(run("--timeout", "1", str(fiche(tmp_path, text))))

    elapsed = time.monotonic() - started
    pid = int(found["escaped"]["stdout"].split()[1])
    with contextlib.suppress(ProcessLookupError):
        os.kill(pid, signal.SIGKILL)
    assert elapsed < 20
    assert list(found) == ["escaped"]
    assert found["escaped"]["reason"] == "timed out after 1s"
    assert found["escaped"]["exit"] is None


def test_an_interrupt_exits_130_and_ends_the_case(tmp_path: Path) -> None:
    pids = tmp_path / "pids"
    text = (
        f"<!-- refusal: slow expect=Stop PIDS={pids} -->\n"
        "<!-- success: same -->\n"
        "```bash\n"
        'sleep 60 & echo $! >> "$PIDS"\n'
        "wait\n"
        "sudo true\n"
        "```\n"
    )
    checker = subprocess.Popen(
        command("--timeout", "60", str(fiche(tmp_path, text))),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    deadline = time.monotonic() + 60
    while not pids.exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    os.killpg(checker.pid, signal.SIGINT)
    stdout, stderr = checker.communicate(timeout=60)

    assert (checker.returncode, stdout) == (130, "")
    assert json.loads(stderr.splitlines()[-1])["errors"] == ["interrupted"]
    pid = int(pids.read_text(encoding="utf-8").split()[0])
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


def test_a_file_named_with_a_leading_dash_is_read_as_a_file(tmp_path: Path) -> None:
    fiche(tmp_path, CASES + ANNOUNCED, name="-fiche.md")

    result = run("--", "-fiche.md", cwd=tmp_path)

    assert answer(result) == {"ok": True, "cases": 2}


def test_a_dash_reads_the_file_from_stdin(tmp_path: Path) -> None:
    result = run("-", stdin=CASES + SILENT)

    assert failed(result)["changed"]["file"] == "-"


def test_several_files_are_checked_together(tmp_path: Path) -> None:
    good = fiche(tmp_path, CASES + ANNOUNCED, name="good.md")
    bad = fiche(tmp_path, CASES + SILENT, name="bad.md")

    found = failed(run(str(good), str(bad)))

    assert [each["file"] for each in found.values()] == [str(bad)]


def test_bytes_that_are_not_utf8_are_refused(tmp_path: Path) -> None:
    path = tmp_path / "fiche.md"
    path.write_bytes(b"# Fiche \xff\n")

    result = run(str(path))

    assert result.returncode == 1
    assert "not UTF-8" in answer(result)["errors"][0]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_an_unreadable_file_is_refused(tmp_path: Path) -> None:
    path = fiche(tmp_path, CASES + ANNOUNCED)
    path.chmod(0)
    try:
        result = run(str(path))
    finally:
        path.chmod(0o644)

    assert result.returncode == 1
    assert "not readable" in answer(result)["errors"][0]


def test_a_missing_file_is_refused(tmp_path: Path) -> None:
    result = run(str(tmp_path / "absent.md"))

    assert result.returncode == 1
    assert "does not exist" in answer(result)["errors"][0]


@pytest.mark.parametrize(
    "args",
    [[], ["--timeout", "0", "fiche.md"], ["--no-such-flag", "fiche.md"], ["-", "-"]],
    ids=["no-file", "zero-timeout", "unknown-flag", "stdin-twice"],
)
def test_bad_usage_exits_2(args: list[str]) -> None:
    result = run(*args, stdin="")

    assert result.returncode == 2
    assert answer(result)["help"] == "check_refusals.py --help"


def test_help_shows_the_format_examples_and_exit_codes() -> None:
    result = run("--help", "--no-such-flag")

    assert result.returncode == 0
    for words in ("<!-- refusal:", "examples:", "exit codes:"):
        assert words in result.stdout
