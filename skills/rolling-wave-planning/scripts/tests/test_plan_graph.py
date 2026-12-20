"""Run plan_graph.py on copies of references/example."""

import json
import shutil
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime, timezone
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
    if result.returncode == 0:
        lines = result.stdout.splitlines()
        assert len(lines) == 1, result.stdout
        answer = json.loads(lines[0])
    else:
        assert result.stdout == "", result.stdout
        answer = json.loads(result.stderr.strip().splitlines()[-1])
    assert answer["ok"] is (result.returncode == 0), answer
    return result.returncode, answer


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


def test_wave_task_limit_rejects_and_points_to_budget_without_splitting(
    plan: Path,
) -> None:
    edit_project(plan, lambda project: project["limits"].update(wave_tasks=2))
    code, answer = run(plan, "check")
    assert code == 1
    assert any(
        "limits.wave_tasks" in error
        and "project.json" in error
        and "split the wave" not in error
        for error in answer["errors"]
    )

    edit_project(plan, lambda project: project["limits"].update(wave_tasks=30))
    assert run(plan, "check")[0] == 0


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


def test_parallel_tasks_that_touch_one_path_show_with_verbose(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T03").update(touches=["src/auth/login.rs"]),
    )
    code, answer = run(plan, "check")
    assert code == 0
    assert "warnings" not in answer
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--plan", str(plan), "check", "-v"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert "src/auth/** and src/auth/login.rs" in result.stderr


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


def drop_lines(plan: Path, *needles: str) -> None:
    journal = plan / "events.jsonl"
    lines = [
        line
        for line in journal.read_text().splitlines()
        if not any(needle in line for needle in needles)
    ]
    journal.write_text("\n".join(lines) + "\n")


def refused(plan: Path, event: dict[str, Any]) -> str:
    code, answer = run(plan, "log", json.dumps(event))
    assert code == 1, answer
    return " | ".join(answer["errors"])


def test_activation_follows_the_queue(plan: Path) -> None:
    drop_lines(plan, '"wave":"W02"')
    activate = {"type": "activate", "wave": "W03"}
    assert "only a ready wave starts" in refused(plan, activate)
    ready = {"status": "ready", "exit_criteria": ["One.", "Two."]}
    ready |= {"demo": {"none": "x"}}
    ready["epics"] = [{"id": "E02", "continued_from": "W02", "tasks": []}]
    edit_wave(plan, "W03-billing.json", lambda w: w.update(ready))
    edit_wave(plan, "W02-sign-in.json", lambda w: w.update(status="draft"))
    assert "W02 comes first in the queue" in refused(plan, activate)


def test_show_gives_the_card_with_defaults(plan: Path) -> None:
    code, card = run(plan, "show", "E02-T02")
    assert code == 0
    assert card["verify"] == "just check"
    assert card["epic"]["full_check"] == "just check --sweep"
    assert card["blocked_by"] == [
        {"id": "E02-T01", "why": "contract api:session", "state": "todo"}
    ]
    assert card["touches"] == ["src/auth/**", "src/routes/**"]
    assert card["epic"]["wave_goal"] == "A new user creates an account and signs in."
    assert card["epic"]["problem"].startswith("Accounts are created by support")
    assert card["epic"]["traces"] == [
        "00-business-case.md#4-onboarding",
        "SC1",
        "FR-01",
    ]
    _, qa = run(plan, "show", "E02-QA1")
    assert [t["id"] for t in qa["verifies"]] == ["E02-T01", "E02-T02"]
    assert qa["verifies"][1]["after"].startswith("`POST /login`")
    assert qa["verifies"][1]["traps"].startswith("Want:")
    assert qa["verifies"][1]["out_of_scope"] == ["Password reset (E03)"]
    assert qa["qa_machine"] == "qa-host"
    assert "qa_target" not in qa
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: w["epics"][0]["qa"][0].update(qa_target="desktop-b"),
    )
    code, targeted = run(plan, "show", "E02-QA1")
    assert code == 0
    assert targeted["qa_machine"] == "qa-host"
    assert targeted["qa_target"] == "desktop-b"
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


def append_raw(plan: Path, *events: dict[str, Any]) -> None:
    with (plan / "events.jsonl").open("a") as journal:
        for event in events:
            journal.write(json.dumps(event) + "\n")


def human_done(plan: Path) -> None:
    log(plan, {"type": "done", "task": "E02-T03", "result": "Provider chosen"})


def test_project_question_holds_the_gate(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "question", "scope": "project", "text": "Keep Postgres?"})
    _, answer = run(plan, "ready")
    assert answer["agent_ready"] is False
    assert [u["id"] for u in answer["unresolved"]] == ["Q002"]


def test_unknown_question_scope_is_refused(plan: Path) -> None:
    code, answer = run(
        plan, "log", json.dumps({"type": "question", "scope": "E77", "text": "x"})
    )
    assert code == 1
    assert "unknown scope E77" in answer["errors"][0]


def test_activation_needs_answered_questions(plan: Path) -> None:
    drop_lines(plan, '"D003"', '"wave":"W02"')
    assert run(plan, "check")[0] == 0
    activate = {"type": "activate", "wave": "W02"}
    assert "W02 has open PM questions Q001" in refused(plan, activate)


def test_agent_work_waits_for_the_gate_and_its_blockers(plan: Path) -> None:
    code, answer = run(
        plan, "log", json.dumps({"type": "start", "task": "E02-T01", "by": "cook-1"})
    )
    assert code == 1
    assert "W02 waits for E02-T03" in answer["errors"][0]
    human_done(plan)
    code, answer = run(
        plan, "log", json.dumps({"type": "done", "task": "E02-T02", "pr": "#9"})
    )
    assert code == 1
    assert "E02-T02 merges after E02-T01" in answer["errors"][0]
    code, answer = run(
        plan, "log", json.dumps({"type": "start", "task": "E02-T02", "by": "cook-1"})
    )
    assert code == 1
    assert "E02-T02 waits for E02-T01" in answer["errors"][0]


def test_close_needs_finished_work_and_exit_evidence(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "Stop W02.", "why": "test"})
    exit_ = [{"criterion": "x", "met": True, "evidence": "y"}] * 2
    code, answer = run(
        plan,
        "log",
        json.dumps({"type": "close", "wave": "W02", "decision": "D004", "exit": exit_}),
    )
    assert code == 1
    assert (
        "E02-T01, E02-T02, E02-T03, E02-QA1, W02-DEMO of W02 are open"
        in answer["errors"][0]
    )


def test_implemented_wave_never_starts_again(plan: Path) -> None:
    activate = {"type": "activate", "wave": "W01"}
    assert "W01 is implemented; it never starts again" in refused(plan, activate)


def test_drop_needs_a_logged_decision(plan: Path) -> None:
    code, answer = run(
        plan,
        "log",
        json.dumps({"type": "drop", "task": "E02-T02", "why": "x", "decision": "D099"}),
    )
    assert code == 1
    assert "log D099 before dropping E02-T02" in answer["errors"][0]


def test_dropped_prerequisite_blocks_the_plan(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "Drop sessions.", "why": "test"})
    code, answer = run(
        plan,
        "log",
        json.dumps({"type": "drop", "task": "E02-T01", "why": "x", "decision": "D004"}),
    )
    assert code == 1
    assert "E02-T02 waits for dropped E02-T01" in answer["errors"][0]


def test_journal_without_final_newline_still_appends(plan: Path) -> None:
    journal = plan / "events.jsonl"
    journal.write_text(journal.read_text().rstrip("\n"))
    human_done(plan)
    question = {"type": "question", "scope": "W03", "text": "line\u2028separator"}
    log(plan, question)
    assert run(plan, "check")[0] == 0
    assert journal.read_text().endswith("\n")


def test_waits_for_a_later_wave_is_refused(plan: Path) -> None:
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[{"id": "E03", "tasks": [{"id": "E03-T01", "title": "Pay"}]}]
        ),
    )
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(
            waits_for=[{"id": "E03-T01", "why": "result"}]
        ),
    )
    assert "waits for E03-T01 of a later wave" in errors_of(plan)


def test_final_qa_verifies_only_its_wave_and_earlier(plan: Path) -> None:
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[
                {
                    "id": "E02",
                    "continued_from": "W02",
                    "tasks": [{"id": "E02-T04", "title": "Reset password"}],
                }
            ]
        ),
    )
    _, card = run(plan, "show", "E02-QA1")
    assert [t["id"] for t in card["verifies"]] == ["E02-T01", "E02-T02"]


def test_two_rejections_in_a_row_stop_for_the_pm(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    verdict = {"type": "verdict", "verdict": "rejected", "revision": "a", "report": "r"}
    log(plan, {**verdict, "qa": "E02-QA1"})
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: w["epics"][0]["qa"].append(
            {
                "id": "E02-QA2",
                "replaces": "E02-QA1",
                "scenarios": [{"steps": "Sign in", "expect": "Dashboard"}],
            }
        ),
    )
    log(plan, {**verdict, "qa": "E02-QA2"})
    _, status = run(plan, "status")
    assert status["next"] == "pm"
    assert "E02 got two rejected verdicts" in status["reason"]
    log(plan, {"type": "decision", "scope": "E02", "text": "Try again.", "why": "PM"})
    _, status = run(plan, "status")
    assert status["next"] != "pm"


def test_no_stacking_on_a_stopped_blocker(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-2"})
    log(plan, {"type": "stop", "task": "E02-T01", "kind": "impediment", "why": "key"})
    _, answer = run(plan, "ready", "--by", "cook-2")
    assert answer["stackable"] == []


def test_times_compare_across_offsets(plan: Path) -> None:
    append_raw(
        plan,
        {
            "type": "done",
            "at": "2026-12-03T08:00:00-05:00",
            "task": "E02-T03",
            "result": "x",
        },
    )
    assert run(plan, "check")[0] == 0
    append_raw(
        plan, {"type": "question", "at": "z", "id": "Q009", "scope": "W03", "text": "x"}
    )
    assert "use RFC 3339" in errors_of(plan)


def test_event_errors_name_the_field(plan: Path) -> None:
    code, answer = run(plan, "log", json.dumps({"type": "start", "task": "E02-T01"}))
    assert code == 1
    assert "'by' is a required property" in answer["errors"][0]


def test_citations_spare_urls_and_catch_source_lines(plan: Path) -> None:
    def today(text: str) -> int:
        edit_wave(
            plan, "W02-sign-in.json", lambda w: task(w, "E02-T02").update(today=text)
        )
        return run(plan, "check")[0]

    assert today("Calls https://foo.app:443 and foo.test:3000.") == 0
    assert today("See Makefile:12.") == 1
    assert today("See src/auth/login.rs#L42.") == 1
    assert today("See login.rs:42.") == 1


def test_qa_card_lists_the_needs_of_its_tasks(plan: Path) -> None:
    need = {"what": "Stripe key", "check": 'test -n "$KEY"'}
    edit_wave(
        plan, "W02-sign-in.json", lambda w: task(w, "E02-T01").update(needs=[need])
    )
    _, card = run(plan, "show", "E02-QA1")
    assert card["needs"] == [need]


def test_help_command_and_typo_suggestion(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "help", "log"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert "--dry-run" in result.stdout
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--plan", str(tmp_path), "statsu"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode == 2
    assert "did you mean `status`" in result.stderr


def test_only_the_pm_answers_a_pm_question(plan: Path) -> None:
    log(plan, {"type": "question", "scope": "W03", "text": "Which provider?"})
    decision = {"type": "decision", "text": "Stripe", "why": "x", "resolves": ["Q002"]}
    code, answer = run(plan, "log", json.dumps({**decision, "by": "coordinator"}))
    assert code == 1
    assert "only the PM answers Q002" in answer["errors"][0]
    log(plan, decision)


def move_task(plan: Path, task_id: str, source: str, target: str) -> None:
    moved: dict[str, Any] = {}

    def take(wave: dict[str, Any]) -> None:
        epic = wave["epics"][0]
        moved.update(next(t for t in epic["tasks"] if t["id"] == task_id))
        epic["tasks"] = [t for t in epic["tasks"] if t["id"] != task_id]

    edit_wave(plan, source, take)
    edit_wave(
        plan,
        target,
        lambda w: w.update(
            epics=[{"id": "E02", "continued_from": "W02", "tasks": [moved]}]
        ),
    )


def test_carry_follows_the_last_move(plan: Path) -> None:
    move_task(plan, "E02-T02", "W02-sign-in.json", "W03-billing.json")
    log(plan, {"type": "carry", "task": "E02-T02", "to": "W03"})
    assert run(plan, "check")[0] == 0
    shutil.copy(
        plan / "waves" / "W03-billing.json", plan / "waves" / "W04-reports.json"
    )
    edit_wave(plan, "W04-reports.json", lambda w: w.update(id="W04", status="draft"))
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[]))
    edit_project(plan, lambda p: p["waves"].append("W04"))
    assert "its last carry went to W03" in errors_of(plan)
    log(plan, {"type": "carry", "task": "E02-T02", "to": "W04"})
    code, answer = run(
        plan, "log", json.dumps({"type": "carry", "task": "W02-DEMO", "to": "W04"})
    )
    assert code == 1
    assert "never carry the demo" in answer["errors"][0]


def test_human_task_cannot_wait_for_agent_work_of_its_wave(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T03").update(
            waits_for=[{"id": "E02-T01", "why": "result"}]
        ),
    )
    assert "a human task holds the gate of W02" in errors_of(plan)


def test_nit_finding_needs_no_fix_task(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    verdict = {"type": "verdict", "qa": "E02-QA1", "revision": "a", "report": "r"}
    log(plan, {**verdict, "verdict": "accepted-with-findings"})
    log(plan, {"type": "finding", "qa": "E02-QA1", "severity": "nit", "text": "Typo"})
    _, status = run(plan, "status")
    assert status["next"] == "execute"
    assert status["waves"][1]["epics_done"] == 1


def test_graph_shows_earlier_waves_it_waits_for(plan: Path) -> None:
    graph = json.loads((plan / "views" / "W02-sign-in.graph.json").read_text())
    outside = [n for n in graph["nodes"] if n["wave"] != "W02"]
    assert outside == [
        {"id": "E01-T01", "kind": "task", "wave": "W01", "title": "Add the CI baseline"}
    ]
    view = (plan / "views" / "W02-sign-in.md").read_text()
    assert 'E01_T01["E01-T01 (W01)"]' in view


def test_a_whole_wave_from_gate_to_close(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "question", "scope": "E02-T02", "text": "One error message?"})
    log(plan, {"type": "decision", "text": "Yes.", "why": "PM", "resolves": ["Q002"]})
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-1"})
    assert run(plan, "ready")[1]["candidate"] == ["E02-QA1"]
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#10"})
    log(plan, {"type": "done", "task": "E02-T02", "pr": "#11"})
    verdict = {"type": "verdict", "revision": "abc", "report": "qa/r1.json"}
    log(plan, {**verdict, "qa": "E02-QA1", "verdict": "rejected"})
    log(
        plan, {"type": "finding", "qa": "E02-QA1", "severity": "blocker", "text": "500"}
    )
    log(plan, {"type": "discovery", "from": "E02-T02", "text": "Lockout"})
    assert run(plan, "status")[1]["next"] == "triage"

    fix = {"id": "E02-T04", "title": "Fix 500", "today": "500", "after": "401"}
    fix |= {"acceptance": ["A wrong password returns 401."], "fixes": "F001"}
    extra = {"id": "E02-T05", "title": "Lock out", "today": "x", "after": "y"}
    extra |= {"acceptance": ["Five failures lock the account."], "from": "X001"}
    reqa: dict[str, Any] = {"id": "E02-QA2", "replaces": "E02-QA1"}
    reqa["scenarios"] = [{"steps": "Sign in wrong", "expect": "One error"}]

    def triage(wave: dict[str, Any]) -> None:
        wave["epics"][0]["tasks"] += [fix, extra]
        wave["epics"][0]["qa"].append(reqa)

    edit_wave(plan, "W02-sign-in.json", triage)
    code, status = run(plan, "status")
    assert code == 0, status
    assert status["next"] == "execute"
    log(plan, {"type": "start", "task": "E02-T04", "by": "cook-2"})
    log(plan, {"type": "done", "task": "E02-T04", "pr": "#12"})
    move_task(plan, "E02-T05", "W02-sign-in.json", "W03-billing.json")
    log(plan, {"type": "carry", "task": "E02-T05", "to": "W03"})
    log(plan, {**verdict, "qa": "E02-QA2", "verdict": "accepted"})
    log(plan, {"type": "finding_closed", "finding": "F001", "evidence": "qa/r2.json"})
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "docs/demos/W02.md"})
    log(plan, {"type": "decision", "text": "W02 is implemented.", "why": "QA2 passed"})
    criteria = json.loads((plan / "waves" / "W02-sign-in.json").read_text())[
        "exit_criteria"
    ]
    exit_ = [{"criterion": c, "met": True, "evidence": "E02-QA2"} for c in criteria]
    log(plan, {"type": "close", "wave": "W02", "decision": "D005", "exit": exit_})
    code, status = run(plan, "status")
    assert code == 0
    assert status["waves"][1]["status"] == "implemented"
    assert status["waves"][1]["late_questions"] == ["Q002"]
    assert status["next"] == "plan"
    assert run(plan, "render", "--check")[0] == 0


def test_replanning_keeps_past_events_valid(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02", "W02-DEMO"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    fix = {
        "id": "E02-T04",
        "title": "Fix",
        "today": "x",
        "after": "y",
        "acceptance": ["z"],
    }
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["tasks"].append(fix))
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_verdict_needs_the_work_and_the_gate(plan: Path) -> None:
    verdict = {"type": "verdict", "qa": "E02-QA1", "verdict": "accepted"}
    verdict |= {"revision": "a", "report": "r"}
    assert "W02 waits for E02-T03" in refused(plan, verdict)
    human_done(plan)
    assert "E02-QA1 cannot test E02-T01, E02-T02 yet" in refused(plan, verdict)


def test_started_work_finishes_while_a_late_question_is_open(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-2"})
    log(plan, {"type": "question", "scope": "E02", "text": "Keep the remember-me box?"})
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#21"})
    assert "W02 waits for Q002" in refused(
        plan, {"type": "start", "task": "E02-T02", "by": "cook-2"}
    )


def test_carry_a_released_task(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-2"})
    log(plan, {"type": "release", "task": "E02-T01", "why": "cook-2 stopped"})
    move_task(plan, "E02-T02", "W02-sign-in.json", "W03-billing.json")
    log(plan, {"type": "carry", "task": "E02-T02", "to": "W03"})
    assert run(plan, "check")[0] == 0
    _, answer = run(plan, "ready")
    assert answer["ready"] == ["E02-T01"]


def test_epic_wait_skips_dropped_tasks(plan: Path) -> None:
    def add_epic(wave: dict[str, Any]) -> None:
        wave["epics"] = [
            {
                "id": "E03",
                "outcome": "A user pays for a plan.",
                "tasks": [
                    {
                        "id": "E03-T01",
                        "title": "Add checkout",
                        "waits_for": [{"id": "E02", "why": "result"}],
                    }
                ],
            }
        ]

    edit_wave(plan, "W03-billing.json", add_epic)
    assert run(plan, "check")[0] == 0
    log(plan, {"type": "decision", "text": "Drop the login endpoint.", "why": "test"})
    log(plan, {"type": "drop", "task": "E02-T02", "why": "x", "decision": "D004"})
    assert run(plan, "check")[0] == 0
    _, card = run(plan, "show", "E03-T01")
    assert {b["id"] for b in card["blocked_by"]} == {"E02-T01", "E02-T03"}


def test_touches_ignore_dot_slash_and_trailing_slash(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T03").update(touches=["./src/auth/"]),
    )
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--plan", str(plan), "check", "-v"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert "src/auth/** and ./src/auth/" in result.stderr or (
        "./src/auth/ and src/auth/**" in result.stderr
    )


def test_citations_in_the_demo_and_the_scope(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: w.update(demo={"after": ["Open settings.gradle:4 to see it"]}),
    )
    assert "cites `settings.gradle:4`" in errors_of(plan)


def test_close_needs_the_pm_and_the_exact_criteria(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(
        plan,
        {
            "type": "verdict",
            "qa": "E02-QA1",
            "verdict": "accepted",
            "revision": "a",
            "report": "r",
        },
    )
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "No demo"})
    log(plan, {"type": "decision", "text": "Close.", "why": "x", "by": "coordinator"})
    exit_ = [{"criterion": "bogus", "met": True, "evidence": "x"}] * 2
    close = {"type": "close", "wave": "W02", "decision": "D004", "exit": exit_}
    assert "D004 is not one" in refused(plan, close)
    close["decision"] = "D001"
    assert "D001 is not one" in refused(plan, close)
    log(plan, {"type": "decision", "text": "Close.", "why": "x", "scope": "W03"})
    close["decision"] = "D005"
    assert "D005 is not one" in refused(plan, close)
    log(plan, {"type": "decision", "text": "Close.", "why": "x"})
    close["decision"] = "D006"
    assert "with its exact text" in refused(plan, close)


def test_rejected_final_qa_needs_a_plan_before_close(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02", "W02-DEMO"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(
        plan,
        {
            "type": "verdict",
            "qa": "E02-QA1",
            "verdict": "rejected",
            "revision": "a",
            "report": "r",
        },
    )
    log(plan, {"type": "decision", "text": "Close.", "why": "x"})
    criteria = json.loads((plan / "waves" / "W02-sign-in.json").read_text())[
        "exit_criteria"
    ]
    exit_ = [{"criterion": c, "met": False, "evidence": "x"} for c in criteria]
    close = {"type": "close", "wave": "W02", "decision": "D004", "exit": exit_}
    assert "plan a re-QA or a fix for E02-QA1" in refused(plan, close)


def test_dropped_wave_cannot_feed_a_contract(plan: Path) -> None:
    edit_wave(
        plan,
        "W01-walking-skeleton.json",
        lambda w: w.update(status="dropped", dropped={"why": "x", "decision": "D001"}),
    )
    assert "waits for E01-T01 of dropped wave W01" in errors_of(plan)


def test_only_tasks_stack_and_terminal_states_stay(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-1"})
    assert "W02-DEMO waits for" in refused(
        plan, {"type": "start", "task": "W02-DEMO", "by": "cook-1"}
    )
    log(plan, {"type": "stop", "task": "E02-T02", "kind": "impediment", "why": "key"})
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#1"})
    assert "E02-T02 is stopped" in refused(
        plan, {"type": "done", "task": "E02-T02", "pr": "#2"}
    )


def test_coordinator_cannot_lift_the_rejection_stop(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    verdict = {"type": "verdict", "verdict": "rejected", "revision": "a", "report": "r"}
    log(plan, {**verdict, "qa": "E02-QA1"})
    reqa = {
        "id": "E02-QA2",
        "replaces": "E02-QA1",
        "scenarios": [{"steps": "a", "expect": "b"}],
    }
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].append(reqa))
    log(plan, {**verdict, "qa": "E02-QA2"})
    log(
        plan,
        {
            "type": "decision",
            "scope": "E02",
            "text": "Go",
            "why": "x",
            "by": "coordinator",
        },
    )
    assert run(plan, "status")[1]["next"] == "pm"


def test_citations_in_verify_and_needs(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(verify="See Dockerfile:5"),
    )
    assert "cites `Dockerfile:5`" in errors_of(plan)


def test_event_type_must_be_a_name(plan: Path) -> None:
    code, answer = run(plan, "log", json.dumps({"type": []}))
    assert code == 1
    assert "unknown event type" in answer["errors"][0]


def fix_and_reqa(plan: Path) -> None:
    fix = {"id": "E02-T04", "title": "Fix 500", "today": "500", "after": "401"}
    fix |= {"acceptance": ["A wrong password returns 401."], "fixes": "F001"}
    reqa: dict[str, Any] = {"id": "E02-QA2", "replaces": "E02-QA1"}
    reqa["scenarios"] = [{"steps": "Sign in wrong", "expect": "One error"}]

    def triage(wave: dict[str, Any]) -> None:
        wave["epics"][0]["tasks"].append(fix)
        wave["epics"][0]["qa"].append(reqa)

    edit_wave(plan, "W02-sign-in.json", triage)


REJECTED = {
    "type": "verdict",
    "qa": "E02-QA1",
    "verdict": "rejected",
    "revision": "a",
    "report": "r",
}


def test_carry_a_started_task(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-2"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-2"})
    move_task(plan, "E02-T02", "W02-sign-in.json", "W03-billing.json")
    log(plan, {"type": "carry", "task": "E02-T02", "to": "W03"})
    assert run(plan, "check")[0] == 0
    _, answer = run(plan, "ready")
    assert answer["taken"] == {"E02-T01": "cook-2"}
    _, card = run(plan, "show", "E02-T02")
    assert card["state"] == "todo"


def test_demo_done_before_a_rejected_qa_stays_valid(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "docs/demos/W02.md"})
    log(plan, REJECTED)
    log(
        plan, {"type": "finding", "qa": "E02-QA1", "severity": "blocker", "text": "500"}
    )
    fix_and_reqa(plan)
    code, status = run(plan, "status")
    assert code == 0, status
    assert status["next"] == "execute"


def test_rejected_qa_without_a_plan_goes_to_triage(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, REJECTED)
    _, status = run(plan, "status")
    assert status["next"] == "triage"
    assert "E02-QA1" in status["reason"]
    log(plan, {"type": "decision", "text": "Ship.", "why": "x", "waives": ["E02-QA1"]})
    assert run(plan, "status")[1]["next"] != "triage"


def test_verdict_and_start_respect_gate_stop_and_waiver(plan: Path) -> None:
    human_done(plan)
    for item in ("E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, {"type": "question", "scope": "E02", "text": "Keep the remember-me box?"})
    accepted = {**REJECTED, "verdict": "accepted"}
    assert "W02 waits for Q002" in refused(plan, accepted)
    log(plan, {"type": "decision", "text": "No.", "why": "x", "resolves": ["Q002"]})
    log(plan, {"type": "start", "task": "E02-QA1", "by": "qa-1"})
    log(plan, {"type": "stop", "task": "E02-QA1", "kind": "impediment", "why": "vm"})
    assert "E02-QA1 is stopped" in refused(plan, accepted)
    log(
        plan,
        {"type": "decision", "text": "Skip QA.", "why": "x", "waives": ["E02-QA1"]},
    )
    assert "finished or waived" in refused(
        plan, {"type": "start", "task": "E02-QA1", "by": "qa-2"}
    )


def test_a_decision_resolves_a_stopped_demo(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, {"type": "stop", "task": "W02-DEMO", "kind": "replan", "why": "no data"})
    assert run(plan, "status")[1]["next"] == "triage"
    log(
        plan,
        {
            "type": "decision",
            "text": "Seed data.",
            "why": "x",
            "resolves": ["W02-DEMO"],
        },
    )
    assert run(plan, "status")[1]["next"] != "triage"


def test_impediment_that_blocks_all_work_goes_to_the_pm(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "stop", "task": "E02-T01", "kind": "impediment", "why": "key"})
    _, status = run(plan, "status")
    assert status["next"] == "pm"
    assert "E02-T01 stopped on an impediment" in status["reason"]


def test_epic_continued_later_keeps_earlier_waits(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T01").update(waits_for=[{"id": "E01", "why": "result"}]),
    )
    extra = {"id": "E01-T09", "title": "Add a health page"}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[{"id": "E01", "continued_from": "W01", "tasks": [extra]}]
        ),
    )
    assert run(plan, "check")[0] == 0
    _, card = run(plan, "show", "E02-T01")
    assert card["blocked_by"] == []


def test_dropped_wave_leaves_its_epic_done(plan: Path) -> None:
    extra = {"id": "E01-T09", "title": "Add a health page"}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            status="dropped",
            dropped={"why": "x", "decision": "D001"},
            epics=[{"id": "E01", "continued_from": "W01", "tasks": [extra]}],
        ),
    )
    _, status = run(plan, "status")
    assert status["waves"][0]["epics_done"] == 1


def test_carry_the_only_final_qa(plan: Path) -> None:
    moved: dict[str, Any] = {}

    def take(wave: dict[str, Any]) -> None:
        moved.update(wave["epics"][0]["qa"][0])
        del wave["epics"][0]["qa"]

    edit_wave(plan, "W02-sign-in.json", take)
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[{"id": "E02", "continued_from": "W02", "tasks": [], "qa": [moved]}]
        ),
    )
    assert "add a final QA task in this wave" in errors_of(plan)
    log(plan, {"type": "carry", "task": "E02-QA1", "to": "W03"})
    assert run(plan, "check")[0] == 0
    ready = {
        "status": "ready",
        "exit_criteria": ["QA accepts sign-in.", "Support sees no error."],
        "demo": {"none": "QA only."},
    }
    edit_wave(plan, "W03-billing.json", lambda w: w.update(ready))
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_help_wins_over_an_unknown_command(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "statsu", "--help"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
        cwd=tmp_path,
    )
    assert result.returncode == 0
    assert result.stdout.startswith("usage: plan_graph.py")


def test_card_reads_full_check_of_its_own_epic_part(plan: Path) -> None:
    extra = {"id": "E02-T09", "title": "Add a logout button"}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[
                {
                    "id": "E02",
                    "continued_from": "W02",
                    "full_check": "just e2e",
                    "tasks": [extra],
                }
            ]
        ),
    )
    _, card = run(plan, "show", "E02-T09")
    assert card["epic"]["full_check"] == "just e2e"


def test_citation_with_a_dotted_file_name(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(verify="See src/auth/login.test.proto:42"),
    )
    assert "cites `src/auth/login.test.proto:42`" in errors_of(plan)


def test_active_wave_stays_ready(plan: Path) -> None:
    edit_wave(plan, "W02-sign-in.json", lambda w: w.update(status="draft"))
    assert "W02 is active; keep its status `ready`" in errors_of(plan)


def test_qa_never_tests_stopped_work(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-1"})
    log(plan, {"type": "stop", "task": "E02-T02", "kind": "impediment", "why": "key"})
    assert "E02-QA1 cannot test E02-T02 yet" in refused(
        plan, {"type": "start", "task": "E02-QA1", "by": "qa-1"}
    )
    assert "E02-QA1 cannot test E02-T02 yet" in refused(
        plan, {**REJECTED, "verdict": "accepted"}
    )


def test_fixes_in_a_dropped_wave_do_not_count(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "docs/demos/W02.md"})
    log(plan, REJECTED)
    log(
        plan, {"type": "finding", "qa": "E02-QA1", "severity": "blocker", "text": "500"}
    )
    fix = {"id": "E02-T04", "title": "Fix 500", "fixes": "F001"}
    reqa = {"id": "E02-QA2", "replaces": "E02-QA1"}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            status="dropped",
            dropped={"why": "x", "decision": "D001"},
            epics=[
                {"id": "E02", "continued_from": "W02", "tasks": [fix], "qa": [reqa]}
            ],
        ),
    )
    _, status = run(plan, "status")
    assert status["next"] == "triage"
    assert "E02-QA1" in status["reason"] and "F001" in status["reason"]


def test_wait_on_qa_checks_the_wave_of_its_re_qa(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T03").update(waits_for=[{"id": "E01-QA1", "why": "qa"}]),
    )
    reqa = {"id": "E01-QA2", "replaces": "E01-QA1"}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[{"id": "E01", "continued_from": "W01", "tasks": [], "qa": [reqa]}]
        ),
    )
    assert "whose re-QA E01-QA2 is in a later wave" in errors_of(plan)


def test_new_question_takes_its_wave_from_the_journal(plan: Path) -> None:
    human_done(plan)
    log(
        plan,
        {
            "type": "question",
            "scope": "project",
            "text": "Keep Postgres?",
            "wave": "W03",
        },
    )
    _, status = run(plan, "status")
    assert status["waves"][1]["late_questions"] == ["Q002"]
    assert "late_questions" not in status["waves"][2]


def test_event_text_must_be_utf8(plan: Path) -> None:
    code, answer = run(
        plan, "log", '{"type":"question","scope":"W02","text":"\\ud800"}'
    )
    assert code == 2
    assert "not UTF-8" in answer["errors"][0]


def test_unstarted_work_cannot_finish_through_a_closed_gate(plan: Path) -> None:
    assert "W02 waits for E02-T03" in refused(
        plan, {"type": "done", "task": "E02-T01", "pr": "#1"}
    )
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "question", "scope": "E02", "text": "Keep the remember-me box?"})
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#1"})


def test_stop_only_open_work(plan: Path) -> None:
    assert "stop only open work" in refused(
        plan, {"type": "stop", "task": "E01-T01", "kind": "replan", "why": "x"}
    )


def test_only_the_pm_drops_a_qa_task(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "No QA.", "why": "x", "by": "coordinator"})
    drop = {"type": "drop", "task": "E02-QA1", "why": "x", "decision": "D004"}
    assert "only the PM drops or waives QA task E02-QA1" in refused(plan, drop)


def test_pm_waiver_ends_the_rejection_streak(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, REJECTED)
    reqa: dict[str, Any] = {"id": "E02-QA2", "replaces": "E02-QA1"}
    reqa["scenarios"] = [{"steps": "Sign in wrong", "expect": "One error"}]
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].append(reqa))
    log(plan, {**REJECTED, "qa": "E02-QA2"})
    assert run(plan, "status")[1]["next"] == "pm"
    log(plan, {"type": "decision", "text": "Ship.", "why": "x", "waives": ["E02-QA2"]})
    assert run(plan, "status")[1]["next"] != "pm"


def test_help_of_an_unknown_command_is_a_usage_error(tmp_path: Path) -> None:
    for args, code in ((["help", "statsu"], 2), (["-vh", "statsu"], 0)):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            check=False,
            text=True,
            timeout=30,
            cwd=tmp_path,
        )
        assert result.returncode == code, args
        if code == 2:
            assert "did you mean `status`" in result.stderr


def test_event_from_the_future_is_refused(plan: Path) -> None:
    event = {
        "type": "question",
        "scope": "W02",
        "text": "x",
        "at": "2099-01-01T00:00:00Z",
    }
    code, answer = run(plan, "log", json.dumps(event))
    assert code == 2
    assert "in the future" in answer["errors"][0]


def test_task_cannot_use_a_contract_it_defines(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T01").update(uses=["api:session"]),
    )
    assert "defines and uses api:session" in errors_of(plan)


def test_host_names_are_not_citations(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(verify="Call api.example.cc:443"),
    )
    assert run(plan, "check")[0] == 0
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(verify="See LOGIN.RS:42"),
    )
    assert "cites `LOGIN.RS:42`" in errors_of(plan)


DROPPED = {"status": "dropped", "dropped": {"why": "x", "decision": "D001"}}
GENERATED = "<!-- Generated by plan_graph.py render. Edit the JSON files, not this view. -->\n\n"


@pytest.mark.parametrize(
    ("event", "message"),
    [
        ({"type": "activate", "wave": "W03"}, "W02 is active; close it before"),
        ({"type": "activate", "wave": "W01"}, "W01 is implemented"),
        (
            {
                "type": "close",
                "wave": "W03",
                "decision": "D003",
                "exit": [{"criterion": "x", "met": True, "evidence": "x"}],
            },
            "W03 is not the active wave",
        ),
        (
            {
                "type": "close",
                "wave": "W02",
                "decision": "D999",
                "exit": [{"criterion": "x", "met": True, "evidence": "x"}],
            },
            "D999 is not one",
        ),
        (
            {"type": "drop", "task": "E02-T01", "why": "x", "decision": "D888"},
            "log D888 before dropping E02-T01",
        ),
        ({"type": "resume", "task": "E02-T01"}, "E02-T01 is not stopped"),
        (
            {"type": "decision", "id": "D004", "text": "x", "why": "x"}
            | {"resolves": ["E01-T01"]},
            "resolves E01-T01, which is not an open",
        ),
        (
            {"type": "decision", "id": "D004", "text": "x", "why": "x"}
            | {"resolves": ["Q001"]},
            "Q001 is already answered",
        ),
        ({"type": "start", "task": "E01-T01", "by": "x"}, "E01-T01 is finished"),
        ({"type": "done", "task": "E01-T01", "pr": "#2"}, "E01-T01 is already done"),
        (
            {"type": "verdict", "qa": "E01-QA1", "verdict": "accepted"}
            | {"revision": "a", "report": "r"},
            "E01-QA1 has its verdict",
        ),
        ({"type": "release", "task": "E02-T01", "why": "x"}, "nobody holds E02-T01"),
    ],
)
def test_check_replays_the_rules_of_the_journal_itself(
    plan: Path, event: dict[str, Any], message: str
) -> None:
    append_raw(plan, {**event, "at": "2026-12-04T00:00:00+00:00"})
    assert message in errors_of(plan)


def test_dropped_wave_keeps_its_own_waits(plan: Path) -> None:
    api = {"id": "E03-T01", "title": "Add the checkout API", "defines": ["api:pay"]}
    page = {"id": "E03-T02", "title": "Add the checkout page", "uses": ["api:pay"]}
    epic = {"id": "E03", "tasks": [api, page]}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(DROPPED, epics=[epic]))
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_human_task_can_wait_for_a_human_task_of_its_wave(plan: Path) -> None:
    key: dict[str, Any] = {"id": "E02-T04", "title": "Store the provider key"}
    key["executor"] = "human"
    key |= {"kind": "chore", "today": "No key.", "after": "The key is stored."}
    key |= {"acceptance": ["The key is in the vault."]}
    key["waits_for"] = [{"id": "E02-T03", "why": "human"}]
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["tasks"].append(key))
    code, answer = run(plan, "check")
    assert code == 0, answer


def reject_qa1(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, REJECTED)


def test_dropped_re_qa_never_hides_the_live_one(plan: Path) -> None:
    reject_qa1(plan)
    live: dict[str, Any] = {"id": "E02-QA3", "replaces": "E02-QA1"}
    live["scenarios"] = [{"steps": "Sign in", "expect": "Dashboard"}]
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].append(live))
    bill: dict[str, Any] = {"id": "E03-T01", "title": "Bill a signed-in user"}
    bill["waits_for"] = [{"id": "E02-QA1", "why": "qa"}]
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(epics=[{"id": "E03", "tasks": [bill]}]),
    )
    dead = {"id": "E02", "continued_from": "W02", "tasks": []}
    dead["qa"] = [{"id": "E02-QA2", "replaces": "E02-QA1"}]
    wave = {"schema": "rwp/wave@6", "id": "W04", "title": "extra", "goal": "x"}
    wave |= {"scope": ["x"], **DROPPED, "epics": [dead]}
    (plan / "waves" / "W04-extra.json").write_text(json.dumps(wave))
    edit_project(plan, lambda p: p["waves"].append("W04"))
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_qa_has_one_live_re_qa_and_never_replaces_itself(plan: Path) -> None:
    reject_qa1(plan)
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: w["epics"][0]["qa"][0].update(replaces="E02-QA1"),
    )
    assert "E02-QA1: a QA task cannot replace itself" in errors_of(plan)
    edit_wave(
        plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"][0].pop("replaces")
    )
    scenarios = [{"steps": "Sign in", "expect": "Dashboard"}]
    twins = [
        {"id": qa_id, "replaces": "E02-QA1", "scenarios": scenarios}
        for qa_id in ("E02-QA2", "E02-QA3")
    ]
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].extend(twins))
    assert "E02-QA1 has more than one live re-QA: E02-QA2, E02-QA3" in errors_of(plan)


def test_final_qa_carried_to_a_dropped_wave_is_gone(plan: Path) -> None:
    moved: dict[str, Any] = {}

    def take(wave: dict[str, Any]) -> None:
        moved.update(wave["epics"][0]["qa"][0])
        del wave["epics"][0]["qa"]

    edit_wave(plan, "W02-sign-in.json", take)
    later = {"id": "E02", "continued_from": "W02", "tasks": [], "qa": [moved]}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[later]))
    log(plan, {"type": "carry", "task": "E02-QA1", "to": "W03"})
    edit_wave(plan, "W03-billing.json", lambda w: w.update(DROPPED))
    assert "W02/E02: add a final QA task in this wave" in errors_of(plan)


def test_help_of_help(tmp_path: Path) -> None:
    for args in (["help", "--help"], ["help", "-h"]):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            check=False,
            text=True,
            timeout=30,
            cwd=tmp_path,
        )
        assert result.returncode == 0, (args, result.stderr)
        assert "examples:" in result.stdout


@pytest.mark.parametrize(
    ("setup", "args", "message"),
    [
        (lambda p: (p / "project.json").write_text("[]"), ["check"], "project.json"),
        (lambda p: None, ["show", "--", "-E02"], "unknown ID -E02"),
        (
            lambda p: (p / "waves" / "W03-billing.json").chmod(0),
            ["check"],
            "W03-billing.json is unreadable",
        ),
        (
            lambda p: (p / "views" / "README.md").unlink(),
            ["render", "--check"],
            "views are out of date",
        ),
    ],
)
def test_bad_input_fails_with_one_named_error(
    plan: Path, setup: Callable[[Path], object], args: list[str], message: str
) -> None:
    setup(plan)
    code, answer = run(plan, *args)
    assert code in {1, 2}
    assert message in answer["errors"][0]


def test_render_dry_run_and_stale_views(plan: Path) -> None:
    (plan / "views" / "W09-old.md").write_text(GENERATED + "old")
    code, answer = run(plan, "render", "-n")
    assert code == 0
    assert answer["changes"] == [["delete", "views/W09-old.md"]]
    assert (plan / "views" / "W09-old.md").exists()
    run(plan, "render")
    assert not (plan / "views" / "W09-old.md").exists()


def test_settled_work_stays_settled(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "Skip.", "why": "x", "waives": ["E02-QA1"]})
    for event in (
        {"type": "carry", "task": "E02-QA1", "to": "W03"},
        {"type": "drop", "task": "E02-QA1", "why": "x", "decision": "D004"},
    ):
        assert "is finished or waived" in refused(plan, event)


def test_no_human_work_in_a_dropped_wave(plan: Path) -> None:
    chore = {"id": "E03-T01", "title": "Open the merchant account"}
    chore |= {"executor": "human", "kind": "chore"}
    epic = {"id": "E03", "tasks": [chore]}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(DROPPED, epics=[epic]))
    done = {"type": "done", "task": "E03-T01", "result": "Account open"}
    assert "W03 is dropped" in refused(plan, done)


def test_epic_appears_once_per_wave(plan: Path) -> None:
    twin = {"id": "E02", "continued_from": "W02", "tasks": []}
    twin["qa"] = [{"id": "E02-QA9", "scenarios": [{"steps": "x", "expect": "y"}]}]
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"].append(twin))
    assert "E02 appears twice in W02" in errors_of(plan)


def test_dropped_task_leaves_its_contracts(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "Drop the endpoint.", "why": "x"})
    log(plan, {"type": "drop", "task": "E02-T02", "why": "x", "decision": "D004"})
    move_task(plan, "E02-T01", "W02-sign-in.json", "W03-billing.json")
    log(plan, {"type": "carry", "task": "E02-T01", "to": "W03"})
    assert run(plan, "check")[0] == 0


def test_a_new_task_takes_the_contract_of_a_dropped_one(plan: Path) -> None:
    def replace(wave: dict[str, Any]) -> None:
        tasks = wave["epics"][0]["tasks"]
        tasks.append({**tasks[0], "id": "E02-T04", "title": "Store sessions in Redis"})

    log(plan, {"type": "decision", "text": "Use Redis.", "why": "x"})
    edit_wave(plan, "W02-sign-in.json", replace)
    assert "contract api:session: defined by E02-T01, E02-T04" in errors_of(plan)
    log(plan, {"type": "drop", "task": "E02-T01", "why": "x", "decision": "D004"})
    assert run(plan, "check")[0] == 0


def test_views_stay_inside_the_plan(plan: Path) -> None:
    (plan / "views" / "notes.txt").write_text("mine")
    (plan / "views" / ".gitkeep").write_text("")
    (plan / "views" / "W09-gone.md").write_text(GENERATED + "stale")
    (plan / "views" / "W02-review-notes.md").write_text("# My notes")
    code, answer = run(plan, "render")
    assert code == 0
    assert answer["changes"] == [["delete", "views/W09-gone.md"]]
    assert (plan / "views" / "notes.txt").exists()
    assert (plan / "views" / "W02-review-notes.md").exists()
    assert (plan / "views" / ".gitkeep").exists()
    shutil.rmtree(plan / "views")
    (plan / "views").symlink_to(".")
    code, answer = run(plan, "render")
    assert code == 1
    assert "views/ must be a plain folder" in answer["errors"][0]
    assert (plan / "project.json").exists() and (plan / "events.jsonl").exists()
    human = {"type": "done", "task": "E02-T03", "result": "Provider chosen"}
    assert "views/ must be a plain folder" in refused(plan, human)


def test_carry_goes_to_a_live_wave(plan: Path) -> None:
    edit_wave(plan, "W03-billing.json", lambda w: w.update(DROPPED))
    carry = {"type": "carry", "task": "E02-QA1", "to": "W03"}
    assert "W03 is dropped; carry to a live wave" in refused(plan, carry)


def test_epic_with_tasks_needs_a_live_final_qa_to_be_done(plan: Path) -> None:
    work = {"id": "E03-T01", "title": "Bill"}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(epics=[{"id": "E03", "tasks": [work]}]),
    )
    append_raw(plan, {"type": "done", "task": "E03-T01", "pr": "#1", "at": now()})
    _, status = run(plan, "status")
    assert status["waves"][2]["epics_done"] == 0


def test_a_human_only_epic_is_done_without_qa(plan: Path) -> None:
    chore = {"id": "E03-T01", "title": "Sign the contract", "executor": "human"}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(epics=[{"id": "E03", "tasks": [chore]}]),
    )
    log(plan, {"type": "done", "task": "E03-T01", "result": "Signed"})
    _, status = run(plan, "status")
    assert status["waves"][2]["epics_done"] == 1


def test_intermediate_re_qa_keeps_what_it_covers(plan: Path) -> None:
    check = {"id": "E02-QA2", "final": False, "verifies": ["E02-T01"]}
    check["scenarios"] = [{"steps": "Create a session", "expect": "It expires"}]
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].append(check))
    human_done(plan)
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#1"})
    log(plan, {**REJECTED, "qa": "E02-QA2"})
    reqa = {"id": "E02-QA3", "final": False, "verifies": ["E02-T02"]}
    reqa |= {"replaces": "E02-QA2", "scenarios": check["scenarios"]}
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].append(reqa))
    assert "E02-QA3: a re-QA still verifies E02-T01" in errors_of(plan)


@pytest.mark.parametrize(
    ("text", "cited"),
    [
        ("See auth.service.ts:42", "auth.service.ts:42"),
        ("See login.spec.js:42", "login.spec.js:42"),
        ("See https://github.com/o/r/blob/main/src/a.rs#L10", "#L10"),
        ("Call api.example.cc:443", None),
    ],
)
def test_more_citations(plan: Path, text: str, cited: str | None) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(
            needs=[{"what": "A test account", "check": text}]
        ),
    )
    if cited is None:
        assert run(plan, "check")[0] == 0
    else:
        assert cited in errors_of(plan)


def test_first_part_of_a_ready_epic_traces_its_need(plan: Path) -> None:
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0].update(traces=[]))
    assert "traces" in errors_of(plan)


def test_check_replays_resume_and_qa_drop_rules(plan: Path) -> None:
    log(plan, {"type": "stop", "task": "E02-T01", "kind": "impediment", "why": "key"})
    at = "2026-12-20T00:00:00+00:00"
    append_raw(
        plan, {"type": "resume", "task": "E02-T01", "decision": "D777", "at": at}
    )
    assert "log D777 before resuming" in errors_of(plan)
    drop_lines(plan, "D777")
    coordinator = {"type": "decision", "id": "D004", "text": "x", "why": "x"}
    append_raw(plan, {**coordinator, "by": "coordinator", "at": at})
    drop = {"type": "drop", "task": "E02-QA1", "why": "x", "decision": "D004"}
    append_raw(plan, {**drop, "at": at})
    assert "only the PM drops or waives QA task E02-QA1" in errors_of(plan)


def test_check_refuses_a_carry_into_an_implemented_wave(plan: Path) -> None:
    move = {"type": "carry", "task": "E02-T01", "to": "W01"}
    append_raw(plan, {**move, "at": "2026-12-20T00:00:00+00:00"})
    assert "W01 is implemented; carry to a later wave" in errors_of(plan)


def test_qa_never_verifies_a_task_of_a_dropped_wave(plan: Path) -> None:
    edit_project(plan, lambda p: p["waves"].insert(1, "W01B"))
    old = {"id": "E02", "tasks": [{"id": "E02-T00", "title": "Draft sessions"}]}
    wave = {"schema": "rwp/wave@6", "id": "W01B", "title": "draft", "goal": "x"}
    wave |= {"scope": ["x"], **DROPPED, "epics": [old]}
    (plan / "waves" / "W01B-draft.json").write_text(json.dumps(wave))
    edit_wave(
        plan, "W02-sign-in.json", lambda w: w["epics"][0].update(continued_from="W01B")
    )
    check = {"id": "E02-QA2", "final": False, "verifies": ["E02-T00"]}
    check["scenarios"] = [{"steps": "x", "expect": "y"}]
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].append(check))
    assert "E02-QA2: verifies E02-T00 of dropped wave W01B" in errors_of(plan)


def test_work_that_never_happens_leaves_triage(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "discovery", "from": "E02-T01", "text": "Lockout"})
    later = {"id": "E03-T01", "title": "Handle lockout", "from": "X001"}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(DROPPED, epics=[{"id": "E03", "tasks": [later]}]),
    )
    _, status = run(plan, "status")
    assert status["next"] == "triage" and "X001" in status["reason"]


def test_first_part_of_an_epic_holds_its_outcome(plan: Path) -> None:
    edit_project(plan, lambda p: p["waves"].insert(1, "W01B"))
    old = {"id": "E02", "tasks": [{"id": "E02-T00", "title": "Draft sessions"}]}
    wave = {"schema": "rwp/wave@6", "id": "W01B", "title": "draft", "goal": "x"}
    wave |= {"scope": ["x"], **DROPPED, "epics": [old]}
    (plan / "waves" / "W01B-draft.json").write_text(json.dumps(wave))
    edit_wave(
        plan, "W02-sign-in.json", lambda w: w["epics"][0].update(continued_from="W01B")
    )
    assert "E02: its first part in W01B lacks outcome, problem, traces" in errors_of(
        plan
    )


def test_replan_stop_in_a_dropped_wave_leaves_triage(plan: Path) -> None:
    human_done(plan)
    chore = {"id": "E03-T01", "title": "Choose a payment provider"}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(epics=[{"id": "E03", "tasks": [chore]}]),
    )
    log(plan, {"type": "stop", "task": "E03-T01", "kind": "replan", "why": "x"})
    assert run(plan, "status")[1]["next"] == "triage"
    edit_wave(plan, "W03-billing.json", lambda w: w.update(DROPPED))
    assert run(plan, "status")[1]["next"] == "execute"


def test_removing_a_questioned_epic_keeps_the_journal(plan: Path) -> None:
    epic = {"id": "E04", "tasks": [{"id": "E04-T01", "title": "Refunds"}]}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[epic]))
    log(plan, {"type": "question", "scope": "E04", "text": "Refunds now?"})
    log(plan, {"type": "decision", "text": "No.", "why": "x", "resolves": ["Q002"]})
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[]))
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_only_the_pm_drops_a_wave_that_holds_qa(plan: Path) -> None:
    qa = {"id": "E03-QA1", "scenarios": [{"steps": "Pay", "expect": "Receipt"}]}
    epic = {"id": "E03", "tasks": [{"id": "E03-T01", "title": "Pay"}], "qa": [qa]}
    log(
        plan,
        {"type": "decision", "text": "Drop billing.", "why": "x", "by": "coordinator"},
    )
    dropped = {"status": "dropped", "dropped": {"why": "x", "decision": "D004"}}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(dropped, epics=[epic]))
    assert "W03 holds E03-QA1; only a PM decision drops it" in errors_of(plan)


def test_open_finding_keeps_the_plan_from_done(plan: Path) -> None:
    at = "2026-12-20T00:00:00+00:00"
    finding = {"type": "finding", "id": "F001", "qa": "E02-QA1", "severity": "blocker"}
    review = {"type": "decision", "id": "D004", "text": "Close.", "why": "x"}
    close: dict[str, Any] = {"type": "close", "wave": "W02", "decision": "D004"}
    close["exit"] = [{"criterion": "x", "met": True, "evidence": "x"}]
    append_raw(
        plan,
        {**finding, "text": "500", "at": at},
        {**review, "at": at},
        {**close, "at": at},
    )
    edit_wave(plan, "W03-billing.json", lambda w: w.update(DROPPED))
    code, status = run(plan, "status")
    assert code == 0, status
    assert status["next"] == "pm" and "F001" in status["reason"]


def test_started_work_moves_only_with_a_carry(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    move_task(plan, "E02-T01", "W02-sign-in.json", "W03-billing.json")
    assert "E02-T01 started in W02; log `carry` to W03, or move it back" in errors_of(
        plan
    )


def test_work_added_after_a_final_verdict_needs_new_qa(plan: Path) -> None:
    reject_qa1(plan)
    drop_lines(plan, '"verdict":"rejected"')
    log(plan, {**REJECTED, "verdict": "accepted"})
    log(plan, {"type": "discovery", "from": "E02-T02", "text": "Sign out"})
    extra = {"id": "E02-T04", "title": "Sign out", "today": "x", "after": "y"}
    extra |= {"acceptance": ["The session ends."], "from": "X001"}
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["tasks"].append(extra))
    assert (
        "E02-T04 came after the verdict of E02-QA1; add a final QA task that tests it"
        in errors_of(plan)
    )
    again = {
        "id": "E02-QA2",
        "scenarios": [{"steps": "Sign out", "expect": "Signed out"}],
    }
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].append(again))
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_an_epic_can_lend_all_its_tasks_to_a_later_wave(plan: Path) -> None:
    moved: dict[str, Any] = {}

    def take(wave: dict[str, Any]) -> None:
        moved.update(tasks=wave["epics"][0]["tasks"], qa=wave["epics"][0]["qa"])
        wave["epics"][0].update(tasks=[], qa=[])

    edit_wave(plan, "W02-sign-in.json", take)
    later = {"id": "E02", "continued_from": "W02", **moved}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[later]))
    code, answer = run(plan, "check")
    assert code == 0, answer
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[]))
    assert "E02: no task; add one or remove the epic" in errors_of(plan)


def test_re_qa_never_loops(plan: Path) -> None:
    reject_qa1(plan)
    reqa: dict[str, Any] = {"id": "E02-QA2", "replaces": "E02-QA1"}
    reqa["scenarios"] = [{"steps": "Sign in", "expect": "Dashboard"}]
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].append(reqa))
    log(plan, {**REJECTED, "qa": "E02-QA2"})
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: w["epics"][0]["qa"][0].update(replaces="E02-QA2"),
    )
    assert "E02-QA1: `replaces` forms a cycle" in errors_of(plan)


def test_plan_text_must_be_utf8(plan: Path) -> None:
    path = plan / "waves" / "W03-billing.json"
    path.write_text(path.read_text().replace('"billing"', '"bill\\ud800ing"'))
    assert "holds text that is not UTF-8" in errors_of(plan)


def test_final_qa_never_tests_a_human_task(plan: Path) -> None:
    code, card = run(plan, "show", "E02-QA1")
    assert code == 0, card
    assert "E02-T03" not in json.dumps(card)


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


EXIT = [{"criterion": "x", "met": True, "evidence": "x"}]


def close_w02_raw(plan: Path) -> None:
    review = {
        "type": "decision",
        "id": "D010",
        "text": "Close.",
        "why": "x",
        "at": now(),
    }
    close = {"type": "close", "wave": "W02", "decision": "D010", "exit": EXIT}
    close["at"] = now()
    append_raw(plan, review, close)


def test_drop_every_task_of_an_epic(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "Drop sign-in.", "why": "x"})
    for item in ("E02-T02", "E02-T01", "E02-T03"):
        log(plan, {"type": "drop", "task": item, "why": "x", "decision": "D004"})
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_carried_work_moves_again_between_waves(plan: Path) -> None:
    move_task(plan, "E02-T02", "W02-sign-in.json", "W03-billing.json")
    log(plan, {"type": "carry", "task": "E02-T02", "to": "W03"})
    close_w02_raw(plan)
    shutil.copy(
        plan / "waves" / "W03-billing.json", plan / "waves" / "W04-reports.json"
    )
    edit_wave(plan, "W04-reports.json", lambda w: w.update(id="W04"))
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[]))
    edit_project(plan, lambda p: p["waves"].append("W04"))
    log(plan, {"type": "carry", "task": "E02-T02", "to": "W04"})
    code, answer = run(plan, "check")
    assert code == 0, answer


def accept_qa1(plan: Path) -> None:
    reject_qa1(plan)
    drop_lines(plan, '"verdict":"rejected"')
    log(plan, {**REJECTED, "verdict": "accepted"})


def test_dropped_final_qa_never_counts(plan: Path) -> None:
    accept_qa1(plan)
    log(plan, {"type": "discovery", "from": "E02-T02", "text": "Sign out"})
    extra = {"id": "E02-T04", "title": "Sign out", "today": "x", "after": "y"}
    extra |= {"acceptance": ["The session ends."], "from": "X001"}
    again = {"id": "E02-QA2", "scenarios": [{"steps": "Sign out", "expect": "Done"}]}

    def add(wave: dict[str, Any]) -> None:
        wave["epics"][0]["tasks"].append(extra)
        wave["epics"][0]["qa"].append(again)

    edit_wave(plan, "W02-sign-in.json", add)
    log(plan, {"type": "decision", "text": "No sign-out QA.", "why": "x"})
    drop = {"type": "drop", "task": "E02-QA2", "why": "x", "decision": "D004"}
    assert "E02-T04 came after the verdict of E02-QA1" in refused(plan, drop)


def test_a_later_final_qa_never_covers_this_wave(plan: Path) -> None:
    accept_qa1(plan)
    later = {"id": "E02", "continued_from": "W02", "tasks": []}
    later["qa"] = [{"id": "E02-QA2", "scenarios": [{"steps": "x", "expect": "y"}]}]
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[later]))
    extra = {"id": "E02-T04", "title": "Sign out", "today": "x", "after": "y"}
    extra |= {"acceptance": ["The session ends."]}
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["tasks"].append(extra))
    assert "E02-T04 came after the verdict of E02-QA1" in errors_of(plan)


def test_a_rejected_qa_of_a_closed_wave_still_needs_a_plan(plan: Path) -> None:
    reject_qa1(plan)
    log(
        plan, {"type": "finding", "qa": "E02-QA1", "severity": "blocker", "text": "500"}
    )
    fix = {"id": "E02-T04", "title": "Fix 500", "today": "500", "after": "401"}
    fix |= {"acceptance": ["A wrong password returns 401."], "fixes": "F001"}
    reqa: dict[str, Any] = {"id": "E02-QA2", "replaces": "E02-QA1"}
    reqa["scenarios"] = [{"steps": "Sign in wrong", "expect": "One error"}]
    part = {"id": "E02", "continued_from": "W02", "tasks": [fix], "qa": [reqa]}
    ready = {"status": "ready", "exit_criteria": ["QA accepts sign-in.", "No 500."]}
    ready |= {"demo": {"none": "QA only."}, "epics": [part]}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(ready))
    close_w02_raw(plan)
    pm = {"type": "decision", "id": "D011", "text": "Defer.", "why": "x", "at": now()}
    append_raw(plan, {"type": "activate", "wave": "W03", "at": now()}, pm)
    for item in ("E02-QA2", "E02-T04"):
        append_raw(
            plan,
            {"type": "drop", "task": item, "why": "x", "decision": "D011", "at": now()},
        )
    code, status = run(plan, "status")
    assert code == 0, status
    assert status["next"] == "triage"
    assert "E02-QA1" in status["reason"] and "F001" in status["reason"]


def test_agent_work_needs_an_active_wave_on_replay(plan: Path) -> None:
    drop_lines(plan, '"type":"activate","at":"2026-12-03T12:30:00+00:00"')
    append_raw(plan, {"type": "done", "task": "E02-T01", "pr": "#1", "at": now()})
    assert "E02-T01: no wave is active" in errors_of(plan)


def test_render_keeps_a_linked_view(plan: Path) -> None:
    (plan / "views" / "W09-old.md").symlink_to("README.md")
    assert run(plan, "render")[0] == 0
    assert (plan / "views" / "W09-old.md").is_symlink()


def test_only_the_pm_drops_a_human_task(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "Skip it.", "why": "x", "by": "coordinator"})
    drop = {"type": "drop", "task": "E02-T03", "why": "x", "decision": "D004"}
    assert "only the PM drops human task E02-T03" in refused(plan, drop)


def test_a_human_only_part_needs_no_final_qa(plan: Path) -> None:
    def only_human(wave: dict[str, Any]) -> None:
        epic = wave["epics"][0]
        epic["tasks"] = [t for t in epic["tasks"] if t.get("executor") == "human"]
        epic["qa"] = []

    edit_wave(plan, "W02-sign-in.json", only_human)
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_schema_errors_name_the_full_path(plan: Path) -> None:
    edit_wave(plan, "W02-sign-in.json", lambda w: w.update(demo={}))
    assert "waves/W02-sign-in.json/demo" in errors_of(plan)


def test_render_never_overwrites_a_handwritten_view(plan: Path) -> None:
    (plan / "views" / "W03-billing.md").write_text("# My notes")
    code, answer = run(plan, "render")
    assert code == 1
    assert "views/W03-billing.md was not written by render" in answer["errors"][0]
    assert (plan / "views" / "W03-billing.md").read_text() == "# My notes"
    human = {"type": "done", "task": "E02-T03", "result": "Provider chosen"}
    assert "was not written by render" in refused(plan, human)
    assert "E02-T03" not in (plan / "events.jsonl").read_text().split("\n")[-2]


def test_close_and_done_wait_for_open_questions(plan: Path) -> None:
    log(plan, {"type": "question", "scope": "project", "text": "Keep logs?"})
    review = {"type": "decision", "id": "D010", "text": "Close.", "why": "x"}
    close = {"type": "close", "wave": "W02", "decision": "D010", "exit": EXIT}
    append_raw(plan, {**review, "at": now()}, {**close, "at": now()})
    edit_wave(plan, "W03-billing.json", lambda w: w.update(DROPPED))
    code, status = run(plan, "status")
    assert code == 0, status
    assert status["next"] == "pm" and "Q002" in status["reason"]


def test_close_refuses_an_open_question_of_the_wave(plan: Path) -> None:
    log(plan, {"type": "question", "scope": "W02", "text": "Ship now?"})
    log(plan, {"type": "decision", "text": "Close.", "why": "x"})
    criteria = json.loads((plan / "waves" / "W02-sign-in.json").read_text())
    exit_ = [
        {"criterion": c, "met": True, "evidence": "x"}
        for c in criteria["exit_criteria"]
    ]
    close = {"type": "close", "wave": "W02", "decision": "D004", "exit": exit_}
    assert "W02 has open PM questions Q002" in refused(plan, close)


def test_next_epic_skips_ids_the_journal_names(plan: Path) -> None:
    epic = {"id": "E03", "tasks": [{"id": "E03-T01", "title": "Refunds"}]}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[epic]))
    log(plan, {"type": "question", "scope": "E03-T01", "text": "Refunds now?"})
    log(plan, {"type": "decision", "text": "No.", "why": "x", "resolves": ["Q002"]})
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[]))
    _, status = run(plan, "status")
    assert status["next_ids"]["epic"] == "E04"


def ready_epic(epic_id: str, *tasks: dict[str, Any]) -> dict[str, Any]:
    """A ready epic part with full tasks and a final QA task."""
    full = [
        {"today": "x", "after": "y", "acceptance": ["It works."], **t} for t in tasks
    ]
    qa: dict[str, Any] = {"id": f"{epic_id}-QA1", "context": "x"}
    qa["scenarios"] = [{"steps": "Use it", "expect": "It works"}]
    return {
        "id": epic_id,
        "outcome": "x",
        "problem": "y",
        "traces": ["SC1"],
        "tasks": full,
        "qa": [qa],
    }


def add_epic(plan: Path, name: str, epic: dict[str, Any]) -> None:
    edit_wave(plan, name, lambda w: w["epics"].append(epic))


def test_epic_wait_needs_a_task_left(plan: Path) -> None:
    bill = {
        "id": "E03-T01",
        "title": "Bill",
        "waits_for": [{"id": "E02", "why": "result"}],
    }
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(epics=[{"id": "E03", "tasks": [bill]}]),
    )
    log(plan, {"type": "decision", "text": "Drop sign-in.", "why": "x"})
    for item in ("E02-T02", "E02-T01", "E02-T03"):
        append_raw(
            plan,
            {"type": "drop", "task": item, "why": "x", "decision": "D004", "at": now()},
        )
    assert (
        "E03-T01: waits for E02, which has no task left in this wave or before"
        in errors_of(plan)
    )


def test_started_human_work_moves_only_with_a_carry(plan: Path) -> None:
    log(plan, {"type": "start", "task": "E02-T03", "by": "pm"})
    move_task(plan, "E02-T03", "W02-sign-in.json", "W03-billing.json")
    assert "E02-T03 started in W02; log `carry` to W03" in errors_of(plan)


def test_dropped_work_makes_no_cycle(plan: Path) -> None:
    first = {
        "id": "E03-T01",
        "title": "Bill",
        "waits_for": [{"id": "E02", "why": "result"}],
    }
    second = {"id": "E03-T02", "title": "Refund"}
    add_epic(plan, "W02-sign-in.json", ready_epic("E03", first, second))
    assert run(plan, "check")[0] == 0
    log(plan, {"type": "decision", "text": "No billing yet.", "why": "x"})
    log(plan, {"type": "drop", "task": "E03-T01", "why": "x", "decision": "D004"})
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(waits_for=[{"id": "E03", "why": "result"}]),
    )
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_qa_wait_needs_the_tested_work_merged(plan: Path) -> None:
    after = {
        "id": "E03-T01",
        "title": "Bill",
        "waits_for": [{"id": "E02-QA1", "why": "qa"}],
    }
    add_epic(plan, "W02-sign-in.json", ready_epic("E03", after))
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-1"})
    log(plan, {**REJECTED, "verdict": "accepted"})
    for item in ("E02-T02", "E02-T01"):
        log(plan, {"type": "release", "task": item, "why": "x"})
    assert "E03-T01" not in run(plan, "ready")[1]["ready"]


def test_traces_are_task_text(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T02").update(traces=["src/login.rs:57"]),
    )
    assert "src/login.rs:57" in errors_of(plan)


def test_a_failed_render_reports_what_it_wrote(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T01").update(title="Keep sessions"),
    )
    (plan / "views" / "W02-sign-in.graph.json").chmod(0o444)
    code, answer = run(plan, "render")
    assert code == 1
    assert answer["changes"] == [["write", "views/W02-sign-in.md"]]
    assert "W02-sign-in.graph.json" in answer["errors"][0]


def test_carry_a_second_final_qa_after_the_first_passed(plan: Path) -> None:
    accept_qa1(plan)
    log(plan, {"type": "discovery", "from": "E02-T02", "text": "Sign out"})
    extra = {"id": "E02-T04", "title": "Sign out", "today": "x", "after": "y"}
    extra |= {"acceptance": ["The session ends."], "from": "X001"}
    again = {"id": "E02-QA2", "scenarios": [{"steps": "Sign out", "expect": "Done"}]}

    def add(wave: dict[str, Any]) -> None:
        wave["epics"][0]["tasks"].append(extra)
        wave["epics"][0]["qa"].append(again)

    edit_wave(plan, "W02-sign-in.json", add)
    log(plan, {"type": "done", "task": "E02-T04", "pr": "#5"})
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].pop())
    later = {"id": "E02", "continued_from": "W02", "tasks": [], "qa": [again]}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(epics=[later]))
    log(plan, {"type": "carry", "task": "E02-QA2", "to": "W03"})
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_a_re_qa_never_sits_in_an_earlier_wave(plan: Path) -> None:
    reject_qa1(plan)
    edit_wave(
        plan, "W02-sign-in.json", lambda w: w["epics"][0].update(continued_from="W01B")
    )
    edit_project(plan, lambda p: p["waves"].insert(1, "W01B"))
    reqa = {"id": "E02-QA2", "replaces": "E02-QA1"}
    early = {"id": "E02", "outcome": "x", "problem": "y", "traces": ["SC1"]}
    early |= {"tasks": [], "qa": [reqa]}
    wave = {"schema": "rwp/wave@6", "id": "W01B", "title": "early", "goal": "x"}
    wave |= {"scope": ["x"], "status": "draft", "epics": [early]}
    (plan / "waves" / "W01B-early.json").write_text(json.dumps(wave))
    assert "E02-QA2: a re-QA sits in a wave before E02-QA1" in errors_of(plan)


def test_a_dropped_intermediate_qa_lets_its_task_move(plan: Path) -> None:
    check = {"id": "E02-QA2", "final": False, "verifies": ["E02-T02"]}
    check["scenarios"] = [{"steps": "Sign in", "expect": "Token"}]
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].append(check))
    log(plan, {"type": "decision", "text": "No middle QA.", "why": "x"})
    log(plan, {"type": "drop", "task": "E02-QA2", "why": "x", "decision": "D004"})
    move_task(plan, "E02-T02", "W02-sign-in.json", "W03-billing.json")
    log(plan, {"type": "carry", "task": "E02-T02", "to": "W03"})
    assert run(plan, "check")[0] == 0


def test_the_demo_is_never_dropped(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "Skip the demo.", "why": "x"})
    drop = {"type": "drop", "task": "W02-DEMO", "why": "x", "decision": "D004"}
    assert "never drop the demo" in refused(plan, drop)


def test_only_the_pm_drops_a_wave_that_holds_human_work(plan: Path) -> None:
    chore = {"id": "E03-T01", "title": "Sign the contract", "executor": "human"}
    log(
        plan,
        {"type": "decision", "text": "Drop billing.", "why": "x", "by": "coordinator"},
    )
    dropped = {"status": "dropped", "dropped": {"why": "x", "decision": "D004"}}
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(dropped, epics=[{"id": "E03", "tasks": [chore]}]),
    )
    assert "W03 holds E03-T01; only a PM decision drops it" in errors_of(plan)


def test_an_open_discovery_keeps_the_plan_from_done(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "discovery", "from": "E02-T01", "text": "Lockout"})
    close_w02_raw(plan)
    edit_wave(plan, "W03-billing.json", lambda w: w.update(DROPPED))
    _, status = run(plan, "status")
    assert status["next"] == "pm" and "X001" in status["reason"]


def test_close_needs_a_review_after_the_demo_and_the_verdicts(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "discovery", "from": "E02-T01", "text": "Lockout"})
    defer = {
        "type": "decision",
        "text": "Defer X001.",
        "why": "x",
        "resolves": ["X001"],
    }
    log(plan, defer)
    for item in ("E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, {**REJECTED, "verdict": "accepted"})
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "docs/demos/W02.md"})
    criteria = json.loads((plan / "waves" / "W02-sign-in.json").read_text())
    exit_ = [
        {"criterion": c, "met": True, "evidence": "x"}
        for c in criteria["exit_criteria"]
    ]
    close = {"type": "close", "wave": "W02", "decision": "D004", "exit": exit_}
    assert "after the demo, the last verdict and the last fix" in refused(plan, close)
    log(plan, {"type": "decision", "text": "W02 is implemented.", "why": "Demo seen"})
    log(plan, {**close, "decision": "D005"})


def test_decisions_view_names_who_decided(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "Retry.", "why": "x", "by": "coordinator"})
    assert "- By: coordinator" in (plan / "views" / "decisions.md").read_text()


def test_a_carry_never_releases_a_qa_wait(plan: Path) -> None:
    after = {
        "id": "E03-T01",
        "title": "Release",
        "waits_for": [{"id": "E02-QA1", "why": "qa"}],
    }
    add_epic(plan, "W02-sign-in.json", ready_epic("E03", after))
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-1"})
    log(plan, {**REJECTED, "verdict": "accepted"})
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#1"})
    move_task(plan, "E02-T02", "W02-sign-in.json", "W03-billing.json")
    log(plan, {"type": "carry", "task": "E02-T02", "to": "W03"})
    assert "E03-T01" not in run(plan, "ready")[1]["ready"]


def test_a_drop_never_releases_a_qa_wait(plan: Path) -> None:
    after = {
        "id": "E03-T01",
        "title": "Release",
        "waits_for": [{"id": "E02-QA1", "why": "qa"}],
    }
    add_epic(plan, "W02-sign-in.json", ready_epic("E03", after))
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-1"})
    log(plan, {**REJECTED, "verdict": "accepted"})
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#1"})
    log(plan, {"type": "decision", "id": "D050", "text": "Drop it.", "why": "x"})
    log(plan, {"type": "drop", "task": "E02-T02", "why": "x", "decision": "D050"})
    assert "E03-T01" not in run(plan, "ready")[1]["ready"]
    again = {"id": "E02-QA2", "scenarios": [{"steps": "Sign in", "expect": "Done"}]}

    def retest(wave: dict[str, Any]) -> None:
        wave["epics"][0]["qa"].append(again)
        task(wave, "E03-T01")["waits_for"] = [{"id": "E02-QA2", "why": "qa"}]

    edit_wave(plan, "W02-sign-in.json", retest)
    log(plan, {**REJECTED, "qa": "E02-QA2", "verdict": "accepted"})
    assert "E03-T01" in run(plan, "ready")[1]["ready"]


def test_a_past_qa_shows_what_it_tested(plan: Path) -> None:
    reject_qa1(plan)
    log(
        plan, {"type": "finding", "qa": "E02-QA1", "severity": "blocker", "text": "500"}
    )
    fix_and_reqa(plan)
    code, card = run(plan, "show", "E02-QA1")
    assert code == 0, card
    assert [t["id"] for t in card["verifies"]] == ["E02-T01", "E02-T02"]


def test_close_needs_a_review_after_the_last_fix(plan: Path) -> None:
    human_done(plan)
    for item in ("E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(plan, {**REJECTED, "verdict": "accepted-with-findings"})
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "docs/demos/W02.md"})
    log(plan, {"type": "decision", "text": "Labels stay English.", "why": "x"})
    log(
        plan, {"type": "finding", "qa": "E02-QA1", "severity": "should", "text": "Typo"}
    )
    fix = {"id": "E02-T04", "title": "Fix typo", "today": "x", "after": "y"}
    fix |= {"acceptance": ["No typo."], "fixes": "F001"}
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["tasks"].append(fix))
    log(plan, {"type": "done", "task": "E02-T04", "pr": "#2"})
    log(plan, {"type": "finding_closed", "finding": "F001", "evidence": "qa/r2.json"})
    criteria = json.loads((plan / "waves" / "W02-sign-in.json").read_text())
    exit_ = [
        {"criterion": c, "met": True, "evidence": "x"}
        for c in criteria["exit_criteria"]
    ]
    close = {"type": "close", "wave": "W02", "decision": "D004", "exit": exit_}
    assert "came before" in refused(plan, close)


def test_a_repeated_key_is_refused(plan: Path) -> None:
    path = plan / "waves" / "W02-sign-in.json"
    path.write_text(
        path.read_text().replace(
            '"executor": "human"', '"executor": "human", "executor": "agent"', 1
        )
    )
    assert "repeats the key `executor`" in errors_of(plan)
    code, answer = run(
        plan,
        "log",
        '{"type": "decision", "text": "x", "why": "x", "by": "coordinator", "by": "pm"}',
    )
    assert code == 2
    assert "repeats the key `by`" in answer["errors"][0]


def test_dropping_the_only_final_qa_is_refused(plan: Path) -> None:
    log(plan, {"type": "decision", "text": "No QA.", "why": "x"})
    drop = {"type": "drop", "task": "E02-QA1", "why": "x", "decision": "D004"}
    assert "W02/E02: add a final QA task in this wave" in refused(plan, drop)


def test_success_criteria_ids_are_unique(plan: Path) -> None:
    edit_project(plan, lambda p: p["success_criteria"][1].update(id="SC1"))
    assert "success criterion SC1 appears twice" in errors_of(plan)


def test_close_waits_for_qa_to_close_a_fixed_finding(plan: Path) -> None:
    reject_qa1(plan)
    log(
        plan, {"type": "finding", "qa": "E02-QA1", "severity": "blocker", "text": "500"}
    )
    fix_and_reqa(plan)
    log(plan, {"type": "done", "task": "E02-T04", "pr": "#4"})
    log(plan, {**REJECTED, "qa": "E02-QA2", "verdict": "accepted"})
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "docs/demos/W02.md"})
    log(plan, {"type": "decision", "text": "W02 is implemented.", "why": "x"})
    criteria = json.loads((plan / "waves" / "W02-sign-in.json").read_text())
    exit_ = [
        {"criterion": c, "met": True, "evidence": "x"}
        for c in criteria["exit_criteria"]
    ]
    close = {"type": "close", "wave": "W02", "decision": "D004", "exit": exit_}
    assert "F001 has a merged fix; QA closes it" in refused(plan, close)


def test_each_wave_part_checks_its_own_final_qa(plan: Path) -> None:
    reject_qa1(plan)
    log(
        plan, {"type": "finding", "qa": "E02-QA1", "severity": "blocker", "text": "500"}
    )
    fix = {"id": "E02-T04", "title": "Fix 500", "today": "500", "after": "401"}
    fix |= {"acceptance": ["A wrong password returns 401."], "fixes": "F001"}
    reqa: dict[str, Any] = {"id": "E02-QA2", "replaces": "E02-QA1"}
    reqa["scenarios"] = [{"steps": "Sign in wrong", "expect": "One error"}]
    part: dict[str, Any] = {
        "id": "E02",
        "continued_from": "W02",
        "tasks": [fix],
        "qa": [reqa],
    }
    ready = {"status": "ready", "exit_criteria": ["QA accepts sign-in.", "No 500."]}
    ready |= {"demo": {"none": "QA only."}, "epics": [part]}
    edit_wave(plan, "W03-billing.json", lambda w: w.update(ready))
    close_w02_raw(plan)
    append_raw(plan, {"type": "activate", "wave": "W03", "at": now()})
    log(plan, {"type": "done", "task": "E02-T04", "pr": "#4"})
    log(plan, {**REJECTED, "qa": "E02-QA2", "verdict": "accepted"})
    log(plan, {"type": "finding_closed", "finding": "F001", "evidence": "qa/r2.json"})
    log(plan, {"type": "discovery", "from": "E02-T04", "text": "Lockout"})
    extra = {"id": "E02-T05", "title": "Lock out", "today": "x", "after": "y"}
    extra |= {"acceptance": ["Five failures lock."], "from": "X001"}
    again = {
        "id": "E02-QA3",
        "scenarios": [{"steps": "Fail five times", "expect": "Locked"}],
    }

    def add(wave: dict[str, Any]) -> None:
        wave["epics"][0]["tasks"].append(extra)
        wave["epics"][0]["qa"].append(again)

    edit_wave(plan, "W03-billing.json", add)
    code, answer = run(plan, "check")
    assert code == 0, answer


def test_an_implemented_wave_stays_ready(plan: Path) -> None:
    edit_wave(plan, "W01-walking-skeleton.json", lambda w: w.update(DROPPED))
    assert "W01 is implemented; keep its status `ready`" in errors_of(plan)


def test_help_with_a_double_dash(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "help", "--"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr
    assert "examples:" in result.stdout


def carry_out(plan: Path, item: str) -> None:
    """Move a W02 task into the E02 part of W03, then log its carry."""
    moved: dict[str, Any] = {}

    def take(wave: dict[str, Any]) -> None:
        epic = wave["epics"][0]
        moved.update(next(t for t in epic["tasks"] if t["id"] == item))
        epic["tasks"] = [t for t in epic["tasks"] if t["id"] != item]

    edit_wave(plan, "W02-sign-in.json", take)
    edit_wave(plan, "W03-billing.json", lambda w: w["epics"][0]["tasks"].append(moved))
    log(plan, {"type": "carry", "task": item, "to": "W03"})


def test_a_final_qa_with_nothing_to_test_is_not_ready(plan: Path) -> None:
    human_done(plan)
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(epics=[{"id": "E02", "continued_from": "W02", "tasks": []}]),
    )
    carry_out(plan, "E02-T02")
    carry_out(plan, "E02-T01")
    assert "E02-QA1" not in run(plan, "ready")[1]["ready"]


def test_continuing_an_epic_in_a_later_draft_keeps_closed_wave_done(plan: Path) -> None:
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[
                {
                    "id": "E01",
                    "continued_from": "W01",
                    "tasks": [{"id": "E01-T09", "title": "Extend baseline"}],
                }
            ]
        ),
    )
    _, status = run(plan, "status")
    assert status["waves"][0]["epics_done"] == 1
    assert status["waves"][2]["epics_done"] == 0


def test_dropped_task_leaves_counts_batches_and_demo_edges(plan: Path) -> None:
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[
                {
                    "id": "E03",
                    "outcome": "Billing works.",
                    "tasks": [
                        {"id": "E03-T01", "title": "Old task"},
                        {"id": "E03-T02", "title": "Live task"},
                    ],
                }
            ],
            demo={"after": ["Users pay."]},
        ),
    )
    log(plan, {"type": "decision", "text": "Drop old task.", "why": "replaced"})
    log(
        plan, {"type": "drop", "task": "E03-T01", "why": "replaced", "decision": "D004"}
    )
    _, status = run(plan, "status")
    assert (status["waves"][2]["tasks"], status["waves"][2]["tasks_finished"]) == (1, 0)
    run(plan, "render")
    graph = json.loads((plan / "views" / "W03-billing.graph.json").read_text())
    assert all("E03-T01" not in batch for batch in graph["batches"])
    assert all(edge["from"] != "E03-T01" for edge in graph["edges"])


def test_planned_nit_finding_leaves_pm_findings_while_blocker_stays(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    verdict = {"type": "verdict", "qa": "E02-QA1", "revision": "a", "report": "r"}
    log(plan, {**verdict, "verdict": "accepted-with-findings"})
    log(plan, {"type": "finding", "qa": "E02-QA1", "severity": "nit", "text": "Typo"})
    log(
        plan,
        {
            "type": "finding",
            "qa": "E02-QA1",
            "severity": "should",
            "text": "Missing check",
        },
    )
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[
                {
                    "id": "E03",
                    "outcome": "Cleanup.",
                    "tasks": [
                        {
                            "id": "E03-T01",
                            "title": "Fix nit",
                            "kind": "fix",
                            "fixes": "F001",
                        },
                        {
                            "id": "E03-T02",
                            "title": "Fix should",
                            "kind": "fix",
                            "fixes": "F002",
                        },
                    ],
                }
            ]
        ),
    )
    _, status = run(plan, "status")
    assert status["pm"]["findings"] == ["F002"]


def test_show_and_ready_expose_epic_closure_and_merged_prs(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#101"})
    _, ready = run(plan, "ready")
    assert ready["epics"]["E02"] == {
        "remaining_tasks": ["E02-T02"],
        "merged_prs": [{"task": "E02-T01", "pr": "#101"}],
        "final_qa": "E02-QA1",
    }
    _, card = run(plan, "show", "E02-T02")
    assert card["epic"]["remaining_tasks"] == ["E02-T02"]
    assert card["epic"]["merged_prs"] == [{"task": "E02-T01", "pr": "#101"}]
    assert card["epic"]["final_qa"] == "E02-QA1"


def test_continued_epic_closure_excludes_closed_wave_prs_and_qa(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#101"})
    log(plan, {"type": "done", "task": "E02-T02", "pr": "#102"})
    log(
        plan,
        {
            "type": "verdict",
            "qa": "E02-QA1",
            "verdict": "accepted",
            "revision": "rev1",
            "report": "r1",
        },
    )
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "demo"})
    decision = log(
        plan,
        {
            "type": "decision",
            "by": "pm",
            "scope": "W02",
            "text": "Close W02",
            "why": "done",
        },
    )
    criteria = json.loads((plan / "waves" / "W02-sign-in.json").read_text())[
        "exit_criteria"
    ]
    exit_ = [{"criterion": c, "met": True, "evidence": "r1"} for c in criteria]
    log(
        plan,
        {
            "type": "close",
            "wave": "W02",
            "decision": decision["event"]["id"],
            "exit": exit_,
        },
    )
    # Before W03 has its own final QA (draft wave), show must not leak W02's E02-QA1 or W02 PRs
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            status="draft",
            epics=[
                {
                    "id": "E02",
                    "continued_from": "W02",
                    "tasks": [
                        {
                            "id": "E02-T04",
                            "title": "Follow-up part 1",
                            "today": "Old.",
                            "after": "Part 1.",
                            "acceptance": ["Part 1 works."],
                            "traces": ["SC1"],
                        },
                        {
                            "id": "E02-T05",
                            "title": "Follow-up part 2",
                            "today": "Old.",
                            "after": "Part 2.",
                            "acceptance": ["Part 2 works."],
                            "traces": ["SC1"],
                        },
                    ],
                }
            ],
        ),
    )
    _, draft_card = run(plan, "show", "E02-T04")
    assert draft_card["epic"]["merged_prs"] == []
    assert draft_card["epic"]["final_qa"] is None

    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            status="ready",
            exit_criteria=["Follow-up part 1 passes.", "Follow-up part 2 passes."],
            demo={"after": ["Follow-up visible."]},
            epics=[
                {
                    "id": "E02",
                    "continued_from": "W02",
                    "tasks": [
                        {
                            "id": "E02-T04",
                            "title": "Follow-up part 1",
                            "today": "Old.",
                            "after": "Part 1.",
                            "acceptance": ["Part 1 works."],
                            "traces": ["SC1"],
                        },
                        {
                            "id": "E02-T05",
                            "title": "Follow-up part 2",
                            "today": "Old.",
                            "after": "Part 2.",
                            "acceptance": ["Part 2 works."],
                            "traces": ["SC1"],
                        },
                    ],
                    "qa": [
                        {
                            "id": "E02-QA2",
                            "final": True,
                            "context": "Follow-up QA.",
                            "scenarios": [
                                {
                                    "steps": "Run follow-up",
                                    "expect": "Part 1 and 2 pass.",
                                }
                            ],
                        }
                    ],
                }
            ],
        ),
    )
    log(plan, {"type": "activate", "wave": "W03"})
    log(plan, {"type": "done", "task": "E02-T04", "pr": "#201"})
    _, card = run(plan, "show", "E02-T05")
    assert card["epic"]["remaining_tasks"] == ["E02-T05"]
    assert card["epic"]["merged_prs"] == [{"task": "E02-T04", "pr": "#201"}]
    assert card["epic"]["final_qa"] == "E02-QA2"

    # Even if W03's final QA is dropped in the journal while E02-T04/T05 are done,
    # W02's already-accepted E02-QA1 must NOT mark W03's E02 done.
    log(plan, {"type": "done", "task": "E02-T05", "pr": "#202"})
    drop_dec = log(
        plan,
        {
            "type": "decision",
            "by": "pm",
            "scope": "E02",
            "text": "Drop W03 QA",
            "why": "test",
        },
    )
    with (plan / "events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "at": "2026-06-01T00:00:00Z",
                    "type": "drop",
                    "task": "E02-QA2",
                    "decision": drop_dec["event"]["id"],
                    "why": "test",
                }
            )
            + "\n"
        )
    import importlib.util

    spec = importlib.util.spec_from_file_location("plan_graph", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    loaded = module.Plan(plan)
    assert loaded.epic_done("E02", until="W03") is False
    assert loaded.epic_closure("E02", "W03")["final_qa"] is None


def test_post_verdict_fix_task_closes_epic_and_never_leaks_to_next_wave(
    plan: Path,
) -> None:
    human_done(plan)
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#101"})
    log(plan, {"type": "done", "task": "E02-T02", "pr": "#102"})
    log(
        plan,
        {
            "type": "verdict",
            "qa": "E02-QA1",
            "verdict": "accepted-with-findings",
            "revision": "rev1",
            "report": "r1",
        },
    )
    log(
        plan,
        {
            "type": "finding",
            "qa": "E02-QA1",
            "severity": "should",
            "text": "Missing retry",
        },
    )
    fix = {
        "id": "E02-T04",
        "title": "Add retry",
        "kind": "fix",
        "fixes": "F001",
        "today": "No retry.",
        "after": "Retries once.",
        "acceptance": ["Retries once."],
        "traces": ["SC1"],
    }
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["tasks"].append(fix))
    log(plan, {"type": "done", "task": "E02-T04", "pr": "#104"})
    # Still blocked until finding_closed is logged
    w02_before = next(w for w in run(plan, "status")[1]["waves"] if w["id"] == "W02")
    assert w02_before["epics_done"] == 0

    log(plan, {"type": "finding_closed", "finding": "F001", "evidence": "qa/r2.json"})
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "demo"})
    decision = log(
        plan,
        {
            "type": "decision",
            "by": "pm",
            "scope": "W02",
            "text": "Close W02",
            "why": "done",
        },
    )
    criteria = json.loads((plan / "waves" / "W02-sign-in.json").read_text())[
        "exit_criteria"
    ]
    exit_ = [{"criterion": c, "met": True, "evidence": "r1"} for c in criteria]
    log(
        plan,
        {
            "type": "close",
            "wave": "W02",
            "decision": decision["event"]["id"],
            "exit": exit_,
        },
    )
    w02_after = next(w for w in run(plan, "status")[1]["waves"] if w["id"] == "W02")
    assert w02_after["status"] == "implemented"
    assert w02_after["epics_done"] == 1

    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            status="draft",
            epics=[
                {
                    "id": "E02",
                    "continued_from": "W02",
                    "tasks": [
                        {
                            "id": "E02-T05",
                            "title": "Follow-up task",
                            "today": "Old.",
                            "after": "New.",
                            "acceptance": ["Works."],
                            "traces": ["SC1"],
                        }
                    ],
                }
            ],
        ),
    )
    _, card = run(plan, "show", "E02-T05")
    assert card["epic"]["merged_prs"] == []
    assert card["epic"]["final_qa"] is None


def test_show_resolves_journal_and_archived_decisions(plan: Path) -> None:
    archive = plan / "archive"
    archive.mkdir()
    (archive / "decisions.md").write_text(
        "# Archived decisions\n\n## D291\n\n## D292\n", encoding="utf-8"
    )

    def add_refs(w: dict[str, Any]) -> None:
        w["epics"][0]["traces"].extend(["D001", "D291", "D999"])
        w["epics"][0]["qa"][0]["scenarios"][0]["expect"] += " (per D292)"

    edit_wave(plan, "W02-sign-in.json", add_refs)
    _, card = run(plan, "show", "E02-T01")
    assert card["decisions"][0]["id"] == "D001"
    assert "text" in card["decisions"][0]
    assert card["decisions"][1] == {"id": "D291", "archived": "archive/decisions.md"}
    assert [d["id"] for d in card["decisions"]] == ["D001", "D291"]
    _, qa = run(plan, "show", "E02-QA1")
    assert [d["id"] for d in qa["decisions"]] == ["D001", "D291", "D292"]


def test_check_verbose_warns_when_ready_agent_task_omits_touches(plan: Path) -> None:
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T01").pop("touches", None),
    )
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--plan", str(plan), "check", "-v"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert "E02-T01 has no `touches`" in result.stderr
    assert "E02-T03 has no `touches`" not in result.stderr
    human_done(plan)
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#101"})
    after = subprocess.run(
        [sys.executable, str(SCRIPT), "--plan", str(plan), "check", "-v"],
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert after.returncode == 0
    assert "E02-T01 has no `touches`" not in after.stderr


def test_task_words_excludes_guardrails_while_citations_still_fail(plan: Path) -> None:
    edit_project(plan, lambda p: p["limits"].update(task_words=50))
    long_trap = (
        "Want: " + " ".join(["guard"] * 40) + " Not: " + " ".join(["drift"] * 40)
    )
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T01").update(
            traps=long_trap,
            out_of_scope=[" ".join(["excluded"] * 40)],
            verify=" ".join(["just", "check"] + ["--flag"] * 20),
        ),
    )
    assert run(plan, "check")[0] == 0
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: task(w, "E02-T01").update(
            traps="Want: clean code Not: src/app.rs:12"
        ),
    )
    assert "cites `src/app.rs:12`" in errors_of(plan)


def test_intermediate_qa_stays_post_merge_and_rejects_qa_attempt(plan: Path) -> None:
    human_done(plan)
    mid = {
        "id": "E02-QA2",
        "final": False,
        "verifies": ["E02-T01"],
        "scenarios": [{"steps": "Check session", "expect": "Saved"}],
    }
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].insert(0, mid))
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    _, ready = run(plan, "ready")
    assert "E02-QA2" not in ready.get("candidate", [])
    assert "E02-QA2" in ready["blocked"]
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#10"})
    _, ready_after = run(plan, "ready")
    assert "E02-QA2" in ready_after["ready"]
    assert "not final QA" in refused(
        plan,
        {
            "type": "qa_attempt",
            "qa": "E02-QA2",
            "verdict": "rejected",
            "revision": "sha1",
            "report": "qa/r1.json",
        },
    )


def test_qa_attempt_tracks_rejections_without_closing_qa_id(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-QA1", "by": "qa-1"})
    attempt = {
        "type": "qa_attempt",
        "qa": "E02-QA1",
        "verdict": "rejected",
        "revision": "sha1",
        "report": "qa/r1.json",
    }
    log(plan, attempt)
    assert run(plan, "status")[1]["next"] == "execute"
    log(plan, {**attempt, "revision": "sha2", "report": "qa/r2.json"})
    _, qa_card = run(plan, "show", "E02-QA1")
    assert [a["revision"] for a in qa_card["qa_attempts"]] == ["sha1", "sha2"]
    assert all(
        not key.startswith("_") for entry in qa_card["qa_attempts"] for key in entry
    )
    wave_view = (plan / "views" / "W02-sign-in.md").read_text(encoding="utf-8")
    assert "QA attempts: 2 (rejected@sha1, rejected@sha2)" in wave_view
    _, status = run(plan, "status")
    assert status["next"] == "pm"
    assert "E02" in status["reason"]
    log(plan, {"type": "decision", "scope": "E02", "text": "Retry once.", "why": "pm"})
    log(
        plan,
        {
            "type": "verdict",
            "qa": "E02-QA1",
            "verdict": "accepted",
            "revision": "sha3",
            "report": "qa/r3.json",
        },
    )
    assert run(plan, "status")[1]["next"] == "execute"


def test_non_settling_passing_qa_attempt_resets_rejection_streak(plan: Path) -> None:
    human_done(plan)
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-QA1", "by": "qa-1"})
    log(
        plan,
        {
            "type": "qa_attempt",
            "qa": "E02-QA1",
            "verdict": "rejected",
            "revision": "sha1",
            "report": "qa/r1.json",
        },
    )
    # Candidate passes QA while Full fails; non-settling pass resets streak without closing QA
    log(
        plan,
        {
            "type": "qa_attempt",
            "qa": "E02-QA1",
            "verdict": "accepted",
            "revision": "sha2",
            "report": "qa/r2.json",
        },
    )
    log(
        plan,
        {
            "type": "qa_attempt",
            "qa": "E02-QA1",
            "verdict": "rejected",
            "revision": "sha3",
            "report": "qa/r3.json",
        },
    )
    assert run(plan, "status")[1]["next"] == "execute"
    # Second consecutive rejection after the pass still stops for PM
    log(
        plan,
        {
            "type": "qa_attempt",
            "qa": "E02-QA1",
            "verdict": "rejected",
            "revision": "sha4",
            "report": "qa/r4.json",
        },
    )
    assert run(plan, "status")[1]["next"] == "pm"


def test_carrying_or_unrelated_drop_preserves_rejection_streak_until_pm_decision(
    plan: Path,
) -> None:
    human_done(plan)
    mid = {
        "id": "E02-QA2",
        "final": False,
        "verifies": ["E02-T01"],
        "scenarios": [{"steps": "Check session", "expect": "Saved"}],
    }
    edit_wave(plan, "W02-sign-in.json", lambda w: w["epics"][0]["qa"].insert(0, mid))
    log(plan, {"type": "start", "task": "E02-T01", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-T02", "by": "cook-1"})
    log(plan, {"type": "start", "task": "E02-QA1", "by": "qa-1"})
    attempt = {
        "type": "qa_attempt",
        "qa": "E02-QA1",
        "verdict": "rejected",
        "revision": "sha1",
        "report": "qa/r1.json",
    }
    log(plan, attempt)
    log(plan, {**attempt, "revision": "sha2", "report": "qa/r2.json"})
    assert run(plan, "status")[1]["next"] == "pm"

    # Dropping an unrelated QA of E02 using a wave-scoped PM decision must NOT clear E02's streak
    drop_dec = log(
        plan,
        {
            "type": "decision",
            "by": "pm",
            "scope": "W02",
            "text": "Drop intermediate QA",
            "why": "scope",
        },
    )
    log(
        plan,
        {
            "type": "drop",
            "task": "E02-QA2",
            "decision": drop_dec["event"]["id"],
            "why": "scope",
        },
    )
    assert run(plan, "status")[1]["next"] == "pm"

    # Carrying the stuck QA without an epic-scoped PM decision must NOT bypass the PM stop
    moved_qa: dict[str, Any] = {}

    def take_qa(wave: dict[str, Any]) -> None:
        epic = wave["epics"][0]
        moved_qa.update(next(q for q in epic["qa"] if q["id"] == "E02-QA1"))
        epic["qa"] = [q for q in epic["qa"] if q["id"] != "E02-QA1"]

    edit_wave(plan, "W02-sign-in.json", take_qa)
    edit_wave(
        plan,
        "W03-billing.json",
        lambda w: w.update(
            epics=[{"id": "E02", "continued_from": "W02", "qa": [moved_qa]}]
        ),
    )
    log(plan, {"type": "carry", "task": "E02-QA1", "to": "W03"})
    assert run(plan, "status")[1]["next"] == "pm"

    # Only an epic-scoped PM decision clears the streak
    log(
        plan,
        {
            "type": "decision",
            "by": "pm",
            "scope": "E02",
            "text": "Retry E02 in W03.",
            "why": "pm",
        },
    )
    assert run(plan, "status")[1]["next"] != "pm"


def test_demo_excludes_unblocks_demo_and_rejects_unknown_id(plan: Path) -> None:
    human_done(plan)
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: w["demo"].update(excludes=["E02-T02"]),
    )
    assert run(plan, "check")[0] == 0
    log(plan, {"type": "done", "task": "E02-T01", "pr": "#10"})
    _, ready = run(plan, "ready")
    assert "W02-DEMO" in ready["ready"]
    edit_wave(
        plan,
        "W02-sign-in.json",
        lambda w: w["demo"].update(excludes=["E02-T99"]),
    )
    assert "excludes unknown task E02-T99" in errors_of(plan)


def test_close_returns_limits_review_note(plan: Path) -> None:
    for item in ("E02-T03", "E02-T01", "E02-T02"):
        log(plan, {"type": "done", "task": item, "pr": "#1"})
    log(
        plan,
        {
            "type": "verdict",
            "qa": "E02-QA1",
            "verdict": "accepted",
            "revision": "a",
            "report": "r",
        },
    )
    log(plan, {"type": "done", "task": "W02-DEMO", "result": "Demo recorded"})
    log(plan, {"type": "decision", "text": "Close W02.", "why": "All green"})
    closed = log(
        plan,
        {
            "type": "close",
            "wave": "W02",
            "decision": "D004",
            "exit": [
                {
                    "criterion": "A new user signs up and lands on the dashboard.",
                    "met": True,
                    "evidence": "E02-QA1",
                },
                {
                    "criterion": "A wrong password shows one error and creates no session.",
                    "met": True,
                    "evidence": "E02-QA1",
                },
            ],
        },
    )
    assert "project.json limits" in closed["note"]


def test_schema_version_6_1_and_legacy_6_compatibility(plan: Path) -> None:
    # Current @6.1 fixture validates and renders rwp/graph@6.1 views
    assert run(plan, "check")[0] == 0
    assert run(plan, "render")[0] == 0
    rendered_graph = json.loads((plan / "views" / "W02-sign-in.graph.json").read_text())
    assert rendered_graph["schema"] == "rwp/graph@6.1"

    # Legacy @6 project, waves and previously rendered @6 graph views stay supported
    edit_project(plan, lambda p: p.update(schema="rwp/project@6"))
    for wave_file in (plan / "waves").glob("*.json"):
        edit_wave(plan, wave_file.name, lambda w: w.update(schema="rwp/wave@6"))
    w02_graph_path = plan / "views" / "W02-sign-in.graph.json"
    w02_legacy = json.loads(w02_graph_path.read_text(encoding="utf-8"))
    w02_legacy["schema"] = "rwp/graph@6"
    w02_graph_path.write_text(json.dumps(w02_legacy) + "\n", encoding="utf-8")
    legacy_orphan = plan / "views" / "W99-old.graph.json"
    legacy_orphan.write_text(
        json.dumps({"schema": "rwp/graph@6", "wave": "W99"}) + "\n", encoding="utf-8"
    )
    malformed_orphan = plan / "views" / "W98-custom.graph.json"
    malformed_orphan.write_text('{"schema": []}\n', encoding="utf-8")
    assert run(plan, "check")[0] == 0
    assert run(plan, "render")[0] == 0
    assert not legacy_orphan.exists()
    assert malformed_orphan.exists()
    upgraded_graph = json.loads(w02_graph_path.read_text(encoding="utf-8"))
    assert upgraded_graph["schema"] == "rwp/graph@6.1"

    # Malformed occupied graph path is rejected cleanly without TypeError
    w02_graph_path.write_text('{"schema": {}}\n', encoding="utf-8")
    code, err = run(plan, "render")
    assert code == 1
    assert not err["ok"]
    assert w02_graph_path.read_text(encoding="utf-8") == '{"schema": {}}\n'
    w02_graph_path.unlink()
    assert run(plan, "render")[0] == 0

    # Unsupported schema versions are rejected
    edit_project(plan, lambda p: p.update(schema="rwp/project@6.2"))
    assert "project.json" in errors_of(plan)
    edit_project(plan, lambda p: p.update(schema="rwp/project@6.1"))
    edit_wave(plan, "W02-sign-in.json", lambda w: w.update(schema="rwp/wave@7"))
    assert "waves/W02-sign-in.json" in errors_of(plan)
