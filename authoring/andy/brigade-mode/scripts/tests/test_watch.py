"""`scripts/watch.py`, driven through the command the way a Head Chef runs it.

Each test writes a watch.toml in the layout of playbooks/nachos/sop/watchdog.md,
section Files, runs the command, and reads the answer, the exit code and the
bytes of the file.
"""

from __future__ import annotations

import fcntl
import json
import os
import signal
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import pytest
import tomllib
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule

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


COOK = """\
[[slots]]
slot = "cook-2.1"
threadId = "A"
branch = "delivery"
freeze = 4
lastReceivedPhase = "🍳"
reportReceived = false
hold = false
delegates = ["one", "two"]
[slots.ledger]
budget = 2
evidence = "/proof"
"""


@pytest.fixture
def cook(watch: Path) -> Path:
    watch.write_text(WATCH + COOK, encoding="utf-8")
    return watch


def refused(path: Path, action: str, *args: str) -> None:
    before = path.read_bytes()
    result = run(action, str(path), "cook-2.1", *args)
    assert result.returncode == 1, result
    assert answer(result)["errors"]
    assert path.read_bytes() == before


def test_set_cannot_retire_the_only_owner_or_reopen_a_delivery(cook: Path) -> None:
    refused(cook, "set", "replacedBy=pending")
    refused(cook, "set", "hold=true")
    for field in ("replacedBy=pending", "threadId=B", "handoffAttempt=key"):
        refused(cook, "set", field, "--owner", "A")
    slot = (str(cook), "cook-2.1")
    final = ("lastReceivedPhase=⛳", "reportReceived=true", "outcome=delivered")
    assert answer(run("set", *slot, *final, "--owner", "A"))["ok"]
    refused(cook, "set", "lastReceivedPhase=🍳", "--owner", "A")
    refused(cook, "set", "reportReceived=false", "--owner", "A")
    work = ("lastReceivedPhase=🍳", "reportReceived=false")
    refused(cook, "set", *work, "--owner", "A")
    for attempt in ("closureAttempt=c1", "qaReturnAttempt=q1", "closureAttempt=c2"):
        assert answer(run("set", *slot, *work, attempt, "--owner", "A"))["ok"]
        assert records(cook, "cook-2.1")[0]["outcome"] == "delivered"
        assert answer(
            run(
                "set",
                *slot,
                *final,
                "--owner",
                "A",
                "--return-attempt",
                attempt.split("=")[1],
            )
        )["ok"]
    refused(cook, "set", *work, "closureAttempt=c1", "--owner", "A")


def test_resume_pending_handoff_and_replay_bind(cook: Path) -> None:
    slot = (str(cook), "cook-2.1")
    handoff = ("handoff", *slot, "--owner", "A", "--attempt", "key")
    bind = ("bind", *slot, "--attempt", "key", "--thread", "B")
    original = records(cook, "cook-2.1")[0]
    for operation in (handoff, bind):
        before = cook.read_bytes()
        preview = answer(run(*operation, "--dry-run"))
        assert cook.read_bytes() == before
        assert answer(run(*operation))["changes"] == preview["changes"]
        written = cook.read_bytes()
        assert answer(run(*operation)) == {"ok": True}
        assert cook.read_bytes() == written
        if operation == handoff:
            assert records(cook, "cook-2.1") == [original | {"handoffAttempt": "key"}]
            refused(cook, "set", "hold=false", "--owner", "A")
            refused(cook, "set", "replacedBy=split", "--owner", "A")
            refused(cook, "handoff", "--owner", "A", "--attempt", "other")
            refused(cook, "bind", "--attempt", "key", "--thread", "A")
            refused(cook, "bind", "--attempt", "other", "--thread", "B")
    assert records(cook, "cook-2.1") == [
        original | {"handoffAttempt": "key", "replacedBy": "B"},
        original | {"threadId": "B"},
    ]
    refused(cook, "set", "hold=true", "--owner", "A")
    refused(cook, "handoff", "--owner", "B", "--attempt", "key")
    assert answer(run("handoff", *slot, "--owner", "B", "--attempt", "next"))["ok"]
    refused(cook, "bind", "--attempt", "key", "--thread", "B")
    refused(cook, "bind", "--attempt", "next", "--thread", "A")
    assert answer(run("bind", *slot, "--attempt", "next", "--thread", "C"))["ok"]
    refused(cook, "bind", "--attempt", "key", "--thread", "B")
    assert answer(run("set", *slot, "replacedBy=split", "--owner", "C"))["ok"]
    assert records(cook, "cook-2.1")[-1]["replacedBy"] == "split"
    refused(cook, "handoff", "--owner", "C", "--attempt", "third")


