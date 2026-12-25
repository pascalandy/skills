"""Exercise watch.py through its CLI with slot records, T3 returns and RWP QA cards."""

from __future__ import annotations

import fcntl
import json
import os
import signal
import subprocess
from pathlib import Path
from typing import Any

import pytest
import tomllib

SCRIPT = Path(__file__).resolve().parents[1] / "watch.py"

WATCH = """\
parentThreadId = "parent-1" # Head Chef
projectId = "project-1"
subject = "Wave 3"

[[slots]]
slot = "head-chef"
threadId = "parent-1"
projectId = "project-1"
lastReceivedPhase = "🍳"
hold = false
reportReceived = false

[[slots]]
slot = "qa-77"
threadId = "thread-77"
projectId = "project-1"
lastReceivedPhase = "queued"
hold = false
reportReceived = false

[[slots]]
slot = "qa-7"
threadId = "thread-7a"   # first QA thread
projectId = "project-1"
lastReceivedPhase = "🧪"
hold = false
reportReceived = false
replacedBy = "thread-7b"

[[slots]]
slot = "qa-7"
threadId = "thread-7b"
projectId = "project-1"
lastReceivedPhase = "🧪"
hold = false
reportReceived = false

[[planInputs]]
url = "https://github.com/example/widget/issues/7"
"""


def command(*args: str) -> list[str]:
    return ["uv", "run", "--quiet", str(SCRIPT), *args]


def run(
    *args: str, cwd: Path | None = None, timeout: float = 120
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command(*args),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        cwd=cwd,
        timeout=timeout,
    )


