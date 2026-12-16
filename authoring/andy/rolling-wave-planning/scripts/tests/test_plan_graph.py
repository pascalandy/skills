"""Run plan_graph.py on copies of references/example."""

import json
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "plan_graph.py"
EXAMPLE = SCRIPT.parents[1] / "references" / "example"


def run(plan: Path, *args: str, stdin: str = "") -> tuple[int, dict[str, Any]]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--plan", str(plan), *args],
        capture_output=True,
        check=False,
        text=True,
        input=stdin,
        timeout=30,
    )
    stream = result.stdout if result.returncode == 0 else result.stderr
    return result.returncode, json.loads(stream.strip().splitlines()[-1])


@pytest.fixture
def plan(tmp_path: Path) -> Path:
    target = tmp_path / "plan"
    shutil.copytree(EXAMPLE, target)
    return target


def edit_wave(plan: Path, name: str, change: Callable[[dict[str, Any]], None]) -> None:
    path = plan / "waves" / name
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data, indent=2))


def edit_project(plan: Path, change: Callable[[dict[str, Any]], None]) -> None:
    path = plan / "project.json"
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data, indent=2))


def log(plan: Path, event: dict[str, Any]) -> dict[str, Any]:
    code, answer = run(plan, "log", json.dumps(event))
    assert code == 0, answer
    return answer


def task(data: dict[str, Any], task_id: str) -> dict[str, Any]:
    return next(t for e in data["epics"] for t in e["tasks"] if t["id"] == task_id)


def errors_of(plan: Path) -> str:
    code, answer = run(plan, "check")
    assert code == 1, answer
    return " | ".join(answer["errors"])


def test_example_passes_and_its_views_are_current() -> None:
    assert run(EXAMPLE, "check")[0] == 0
    code, answer = run(EXAMPLE, "render", "--check")
    assert code == 0, answer


def test_open_human_task_holds_the_wave(plan: Path) -> None:
    code, answer = run(plan, "ready")
    assert code == 0
    assert answer["agent_ready"] is False
    assert [u["id"] for u in answer["unresolved"]] == ["E02-T03"]
    log(plan, {"type": "done", "task": "E02-T03", "result": "Provider chosen"})
    _, answer = run(plan, "ready")
    assert answer["agent_ready"] is True
    assert answer["ready"] == ["E02-T01"]
    assert set(answer["blocked"]) == {"E02-T02", "E02-QA1", "W02-DEMO"}


def test_pm_question_holds_the_gate_and_counts_as_late(plan: Path) -> None:
    log(plan, {"type": "done", "task": "E02-T03", "result": "Provider chosen"})
    answer = log(
        plan, {"type": "question", "scope": "E02-T02", "text": "One error or two?"}
    )
    assert answer["event"]["id"] == "Q002"
    _, status = run(plan, "status")
    wave = status["waves"][1]
    assert wave["agent_ready"] is False
    assert wave["late_questions"] == ["Q002"]
    assert status["next"] == "pm"
    log(
        plan,
        {
            "type": "decision",
            "text": "One error.",
            "why": "Security",
            "resolves": ["Q002"],
        },
    )
    _, status = run(plan, "status")
    assert status["waves"][1]["agent_ready"] is True
    assert status["waves"][1]["late_questions"] == ["Q002"]
    assert status["next"] == "execute"


def test_question_outside_the_wave_does_not_hold_it(plan: Path) -> None:
    log(plan, {"type": "done", "task": "E02-T03", "result": "Provider chosen"})
    log(plan, {"type": "question", "scope": "W03", "text": "Which payment provider?"})
    _, status = run(plan, "status")
    assert status["waves"][1]["agent_ready"] is True
    assert [q["id"] for q in status["pm"]["questions"]] == ["Q002"]


def test_executor_can_stack_on_its_own_task(plan: Path) -> None:
    log(plan, {"type": "done", "task": "E02-T03", "result": "Provider chosen"})
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-2"})
    _, answer = run(plan, "ready", "--by", "cook-2")
    assert answer["stackable"] == ["E02-T02"]
    assert answer["taken"] == {"E02-T01": "cook-2"}
    _, answer = run(plan, "ready", "--by", "cook-3")
    assert answer["stackable"] == []
    code, answer = run(
        plan, "log", json.dumps({"type": "start", "task": "E02-T01", "by": "cook-3"})
    )
    assert code == 1
    assert "one executor at a time" in answer["errors"][0]


def test_final_qa_can_test_the_candidate_before_merge(plan: Path) -> None:
    log(plan, {"type": "done", "task": "E02-T03", "result": "Provider chosen"})
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-2"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-2"})
    _, answer = run(plan, "ready")
    assert answer["candidate"] == ["E02-QA1"]


def test_demo_waits_for_tasks_but_not_for_qa(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    _, answer = run(plan, "ready")
    assert answer["ready"] == ["E02-QA1", "W02-DEMO"]


def test_epic_closes_only_on_a_passing_final_qa(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    verdict = {
        "type": "verdict",
        "qa": "E02-QA1",
        "revision": "abc",
        "report": "r.json",
    }
    log(plan, {**verdict, "verdict": "rejected"})
    log(
        plan,
        {"type": "finding", "qa": "E02-QA1", "severity": "blocker", "text": "Crash"},
    )
    _, status = run(plan, "status")
    assert status["waves"][1]["epics_done"] == 0
    assert status["next"] == "triage"
    assert "F001" in status["reason"]


def test_line_citation_is_refused(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(
            today="See src/auth/login.rs:42 for the handler."
        ),
    )
    assert "cites `src/auth/login.rs:42`" in errors_of(plan)


def test_urls_and_ports_are_not_citations(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(
            today="The proxy at example.com:443 and 127.0.0.1:8080 answers."
        ),
    )
    assert run(plan, "check")[0] == 0


def test_cycle_is_refused(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T01").update(
            waits_for=[{"id": "E02-T02", "why": "result"}]
        ),
    )
    assert "cycle" in errors_of(plan)


def test_contract_without_definer_is_refused(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(uses=["api:billing"]),
    )
    assert "no task defines contract api:billing" in errors_of(plan)


def test_too_many_words_is_refused(plan: Path) -> None:
    edit_project(plan, lambda p: p["limits"].update(task_words=50))
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(after="word " * 60),
    )
    assert "say what to build, not how" in errors_of(plan)