def test_resume_a_legacy_pending_replacement(cook: Path) -> None:
    text = cook.read_text().replace(
        "[slots.ledger]", 'replacedBy = "pending"\n[slots.ledger]'
    )
    cook.write_text(text)
    slot = (str(cook), "cook-2.1")
    refused(cook, "handoff", "--owner", "other", "--attempt", "key")
    assert answer(run("handoff", *slot, "--owner", "A", "--attempt", "key"))["ok"]
    assert answer(run("bind", *slot, "--attempt", "key", "--thread", "B"))["ok"]
    old, current = records(cook, "cook-2.1")
    assert old["replacedBy"] == current["threadId"] == "B"
    assert "replacedBy" not in current


def test_a_replacement_needs_its_own_receipt_before_closing(cook: Path) -> None:
    slot = (str(cook), "cook-2.1")
    assert answer(run("set", *slot, "ownerConfirmed=true", "--owner", "A"))["ok"]
    final = ("lastReceivedPhase=⛳", "reportReceived=true", "outcome=delivered")
    assert answer(run("set", *slot, *final, "--owner", "A"))["ok"]
    assert answer(run("handoff", *slot, "--owner", "A", "--attempt", "key"))["ok"]
    bind = ("bind", *slot, "--attempt", "key", "--thread", "B")
    assert answer(run(*bind))["ok"]
    old, current = records(cook, "cook-2.1")
    assert old["reportReceived"] is True
    assert current["reportReceived"] is False
    assert old["ownerConfirmed"] is True
    assert current.get("ownerConfirmed", False) is False
    assert current["outcome"] == "delivered"
    refused(cook, "set", "reportReceived=true", "--owner", "A")
    work = ("lastReceivedPhase=🍳", "reportReceived=false", "--owner", "B")
    refused(cook, "set", *work)
    assert answer(run("set", *slot, "closureAttempt=c1", *work))["ok"]
    assert answer(run("set", *slot, *final, "--owner", "B", "--return-attempt", "c1"))[
        "ok"
    ]
    assert answer(run(*bind)) == {"ok": True}
    assert records(cook, "cook-2.1")[-1]["reportReceived"] is True


def test_an_old_qa_reply_cannot_finish_another_return(cook: Path) -> None:
    slot = ("set", str(cook), "cook-2.1", "--owner", "A")
    finish = ("lastReceivedPhase=⛳", "reportReceived=true")
    assert answer(run(*slot, *finish))["ok"]
    work = ("lastReceivedPhase=🍳", "reportReceived=false")
    assert answer(run(*slot, "qaReturnAttempt=one", *work))["ok"]
    refused(cook, "set", *finish, "--owner", "A")
    assert answer(run(*slot, *finish, "--return-attempt", "one"))["ok"]
    assert answer(run(*slot, "qaReturnAttempt=two", *work))["ok"]
    refused(cook, "set", *finish, "--owner", "A", "--return-attempt", "one")
    assert answer(run(*slot, *finish, "--return-attempt", "two"))["ok"]


def test_stop_during_a_return_needs_the_current_attempt(cook: Path) -> None:
    slot = ("set", str(cook), "cook-2.1", "--owner", "A")
    assert answer(run(*slot, "lastReceivedPhase=⛳", "reportReceived=true"))["ok"]
    work = ("lastReceivedPhase=🍳", "reportReceived=false")
    assert answer(run(*slot, "qaReturnAttempt=latest", *work))["ok"]
    stop = ("lastReceivedPhase=⏹️", "reportReceived=true")
    refused(cook, "set", *stop, "--owner", "A", "--return-attempt", "old")
    assert answer(run(*slot, *stop, "--return-attempt", "latest"))["ok"]
    assert records(cook, "cook-2.1")[-1]["lastReceivedPhase"] == "⏹️"