def answer(result: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    """The JSON answer: all of stdout on success, the last stderr line otherwise."""
    if result.returncode == 0:
        assert result.stdout.count("\n") == 1, result.stdout
        return json.loads(result.stdout)
    assert result.stdout == ""
    return json.loads(result.stderr.splitlines()[-1])


@pytest.fixture
def watch(tmp_path: Path) -> Path:
    path = tmp_path / "watch.toml"
    path.write_text(WATCH, encoding="utf-8")
    return path


def records(path: Path, slot: str) -> list[dict[str, Any]]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return [record for record in data["slots"] if record["slot"] == slot]


def test_a_set_changes_one_line_of_the_current_record(watch: Path) -> None:
    result = run("set", str(watch), "qa-7", "lastReceivedPhase=done")

    assert answer(result) == {
        "ok": True,
        "changes": [["set", "qa-7.lastReceivedPhase", '"done"']],
    }
    # Only the current qa-7 record changes: the replaced one and qa-77 keep their bytes
    current = 'threadId = "thread-7b"\nprojectId = "project-1"\nlastReceivedPhase = '
    expected = WATCH.replace(f'{current}"🧪"', f'{current}"done"')
    assert expected != WATCH
    assert watch.read_text(encoding="utf-8") == expected


def test_a_slot_whose_name_holds_another_slot_name_is_its_own_record(
    watch: Path,
) -> None:
    result = run("set", str(watch), "qa-77", "hold=true")

    assert result.returncode == 0, result.stderr
    assert [record["hold"] for record in records(watch, "qa-77")] == [True]
    assert [record["hold"] for record in records(watch, "qa-7")] == [False, False]


def test_only_the_current_record_of_a_replaced_slot_changes(watch: Path) -> None:
    result = run("set", str(watch), "qa-7", "reportReceived=true")

    assert result.returncode == 0, result.stderr
    old, current = records(watch, "qa-7")
    assert (old["threadId"], old["reportReceived"]) == ("thread-7a", False)
    assert (current["threadId"], current["reportReceived"]) == ("thread-7b", True)


def test_a_value_with_quotes_and_a_hash_stays_one_string(watch: Path) -> None:
    value = """merged "W03" #12 with a 'note'"""

    result = run("set", str(watch), "qa-77", f"outcome={value}")

    assert result.returncode == 0, result.stderr
    assert records(watch, "qa-77")[0]["outcome"] == value


def test_a_new_key_joins_the_record_before_its_blank_line(watch: Path) -> None:
    result = run("set", str(watch), "qa-77", "workFolder=/tmp/qa-77")

    assert answer(result)["changes"] == [["add", "qa-77.workFolder", '"/tmp/qa-77"']]
    expected = WATCH.replace(
        'reportReceived = false\n\n[[slots]]\nslot = "qa-7"\n',
        'reportReceived = false\nworkFolder = "/tmp/qa-77"\n\n[[slots]]\nslot = "qa-7"\n',
        1,
    )
    assert watch.read_text(encoding="utf-8") == expected


@pytest.mark.parametrize(
    ("raw", "value"),
    [
        ("true", True),
        ("done", "done"),
        ("3", 3),
        ('"123"', "123"),
        ("'literal # text'", "literal # text"),
        ('"2026-12-07T10:00:00Z"', "2026-12-07T10:00:00Z"),
        ("⏹️", "⏹️"),
        ("a = b", "a = b"),
        ("1\nother = 2", "1\nother = 2"),
    ],
    ids=[
        "bool",
        "bare-word",
        "int",
        "quoted-digits",
        "literal",
        "quoted-time",
        "emoji",
        "equals",
        "two-lines",
    ],
)
def test_a_value_is_toml_when_it_parses_as_one_value_else_a_string(
    watch: Path, raw: str, value: object
) -> None:
    result = run("set", str(watch), "head-chef", f"field={raw}")

    assert result.returncode == 0, result.stderr
    assert records(watch, "head-chef")[0]["field"] == value


def typed_values(value: object) -> object:
    """`value` with each leaf paired with its type, so true and 1 differ."""
    if isinstance(value, list):
        return [typed_values(each) for each in value]
    return (type(value).__name__, value)


@pytest.mark.parametrize(
    ("old", "raw", "value"),
    [
        ("[1]", "[true]", [True]),
        ("[true, false]", "[1, 0]", [1, 0]),
        ('[1, "a", 1, 2.0]', '[true, "a", 1, 2.0]', [True, "a", 1, 2.0]),
        ("[[1], [0]]", "[[true], [false]]", [[True], [False]]),
    ],
    ids=["bools-over-ints", "ints-over-bools", "mixed-types", "nested"],
)
def test_an_array_keeps_the_toml_type_of_each_element(
    watch: Path, old: str, raw: str, value: object
) -> None:
    text = WATCH.replace('slot = "qa-77"\n', f'slot = "qa-77"\nflags = {old}\n')
    watch.write_text(text, encoding="utf-8")

    result = run("set", str(watch), "qa-77", f"flags={raw}")

    assert answer(result)["changes"] == [["set", "qa-77.flags", raw]]
    written = records(watch, "qa-77")[0]["flags"]
    assert typed_values(written) == typed_values(value)
    assert watch.read_text(encoding="utf-8") == text.replace(
        f"flags = {old}", f"flags = {raw}"
    )


def test_an_array_of_the_same_typed_values_changes_nothing(watch: Path) -> None:
    text = WATCH.replace('slot = "qa-77"\n', 'slot = "qa-77"\nflags = [true, 1]\n')
    watch.write_text(text, encoding="utf-8")

    result = run("set", str(watch), "qa-77", "flags=[true, 1]")

    assert answer(result) == {"ok": True}
    assert watch.read_text(encoding="utf-8") == text


def test_an_unrelated_nan_field_is_left_unchanged(watch: Path) -> None:
    text = WATCH.replace('subject = "Wave 3"\n', 'subject = "Wave 3"\nx = nan\n')
    text = text.replace('slot = "qa-77"\n', 'slot = "qa-77"\nscore = nan\n')
    watch.write_text(text, encoding="utf-8")

    result = run("set", str(watch), "qa-77", "hold=true", "score=nan")

    assert answer(result)["changes"] == [["set", "qa-77.hold", "true"]]
    expected = text.replace(
        'lastReceivedPhase = "queued"\nhold = false',
        'lastReceivedPhase = "queued"\nhold = true',
    )
    assert expected != text
    assert watch.read_text(encoding="utf-8") == expected


def test_several_fields_land_in_one_write(watch: Path) -> None:
    result = run(
        "set", str(watch), "qa-77", "lastReceivedPhase=⛳", "reportReceived=true"
    )

    assert [change[1] for change in answer(result)["changes"]] == [
        "qa-77.lastReceivedPhase",
        "qa-77.reportReceived",
    ]
    record = records(watch, "qa-77")[0]
    assert (record["lastReceivedPhase"], record["reportReceived"]) == ("⛳", True)


def test_an_equal_value_changes_nothing(watch: Path) -> None:
    before = watch.stat().st_mtime_ns

    result = run("set", str(watch), "qa-77", "hold=false")

    assert answer(result) == {"ok": True}
    assert watch.read_text(encoding="utf-8") == WATCH
    assert watch.stat().st_mtime_ns == before


def test_a_dry_run_answers_the_changes_and_writes_nothing(watch: Path) -> None:
    result = run("set", "--dry-run", str(watch), "qa-7", "hold=true")

    reply = answer(result)
    assert reply["changes"] == [["set", "qa-7.hold", "true"]]
    assert reply["pending_checks"]
    assert watch.read_text(encoding="utf-8") == WATCH
    assert sorted(path.name for path in watch.parent.iterdir()) == ["watch.toml"]


def test_an_unknown_slot_exits_2_and_leaves_the_file_byte_identical(
    watch: Path,
) -> None:
    result = run("set", str(watch), "qa-777", "x=y")

    assert result.returncode == 2
    reply = answer(result)
    assert "qa-777" in reply["errors"][0]
    assert "qa-77, qa-7" in reply["errors"][0]
    assert watch.read_bytes() == WATCH.encode()


@pytest.mark.parametrize(
    ("text", "words"),
    [
        (WATCH.replace('\nreplacedBy = "thread-7b"', ""), "2 records"),
        (
            WATCH.replace(
                "reportReceived = false\n\n[[planInputs]]",
                'reportReceived = false\nreplacedBy = "split"\n\n[[planInputs]]',
            ),
            "replacedBy",
        ),
    ],
    ids=["two-current", "none-current"],
)
def test_a_slot_without_exactly_one_current_record_is_refused(
    watch: Path, text: str, words: str
) -> None:
    assert text != WATCH
    watch.write_text(text, encoding="utf-8")

    result = run("set", str(watch), "qa-7", "hold=true")

    assert result.returncode == 1
    assert words in answer(result)["errors"][0]
    assert watch.read_text(encoding="utf-8") == text


def test_a_missing_file_is_refused_without_a_lock_file(tmp_path: Path) -> None:
    result = run("set", str(tmp_path / "watch.toml"), "qa-7", "hold=true")

    assert result.returncode == 1
    assert "does not exist" in answer(result)["errors"][0]
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ('slots = "qa-7"\n', "not an array of tables"),
        ("[[slots]]\nslot = []\n", "no string slot"),
        ("[[slots]]\nslot = 7\n", "no string slot"),
    ],
    ids=["slots-string", "slot-list", "slot-int"],
)
def test_a_field_of_the_wrong_type_answers_one_error_naming_it(
    watch: Path, text: str, words: str
) -> None:
    watch.write_text(text, encoding="utf-8")

    result = run("set", str(watch), "qa-7", "hold=true")

    assert result.returncode == 1
    assert words in answer(result)["errors"][0]
    assert "Traceback" not in result.stderr
    assert watch.read_text(encoding="utf-8") == text