def test_only_one_ready_wave_waits_after_the_active_one(plan: Path) -> None:
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            status="ready",
            exit_criteria=["A user pays.", "A receipt arrives."],
            demo={"none": "Nothing visible."},
            epics=[
                {
                    "id": "E03",
                    "outcome": "Users pay",
                    "problem": "Nobody can pay.",
                    "traces": ["SC1"],
                    "tasks": [
                        {
                            "id": "E03-T01",
                            "title": "Pay",
                            "today": "x",
                            "after": "y",
                            "acceptance": ["z"],
                        }
                    ],
                    "qa": [
                        {
                            "id": "E03-QA1",
                            "scenarios": [{"steps": "Pay", "expect": "Paid"}],
                        }
                    ],
                }
            ],
        ),
    )
    assert run(plan, "check")[0] == 0
    shutil.copy(
        plan / "waves" / "W03-billing.json", plan / "waves" / "W04-reports.json"
    )
    edit_wave(
        plan,
        "W04-reports.json",
        lambda w: w.update(
            id="W04",
            epics=json.loads(json.dumps(w["epics"]).replace("E03", "E04")),
        ),
    )
    edit_project(plan, lambda p: p["waves"].append("W04"))
    assert "keep one ready wave after the active one" in errors_of(plan)


def test_parallel_tasks_that_touch_one_path_get_a_warning(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T03").update(touches=["src/auth/**"]),
    )
    code, answer = run(plan, "check")
    assert code == 0
    assert "one executor can stack them" in answer["warnings"][0]


def test_log_refuses_a_bad_event_and_writes_nothing(plan: Path) -> None:
    before = (plan / "events.jsonl").read_text()
    code, answer = run(
        plan, "log", json.dumps({"type": "done", "task": "E09-T01", "pr": "#1"})
    )
    assert code == 1
    assert "unknown E09-T01" in answer["errors"][0]
    code, _ = run(plan, "log", json.dumps({"type": "done", "task": "E02-T01"}))
    assert code == 1
    assert (plan / "events.jsonl").read_text() == before


def test_log_dry_run_writes_nothing(plan: Path) -> None:
    before = (plan / "events.jsonl").read_text()
    code, answer = run(
        plan,
        "log",
        "-n",
        json.dumps({"type": "done", "task": "E02-T03", "result": "ok"}),
    )
    assert code == 0
    assert ["append", "events.jsonl", "done"] in answer["changes"]
    assert (plan / "events.jsonl").read_text() == before


def test_log_reads_stdin(plan: Path) -> None:
    code, answer = run(
        plan, "log", "-", stdin='{"type":"done","task":"E02-T03","result":"ok"}'
    )
    assert code == 0, answer
    assert answer["event"]["at"]


def test_activation_follows_the_queue(plan: Path) -> None:
    lines = (plan / "events.jsonl").read_text().splitlines()
    lines[-1] = '{"type":"activate","at":"2026-12-03T12:30:00+00:00","wave":"W03"}'
    (plan / "events.jsonl").write_text("\n".join(lines) + "\n")
    assert "only a ready wave starts" in errors_of(plan)


def test_show_gives_the_card_with_defaults(plan: Path) -> None:
    code, card = run(plan, "show", "E02-T02")
    assert code == 0
    assert card["verify"] == "just check"
    assert card["epic"]["full_check"] == "just check --sweep"
    assert card["blocked_by"] == [
        {"id": "E02-T01", "why": "contract api:session", "state": "todo"}
    ]
    assert "touches" not in card
    _, qa = run(plan, "show", "E02-QA1")
    assert [t["id"] for t in qa["verifies"]] == ["E02-T01", "E02-T02", "E02-T03"]
    assert qa["qa_machine"] == "qa-host"
    code, _ = run(plan, "show", "E99-T01")
    assert code == 2


def test_render_writes_then_reports_current(plan: Path) -> None:
    shutil.rmtree(plan / "views")
    code, answer = run(plan, "render")
    assert code == 0
    assert ["write", "views/W02-sign-in.graph.json"] in answer["changes"]
    graph = json.loads((plan / "views" / "W02-sign-in.graph.json").read_text())
    assert graph["batches"][0] == ["E02-T01", "E02-T03"]
    assert run(plan, "render", "--check") == (0, {"ok": True})


def test_invalid_json_names_the_file(plan: Path) -> None:
    (plan / "waves" / "W03-billing.json").write_text("{")
    code, answer = run(plan, "check")
    assert code == 1
    assert "W03-billing.json is not valid JSON" in answer["errors"][0]


def test_missing_folder_and_help(tmp_path: Path) -> None:
    code, answer = run(tmp_path / "nope", "check")
    assert code == 1
    assert "not a plan folder" in answer["errors"][0]
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert "examples:" in result.stdout
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "statuss"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode == 2