def test_first_launch_and_a_stopped_cook(cook: Path) -> None:
    cook.write_text(cook.read_text().replace('threadId = "A"', 'threadId = ""'))
    slot = (str(cook), "cook-2.1")
    refused(cook, "handoff", "--owner", "A", "--attempt", "key")
    assert answer(run("set", *slot, "threadId=A"))["ok"]
    refused(cook, "set", "threadId=B")
    assert answer(
        run("set", *slot, "lastReceivedPhase=⏹️", "reportReceived=true", "--owner", "A")
    )["ok"]
    refused(cook, "handoff", "--owner", "A", "--attempt", "key")
    refused(
        cook,
        "set",
        "lastReceivedPhase=🍳",
        "reportReceived=false",
        "qaReturnAttempt=q1",
        "--owner",
        "A",
    )


@pytest.mark.parametrize(
    "args",
    [
        ("handoff", "--owner", "A", "--attempt", ""),
        ("handoff", "--attempt", "key"),
        ("bind", "--attempt", "key", "--thread", " "),
        ("bind", "--thread", "B"),
    ],
)
def test_transfer_requires_explicit_ids(cook: Path, args: tuple[str, ...]) -> None:
    before = cook.read_bytes()
    result = run(args[0], str(cook), "cook-2.1", *args[1:])
    assert result.returncode == 2
    assert answer(result)["help"]
    assert cook.read_bytes() == before


def test_only_one_concurrent_bind_installs_a_successor(cook: Path) -> None:
    slot = (str(cook), "cook-2.1")
    assert answer(run("handoff", *slot, "--owner", "A", "--attempt", "key"))["ok"]
    lock = Lock(cook)
    writers = {
        thread: subprocess.Popen(
            command("bind", "-v", *slot, "--attempt", "key", "--thread", thread),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for thread in ("B", "C")
    }
    try:
        for writer in writers.values():
            assert writer.stderr and "waiting for" in writer.stderr.readline()
    finally:
        lock.release()
    for writer in writers.values():
        stdout, stderr = writer.communicate(timeout=60)
        if writer.returncode:
            assert not stdout
            assert json.loads(stderr.splitlines()[-1])["errors"]
        else:
            assert json.loads(stdout)["changes"]
    assert sorted(w.returncode for w in writers.values()) == [0, 1]
    old, current = records(cook, "cook-2.1")
    assert old["replacedBy"] == current["threadId"]
    assert writers[current["threadId"]].returncode == 0


class CookOwnership(RuleBasedStateMachine):
    def __init__(self) -> None:
        super().__init__()
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "watch.toml"
        self.path.write_text(COOK)
        self.owners = ["A"]
        self.pending = False
        self.reported: set[str] = set()

    @rule()
    def advance(self) -> None:
        key = str(len(self.owners))
        slot = (str(self.path), "cook-2.1", "--attempt", key)
        if self.pending:
            thread = f"new-{key}"
            assert answer(run("bind", *slot, "--thread", thread))["ok"]
            self.owners.append(thread)
        else:
            assert answer(run("handoff", *slot, "--owner", self.owners[-1]))["ok"]
        self.pending = not self.pending

    @rule(sender=st.sampled_from(["A", "new-1", "new-2", "unknown"]))
    def receive(self, sender: str) -> None:
        args = ("reportReceived=true", "--owner", sender)
        if self.pending or sender != self.owners[-1]:
            refused(self.path, "set", *args)
        else:
            assert answer(run("set", str(self.path), "cook-2.1", *args))["ok"]
            self.reported.add(sender)

    @invariant()
    def one_current_owner(self) -> None:
        rows = records(self.path, "cook-2.1")
        assert [row["threadId"] for row in rows] == self.owners
        assert [row.get("replacedBy") for row in rows] == [*self.owners[1:], None]
        assert ("handoffAttempt" in rows[-1]) == self.pending
        assert [row["reportReceived"] for row in rows] == [
            owner in self.reported for owner in self.owners
        ]

    def teardown(self) -> None:
        self.folder.cleanup()


TestCookOwnership = CookOwnership.TestCase
TestCookOwnership.settings = settings(
    max_examples=12, stateful_step_count=6, deadline=None, database=None
)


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
            command("set", str(watch), slot, f"k{n}={n}"),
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