def test_a_record_field_that_is_a_table_is_refused(watch: Path) -> None:
    text = f'{WATCH}\n[[slots]]\nslot = "cook-8.1"\nthreadId = ""\n[slots.meta]\nwave = 3\n'
    watch.write_text(text, encoding="utf-8")

    result = run("set", str(watch), "cook-8.1", "meta=1")

    assert result.returncode == 1
    assert "is a table" in answer(result)["errors"][0]
    assert watch.read_text(encoding="utf-8") == text


def test_an_empty_file_is_refused_naming_it(watch: Path) -> None:
    watch.write_text("\n", encoding="utf-8")

    result = run("set", str(watch), "qa-77", "hold=true")

    assert result.returncode == 1
    error = answer(result)["errors"][0]
    assert str(watch) in error
    assert "is empty" in error
    assert watch.read_text(encoding="utf-8") == "\n"


def test_a_fifo_is_refused_without_blocking(tmp_path: Path) -> None:
    path = tmp_path / "watch.toml"
    os.mkfifo(path)

    result = run("set", str(path), "qa-77", "hold=true", timeout=60)

    assert result.returncode == 1
    error = answer(result)["errors"][0]
    assert str(path) in error
    assert "not a regular file" in error
    assert sorted(each.name for each in tmp_path.iterdir()) == ["watch.toml"]


