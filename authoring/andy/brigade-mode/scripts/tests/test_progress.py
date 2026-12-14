"""Exercise Head Chef progress through the public, read-only command."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

SCRIPT = Path(__file__).resolve().parents[1] / "watch.py"
SHA = "a" * 40


def issue(number: int, *labels: str, state: str = "CLOSED") -> dict[str, Any]:
    return {
        "number": number,
        "state": state,
        "stateReason": "COMPLETED" if state == "CLOSED" else "",
        "labels": [{"name": label} for label in labels],
        "assignees": [],
    }


def wave(count: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    graph: dict[str, Any] = {
        "schema_version": "5.0.0",
        "wave": "W01",
        "wave_file": "W01-widget.md",
        "status": "ready",
        "active": True,
        "validation": "current",
        "created_with": "5.0.0",
        "planned_with": "5.0.0",
        "validated_with": "5.0.0",
        "executor": "agent",
        "epic_count": count,
        "epics": {},
        "issues": {"W01-DEMO": 99},
        "nodes": [],
        "edges": [],
        "batches": [],
        "tbd": [],
        "gates": {},
        "unread": {},
    }
    issues = [issue(99, "demo", state="OPEN")]
    tasks: list[str] = []
    checks: list[str] = []
    for n in range(1, count + 1):
        epic = f"E{n:02}"
        task, qa = f"{epic}-T01", f"{epic}-QA1"
        tasks.append(task)
        checks.append(qa)
        graph["epics"][epic] = {
            "executor": "agent",
            "full_check": "suite",
            "tasks": [task],
            "qa": [qa],
            "final_qa": [qa],
        }
        graph["issues"].update({epic: n, task: 10 + n, qa: 20 + n})
        graph["nodes"].extend(
            [
                {
                    "id": task,
                    "kind": "task",
                    "state": "todo",
                    "needs": [],
                    "blocked_by": [],
                    "touches": [epic],
                },
                {
                    "id": qa,
                    "kind": "qa",
                    "state": "todo",
                    "needs": [],
                    "verifies": [task],
                },
            ]
        )
        graph["edges"].append({"from": task, "to": qa, "why": "verifies"})
        issues.extend(
            [
                issue(n, "4-epic", state="OPEN"),
                issue(10 + n),
                issue(20 + n, "qa", "qa:accepted"),
            ]
        )
    graph["nodes"].append(
        {
            "id": "W01-DEMO",
            "kind": "task",
            "state": "todo",
            "blocked_by": [],
            "needs": [],
            "touches": [],
        }
    )
    graph["batches"] = [tasks, [*checks, "W01-DEMO"]]
    return graph, issues


def run(
    root: Path, manifest: dict[str, Any], observed: str = "", *, fails: bool = False
) -> dict[str, Any]:
    path = root / "progress.json"
    path.write_text(json.dumps(manifest))
    before = {p: p.read_bytes() for p in root.iterdir()}
    result = subprocess.run(
        [
            "uv",
            "run",
            "--quiet",
            str(SCRIPT),
            "progress",
            str(root / "watch.toml"),
            str(path),
            "--observed",
            observed,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
        cwd=root.parent,
    )
    assert before == {p: p.read_bytes() for p in root.iterdir()}
    if fails:
        assert result.returncode == 1 and not result.stdout, result
        assert "Traceback" not in result.stderr
        answer = json.loads(result.stderr.splitlines()[-1])
        assert answer["ok"] is False and answer["errors"]
        return answer
    assert result.returncode == 0, result.stderr
    answer = json.loads(result.stdout)
    assert answer["ok"] is True
    return answer


def setup_run(root: Path, **repos: int) -> dict[str, Any]:
    scope = ", ".join(f'{repo}="W01"' for repo in repos)
    (root / "watch.toml").write_text(
        'parentThreadId="thread-abcd"\n[[slots]]\nslot="head-chef"\n'
        f'displayedWaves={{{scope}}}\n[[slots]]\nslot="cook-1.1"\n'
    )
    manifest: dict[str, Any] = {"repos": {}, "heads": {}, "evidence": {}}
    for repo, count in repos.items():
        graph, issues = wave(count)
        (root / f"{repo}.json").write_text(json.dumps(graph))
        (root / f"{repo}-issues.json").write_text(json.dumps(issues))
        manifest["repos"][repo] = {
            "graphs": [f"{repo}.json"],
            "issues": f"{repo}-issues.json",
        }
        for epic in graph["epics"]:
            manifest["heads"][f"{repo}:{epic}"] = SHA
    return manifest


def proof(scope: str, epic: str = "E01") -> dict[str, Any]:
    return {
        "scope": scope,
        "sha": SHA,
        "integration": "verified",
        "full": "passed",
        "signoff": "passed",
        "qa": [f"{epic}-QA1"],
        "findings": [],
        "record": "not-required",
    }


def test_open_epics_and_readback(tmp_path: Path) -> None:
    manifest = setup_run(tmp_path, widget=4)
    first = run(tmp_path, manifest)
    assert first["title"] == "Head Chef abcd 0/4 epics"
    assert "evidence" in str(first["blocked"]["widget:E01"])
    for epic in ("E01", "E03"):
        key = f"widget:{epic}"
        manifest["evidence"][key] = proof(first["scopes"][key], epic)
    second = run(tmp_path, manifest, first["title"])
    assert (second["done"], second["total"], second["rename"]) == (2, 4, True)
    assert second["title"] == "Head Chef abcd 2/4 epics"
    assert set(second["blocked"]) == {"widget:E02", "widget:E04"}
    assert run(tmp_path, manifest, second["title"])["rename"] is False
    # A timed-out first rename can still land after the second one.
    late = run(tmp_path, manifest, "Head Chef abcd 1/4 epics")
    assert late["rename"] and late["title"] == second["title"]
    assert not run(tmp_path, manifest, late["title"])["rename"]
    manifest["heads"]["widget:E01"] = "b" * 40
    changed = run(tmp_path, manifest, second["title"])
    assert changed["title"] == "Head Chef abcd 1/4 epics"
    assert "SHA" in str(changed["blocked"]["widget:E01"])


def test_takeover_and_disabled_groups_keep_the_original_run_identity(
    tmp_path: Path,
) -> None:
    manifest = setup_run(tmp_path, widget=1)
    registry = tmp_path / "watch.toml"
    registry.write_text('initialThreadId="first-ef12"\n' + registry.read_text())
    current = "Head Chef ef12 0/1 epics ⏳ Widget W01"
    assert run(tmp_path, manifest, current)["rename"] is False
    manifest["evidence"]["widget:E01"] = proof(
        run(tmp_path, manifest)["scopes"]["widget:E01"]
    )
    updated = run(tmp_path, manifest, current)
    assert updated["title"] == "Head Chef ef12 1/1 epics ⏳ Widget W01"
    assert not run(tmp_path, manifest, updated["title"])["rename"]


@settings(max_examples=12, deadline=None, database=None)
@given(
    st.lists(
        st.sampled_from(["publish", "replace", "late", "wake"]), min_size=2, max_size=6
    )
)
def test_progress_after_reordered_reports(events: list[str]) -> None:
    with TemporaryDirectory() as directory:
        root = Path(directory)
        manifest = setup_run(root, widget=1)
        key = "widget:E01"
        scope = run(root, manifest)["scopes"][key]
        observed = "Head Chef abcd 0/1 epics"
        active = SHA
        verified = None
        for event in events:
            if event == "replace":
                active = "b" * 40
                manifest["heads"][key] = active
            elif event == "publish":
                verified = active
                manifest["evidence"][key] = proof(scope) | {"sha": active}
            elif event == "late":
                observed = "Head Chef abcd 0/1 epics"
            result = run(root, manifest, observed)
            expected = f"Head Chef abcd {int(active == verified)}/1 epics"
            assert result["title"] == expected
            assert result["rename"] == (observed != expected)
            observed = result["title"]


def test_repository_scope_and_dropped_epics(tmp_path: Path) -> None:
    manifest = setup_run(tmp_path, widget=3, api=1)
    manifest["repos"]["widget"]["graphs"].append("widget.json")
    path = tmp_path / "widget-issues.json"
    issues = json.loads(path.read_text())
    for index, reason in ((4, "DUPLICATE"), (7, "NOT_PLANNED")):
        issues[index].update(state="CLOSED", stateReason=reason)
    path.write_text(json.dumps(issues))
    first = run(tmp_path, manifest)
    assert set(first["scopes"]) == {"widget:E01", "api:E01"}
    manifest["evidence"]["widget:E01"] = proof(first["scopes"]["widget:E01"])
    assert run(tmp_path, manifest)["title"] == "Head Chef abcd 1/2 epics"
    manifest["evidence"]["api:E01"] = proof(first["scopes"]["api:E01"])
    assert run(tmp_path, manifest)["done"] == 2


@pytest.mark.parametrize(
    "missing", ["full", "signoff", "integration", "record", "qa", "findings"]
)
def test_incomplete_evidence(tmp_path: Path, missing: str) -> None:
    manifest = setup_run(tmp_path, widget=1)
    key = "widget:E01"
    evidence = proof(run(tmp_path, manifest)["scopes"][key])
    manifest["evidence"][key] = evidence
    del evidence[missing]
    assert key in run(tmp_path, manifest)["blocked"]


def test_new_work_verdict_and_recheck(tmp_path: Path) -> None:
    manifest = setup_run(tmp_path, widget=1)
    key = "widget:E01"
    evidence = proof(run(tmp_path, manifest)["scopes"][key])
    manifest["evidence"][key] = evidence
    path = tmp_path / "widget-issues.json"
    issues = json.loads(path.read_text())
    issues[1] = issue(1, "4-epic")
    path.write_text(json.dumps(issues))
    assert run(tmp_path, manifest)["done"] == 1
    issues[3] = issue(21, "qa:rejected")
    issues.append(issue(31, "qa-finding", state="OPEN"))
    path.write_text(json.dumps(issues))
    rejected = run(tmp_path, manifest)
    assert "rejected" in str(rejected["blocked"][key])
    assert rejected["scopes"][key] != evidence["scope"]
    graph_path = tmp_path / "widget.json"
    graph = json.loads(graph_path.read_text())
    graph["epics"]["E01"]["qa"].append("E01-QA2")
    graph["epics"]["E01"]["final_qa"].append("E01-QA2")
    graph["nodes"].append({**graph["nodes"][1], "id": "E01-QA2"})
    graph["issues"]["E01-QA2"] = 22
    graph_path.write_text(json.dumps(graph))
    issues.append(issue(22, "qa:accepted"))
    path.write_text(json.dumps(issues))
    evidence.update(qa=["E01-QA1", "E01-QA2"], findings=[31], record="merged-matching")
    fresh = run(tmp_path, manifest)
    assert fresh["scopes"][key] != rejected["scopes"][key]
    evidence["scope"] = fresh["scopes"][key]
    assert "re-QA" in str(run(tmp_path, manifest)["blocked"][key])
    evidence["rechecks"] = {"E01-QA1": "E01-QA2"}
    assert "finding #31" in str(run(tmp_path, manifest)["blocked"][key])
    issues[4] = issue(31, "qa-finding")
    path.write_text(json.dumps(issues))
    assert run(tmp_path, manifest)["done"] == 1
    issues[5] = issue(22, "qa:rejected")
    path.write_text(json.dumps(issues))
    evidence["rechecks"]["E01-QA2"] = "E01-QA1"
    evidence["scope"] = run(tmp_path, manifest)["scopes"][key]
    assert "re-QA" in str(run(tmp_path, manifest)["blocked"][key])


def test_waiver_is_scoped_and_cannot_replace_full(tmp_path: Path) -> None:
    manifest = setup_run(tmp_path, widget=1)
    key = "widget:E01"
    graph, issues = wave(1)
    graph["nodes"][1]["state"] = "dropped"
    issues[3] = {**issue(21), "stateReason": "NOT_PLANNED"}
    (tmp_path / "widget.json").write_text(json.dumps(graph))
    (tmp_path / "widget-issues.json").write_text(json.dumps(issues))
    evidence = proof(run(tmp_path, manifest)["scopes"][key])
    manifest["evidence"][key] = evidence
    evidence.update(qa=[], waivers={"E02-QA1": "D03"})
    assert "waiver" in str(run(tmp_path, manifest)["blocked"][key])
    evidence["waivers"] = {"E01-QA1": "D04"}
    assert run(tmp_path, manifest)["done"] == 1
    evidence["full"] = "failed"
    assert run(tmp_path, manifest)["done"] == 0


def test_continuation_requires_original_graph_and_children(tmp_path: Path) -> None:
    manifest = setup_run(tmp_path, widget=1)
    key = "widget:E01"
    graph, issues = wave(1)
    graph["epics"]["E01"]["continued_from"] = "W00"
    del graph["issues"]["E01"]
    (tmp_path / "widget.json").write_text(json.dumps(graph))
    assert "W00" in str(run(tmp_path, manifest)["blocked"][key])
    prior, _ = wave(1)
    prior.update(wave="W00", status="implemented", validation="historical")
    prior["nodes"][0]["state"] = "carried→W01"
    prior["nodes"] = [
        prior["nodes"][0],
        {**prior["nodes"][0], "id": "E01-T02", "state": "done"},
    ]
    prior["epics"]["E01"].update(tasks=["E01-T01", "E01-T02"], qa=[], final_qa=[])
    prior["issues"] = {"E01": 1, "E01-T01": 11, "E01-T02": 12}
    (tmp_path / "prior.json").write_text(json.dumps(prior))
    manifest["repos"]["widget"]["graphs"].append("prior.json")
    evidence = proof(run(tmp_path, manifest)["scopes"][key])
    manifest["evidence"][key] = evidence
    assert "#12" in str(run(tmp_path, manifest)["blocked"][key])
    issues.append(issue(12))
    (tmp_path / "widget-issues.json").write_text(json.dumps(issues))
    assert run(tmp_path, manifest)["title"] == "Head Chef abcd 1/1 epics"


def test_two_consecutive_carries_use_the_immediate_destination(tmp_path: Path) -> None:
    manifest = setup_run(tmp_path, widget=1)
    registry = tmp_path / "watch.toml"
    registry.write_text(registry.read_text().replace("W01", "W03"))
    root = tmp_path / "widget.json"
    current = json.loads(root.read_text())
    current["wave"] = "W03"
    current["epics"]["E01"]["continued_from"] = "W02"
    root.write_text(json.dumps(current))
    for origin, destination in (("W02", "W03"), ("W01", "W02")):
        prior = json.loads(root.read_text())
        prior.update(wave=origin, status="implemented", validation="historical")
        prior["epics"]["E01"].update(qa=[], final_qa=[])
        prior["epics"]["E01"].pop("continued_from")
        if origin == "W02":
            prior["epics"]["E01"]["continued_from"] = "W01"
        prior["nodes"] = [prior["nodes"][0]]
        prior["nodes"][0]["state"] = "carried→" + destination
        name = origin + ".json"
        (tmp_path / name).write_text(json.dumps(prior))
        manifest["repos"]["widget"]["graphs"].append(name)
    key = "widget:E01"
    manifest["evidence"][key] = proof(run(tmp_path, manifest)["scopes"][key])
    assert run(tmp_path, manifest)["done"] == 1
    prior["nodes"][0]["state"] = "carried→W03"
    (tmp_path / "W01.json").write_text(json.dumps(prior))
    assert "unresolved carry" in str(run(tmp_path, manifest)["blocked"][key])


def test_waiving_a_rejected_finding_requires_a_scoped_decision(tmp_path: Path) -> None:
    manifest = setup_run(tmp_path, widget=1)
    path = tmp_path / "widget-issues.json"
    issues = json.loads(path.read_text())
    issues[3] = issue(21, "qa:rejected")
    issues.append(issue(31, "qa-finding"))
    issues[-1]["stateReason"] = "NOT_PLANNED"
    path.write_text(json.dumps(issues))
    key = "widget:E01"
    evidence = proof(run(tmp_path, manifest)["scopes"][key])
    manifest["evidence"][key] = evidence
    evidence.update(findings=[31], waivers={"#31": "D07"})
    assert run(tmp_path, manifest)["done"] == 0
    evidence["rejected_findings"] = {"E01-QA1": [31]}
    assert run(tmp_path, manifest)["done"] == 1
    issues[-1]["stateReason"] = "COMPLETED"
    path.write_text(json.dumps(issues))
    assert run(tmp_path, manifest)["done"] == 0
    issues[-1]["stateReason"] = "NOT_PLANNED"
    path.write_text(json.dumps(issues))
    evidence["rejected_findings"]["E01-QA1"].append(32)
    assert run(tmp_path, manifest)["done"] == 0
    evidence["rejected_findings"]["E01-QA1"].pop()
    del evidence["full"]
    assert run(tmp_path, manifest)["done"] == 0


def test_bad_snapshot_refuses_a_partial_title(tmp_path: Path) -> None:
    manifest = setup_run(tmp_path, widget=1)
    path = tmp_path / "widget.json"
    path.write_bytes(b"\xff")
    assert "widget.json" in str(run(tmp_path, manifest, fails=True)["errors"])
    path.write_text('{"epics": {}, "epics": {}}')
    assert "duplicate" in str(run(tmp_path, manifest, fails=True)["errors"])


def test_completed_new_task_withdraws_only_its_epic(tmp_path: Path) -> None:
    manifest = setup_run(tmp_path, widget=2)
    first = run(tmp_path, manifest)
    for key, scope in first["scopes"].items():
        manifest["evidence"][key] = proof(scope, key.split(":")[1])
    assert run(tmp_path, manifest)["done"] == 2
    graph, issues = wave(2)
    graph["epics"]["E01"]["tasks"].append("E01-T02")
    graph["nodes"].append({**graph["nodes"][0], "id": "E01-T02"})
    graph["issues"]["E01-T02"] = 13
    issues.append(issue(13))
    (tmp_path / "widget.json").write_text(json.dumps(graph))
    (tmp_path / "widget-issues.json").write_text(json.dumps(issues))
    result = run(tmp_path, manifest)
    assert result["done"] == 1 and "scope" in str(result["blocked"]["widget:E01"])
    issues[5] = issue(12, state="OPEN")
    (tmp_path / "widget-issues.json").write_text(json.dumps(issues))
    assert run(tmp_path, manifest)["done"] == 0


@pytest.mark.parametrize(
    "labels", [(), ("qa:accepted", "qa:rejected"), ("qa:accepted-with-findings",)]
)
def test_closed_qa_alone_cannot_pass(tmp_path: Path, labels: tuple[str, ...]) -> None:
    manifest = setup_run(tmp_path, widget=1)
    _, issues = wave(1)
    issues[3] = issue(21, *labels)
    (tmp_path / "widget-issues.json").write_text(json.dumps(issues))
    key = "widget:E01"
    manifest["evidence"][key] = proof(run(tmp_path, manifest)["scopes"][key])
    assert run(tmp_path, manifest)["done"] == 0