DRIVER = """\
# /// script
# requires-python = ">=3.11"
# dependencies = ["tomlkit==0.15.3"]
# ///
import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("watch", sys.argv[1])
assert spec is not None and spec.loader is not None
watch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(watch)


def fail(folder: Path) -> None:
    raise OSError(5, "Input/output error", str(folder))


watch.sync_folder = fail
raise SystemExit(watch.main(sys.argv[2:]))
"""


def test_a_failed_folder_flush_after_the_rename_still_lists_the_changes(
    watch: Path, tmp_path: Path
) -> None:
    # The driver runs watch.py's main in its own process with sync_folder
    # failing, as a full disk or an I/O error would after the rename
    driver = tmp_path / "driver.py"
    driver.write_text(DRIVER, encoding="utf-8")
    result = subprocess.run(
        ["uv", "run", "--quiet", str(driver), str(SCRIPT)]
        + ["set", str(watch), "qa-77", "hold=true"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=120,
    )

    assert result.returncode == 1
    reply = answer(result)
    assert reply["changes"] == [["set", "qa-77.hold", "true"]]
    assert "changed, but flushing its folder to disk failed" in reply["errors"][0]
    assert "Input/output error" in reply["errors"][0]
    assert records(watch, "qa-77")[0]["hold"] is True


def test_a_truncated_file_is_refused_unchanged(watch: Path) -> None:
    text = WATCH[: WATCH.index('lastReceivedPhase = "queued"') + 25]
    watch.write_text(text, encoding="utf-8")

    result = run("set", str(watch), "qa-77", "hold=true")

    assert result.returncode == 1
    assert "not valid TOML" in answer(result)["errors"][0]
    assert watch.read_text(encoding="utf-8") == text


def test_bytes_that_are_not_utf8_are_refused_unchanged(watch: Path) -> None:
    data = WATCH.encode().replace(b"Wave 3", b"Wave \xff")
    watch.write_bytes(data)

    result = run("set", str(watch), "qa-77", "hold=true")

    assert result.returncode == 1
    assert "not UTF-8" in answer(result)["errors"][0]
    assert watch.read_bytes() == data


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_an_unreadable_file_is_refused(watch: Path) -> None:
    watch.chmod(0)
    try:
        result = run("set", str(watch), "qa-77", "hold=true")
    finally:
        watch.chmod(0o644)

    assert result.returncode == 1
    assert "not readable" in answer(result)["errors"][0]
    assert watch.read_text(encoding="utf-8") == WATCH


def test_a_file_named_with_a_leading_dash_is_read_as_a_file(tmp_path: Path) -> None:
    path = tmp_path / "-watch.toml"
    path.write_text(WATCH, encoding="utf-8")

    result = run("set", "--", "-watch.toml", "qa-77", "hold=true", cwd=tmp_path)

    assert result.returncode == 0, result.stderr
    assert records(path, "qa-77")[0]["hold"] is True


@pytest.mark.parametrize(
    "fields",
    [["hold"], ["=true"], ["a.b=1"], ["slot=qa-8"], ["hold=true", "hold=false"]],
    ids=["no-equals", "no-key", "dotted-key", "slot-key", "repeated-key"],
)
def test_a_bad_field_exits_2_and_leaves_the_file_unchanged(
    watch: Path, fields: list[str]
) -> None:
    result = run("set", str(watch), "qa-77", *fields)

    assert result.returncode == 2
    assert answer(result)["help"]
    assert watch.read_text(encoding="utf-8") == WATCH


def test_an_unknown_command_suggests_set() -> None:
    result = run("sett", "watch.toml", "qa-7", "hold=true")

    assert result.returncode == 2
    assert "did you mean 'set'" in answer(result)["errors"][0]


def test_help_set_prints_the_same_text_as_set_help() -> None:
    via_help = run("help", "set")
    via_flag = run("set", "--help")

    assert (via_help.returncode, via_flag.returncode) == (0, 0)
    assert via_help.stdout == via_flag.stdout
    assert "examples:" in via_flag.stdout
    assert "exit codes:" in via_flag.stdout


def test_parallel_writers_all_land(watch: Path) -> None:
    slots = ["qa-7", "qa-77", "head-chef"] * 3
    writers = [
        subprocess.Popen(
            # The last writer waits for the eight others, over 10s on a busy machine
            command("set", "--timeout", "60", str(watch), slot, f"k{n}={n}"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for n, slot in enumerate(slots)
    ]
    for writer in writers:
        _, stderr = writer.communicate(timeout=120)
        assert writer.returncode == 0, stderr

    landed = {
        key: value
        for slot in ("qa-7", "qa-77", "head-chef")
        for key, value in records(watch, slot)[-1].items()
        if key.startswith("k")
    }
    assert landed == {f"k{n}": n for n in range(len(slots))}
    assert records(watch, "qa-7")[0].keys().isdisjoint(landed)


class Lock:
    """The test's own hold on watch.toml.lock, as another writer takes it."""

    def __init__(self, watch: Path) -> None:
        self.descriptor = os.open(
            watch.with_name("watch.toml.lock"), os.O_RDWR | os.O_CREAT
        )
        fcntl.flock(self.descriptor, fcntl.LOCK_EX)

    def release(self) -> None:
        os.close(self.descriptor)


def test_a_lock_held_past_the_timeout_exits_75(watch: Path) -> None:
    lock = Lock(watch)
    try:
        result = run("set", "--timeout", "0.5", str(watch), "qa-77", "hold=true")
    finally:
        lock.release()

    assert result.returncode == 75
    reply = answer(result)
    assert "held by another writer" in reply["errors"][0]
    assert reply["retry"]
    assert watch.read_text(encoding="utf-8") == WATCH


def test_a_writer_waits_for_the_lock_then_lands(watch: Path) -> None:
    lock = Lock(watch)
    writer = subprocess.Popen(
        command("set", "-v", str(watch), "qa-77", "hold=true"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        assert writer.stderr is not None
        assert "waiting for" in writer.stderr.readline()
        assert watch.read_text(encoding="utf-8") == WATCH
    finally:
        lock.release()
    stdout, _ = writer.communicate(timeout=60)

    assert writer.returncode == 0
    assert json.loads(stdout)["changes"] == [["set", "qa-77.hold", "true"]]


def test_an_interrupt_exits_130_and_leaves_no_partial_file(watch: Path) -> None:
    lock = Lock(watch)
    writer = subprocess.Popen(
        command("set", "-v", "--timeout", "60", str(watch), "qa-77", "hold=true"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        assert writer.stderr is not None
        assert "waiting for" in writer.stderr.readline()
        os.killpg(writer.pid, signal.SIGINT)
        stdout, stderr = writer.communicate(timeout=60)
    finally:
        lock.release()

    assert (writer.returncode, stdout) == (130, "")
    assert json.loads(stderr.splitlines()[-1])["errors"] == ["interrupted"]
    assert watch.read_text(encoding="utf-8") == WATCH
    assert sorted(path.name for path in watch.parent.iterdir()) == [
        "watch.toml",
        "watch.toml.lock",
    ]


def test_active_skips_replaced_empty_and_settled_terminal_slots(watch: Path) -> None:
    text = (
        WATCH
        + '\n[[slots]]\nslot = "qa-1"\nthreadId = "t-qa1"\nlastReceivedPhase = "done"\nreportReceived = true\n'
        + '\n[[slots]]\nslot = "cook-1.1"\nthreadId = "t-c1"\nlastReceivedPhase = "handed-off"\nreportReceived = true\n'
        + '\n[[slots]]\nslot = "qa-2"\nthreadId = "t-qa2"\nlastReceivedPhase = "done"\nreportReceived = false\n'
        + '\n[[slots]]\nslot = "cook-2.1"\nthreadId = ""\nlastReceivedPhase = "queued"\nreportReceived = false\n'
    )
    watch.write_text(text, encoding="utf-8")

    result = run("active", str(watch))

    reply = answer(result)
    assert result.returncode == 0
    assert reply["parentThreadId"] == "parent-1"
    assert [s["slot"] for s in reply["watched"]] == [
        "head-chef",
        "qa-77",
        "qa-7",
        "qa-2",
    ]
    assert reply["allTerminal"] is False


def test_active_reports_all_terminal_only_when_every_slot_settled(
    tmp_path: Path,
) -> None:
    path = tmp_path / "watch.toml"
    path.write_text(
        'parentThreadId = "p1"\nprojectId = "proj"\n'
        '[[slots]]\nslot = "head-chef"\nthreadId = "p1"\nlastReceivedPhase = "⛳"\nreportReceived = true\n'
        '[[slots]]\nslot = "qa-1"\nthreadId = "t1"\nlastReceivedPhase = "done"\nreportReceived = true\n',
        encoding="utf-8",
    )

    reply = answer(run("active", str(path)))

    assert reply["watched"] == []
    assert reply["allTerminal"] is True


def test_help_active_matches_active_help() -> None:
    via_help = run("help", "active")
    via_flag = run("active", "--help")

    assert (via_help.returncode, via_flag.returncode) == (0, 0)
    assert via_help.stdout == via_flag.stdout
    assert "examples:" in via_flag.stdout


def test_replace_marks_old_record_and_appends_successor_atomically(watch: Path) -> None:
    result = run(
        "replace",
        str(watch),
        "qa-77",
        "--new-thread",
        "thread-77b",
        "lastReceivedPhase=🍳",
    )

    assert result.returncode == 0, result.stderr
    assert answer(result)["changes"] == [
        ["replace", "qa-77", '"thread-77b"'],
        ["add", "qa-77.threadId", '"thread-77b"'],
    ]
    old, current = records(watch, "qa-77")
    assert (old["threadId"], old["replacedBy"], old["handoffComplete"]) == (
        "thread-77",
        "thread-77b",
        True,
    )
    assert (
        current["threadId"],
        current["projectId"],
        current["lastReceivedPhase"],
    ) == (
        "thread-77b",
        "project-1",
        "🍳",
    )
    assert "replacedBy" not in current
    # Follow-up set and active operate on the new successor only
    assert run("set", str(watch), "qa-77", "hold=true").returncode == 0
    assert records(watch, "qa-77")[1]["hold"] is True
    active = answer(run("active", str(watch)))
    qa77 = [s for s in active["watched"] if s["slot"] == "qa-77"]
    assert len(qa77) == 1 and qa77[0]["threadId"] == "thread-77b"


def test_replace_dry_run_writes_nothing_and_same_thread_is_refused(watch: Path) -> None:
    dry = run("replace", "--dry-run", str(watch), "qa-77", "--new-thread", "thread-new")
    assert dry.returncode == 0
    assert answer(dry)["pending_checks"]
    assert watch.read_text(encoding="utf-8") == WATCH

    same_id = run("replace", str(watch), "qa-77", "--new-thread", "thread-77")
    assert same_id.returncode == 1
    assert "already has threadId" in answer(same_id)["errors"][0]


def test_help_replace_matches_replace_help() -> None:
    via_help = run("help", "replace")
    via_flag = run("replace", "--help")

    assert (via_help.returncode, via_flag.returncode) == (0, 0)
    assert via_help.stdout == via_flag.stdout
    assert "examples:" in via_flag.stdout


def test_replace_handles_pending_and_preserves_slot_metadata(tmp_path: Path) -> None:
    path = tmp_path / "watch.toml"
    path.write_text(
        'parentThreadId = "p1"\nprojectId = "proj"\n\n'
        "[[slots]]\n"
        'slot = "cook-1.1"\n'
        'threadId = "t-old"\n'
        'projectId = "proj-1"\n'
        'batch = "E91"\n'
        'repository = "mixtape"\n'
        'worktree = "/tmp/wt-1"\n'
        'branch = "feat/e91"\n'
        'cards = ["E91-T01", "E91-T02"]\n'
        "freeze = 2\n"
        'workFolder = "/tmp/run/cook-1.1"\n'
        'evidenceFolder = "/tmp/qa/e91"\n'
        'lastReceivedPhase = "🍽️"\n'
        "hold = true\n"
        "reportReceived = true\n"
        'outcome = "handed-off"\n',
        encoding="utf-8",
    )

    step1 = run("set", str(path), "cook-1.1", "replacedBy=pending")
    assert step1.returncode == 0, step1.stderr
    step2 = run("replace", str(path), "cook-1.1", "--new-thread", "t-new")
    assert step2.returncode == 0, step2.stderr

    old, current = records(path, "cook-1.1")
    assert (old["threadId"], old["replacedBy"], old["handoffComplete"]) == (
        "t-old",
        "t-new",
        True,
    )
    assert current["threadId"] == "t-new"
    assert current["batch"] == "E91"
    assert current["repository"] == "mixtape"
    assert current["worktree"] == "/tmp/wt-1"
    assert current["branch"] == "feat/e91"
    assert current["cards"] == ["E91-T01", "E91-T02"]
    assert current["freeze"] == 2
    assert current["workFolder"] == "/tmp/run/cook-1.1"
    assert current["evidenceFolder"] == "/tmp/qa/e91"
    assert current["lastReceivedPhase"] == "🍳"
    assert current["hold"] is False
    assert current["reportReceived"] is False
    assert "outcome" not in current
    assert "replacedBy" not in current


def test_replace_refuses_pending_target_and_ambiguous_records(tmp_path: Path) -> None:
    path = tmp_path / "watch.toml"
    base = (
        'parentThreadId = "p1"\n\n'
        "[[slots]]\n"
        'slot = "cook-1.1"\n'
        'threadId = "t-1"\n'
        'replacedBy = "pending"\n\n'
        "[[slots]]\n"
        'slot = "cook-1.1"\n'
        'threadId = "t-2"\n'
    )
    path.write_text(base, encoding="utf-8")

    pending_target = run("replace", str(path), "cook-1.1", "--new-thread", "pending")
    assert pending_target.returncode == 2
    assert path.read_text(encoding="utf-8") == base

    ambiguous = run("replace", str(path), "cook-1.1", "--new-thread", "t-3")
    assert ambiguous.returncode == 1
    assert (
        "both an active record and a replacedBy='pending'"
        in answer(ambiguous)["errors"][0]
    )
    assert path.read_text(encoding="utf-8") == base

    two_pending = base.replace(
        'threadId = "t-2"\n', 'threadId = "t-2"\nreplacedBy = "pending"\n'
    )
    path.write_text(two_pending, encoding="utf-8")
    dup_pending = run("replace", str(path), "cook-1.1", "--new-thread", "t-3")
    assert dup_pending.returncode == 1
    assert "2 records with replacedBy='pending'" in answer(dup_pending)["errors"][0]
    assert path.read_text(encoding="utf-8") == two_pending


def test_review_requires_the_delegated_result_not_just_approve(tmp_path: Path) -> None:
    path = tmp_path / "result.json"
    result = {
        "taskId": "task1",
        "childThreadId": "thread1",
        "status": "completed",
        "workState": "result_available",
        "latestTerminalStatus": "completed",
        "latestTerminalRunId": "run1",
        "hasPendingChildRuns": False,
        "hasPendingQuestion": False,
        "pendingApproval": None,
        "summary": "VERDICT: APPROVE",
    }

    def check(**changes: object) -> subprocess.CompletedProcess[str]:
        path.write_text(json.dumps({**result, **changes}))
        return run("review", "task1", "thread1", str(path))

    assert answer(check()) == {"ok": True, "runId": "run1"}
    assert answer(check(summary="VERDICT: CHANGES"))["ok"]
    for fields in (
        {"status": "interrupted", "latestTerminalStatus": "interrupted"},
        {"status": "failed"},
        {"latestTerminalStatus": "cancelled"},
        {"latestTerminalRunId": None},
        {"taskId": "previous"},
        {"childThreadId": "other-seat"},
        {"hasPendingChildRuns": True},
        {"hasPendingQuestion": True},
        {"pendingApproval": {"requestId": "ask"}},
        {"workState": "waiting_for_children"},
        {"summary": "  "},
    ):
        refused = check(**fields)
        assert refused.returncode == 1
        assert not answer(refused)["ok"]


def test_coverage_uses_every_task_on_the_qa_card(tmp_path: Path) -> None:
    card = tmp_path / "card.json"
    report = tmp_path / "proof.json"
    card.write_text(
        json.dumps(
            {
                "ok": True,
                "kind": "qa",
                "id": "E02-QA2",
                "needs": [{"what": "fixture", "check": "probe"}],
                "scenarios": [{"steps": "open", "expect": "ready"}],
                "verifies": [
                    {
                        "id": "E02-T01",
                        "acceptance": ["old", "installed"],
                        "verify": "fast",
                    },
                    {"id": "E02-T02", "acceptance": ["new"], "verify": "fast"},
                ],
            }
        )
    )
    cmd = ("coverage", str(card), "revision1")
    template = answer(run(*cmd))["template"]
    assert run(*cmd, "").returncode == 1
    checks = template["checks"]
    assert set(checks) == {
        "need.1",
        "scenario.1",
        "E02-T01.1",
        "E02-T01.2",
        "E02-T01.verify",
        "E02-T02.1",
        "E02-T02.verify",
    }
    report.write_text(json.dumps(template))
    assert run(*cmd, str(report)).returncode == 1
    for key in checks:
        checks[key] = {"status": "pass", "evidence": "log#" + key}
    report.write_text(json.dumps(template))
    assert answer(run(*cmd, str(report))) == {"ok": True, "checked": 7}
    assert run("coverage", str(card), "revision2", str(report)).returncode == 1
    original = card.read_text()
    targeted = json.loads(original)
    targeted["qa_target"] = "guest-a"
    card.write_text(json.dumps(targeted))
    assert run(*cmd, str(report)).returncode == 1
    scoped = answer(run(*cmd))["template"]
    scoped["checks"] = checks
    report.write_text(json.dumps(scoped))
    assert answer(run(*cmd, str(report))) == {"ok": True, "checked": 7}
    targeted["qa_target"] = "guest-b"
    card.write_text(json.dumps(targeted))
    assert run(*cmd, str(report)).returncode == 1
    targeted["qa_target"] = " "
    card.write_text(json.dumps(targeted))
    assert run(*cmd).returncode == 1
    report.write_text(json.dumps(template))
    card.write_text(original.replace('"installed"', '"other requirement"'))
    assert run(*cmd, str(report)).returncode == 1
    card.write_text(original)
    for proof in (
        None,
        {"status": "pass", "evidence": " "},
        {"status": "skipped", "evidence": "not installed"},
        {"status": "fail", "evidence": "error"},
    ):
        checks["E02-T01.2"] = proof
        report.write_text(json.dumps(template))
        refused = run(*cmd, str(report))
        assert refused.returncode == 1
        assert "E02-T01.2" in str(answer(refused)["errors"])
    del checks["E02-T01.2"]
    report.write_text(json.dumps(template))
    assert "E02-T01.2" in str(answer(run(*cmd, str(report)))["errors"])


@pytest.mark.parametrize(
    "body", ["", "{", "[]", '{"kind":"qa"}', '{"id":"a","id":"b"}']
)
def test_coverage_refuses_invalid_cards(tmp_path: Path, body: str) -> None:
    path = tmp_path / "invalid.json"
    path.write_text(body)
    result = run("coverage", str(path), "revision1")
    assert result.returncode == 1
    assert not answer(result)["ok"]
