"""Run plan_graph.py on wave files written in a temporary plan folder."""

import hashlib
import json
import os
import pty
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "plan_graph.py"
sys.path.insert(0, str(SCRIPT.parent))
FIXTURES = Path(__file__).resolve().parent / "fixtures"
CHECK_MODELS = Path(__file__).resolve().parent / "model" / "check_models.py"
SUBPROCESS_TIMEOUT = 15
CURRENT = json.loads((SCRIPT.parents[1] / "references/graph.schema.json").read_text())[
    "properties"
]["schema_version"]["const"]


def run_script(
    *args: str,
    input: str | None = None,
    timeout: float = SUBPROCESS_TIMEOUT,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run plan_graph.py with a hard timeout and never inherit a terminal stdin."""
    if input is None:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=check,
            timeout=timeout,
        )
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=input,
        capture_output=True,
        text=True,
        check=check,
        timeout=timeout,
    )


def task(
    brief_id,
    blocked_by=(),
    touches=("src/a.ts",),
    state="todo",
    needs=(),
    executor=None,
):
    block = {
        "id": brief_id,
        "blocked_by": [{"id": blocker, "why": "contract"} for blocker in blocked_by],
        "needs": list(needs),
        "touches": list(touches),
    }
    who = f" · Executor: {executor}" if executor else ""
    kind = "demo" if brief_id.endswith("-DEMO") else "feature"
    return brief(brief_id, block, f"- Kind: {kind}{who} · State: {state}")


def wave(
    executor: str | None = "agent",
    epic: str | None = "agent",
    status: str = "active",
    version: str | None = "3.0.0",
):
    """The head of a wave file: front matter and the entry of epic E04."""
    lines = ["---", "id: W02", f"status: {status}"]
    lines += [f'skill_version: "{version}"'] if version else []
    lines += [f"executor: {executor}   # agent | human | tbd"] if executor else []
    lines += ["---", "", "# W02: x", "", "### E04: epic → #1"]
    lines += [f"- Executor: {epic}"] if epic else []
    return "\n".join(lines) + "\n\n"


def qa(brief_id, verifies, state="todo", verdict="—"):
    block = {"id": brief_id, "verifies": list(verifies), "needs": []}
    return brief(brief_id, block, f"- Kind: qa · State: {state} · Verdict: {verdict}")


def brief(brief_id, block, line):
    return f"#### {brief_id}: title → #1\n{line}\n\n```json\n{json.dumps(block)}\n```\n"


# The issue of each ID that the `--next` tests write
ISSUES = {
    "E03-T01": 31,
    "E03-T02": 32,
    "E03-QA1": 35,
    "E03-QA2": 36,
    "E04-T01": 41,
    "E04-T02": 42,
    "E04-T03": 43,
    "E04-T04": 44,
    "E04-QA1": 45,
    "E04-QA2": 46,
    "W02-DEMO": 49,
}
OPEN = {"state": "OPEN", "stateReason": "", "labels": [], "assignees": []}


def issue(name, closed=False, reason="COMPLETED", labels=(), assignees=()):
    """One issue of `gh issue list --json`, for the ID `name`."""
    return {
        "number": ISSUES[name],
        "state": "CLOSED" if closed else "OPEN",
        "stateReason": reason if closed else "",
        "labels": [{"name": label} for label in labels],
        "assignees": [{"login": login} for login in assignees],
    }


def acme_plan(root: Path, *, carry: bool = False) -> tuple[Path, str]:
    """Create public legacy inputs. No provider or project checkout required."""
    plan = root / "plan"
    waves = plan / "waves"
    waves.mkdir(parents=True)
    (plan / "00-business-case.md").write_text("# Languages\n\n## Français\nBonjour\n")
    (plan / "qa.md").write_text("# ACME QA\n\n## Steps\nFR-01 Select Français\n")
    (plan / "decisions.md").write_text(
        "## D001: Fallback\n- Date: 2026-01-01\n- Trigger: missing locale\n"
        "- Decision: French\n- Why: public contract\n- Affects: W02, E04\n"
    )
    ids = ["E04-T01", "E04-T02", "E04-T03"]
    header = (
        wave(status="ready", version="5.0.0")
        .replace("status: ready", "status: ready\nactive: true")
        .replace(
            "# W02: x",
            "# W02: Languages\n\n## Goal\nChoose Français\n"
            "## Exit criteria\n- [ ] Choice survives restart\n## Epics",
        )
        .replace(
            "epic → #1",
            "Locale → #4\n- Traces: BC §1\n- Problem: English only\n"
            "- Outcome: French\n- Full check: just full",
        )
    )

    def fill(body: str, key: str, title: str, lines: str) -> str:
        return body.replace("title → #1", f"{title} → #{ISSUES[key]}").replace(
            "\n\n```json", f"\n{lines}\n```json"
        )

    work = (
        "- Today: English\n- After: Français\n- Traces: D001\n- Contract: locale\n"
        "- Acceptance:\n  - [ ] Select Français\n- Verify: just fast\n"
        "- Out of scope: billing\n- Traps: accents\n- Ready review: Coordinator"
    )
    body = header
    for i, title in enumerate(["Language picker", "French fallback", "Persistence"]):
        steps = (
            "" if i else "\n- Steps:\n  - [ ] E04-T01-S1: API\n  - [ ] E04-T01-S2: UI"
        )
        body += fill(
            task(ids[i], ids[:1] if i else [], [f"src/{i}"], executor="agent"),
            ids[i],
            title,
            work + steps,
        )
    body += fill(
        qa("E04-QA1", ids),
        "E04-QA1",
        "Test",
        "- Procedure: qa\n- QA scenarios:\n  - [ ] FR-01 Choose Français\n"
        "- Final epic QA: combined\n- Context: Languages\n- Traces: FR-01\n"
        "- Output after the QA issue is ready: Relay the verdict and scenario results.\n"
        "- Record owner: local\n- Evidence handoff: report\n- Ready review: Coordinator",
    )
    body += "## Demo\n" + fill(
        task("W02-DEMO", ids[1:], ["demo"], executor="agent"),
        "W02-DEMO",
        "Show",
        "- Procedure: demo\n" + work,
    )
    rows = "| W02 | ready (active) |\n| W03 | draft |\n"
    if carry:
        first = body[body.index("#### E04-T01") : body.index("#### E04-T02")]
        (waves / "W01-before.md").write_text(
            header.replace("W02", "W01").replace("ready\nactive: true", "implemented")
            + first.replace("State: todo", "State: carried→W02")
        )
        (waves / "W04-after.md").write_text(
            body.replace("W02", "W04")
            .replace("E04", "E06")
            .replace("active: true\n", "")
        )
        rows = "| W01 | implemented |\n" + rows + "| W04 | ready |\n"
    (plan / "01-project.md").write_text(
        "# ACME: Project\n\n## Summary\n- Objective: Locale\n- Stakeholders: readers\n"
        "- Success criteria: French\n- Constraints: offline\n- Out of scope: billing\n"
        "- Source: [BC](00-business-case.md#français)\n- QA machine: qa\n"
        "## Open questions\nNone\n## Limits\n- Task: 5 checks\nNext IDs: E07, D002\n"
        "## Waves\n| ID | Status |\n|---|---|\n" + rows
    )
    (waves / "W03-copy.md").write_text(
        "---\nid: W03\nstatus: draft\nexecutor: agent\n---\n# W03: Copy\n"
    )
    path = waves / "W02-languages.md"
    path.write_text(body)
    return path, json.dumps(
        [issue(k) for k in [*ids, "E04-QA1", "W02-DEMO"]] + [{"number": 4, **OPEN}]
    )


def project() -> dict:
    """The three implementation tasks fan out after the picker lands."""
    base = {"executor": "agent", "needs": [], "review": "Coordinator approved"}
    work = dict(
        **base,
        today="English",
        after="Français",
        acceptance=["Choose Français"],
        verify="just fast",
        touches=["demo"],
    )
    ids = [f"E01-T0{i}" for i in range(1, 4)]

    def edges(keys: list[str]) -> list[dict]:
        return [{"id": k, "why": "contract"} for k in keys]

    tasks = {}
    for i, name in enumerate(("Picker", "Fallback", "Persist")):
        tasks[ids[i]] = dict(
            work,
            kind="task",
            title=name,
            blocked_by=edges(ids[: min(i, 1)]),
            touches=[f"src/{i}"],
            traces="BC §1",
            contract="locale",
            exclusions="billing",
            steps=[]
            if i
            else [
                {"id": f"E01-T01-S{j}", "title": t}
                for j, t in enumerate(("API", "UI"), 1)
            ],
            next_step=1 if i else 3,
        )
    tasks["E01-QA1"] = dict(
        base,
        kind="qa",
        title="Independent test",
        verifies=ids,
        final=True,
        procedure="qa",
        context="Languages",
        environment="qa",
        traces="FR-01",
        scenarios=["FR-01 choose Français"],
        evidence="report",
        record_owner="local",
    )
    tasks["W01-DEMO"] = dict(
        work,
        kind="demo",
        title="Show",
        blocked_by=edges(ids[1:]),
        procedure="demo",
        audience="PM",
        journey="select",
    )
    wave_base = {
        "executor": "agent",
        "created_with": CURRENT,
        "planned_with": None,
        "validated_with": None,
    }
    return {
        "schema_version": CURRENT,
        "project": {
            "slug": "ACME",
            "repository": "example/acme",
            "title": "ACME",
            "objective": "Languages",
            "stakeholders": "Readers",
            "acceptance": "French",
            "constraints": "offline",
            "exclusions": "billing",
            "questions": [],
            "qa_environment": "qa",
            "qa": "FR-01 choose Français",
            "source_sha256": hashlib.sha256(b"BC").hexdigest(),
            "policy": {
                "max_tasks": 8,
                "max_wave": 40,
                "max_checks": 5,
                "max_scenarios": 8,
                "record_pr": False,
            },
            "next": {"wave": 3, "epic": 2, "decision": 2},
            "retired": [],
        },
        "decisions": [
            {
                "id": "D001",
                "title": "French",
                "status": "accepted",
                "date": "2026-01-01",
                "context": "Missing language",
                "alternatives": ["English"],
                "rationale": "public",
                "consequences": "Fallback",
                "targets": ["W01", "E01"],
            }
        ],
        "waves": [
            dict(
                wave_base,
                id="W01",
                title="Languages",
                slug="languages",
                goal="Choose",
                exit=["Persists"],
                active=True,
                status="ready",
                epics=["E01"],
            ),
            dict(
                wave_base,
                id="W02",
                title="Copy",
                slug="copy",
                active=False,
                status="draft",
                epics=[],
            ),
        ],
        "epics": {
            "E01": {
                "title": "Locale",
                "traces": "BC §1",
                "problem": "English only",
                "outcome": "French",
                "executor": "agent",
                "full": "just full",
                "next": {"task": 4, "qa": 2, "finding": 1, "discovery": 1},
            }
        },
        "tasks": tasks,
        "occurrences": [{"id": k, "wave": "W01", "state": "live"} for k in tasks],
        "reports": {},
    }


def bad_projects():
    for path, key, value in [
        ([], "unknown", True),
        (["project"], "slug", ""),
        (["decisions", 0], "id", 3),
        (["tasks", "E01-QA1"], "verifies", []),
        (["tasks", "W01-DEMO"], "audience", None),
        ([], "schema_version", 2),
        (["waves", 0], "active", 1),
    ]:
        data = project()
        node = data
        for part in path:
            node = node[part]
        node[key] = value
        yield data


class Adaptor(unittest.TestCase):
    def test_adaptor_baseline(self) -> None:
        for carry in (False, True):
            with tempfile.TemporaryDirectory() as folder:
                path, issues = acme_plan(Path(folder), carry=carry)
                if carry:
                    run_script(str(path.parent / "W04-after.md"), check=True)
                for mode in ("--prepare", "--check", "--hitl", "--ready", "--next"):
                    target = (
                        path.parent
                        if mode in ("--hitl", "--next")
                        else (
                            path.with_suffix(".graph.json")
                            if mode == "--ready"
                            else path
                        )
                    )
                    result = run_script(mode, str(target), input=issues)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    data = json.loads(result.stdout)
                    if mode in ("--ready", "--next"):
                        self.assertEqual(data["ready"], ["E04-T01"])
                    if mode == "--next":
                        self.assertEqual((data["taken"], data["due"]), ([], []))
                    if mode == "--hitl":
                        self.assertEqual(data["waves"][int(carry)]["unresolved"], [])
                path.write_text(path.read_text().replace("- Acceptance:", "- Lost:", 1))
                result = run_script("--prepare", str(path))
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn("Acceptance", result.stderr)

    def test_adaptor_schema(self) -> None:
        schema = json.loads(
            (SCRIPT.parents[1] / "references/project-graph.schema.json").read_text()
        )
        self.assertEqual(schema["properties"]["schema_version"]["const"], CURRENT)
        self.assertEqual(set(schema["required"]), set(project()))
        try:
            from importlib import import_module

            Draft202012Validator = import_module("jsonschema").Draft202012Validator
        except ImportError:
            return  # optional independent check, never a reader dependency
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        validator.validate(project())
        validator.validate(dict(project(), backend="beads"))
        from projections import render_project

        index_schema = json.loads(
            (SCRIPT.parents[1] / "references/graph.schema.json").read_text()
        )
        for name, raw in render_project(project()).items():
            if name.endswith(".graph.json"):
                Draft202012Validator(index_schema).validate(json.loads(raw))
        for bad in bad_projects():
            self.assertFalse(validator.is_valid(bad))

    def test_adaptor_validate(self) -> None:
        import plan_graph
        from project_graph import parse

        self.assertEqual(
            plan_graph.validate_project(project(), preparing="W01"),
            [["E01-T01"], ["E01-T02", "E01-T03"], ["E01-QA1", "W01-DEMO"]],
        )
        for bad in bad_projects():
            with self.assertRaises(ValueError):
                plan_graph.validate_project(bad)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse('{"id":1,"id":2}')
        data = project()
        data["tasks"]["E01-T01"]["blocked_by"] = [{"id": "E01-QA1", "why": "bad"}]
        with self.assertRaisesRegex(ValueError, "cycle.*E01-QA1"):
            plan_graph.validate_project(data)
        data = project()
        data["tasks"]["E01-T02"]["touches"] = ["src/2"]
        with self.assertRaisesRegex(ValueError, "E01-T02 and E01-T03"):
            plan_graph.validate_project(data)
        for key, val in (
            ("retired", ["E01-T01"]),
            ("next", {"wave": 1, "epic": 2, "decision": 2}),
        ):
            data = project()
            data["project"][key] = val
            with self.assertRaises(ValueError):
                plan_graph.validate_project(data)

    def test_adaptor_migrate(self) -> None:
        from legacy_import import import_legacy, tree

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path, issues = acme_plan(root)
            before = tree(root / "plan")
            result = import_legacy(root / "plan", root / "copy")
            self.assertTrue(result["migration"]["preview_only"])
            g = json.loads((root / "copy/plan/project.graph.json").read_bytes())
            self.assertEqual(g["tasks"]["E04-T01"]["after"], "Français")
            self.assertEqual(
                g["tasks"]["E04-QA1"]["output"],
                "Relay the verdict and scenario results.",
            )
            self.assertFalse(g["waves"][0]["active"])
            self.assertNotIn("backend", g)
            self.assertEqual(before, tree(root / "plan"))
            export = root / "issues.json"
            export.write_text(
                json.dumps(
                    {
                        "repository": "example/acme",
                        "head": "a" * 40,
                        "complete": True,
                        "issues": [
                            {**i, "title": "t", "body": "", "comments": [], "prs": []}
                            for i in json.loads(issues)
                        ],
                    }
                )
            )
            self.assertFalse(
                import_legacy(root / "plan", root / "live", export)["migration"][
                    "preview_only"
                ]
            )
            path.write_text(
                path.read_text().replace("#### E04-T02", "lost\n#### E04-T02")
            )
            with self.assertRaisesRegex(ValueError, "unmapped"):
                import_legacy(root / "plan", root / "bad")
            self.assertFalse((root / "bad").exists())

    def test_adaptor_render(self) -> None:
        from project_graph import sha
        from projections import render_project, write_views

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data = project()
            views = render_project(data)
            name = "plan/waves/W01-languages.md"
            self.assertIn("Français", views[name].decode())
            self.assertIn(b"Unverified", views[name])
            write_views(root, views, {})
            prior = {k: sha(v) for k, v in views.items()}
            self.assertEqual(write_views(root, render_project(data), prior), [])
            data["decisions"][0]["title"] = "Changed"
            self.assertEqual(
                write_views(root, render_project(data), prior, dry_run=True),
                [["write", "plan/decisions.md"]],
            )
            (root / name).write_bytes(b"edited")
            with self.assertRaisesRegex(ValueError, name):
                write_views(root, views, prior)
            self.assertEqual((root / name).read_bytes(), b"edited")

    def test_graph_planning_without_execution(self):
        from unittest.mock import patch

        from test_beads_cli import git

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            git(root, "init", "-q", "-b", "main")
            git(root, "init", "--bare", "-q", "-b", "main", "origin.git")
            git(root, "remote", "add", "origin", str(root / "origin.git"))
            plan = root / "plan"
            plan.mkdir()
            graph = plan / "project.graph.json"
            graph.write_text(json.dumps(project()))
            (plan / "00-business-case.md").write_bytes(b"BC")
            binary = root / "bin"
            binary.mkdir()
            (binary / "git").symlink_to(shutil.which("git") or "git")
            with patch.dict(os.environ, PATH=str(binary)):
                run_script("--prepare-project", str(graph), "--wave", "W01", check=True)
                run_script(
                    "--preview-project",
                    str(graph),
                    "--output",
                    str(root / "views"),
                    check=True,
                )
                index = root / "views/plan/waves/W01-languages.graph.json"
                self.assertNotIn("backend", json.loads(index.read_bytes()))
                git(root, "add", "plan")
                git(
                    root,
                    "-c",
                    "user.name=Test",
                    "-c",
                    "user.email=test@example.org",
                    "commit",
                    "-qm",
                    "Plan",
                )
                git(root, "push", "origin", "main")
                route = json.loads(
                    run_script("--route-project", str(root), check=True).stdout
                )
                self.assertEqual(route["backend"], "graph")
                self.assertFalse(route["agent_ready"])
                self.assertEqual(route["head"], git(root, "rev-parse", "HEAD"))
                for mode in ("--publish-project", "--claim-project"):
                    denied = run_script(
                        mode, str(graph), "--expected-head", route["head"]
                    )
                    self.assertIn("backend mismatch", denied.stderr)
                self.assertFalse(git(root, "ls-remote", "origin", "refs/heads/rwp/*"))
                self.assertFalse((root / ".beads").exists())

    def test_adaptor_nachos(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)

            def git(*args: str) -> None:
                subprocess.run(
                    ["git", *args],
                    cwd=root,
                    check=True,
                    capture_output=True,
                    timeout=10,
                )

            git("init", "-q", "-b", "main")
            git("init", "--bare", "-q", "-b", "main", "origin.git")
            git("remote", "add", "origin", str(root / "origin.git"))
            git(
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.org",
                "commit",
                "--allow-empty",
                "-qm",
                "seed",
            )
            git("push", "origin", "main")
            route = run_script("--route-project", str(root))
            self.assertEqual(json.loads(route.stdout)["backend"], "legacy")
            git("push", "origin", "HEAD:refs/heads/rwp/ACME")
            route = run_script("--route-project", str(root))
            self.assertEqual(route.returncode, 1)
            self.assertEqual(route.stdout, "")
            self.assertIn("mixed backend", route.stderr)


class PlanGraph(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        # `01-project.md` is beside the waves folder, so each test has its own
        self.waves = Path(folder.name) / "waves"
        self.waves.mkdir()

    def run_on(
        self, *briefs, name="W02-x.md", flags=(), head="# W02\n\n### E04: epic\n\n"
    ):
        path = self.waves / name
        path.write_text(head + "\n".join(briefs))
        return run_script(*flags, str(path))

    def passes(self, *briefs, head="# W02\n\n### E04: epic\n\n"):
        result = self.run_on(*briefs, head=head)
        self.assertEqual(result.returncode, 0, result.stderr)
        answer = json.loads(result.stdout)
        self.assertEqual(answer["file"], str(self.waves / "W02-x.graph.json"))
        return json.loads(Path(answer["file"]).read_text())

    def fails(self, *briefs, head="# W02\n\n### E04: epic\n\n"):
        result = self.run_on(*briefs, head=head)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stdout, "")
        answer = json.loads(result.stderr.splitlines()[-1])
        self.assertFalse(answer["ok"])
        return " ".join(answer["errors"])

    def test_batches_follow_the_blockers_and_a_qa_task_gates_only_its_dependents(self):
        answer = self.passes(
            task("E04-T01", touches=["src/a.ts"]),
            task("E05-T01", touches=["src/b.ts"]),
            task("E04-T02", blocked_by=["E04-T01"], touches=["src/a.ts"]),
            qa("E04-QA1", ["E04-T01", "E04-T02"]),
            task("E05-T02", blocked_by=["E04-QA1"], touches=["src/c.ts"]),
        )
        self.assertEqual(
            answer["batches"],
            [["E04-T01", "E05-T01"], ["E04-T02"], ["E04-QA1"], ["E05-T02"]],
        )
        self.assertEqual(answer["gates"], {"E04-QA1": ["E05-T02"]})
        self.assertEqual(answer["wave_file"], "W02-x.md")
        self.assertEqual(answer["nodes"][3]["kind"], "qa")
        self.assertEqual(answer["nodes"][2]["touches"], ["src/a.ts"])
        self.assertIn(
            {"from": "E04-T01", "to": "E04-T02", "why": "contract"}, answer["edges"]
        )
        self.assertIn(
            {"from": "E04-T02", "to": "E04-QA1", "why": "verifies"}, answer["edges"]
        )

    def test_the_graph_file_is_written_once_and_check_fails_when_it_is_stale(self):
        graph_file = self.waves / "W02-x.graph.json"
        dry = self.run_on(task("E04-T01"), flags=["--dry-run"])
        self.assertEqual(
            json.loads(dry.stdout)["changes"], [["write", str(graph_file)]]
        )
        self.assertFalse(graph_file.exists())
        missing = self.run_on(task("E04-T01"), flags=["--check"])
        self.assertEqual(missing.returncode, 1)
        self.assertFalse(graph_file.exists())
        first = json.loads(self.run_on(task("E04-T01")).stdout)
        self.assertEqual(first["changes"], [["write", str(graph_file)]])
        self.assertNotIn("changes", json.loads(self.run_on(task("E04-T01")).stdout))
        self.assertEqual(self.run_on(task("E04-T01"), flags=["--check"]).returncode, 0)
        later = task("E04-T02", blocked_by=["E04-T01"])
        stale = self.run_on(task("E04-T01"), later, flags=["--check"])
        self.assertEqual(stale.returncode, 1)
        answer = json.loads(stale.stderr.splitlines()[-1])
        self.assertEqual(answer["changes"], [["write", str(graph_file)]])
        self.assertIn("does not match the briefs", answer["errors"][0])

    def test_the_demo_of_the_wave_follows_the_tasks_that_it_shows(self):
        answer = self.passes(
            task("E04-T01", executor="agent"),
            task(
                "W02-DEMO",
                blocked_by=["E04-T01"],
                touches=["docs/demos/**"],
                executor="agent",
            ),
            head=wave(),
        )
        self.assertEqual(answer["batches"], [["E04-T01"], ["W02-DEMO"]])
        self.assertEqual(answer["nodes"][1]["kind"], "task")

    def test_the_demo_of_another_wave_fails(self):
        errors = self.fails(
            task("W03-DEMO", touches=["docs/demos/**"], executor="agent"),
            head=wave(),
        )
        self.assertIn("name it W02-DEMO", errors)

    def test_a_qa_task_that_no_task_names_gates_nothing(self):
        answer = self.passes(task("E04-T01"), qa("E04-QA1", ["E04-T01"]))
        self.assertEqual(answer["gates"], {})

    def test_parallel_tasks_with_a_common_path_fail(self):
        errors = self.fails(
            task("E04-T01", touches=["src/auth/**"]),
            task("E04-T02", touches=["src/auth/db.ts"]),
        )
        self.assertIn("E04-T01 and E04-T02 can run at the same time", errors)
        self.passes(
            task("E04-T01", touches=["src/auth/**", "docs/a.md"]),
            task("E04-T02", touches=["src/authz/**", "docs/b.md"]),
        )
        same = self.fails(
            task("E04-T01", touches=["./src/a.ts"]),
            task("E04-T02", touches=["src/a.ts"]),
        )
        self.assertIn("can run at the same time", same)
        self.passes(task("E04-T01", touches=["app/[id]/page.tsx"]))
        glob = self.fails(task("E04-T01", touches=["src/*.ts"]))
        self.assertIn("write each entry as a path or as `dir/**`", glob)

    def test_the_state_comes_from_the_kind_line_only(self):
        mention = task("E04-T01").replace("```json", "- Today: State: done\n\n```json")
        self.assertIn("can run at the same time", self.fails(mention, task("E04-T02")))

    def test_an_unknown_state_and_text_after_the_block_fail(self):
        self.assertIn(
            "has the state 'todo.'", self.fails(task("E04-T01", state="todo."))
        )
        receiving = self.waves / "W03-y.md"
        receiving.write_text(
            wave(status="active").replace("W02", "W03")
            + task("E04-T01", executor="agent")
        )
        self.passes(task("E04-T01", state="carried→W03"))
        receiving.unlink()
        lost = self.fails(task("E04-T01", state="carried→W03"))
        self.assertIn("no wave file with `id: W03` has a brief for it", lost)
        late = task("E04-T01") + "- [ ] a late acceptance item\n"
        self.assertIn("has text after its json block", self.fails(late))
        self.passes(task("E04-T01"), "## Discoveries\n- E04-T01: a finding\n")

    def test_a_level_4_heading_that_is_not_a_brief_fails(self):
        errors = self.fails(task("E04-T01"), "#### E04-TXX: title\n")
        self.assertIn("is not a brief heading", errors)
        unclosed = self.fails(task("E04-T01"), "```json\n")
        self.assertIn("never closes", unclosed)

    def test_a_dropped_qa_task_keeps_its_dropped_targets(self):
        dropped_qa = qa("E04-QA1", ["E04-T01"]).replace("State: todo", "State: dropped")
        self.passes(task("E04-T01", state="dropped"), dropped_qa)

    def test_a_qa_task_of_another_wave_file_gates_and_its_state_counts(self):
        (self.waves / "W01-y.md").write_text(
            qa("E03-QA1", ["E03-T01"]) + task("E03-T02", state="dropped")
        )
        answer = self.passes(task("E04-T01", blocked_by=["E03-QA1"]))
        self.assertEqual(answer["gates"], {"E03-QA1": ["E04-T01"]})
        errors = self.fails(task("E04-T01", blocked_by=["E03-T02"]))
        self.assertIn("which is dropped", errors)
        self.assertIn("a QA task", self.fails(qa("E04-QA1", ["E03-QA1"])))

    def test_a_transitive_blocker_orders_tasks_with_a_common_path(self):
        self.passes(
            task("E04-T01", touches=["src/a.ts"]),
            task("E04-T02", blocked_by=["E04-T01"], touches=["src/b.ts"]),
            task("E04-T03", blocked_by=["E04-T02"], touches=["src/a.ts"]),
        )

    def test_a_done_task_does_not_conflict(self):
        self.passes(task("E04-T01", state="done"), task("E04-T02"))

    def test_a_cycle_fails(self):
        errors = self.fails(
            task("E04-T01", blocked_by=["E04-T02"]),
            task("E04-T02", blocked_by=["E04-T01"]),
        )
        self.assertIn("cycle", errors)

    def test_an_unknown_id_fails_and_an_id_of_another_wave_file_passes(self):
        self.assertIn(
            "names E03-T09", self.fails(task("E04-T01", blocked_by=["E03-T09"]))
        )
        (self.waves / "W01-y.md").write_text(task("E03-T09"))
        self.passes(task("E04-T01", blocked_by=["E03-T09"]))

    def test_a_dropped_blocker_fails(self):
        errors = self.fails(
            task("E04-T01", state="dropped"), task("E04-T02", blocked_by=["E04-T01"])
        )
        self.assertIn("which is dropped", errors)

    def test_a_brief_without_a_valid_block_fails(self):
        self.assertIn(
            "has 0 json blocks", self.fails("#### E04-T01: title\n- Kind: feature\n")
        )
        wrong = brief("E04-T01", {"id": "E04-T01", "touches": []}, "- Kind: feature")
        self.assertIn("exactly the keys", self.fails(wrong))
        need = task("E04-T01", needs=[{"what": "key"}])
        self.assertIn('"needs" each item must be', self.fails(need))

    def test_a_missing_file_is_a_usage_error(self):
        result = run_script(str(self.waves / "none.md"))
        self.assertEqual(result.returncode, 2)

    def hitl(self):
        before = sorted(self.waves.iterdir())
        result = run_script("--hitl", str(self.waves))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(self.waves.iterdir()), before)
        return {each["wave"]: each for each in json.loads(result.stdout)["waves"]}

    def test_a_human_task_blocks_the_wave_until_it_is_done(self):
        human = task("E04-T02", touches=["b"], executor="human")
        (self.waves / "W02-x.md").write_text(
            wave(executor="human", epic="human")
            + task("E04-T01", executor="agent")
            + human
        )
        report = self.hitl()["W02"]
        self.assertFalse(report["agent_ready"])
        self.assertEqual(
            report["unresolved"],
            [{"id": "E04-T02", "executor": "human", "state": "todo"}],
        )
        (self.waves / "W02-x.md").write_text(
            wave(executor="human", epic="human")
            + task("E04-T01", executor="agent")
            + human.replace("State: todo", "State: done")
        )
        self.assertEqual(self.hitl()["W02"]["unresolved"], [])

    def test_a_carried_human_task_counts_only_in_its_receiving_wave(self):
        carried = task("E04-T02", executor="human", state="carried→W03")
        (self.waves / "W02-x.md").write_text(
            wave(status="done", executor="human", epic="human") + carried
        )
        receiving = wave(executor="human", epic=None).replace("W02", "W03")
        receiving = receiving.replace("### E04: epic", "### E04 (continued from W02)")
        copy = task("E04-T02", executor="human")
        (self.waves / "W03-y.md").write_text(receiving + copy)
        report = self.hitl()
        self.assertEqual(report["W02"]["unresolved"], [])
        self.assertEqual(
            [item["id"] for item in report["W03"]["unresolved"]], ["E04-T02"]
        )
        (self.waves / "W03-y.md").write_text(
            receiving + copy.replace("State: todo", "State: done")
        )
        self.assertEqual(self.hitl()["W03"]["unresolved"], [])

    def test_each_tbd_is_unresolved_and_a_legacy_file_reports_unknown(self):
        (self.waves / "W04-z.md").write_text(
            wave(status="proposed", executor="tbd", epic="tbd").replace("W02", "W04")
        )
        (self.waves / "W01-y.md").write_text(
            wave(status="done", executor=None, epic=None, version=None).replace(
                "W02", "W01"
            )
            + task("E04-T01", state="done", executor="agent")
        )
        (self.waves / "W02-x.md").write_text(
            wave().replace("E04", "E05") + task("E05-T01", executor="agent")
        )
        report = self.hitl()
        self.assertFalse(report["W04"]["agent_ready"])
        self.assertEqual(
            report["W04"]["unresolved"],
            [{"id": "W04", "executor": "tbd"}, {"id": "E04", "executor": "tbd"}],
        )
        self.assertEqual(report["W01"]["executor"], "unknown")
        self.assertEqual(report["W01"]["epics"], {"E04": "unknown"})
        self.assertEqual(report["W01"]["unresolved"], [])

    def test_a_human_task_after_unfinished_agent_work_of_its_wave_fails(self):
        head = wave(executor="human", epic="human")
        agent = task("E04-T01", touches=["a"], executor="agent")
        middle = task(
            "E04-T02", ["E04-T01"], touches=["b"], executor="human", state="done"
        )
        late = task("E04-T03", ["E04-T02"], touches=["c"], executor="human")
        errors = self.fails(agent, middle, late, head=head)
        self.assertIn("E04-T03 is a human task that waits", errors)
        self.assertIn("['E04-T01']", errors)
        finished = agent.replace("State: todo", "State: done")
        self.passes(finished, middle, late, head=head)

    def test_a_human_task_after_a_qa_task_of_its_wave_fails(self):
        errors = self.fails(
            task("E04-T01", touches=["a"], executor="agent"),
            qa("E04-QA1", ["E04-T01"]),
            task("E04-T02", ["E04-QA1"], touches=["b"], executor="human"),
            head=wave(executor="human", epic="human"),
        )
        self.assertIn("['E04-QA1', 'E04-T01']", errors)

    def test_the_wave_and_its_epics_agree_with_their_tasks(self):
        human = task("E04-T01", executor="human")
        epic = self.fails(human, head=wave(executor="human", epic="agent"))
        self.assertIn("E04 declares `agent` but has the human tasks", epic)
        whole = self.fails(human, head=wave(executor="agent", epic="human"))
        self.assertIn("the wave declares `agent` but has the human tasks", whole)
        self.assertIn("the human epics ['E04']", whole)
        empty = self.fails(
            task("E04-T01", executor="agent"), head=wave(executor="human", epic="human")
        )
        self.assertIn("declares `human` but has no human task", empty)
        self.passes(human, head=wave(executor="human", epic="human"))

    def test_a_brief_never_says_tbd_and_version_3_needs_each_executor(self):
        self.assertIn(
            "has `Executor: tbd`",
            self.fails(task("E04-T01", executor="tbd"), head=wave()),
        )
        missing = self.fails(task("E04-T01"), head=wave(executor=None, epic=None))
        self.assertIn("the front matter has no `executor`", missing)
        self.assertIn("E04 has no `- Executor:` line", missing)
        self.assertIn("E04-T01 has no `Executor`", missing)

    def test_a_todo_brief_of_version_4_5_has_the_lines_that_its_executor_works_from(
        self,
    ):
        def lines(brief, text):
            return brief.replace("\n\n```json", f"\n{text}\n```json")

        work = (
            "- Today: no page\n- After: one page\n- Acceptance:\n"
            "  - [ ] `just check` passes\n- Verify: `just check`\n"
        )
        test = "- Procedure: Read qa-task.md\n- QA scenarios (≤ 8):\n  - [ ] FR-01: x\n"
        full = [
            lines(task("E04-T01", executor="agent"), work),
            lines(qa("E04-QA1", ["E04-T01"]), test),
            lines(
                task("W02-DEMO", ["E04-T01"], ["docs/demos/**"], executor="agent"),
                "- Procedure: Read demo-task.md\n" + work,
            ),
        ]
        head = wave(version="4.5.0")
        self.passes(*full, head=head)
        bare = [
            task("E04-T01", executor="agent"),
            qa("E04-QA1", ["E04-T01"]),
            task("W02-DEMO", ["E04-T01"], ["docs/demos/**"], executor="agent"),
        ]
        errors = self.fails(*bare, head=head)
        for name, missing in (
            ("E04-T01", ("Today", "After", "Acceptance", "Verify")),
            ("E04-QA1", ("Procedure", "QA scenarios")),
            ("W02-DEMO", ("Procedure", "Today", "After", "Acceptance", "Verify")),
        ):
            for line in missing:
                self.assertIn(f"{name} has no `- {line}:` line", errors)
        # A list line without an item is not an acceptance item
        empty = work.replace("  - [ ] `just check` passes\n", "")
        errors = self.fails(
            lines(task("E04-T01", executor="agent"), empty), *full[1:], head=head
        )
        self.assertIn("E04-T01 has no `- [ ]` item below `- Acceptance:`", errors)
        self.assertNotIn("has no `- Acceptance:` line", errors)
        # A checked item is not an item to do
        checked = work.replace("- [ ]", "- [x]")
        errors = self.fails(
            lines(task("E04-T01", executor="agent"), checked), *full[1:], head=head
        )
        self.assertIn("E04-T01 has no `- [ ]` item below `- Acceptance:`", errors)
        # An example between fences is not a line of the brief
        example = (
            "- After: one page\n- Acceptance:\n```text\n- Today: no page\n"
            "  - [ ] `just check` passes\n```\n- Verify: `just check`\n"
        )
        errors = self.fails(
            lines(task("E04-T01", executor="agent"), example), *full[1:], head=head
        )
        self.assertIn("E04-T01 has no `- Today:` line", errors)
        self.assertIn("E04-T01 has no `- [ ]` item below `- Acceptance:`", errors)
        # Only the fence that opened an example closes it
        nested = work.replace(
            "- Today: no page\n", "~~~markdown\n```text\n- Today: no page\n```\n~~~\n"
        )
        errors = self.fails(
            lines(task("E04-T01", executor="agent"), nested), *full[1:], head=head
        )
        self.assertIn("E04-T01 has no `- Today:` line", errors)
        self.assertNotIn("E04-T01 has no `- After:` line", errors)
        other = work.replace("- Verify:", "~~~text\n```\n~~~\n- Verify:")
        self.passes(
            lines(task("E04-T01", executor="agent"), other), *full[1:], head=head
        )
        # An older wave file, and a brief that is not `todo`, keep their lines
        self.passes(*bare, head=wave(version="4.4.0"))
        done = [
            task("E04-T01", state="done", executor="agent"),
            qa("E04-QA1", ["E04-T01"], state="done", verdict="accepted"),
            task("W02-DEMO", ["E04-T01"], state="done", executor="agent"),
        ]
        self.passes(*done, head=head)

    def test_a_legacy_file_without_executor_lines_passes(self):
        legacy = wave(executor=None, epic=None, version="2.0.0")
        self.passes(task("E04-T01"), task("E04-T02", ["E04-T01"]), head=legacy)
        self.assertIn(
            "has `Executor: tbd`",
            self.fails(task("E04-T01", executor="tbd"), head=legacy),
        )

    def test_hitl_fails_on_an_executor_that_the_graph_check_rejects(self):
        (self.waves / "W02-x.md").write_text(wave() + task("E04-T01", executor="humna"))
        (self.waves / "W03-y.md").write_text(
            wave(executor=None, epic=None, status="planned").replace("W02", "W03")
        )
        result = run_script("--hitl", str(self.waves))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        errors = " ".join(json.loads(result.stderr.splitlines()[-1])["errors"])
        self.assertIn("E04-T01 has `Executor: humna`", errors)
        self.assertIn("W03-y.md:1: the front matter has no `executor`", errors)
        self.assertIn("E04 has no `- Executor:` line", errors)

    def test_hitl_fails_on_an_active_wave_that_disagrees_with_its_tasks(self):
        (self.waves / "W02-x.md").write_text(
            wave(executor="human") + task("E04-T01", executor="agent")
        )
        result = run_script("--hitl", str(self.waves))
        self.assertEqual(result.returncode, 1)
        self.assertIn("the wave declares `human`", result.stderr)

    def test_hitl_needs_a_folder(self):
        result = run_script("--hitl", str(self.waves / "none.md"))
        self.assertEqual(result.returncode, 2)

    def test_only_the_active_wave_is_ready_for_agents(self):
        for name, status, ident in (
            ("W01-y.md", "done", "E03-T01"),
            ("W02-x.md", "active", "E04-T01"),
        ):
            state = "done" if status == "done" else "todo"
            (self.waves / name).write_text(
                wave(status=status).replace("W02", name[:3]).replace("E04", ident[:3])
                + task(ident, state=state, executor="agent")
            )
        (self.waves / "W03-z.md").write_text(
            wave(status="planned").replace("W02", "W03").replace("E04", "E05")
        )
        self.certify(self.legacy_ready())
        report = self.hitl()
        self.assertEqual(
            {name: each["agent_ready"] for name, each in report.items()},
            {"W01": False, "W02": True, "W03": False},
        )

    def test_the_graph_file_gives_the_status_the_issues_and_the_executors(self):
        (self.waves / "W01-y.md").write_text(
            brief(
                "E03-T09",
                {"id": "E03-T09", "blocked_by": [], "needs": [], "touches": ["a"]},
                "- Kind: feature · State: done",
            ).replace("→ #1", "→ #41")
        )
        human = task("E04-T02", touches=["b"], executor="human").replace("#1", "#58")
        answer = self.passes(
            task("E04-T01", ["E03-T09"], executor="agent").replace("#1", "#57"),
            human,
            head=wave(executor="human", epic="human"),
        )
        self.assertEqual(answer["status"], "active")
        self.assertEqual(answer["tbd"], [])
        self.assertEqual(
            answer["issues"], {"E04": 1, "E04-T01": 57, "E04-T02": 58, "E03-T09": 41}
        )
        # Neon N17: the issue of a blocker comes from the copy that is not carried
        (self.waves / "W00-a.md").write_text(
            wave(status="done").replace("W02", "W00").replace("E04", "E03")
            + task("E03-T09", state="carried→W01", executor="agent").replace(
                "#1", "#40"
            )
        )
        self.run_on(
            task("E04-T01", ["E03-T09"], executor="agent").replace("#1", "#57"),
            human,
            head=wave(executor="human", epic="human"),
        )
        graph = json.loads((self.waves / "W02-x.graph.json").read_text())
        self.assertEqual(graph["issues"]["E03-T09"], 41)
        self.assertEqual(
            [node.get("executor") for node in answer["nodes"]], ["agent", "human"]
        )

    def test_a_blocker_takes_its_state_from_the_copy_that_is_not_carried(self):
        (self.waves / "W00-a.md").write_text(task("E03-T01", state="done"))
        (self.waves / "W01-y.md").write_text(
            wave(status="done").replace("W02", "W01")
            + task("E03-T02", ["E03-T01"], state="carried→W03", executor="agent")
        )
        (self.waves / "W03-z.md").write_text(
            wave(status="done").replace("W02", "W03")
            + task("E03-T02", state="dropped", executor="agent")
        )
        errors = self.fails(
            task("E04-T01", blocked_by=["E03-T02"], executor="agent"), head=wave()
        )
        self.assertIn("is blocked by E03-T02, which is dropped", errors)

    def test_a_wave_review_can_commit_the_trimmed_demo_before_it_closes_the_wave(self):
        # Procedure B step 3: the wave is still `active`, and W03 has no copy yet
        self.passes(
            task("E04-T01", state="done", executor="agent"),
            task("E04-T02", touches=["b"], state="carried→W03", executor="agent"),
            task(
                "W02-DEMO",
                blocked_by=["E04-T01"],
                touches=["docs/demos/**"],
                executor="agent",
            ),
            head=wave(),
        )

    def test_a_fix_task_that_opens_again_keeps_the_work_that_followed_it(self):
        # Row T9: the QA agent opens a fix task again after its re-QA task ran
        fix = task("E04-T02", touches=["b"], executor="agent").replace(
            "\n\n```json", "\n- Fixes finding: #71\n\n```json"
        )
        self.passes(
            task("E04-T01", state="done", executor="agent"),
            fix,
            qa("E04-QA1", ["E04-T01"], state="done", verdict="rejected"),
            qa("E04-QA2", ["E04-T02"], state="done", verdict="accepted"),
            task("E04-T03", ["E04-T02"], touches=["c"], state="done", executor="agent"),
            head=wave(),
        )

    def test_a_blocker_that_is_carried_here_takes_its_state_from_its_copy(self):
        # Astra A6: the carried line of this file is history, W03 has the state
        (self.waves / "W03-y.md").write_text(
            wave(status="active").replace("W02", "W03")
            + task("E04-T01", executor="agent")
        )
        errors = self.fails(
            task("E04-T01", state="carried→W03", executor="agent"),
            task("E04-T02", ["E04-T01"], touches=["b"], state="done", executor="agent"),
            head=wave(status="done"),
        )
        self.assertIn("E04-T02 is `done` and its blocker E04-T01 is `todo`", errors)

    def test_the_demo_names_no_qa_task_of_another_wave_file(self):
        # Astra A9
        (self.waves / "W01-y.md").write_text(
            wave(status="done").replace("W02", "W01").replace("E04", "E03")
            + task("E03-T01", state="done", executor="agent")
            + qa("E03-QA1", ["E03-T01"], state="done", verdict="accepted")
        )
        errors = self.fails(
            task("E04-T01", executor="agent"),
            task(
                "W02-DEMO",
                blocked_by=["E04-T01", "E03-QA1"],
                touches=["docs/demos/**"],
                executor="agent",
            ),
            head=wave(),
        )
        self.assertIn("W02-DEMO names the QA tasks ['E03-QA1']", errors)

    def test_a_rejected_qa_task_can_wait_for_its_re_qa_task(self):
        # Neon N1: the wave review writes the verdict, then trims the demo and
        # runs the script, before a triage or the next wave adds the re-QA task
        self.passes(
            task("E04-T01", state="done", executor="agent"),
            qa("E04-QA1", ["E04-T01"], state="done", verdict="rejected"),
            head=wave(),
        )

    def test_the_demo_task_is_never_carried(self):
        # Neon N6
        errors = self.fails(
            task("E04-T01", executor="agent"),
            task(
                "W02-DEMO",
                blocked_by=["E04-T01"],
                touches=["docs/demos/**"],
                state="carried→W03",
                executor="agent",
            ),
            head=wave(),
        )
        self.assertIn("the demo task is never carried", errors)

    def test_a_wave_keeps_its_human_executor_when_its_human_task_is_carried(self):
        # Neon N8: the trim commit of a wave review
        self.passes(
            task("E04-T01", state="done", executor="agent"),
            task("E04-T02", touches=["b"], state="carried→W03", executor="human"),
            head=wave(executor="human", epic="human"),
        )

    def test_a_verdict_covers_only_the_tasks_that_were_finished(self):
        # Astra A4: a triage must not add a task to a QA task that has a verdict
        errors = self.fails(
            task("E04-T01", state="done", executor="agent"),
            task("E04-T02", touches=["b"], executor="agent"),
            qa("E04-QA1", ["E04-T01", "E04-T02"], state="done", verdict="accepted"),
            head=wave(),
        )
        self.assertIn(
            "E04-QA1 has a verdict and tests E04-T02, which is `todo`", errors
        )

    def table(
        self,
        *rows,
        header="| ID | Name | Goal | Status | File |",
        next_ids="Next IDs: E90, D001",
    ):
        lines = [next_ids, "", header, "|---|---|---|---|---|"]
        lines += [
            f"| {w} | x | {goal} | {s} | [{w}](waves/{w}-x.md) |" for w, goal, s in rows
        ]
        project = self.waves.parent / "01-project.md"
        project.write_text("\n".join(lines) + "\n")

    def hitl_errors(self):
        result = run_script("--hitl", str(self.waves))
        self.assertEqual(result.returncode, 1, result.stdout)
        return result.stderr

    def test_the_wave_table_is_read_in_any_language_and_with_an_escaped_pipe(self):
        # Astra A5 and A10: the plan prose is in the language of the PM
        (self.waves / "W02-x.md").write_text(wave() + task("E04-T01", executor="agent"))
        french = "| ID | Nom | But | Statut | Fichier |"
        self.table(("W02", "planned exports", "active"), header=french)
        self.assertTrue(self.hitl()["W02"]["active"])
        self.table(("W02", "Read A \\| B", "active"))
        self.assertTrue(self.hitl()["W02"]["active"])
        self.table(("W02", "x", "done"), header=french)
        self.assertIn("gives W02 the status `done`", self.hitl_errors())
        # a second table with wave IDs and no status, and an ID that is a link
        project = self.waves.parent / "01-project.md"
        lines = [
            "Next IDs: E90, D001",
            "",
            "| Old | New |",
            "|---|---|",
            "| W01 | W02 |",
            "",
            "| ID | But | Statut |",
            "|---|---|---|",
            "| [W02](waves/W02-x.md) | x | active |",
        ]
        project.write_text("\n".join(lines) + "\n")
        self.assertTrue(self.hitl()["W02"]["active"])

    def test_a_wave_table_without_a_status_for_each_wave_fails(self):
        # Astra A5: a table that the script cannot read is an error
        (self.waves / "W02-x.md").write_text(wave() + task("E04-T01", executor="agent"))
        self.table(("W02", "x", "actif"))
        self.assertIn("no table gives each wave one status", self.hitl_errors())
        # Astra A5: a goal that starts with a status word is not a status
        self.table(("W02", "active users", "actif"))
        self.assertIn("no table gives each wave one status", self.hitl_errors())
        self.table()
        self.assertIn("no table gives each wave one status", self.hitl_errors())

    def test_a_finished_demo_names_no_qa_task(self):
        # Astra A9
        errors = self.fails(
            task("E04-T01", state="done", executor="agent"),
            qa("E04-QA1", ["E04-T01"], state="done", verdict="accepted"),
            task(
                "W02-DEMO",
                blocked_by=["E04-T01", "E04-QA1"],
                touches=["docs/demos/**"],
                state="done",
                executor="agent",
            ),
            head=wave(status="done"),
        )
        self.assertIn("W02-DEMO names the QA tasks ['E04-QA1']", errors)

    def test_the_wave_table_gives_its_status_in_the_status_column(self):
        # Astra A5: a goal that starts with a status word is not the status
        (self.waves / "W02-x.md").write_text(wave() + task("E04-T01", executor="agent"))
        self.table(("W02", "planned exports for the user", "active"))
        self.assertTrue(self.hitl()["W02"]["active"])

    def test_old_outline_and_epic_plans_are_drafts_without_losing_work(self):
        for case in ("brief-in-planned-wave", "two-planned-waves"):
            folder = FIXTURES / "counterexamples" / case / "plan" / "waves"
            result = run_script("--hitl", str(folder))
            self.assertEqual(result.returncode, 0, result.stderr)
            active, *rest = json.loads(result.stdout)["waves"]
            self.assertEqual(active["status"], "ready")
            self.assertTrue(active["active"])
            for item in rest:
                self.assertEqual(item["status"], "draft")
                self.assertFalse(item["agent_ready"])

    def test_the_waves_folder_refuses_a_wrong_status_and_a_second_id(self):
        # Neon N4
        def run():
            result = run_script("--hitl", str(self.waves))
            self.assertEqual(result.returncode, 1, result.stdout)
            return result.stderr

        (self.waves / "W02-x.md").write_text(wave() + task("E04-T01", executor="agent"))
        (self.waves / "W03-y.md").write_text(
            wave(status="banana").replace("E04", "E05")
        )
        errors = run()
        self.assertIn("`status` is 'banana'", errors)
        self.assertIn("`id: W02` is also the ID of another wave file", errors)

    def prepared(self, active=False, human=False):
        owner = "human" if human else "agent"
        header = wave(owner, owner, "ready", "4.7.0")
        if active:
            header = header.replace("status: ready", "status: ready\nactive: true")
        work = "- Today: x\n- After: y\n- Acceptance:\n  - [ ] y\n- Verify: check"

        def fill(body, lines):
            return body.replace("\n\n```json", f"\n{lines}\n```json")

        return (
            header
            + fill(task("E04-T01", executor=owner), work)
            + fill(
                qa("E04-QA1", ["E04-T01"]),
                "- Procedure: test\n- QA scenarios:\n  - [ ] y",
            )
            + fill(
                task("W02-DEMO", ["E04-T01"], ["demo"], executor="agent"),
                "- Procedure: demo\n" + work,
            )
        )

    def certify(self, body):
        path = self.waves / "W02-x.md"
        path.write_text(body)
        run_script("--revalidate", str(path), check=True)
        return json.loads(path.with_suffix(".graph.json").read_text())

    def legacy_ready(self):
        return (
            self.closing_wave()
            .replace("4.8.0", "4.2.0")
            .replace("status: ready\nactive: true", "status: active")
        )

    def test_revalidate_binds_current_checks_to_the_exact_wave(self):
        path = self.waves / "W02-x.md"
        graph = path.with_suffix(".graph.json")
        source = self.closing_wave().replace("4.8.0", "4.7.0")
        path.write_text(source)
        run_script(str(path), check=True)
        listed = json.dumps([{"number": 1, **OPEN}])

        def launch(expected):
            self.assertEqual(self.hitl()["W02"]["agent_ready"], bool(expected))
            for mode, target in (("--ready", graph), ("--next", self.waves)):
                result = run_script(mode, str(target), input=listed, check=True)
                self.assertEqual(json.loads(result.stdout)["ready"], expected)

        launch([])
        preview = run_script("--dry-run", "--revalidate", str(path), check=True)
        self.assertEqual(len(json.loads(preview.stdout)["changes"]), 2)
        self.assertEqual(path.read_text(), source)
        run_script("--revalidate", str(path), check=True)
        launch(["E04-T02"])
        row = self.hitl()["W02"]
        self.assertEqual(row["created_with"], "4.7.0")
        self.assertIsNone(row["planned_with"])
        self.assertEqual(row["validated_with"], CURRENT)
        self.assertNotIn(
            "changes",
            json.loads(run_script("--revalidate", str(path), check=True).stdout),
        )
        path.write_text(path.read_text().replace("Today: x", "Today: changed"))
        run_script(str(path), check=True)
        launch([])
        run_script("--prepare", str(path), check=True)
        self.assertEqual(self.hitl()["W02"]["planned_with"], CURRENT)
        self.assertNotIn(
            "changes",
            json.loads(run_script("--revalidate", str(path), check=True).stdout),
        )
        launch(["E04-T02"])
        path.write_text(path.read_text().replace("- Full check:", "- Removed:"))
        before = path.read_bytes(), graph.read_bytes()
        for flags in ((), ("--revalidate",), ("--hitl",), ("--ready",), ("--next",)):
            target = {"--ready": graph, "--next": self.waves, "--hitl": self.waves}.get(
                flags[0] if flags else "", path
            )
            result = run_script(*flags, str(target), input=listed)
            self.assertEqual((result.returncode, result.stdout), (1, ""))
            self.assertIn("Full check", result.stderr)
            self.assertEqual((path.read_bytes(), graph.read_bytes()), before)

    def test_legacy_active_stays_held_until_current_validation(self):
        path = self.waves / "W02-x.md"
        graph = path.with_suffix(".graph.json")
        listed = [{"number": 1, **OPEN}]

        def launches(expected):
            self.assertEqual(self.hitl()["W02"]["agent_ready"], bool(expected))
            self.assertEqual(self.next(*listed)[0]["ready"], expected)
            reply = run_script(
                "--ready", str(graph), input=json.dumps(listed), check=True
            )
            self.assertEqual(json.loads(reply.stdout)["ready"], expected)

        body = self.legacy_ready()
        self.passes(
            head=body.replace("Full check", "old").replace("Final epic QA", "old")
        )
        launches([])
        result = run_script("--revalidate", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Full check", result.stderr)
        self.assertIn("Final epic QA", result.stderr)
        self.certify(body)
        launches(["E04-T02"])
        self.assertIn("status: active", path.read_text())
        path.write_text(path.read_text().replace("Today: x", "Today: edit"))
        run_script(str(path), check=True)
        launches([])

    def test_ready_rechecks_queue_and_isolates_future_versions(self):
        self.certify(self.closing_wave())
        graph = self.waves / "W02-x.graph.json"
        upcoming = self.waves / "W03-x.md"
        upcoming.write_text(
            wave(status="draft", version="99.0.0")
            .replace("W02", "W03")
            .replace("E04", "E05")
        )
        selected = ("W02", "now", "ready (active)")
        future = ("W03", "later", "draft")
        self.table(selected, future)
        before = upcoming.read_bytes()
        rows = self.hitl()
        self.assertTrue(rows["W02"]["agent_ready"])
        self.assertEqual(rows["W03"]["validation"], "incompatible")
        run_script("--revalidate", str(self.waves / "W02-x.md"), check=True)
        self.assertEqual(upcoming.read_bytes(), before)
        self.table(future, selected)
        result = run_script(
            "--ready", str(graph), input=json.dumps([{"number": 1, **OPEN}])
        )
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertIn("row order", result.stderr)

    def test_revalidate_two_ready_waves_after_issue_sync(self):
        paths = []
        for name, epic in (("W02", "E04"), ("W03", "E05")):
            path = self.waves / f"{name}-x.md"
            path.write_text(
                self.closing_wave()
                .replace("W02", name)
                .replace("E04", epic)
                .replace("active: true\n", "")
            )
            run_script("--prepare", str(path), check=True)
            paths.append(path)
        for path in paths:
            path.write_text(path.read_text().replace("→ #23", "→ #24"))
        for path in paths:
            run_script("--revalidate", str(path), check=True)
        self.assertTrue(
            all(row["validation"] == "current" for row in self.hitl().values())
        )

    def test_published_schema_accepts_current_and_unknown_history(self):
        self.certify(self.closing_wave())
        legacy = self.waves / "W03-x.md"
        legacy.write_text(
            wave(status="draft", version=None)
            .replace("W02", "W03")
            .replace("E04", "E05")
            + task("E05-T01", executor="agent")
        )
        run_script(str(legacy), check=True)
        self.assertIsNone(self.hitl()["W03"]["created_with"])
        schema = SCRIPT.parents[1] / "references/graph.schema.json"
        subprocess.run(
            [
                "uvx",
                "check-jsonschema@0.40.0",
                "--schemafile",
                str(schema),
                *map(str, self.waves.glob("*.graph.json")),
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
        )

    def test_current_selection_leaves_other_generations_untouched(self):
        old_files = {}
        for version in (1, 2):
            name = f"W0{version + 2}"
            epic = f"E0{version + 5}"
            path = self.waves / f"{name}-x.md"
            path.write_text(self.prepared().replace("W02", name).replace("E04", epic))
            run_script(str(path), check=True)
            graph = path.with_suffix(".graph.json")
            data = json.loads(graph.read_text())
            for key in ("created_with", "planned_with", "validated_with", "validation"):
                del data[key]
            if version == 1:
                for key in (
                    "schema_version",
                    "epics",
                    "epic_count",
                    "executor",
                    "wave",
                ):
                    del data[key]
                del data["issues"][epic]
                for node in data["nodes"]:
                    node.pop("verify", None)
            else:
                data["schema_version"] = 2
            graph.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
            old_files.update({p: p.read_bytes() for p in (path, graph)})
        self.certify(self.closing_wave())
        summary = json.loads(run_script("--hitl", str(self.waves), check=True).stdout)
        self.assertEqual(summary["upcoming_epic_count"], 3)
        self.assertTrue(summary["waves"][0]["agent_ready"])
        self.assertEqual(
            [w["schema_version"] for w in summary["waves"]], [CURRENT, 1, 2]
        )
        self.assertEqual(
            [w["validation"] for w in summary["waves"]],
            ["current", "revalidate", "revalidate"],
        )
        self.assertTrue(all(p.read_bytes() == old for p, old in old_files.items()))

    def test_a_new_release_rechecks_previous_receipts_and_preserves_history(self):
        root = self.waves.parent / "authoring/andy"
        pkg = root / "rolling-wave-planning"
        for src in (
            SCRIPT,
            SCRIPT.parents[1] / "SKILL.md",
            SCRIPT.parents[1] / "references/graph.schema.json",
            SCRIPT.parents[1] / "references/project-graph.schema.json",
            SCRIPT.parents[1] / "references/graph-v5.schema.json",
            SCRIPT.parents[2] / "brigade-mode/SKILL.md",
        ):
            target = root / src.relative_to(SCRIPT.parents[2])
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, target)

        def cli(*args, code=0):
            result = subprocess.run(
                [sys.executable, str(pkg / "scripts/plan_graph.py"), *args],
                check=False,
                capture_output=True,
                text=True,
                timeout=SUBPROCESS_TIMEOUT,
            )
            self.assertEqual(result.returncode, code, result.stderr)
            return json.loads(result.stdout or result.stderr.splitlines()[-1])

        path = self.waves / "W02-x.md"
        path.write_text(self.closing_wave().replace("skill_version", "created_with"))
        cli("--prepare", str(path))
        entry = pkg / "SKILL.md"
        major, minor, _ = CURRENT.split(".")
        future = f"{major}.{int(minor) + 1}.0"
        entry.write_text(entry.read_text().replace(CURRENT, future))
        self.assertFalse(cli("--release", code=1)["ok"])
        archive = pkg / "references/graph-v5.schema.json"
        before = archive.read_bytes()
        changes = cli("--sync-version", "--dry-run")["changes"]
        self.assertEqual(
            sorted(Path(path).name for _, path in changes),
            ["SKILL.md", "graph.schema.json", "project-graph.schema.json"],
        )
        self.assertEqual(archive.read_bytes(), before)
        cli("--sync-version")
        self.assertNotIn("changes", cli("--sync-version"))
        self.assertEqual(archive.read_bytes(), before)
        self.assertEqual(cli("--release")["version"], future)
        self.assertFalse(cli("--hitl", str(self.waves))["waves"][0]["agent_ready"])
        bid = path.read_bytes()
        self.assertFalse(
            cli("--revalidate", str(path), "--brigade-version", CURRENT, code=1)["ok"]
        )
        self.assertEqual(path.read_bytes(), bid)
        cli("--revalidate", str(path), "--brigade-version", future)
        row = cli("--hitl", str(self.waves))["waves"][0]
        self.assertTrue(row["agent_ready"])
        self.assertEqual(
            (row["created_with"], row["planned_with"], row["validated_with"]),
            ("4.8.0", CURRENT, future),
        )
        self.assertEqual(run_script("--revalidate", str(path)).returncode, 1)
        self.assertEqual(self.hitl()["W02"]["schema_version"], future)
        graph = path.with_suffix(".graph.json")
        prior = graph.read_bytes()
        path.write_bytes(bid)
        held = self.hitl()["W02"]
        self.assertEqual(
            (held["validation"], held["schema_version"]), ("incompatible", future)
        )
        self.assertFalse(held["agent_ready"])
        self.assertEqual(run_script(str(path)).returncode, 1)
        self.assertEqual(graph.read_bytes(), prior)

    def test_forecast_counts_distinct_epics_and_identifies_partial_plans(self):
        for name, status, heading in (
            ("W01", "implemented", "E01: shipped"),
            ("W02", "implemented", "E02: started"),
            ("W03", "draft", "E02 (continued from W02) → #23"),
            ("W04", "draft", "E04: new"),
            ("W05", "draft", ""),
            ("W06", "dropped", "E06: cancelled"),
            ("W801B", "draft", "E07: parked"),
        ):
            body = wave(status=status).replace("W02", name).split("###")[0]
            if heading:
                body += f"### {heading}\n- Executor: agent\n"
            else:
                body += "```markdown\n### E89: Example\n#### E89-T01: Example\n```\n"
            (self.waves / f"{name}-x.md").write_text(body)
        result = run_script("--hitl", str(self.waves), check=True)
        plan = json.loads(result.stdout)
        self.assertEqual(plan["epic_count"], 3)
        self.assertEqual(plan["upcoming_epic_count"], 2)
        self.assertEqual(plan["draft_waves"], ["W03", "W04", "W05"])
        counts = {row["wave"]: row["epic_count"] for row in plan["waves"]}
        self.assertEqual((counts["W03"], counts["W05"], counts["W801B"]), (1, 0, 1))
        self.assertEqual(plan["waves"][2]["epics"], {"E02": "agent"})

    def closing_wave(self):
        body = self.prepared(active=True).replace("4.7.0", "4.8.0")
        body = body.replace(
            "### E04: epic → #1", "### E04: Login → #23\n- Full check: suite"
        )
        body = body.replace(
            "- Procedure: test", "- Final epic QA: combined\n- Procedure: test"
        )
        earlier = body[body.index("#### E04-T01") : body.index("#### E04-QA1")].replace(
            "T01", "T02"
        )
        earlier = earlier.replace("src/a.ts", "src/b.ts")
        body = body.replace(
            '"blocked_by": []', '"blocked_by": [{"id":"E04-T02","why":"first"}]'
        )
        body = body.replace("#### E04-QA1", earlier + "#### E04-QA1")
        body = body.replace('["E04-T01"]', '["E04-T01", "E04-T02"]')
        body = body.replace(
            '"why": "contract"}]', '"why": "contract"}, {"id":"E04-T02","why":"show"}]'
        )
        return body

    def test_final_qa_cannot_publish_before_the_closing_task(self):
        body = self.closing_wave()
        partial = body.replace('["E04-T01", "E04-T02"]', '["E04-T02"]')
        for blocker in ("E04-T02", "E04-QA1"):
            with self.subTest(blocker=blocker):
                invalid = partial.replace(
                    '"id":"E04-T02","why":"first"', f'"id":"{blocker}","why":"first"'
                )
                error = self.fails(head=invalid)
                self.assertIn("E04-QA1", error)
                self.assertIn("E04-T01", error)
                self.assertIn("E04-QA1", self.hitl_errors())

    def test_intermediate_qa_can_gate_work_without_becoming_the_final_qa(self):
        body = self.closing_wave().replace(
            '"id":"E04-T02","why":"first"', '"id":"E04-QA2","why":"first"'
        )
        middle = qa("E04-QA2", ["E04-T02"]).replace(
            "\n\n```json", "\n- Procedure: test\n- QA scenarios:\n  - [ ] y\n```json"
        )
        body = body.replace("#### E04-QA1", middle + "#### E04-QA1")
        for name, number in ISSUES.items():
            body = body.replace(f"{name}: title → #1", f"{name}: title → #{number}")
        graph = self.certify(body)
        self.assertEqual(graph["gates"], {"E04-QA2": ["E04-T01"]})
        self.assertEqual(graph["epics"]["E04"]["qa"], ["E04-QA2", "E04-QA1"])
        self.assertEqual(graph["epics"]["E04"]["final_qa"], ["E04-QA1"])
        # The intermediate verdict releases the closing task. The final QA
        # issue stays blocked for publication until the closing task lands.
        first = issue("E04-T02", closed=True)
        final = issue("E04-QA1")
        demo = issue("W02-DEMO")
        for passed, landed, ready in (
            (False, False, ["E04-QA2"]),
            (True, False, ["E04-T01"]),
            (True, True, ["E04-QA1", "W02-DEMO"]),
        ):
            verdict = issue(
                "E04-QA2", closed=passed, labels=["qa:accepted"] if passed else []
            )
            closing = issue("E04-T01", closed=landed)
            self.assertEqual(
                self.next(first, verdict, closing, final, demo)[0]["ready"], ready
            )

    def test_epic_index_follows_dependencies_and_identifies_only_explicit_final_qa(
        self,
    ):
        body = self.closing_wave()
        graph = self.passes(head=body)
        self.assertEqual(
            (graph["schema_version"], graph["wave"], graph["epic_count"]),
            (CURRENT, "W02", 1),
        )
        self.assertEqual(graph["issues"]["E04"], 23)
        self.assertEqual(
            graph["epics"],
            {
                "E04": {
                    "title": "Login",
                    "executor": "agent",
                    "full_check": "suite",
                    "tasks": ["E04-T02", "E04-T01"],
                    "qa": ["E04-QA1"],
                    "final_qa": ["E04-QA1"],
                }
            },
        )
        self.assertEqual(graph["nodes"][0]["verify"], "check")
        self.assertIn(
            "Verify", self.fails(head=body.replace("Verify: check", "Verify:"))
        )
        self.assertIn(
            "Final epic QA", self.fails(head=body.replace("Final epic QA", "Notes"))
        )
        self.assertIn(
            "Full check", self.fails(head=body.replace("Full check", "Notes"))
        )

    def test_readers_accept_matching_unversioned_graphs_until_regeneration(self):
        graph = self.passes(head=self.prepared(active=True))
        path = self.waves / "W02-x.graph.json"
        for key in (
            "schema_version",
            "wave",
            "epic_count",
            "epics",
            "executor",
            "validation",
            "created_with",
            "planned_with",
            "validated_with",
        ):
            del graph[key]
        del graph["issues"]["E04"]
        for node in graph["nodes"]:
            node.pop("verify", None)
        old = json.dumps(graph, indent=2, ensure_ascii=False) + "\n"
        path.write_text(old)
        self.assertFalse(self.hitl()["W02"]["agent_ready"])
        self.assertEqual(self.next({"number": 1, **OPEN})[0]["ready"], [])
        self.assertEqual(run_script("--ready", str(path), input="[]").returncode, 0)
        wave_file = str(self.waves / "W02-x.md")
        self.assertEqual(run_script("--check", wave_file).returncode, 1)
        self.assertEqual(path.read_text(), old)
        path.write_text(old.replace('"todo"', '"done"', 1))
        self.assertIn("does not match", self.hitl_errors())
        result = run_script(wave_file, check=True)
        self.assertEqual(json.loads(result.stdout)["epic_count"], 1)
        self.assertEqual(json.loads(path.read_text())["schema_version"], CURRENT)

    def test_ambiguous_graphs_cannot_replace_or_authorize_work(self):
        graph = self.passes(head=self.prepared(active=True))
        path = self.waves / "W02-x.graph.json"
        original = path.read_text()
        for key, value in (("schema_version", 3), ("epic_count", 9)):
            path.write_text(json.dumps({**graph, key: value}))
            result = run_script("--ready", str(path), input="[]")
            self.assertEqual((result.returncode, result.stdout), (1, ""))
            self.assertIn(key, json.loads(result.stderr.splitlines()[-1])["errors"][0])
        path.write_text(original)
        duplicate = task("E04-T01").replace('"needs":', '"needs": [], "needs":')
        self.assertIn("duplicate key", self.fails(duplicate))
        self.assertIn(
            "duplicate dependencies",
            self.fails(task("E04-T01"), qa("E04-QA1", ["E04-T01"] * 2)),
        )
        self.assertEqual(path.read_text(), original)

    def test_multiple_ready_waves_only_execute_the_active_one(self):
        first = (
            self.prepared(active=True)
            .replace("- Executor: agent", "- Executor: agent\n- Full check: suite")
            .replace(
                "- Procedure: test", "- Final epic QA: combined\n- Procedure: test"
            )
        )
        later = self.prepared().replace("W02", "W04").replace("E04", "E06")
        for name, content in (("W02-x.md", first), ("W04-z.md", later)):
            result = self.run_on(name=name, head=content)
            self.assertEqual(result.returncode, 0, result.stderr)
        (self.waves / "W03-y.md").write_text(
            wave(status="draft").replace("W02", "W03").replace("E04", "E05")
        )
        self.table(
            ("W02", "x", "ready (active)"), ("W03", "y", "draft"), ("W04", "z", "ready")
        )
        self.certify(first)
        report = self.hitl()
        self.assertTrue(report["W02"]["agent_ready"])
        self.assertFalse(report["W04"]["agent_ready"])
        answer, _ = self.next({"number": 1, **OPEN})
        self.assertEqual((answer["active"], answer["ready"]), ("W02", ["E04-T01"]))
        graph = self.waves / "W04-z.graph.json"
        result = run_script(
            "--ready", str(graph), input=json.dumps([{"number": 1, **OPEN}])
        )
        self.assertEqual(json.loads(result.stdout)["ready"], [])
        self.table(("W02", "x", "ready"), ("W03", "y", "draft"), ("W04", "z", "ready"))
        self.assertIn("active flag", self.hitl_errors())
        (self.waves / "W02-x.md").write_text(
            first.replace("active: true", "active: false")
        )
        self.assertIn("does not match", self.hitl_errors())
        stale = run_script("--ready", str(self.waves / "W02-x.graph.json"), input="[]")
        self.assertIn("does not match", stale.stderr)

    def test_new_files_require_current_status_names(self):
        for status in ("proposed", "planned", "active", "done"):
            (self.waves / "W02-x.md").write_text(wave(status=status, version="4.7.0"))
            self.assertIn(
                "write draft, ready, implemented or dropped", self.hitl_errors()
            )

    def test_readiness_requires_work_qa_demo_and_a_valid_graph(self):
        body = self.prepared()
        self.assertIn("demo brief", self.fails(head=body.split("#### W02")[0]))
        self.assertIn("final QA", self.fails(head=body.split("#### E04-QA1")[0]))
        self.assertIn(
            "does not wait",
            self.fails(
                head=body.replace('[{"id": "E04-T01", "why": "contract"}]', "[]")
            ),
        )
        self.assertIn(
            "no `- Verify:`", self.fails(head=body.replace("- Verify:", "- Removed:"))
        )
        self.passes(head=self.prepared(active=True, human=True))
        self.assertFalse(self.hitl()["W02"]["agent_ready"])
        self.passes(head=self.prepared(human=True))
        graph = self.waves / "W02-x.graph.json"
        result = run_script(
            "--ready", str(graph), input=json.dumps([{"number": 1, **OPEN}])
        )
        self.assertEqual(json.loads(result.stdout)["ready"], [])

    def test_ready_continuation_can_reuse_qa_for_a_finding_fix(self):
        previous = self.waves / "W01-x.md"
        previous.write_text(
            wave(status="implemented").replace("W02", "W01")
            + task("E04-T02", state="done", executor="agent")
            + qa("E04-QA1", ["E04-T02"], state="done", verdict="accepted-with-findings")
            + task("E04-T01", state="carried→W02", executor="agent")
        )
        body = self.prepared(active=True)
        body = (
            body.split("#### E04-QA1")[0]
            + "#### W02-DEMO"
            + body.split("#### W02-DEMO")[1]
        )
        body = body.replace("### E04: epic", "### E04 (continued from W01)")
        self.assertIn("final QA", self.fails(head=body))
        graph = self.certify(
            body.replace(
                "- Executor: agent", "- Executor: agent\n- Full check: suite"
            ).replace("- Kind: feature", "- Fixes finding: #71\n- Kind: fix")
        )
        self.assertEqual(graph["epics"]["E04"]["continued_from"], "W01")
        self.assertEqual(graph["epics"]["E04"]["final_qa"], [])
        self.assertTrue(self.hitl()["W02"]["agent_ready"])
        self.assertEqual(self.next({"number": 1, **OPEN})[0]["active"], "W02")

    def test_status_notes_accept_markdown_around_the_whole_cell(self):
        self.certify(self.closing_wave())
        (self.waves / "W801-x.md").write_text(
            wave(status="draft").replace("W02", "W801")
        )
        for cell in ("`ready (active)`", "**ready (active)**", "`ready` (active)"):
            self.table(("W02", "work", cell), ("W801", "later", "`draft (parked)`"))
            self.assertTrue(self.hitl()["W02"]["agent_ready"])

    def test_hitl_reports_other_errors_alongside_a_missing_graph(self):
        (self.waves / "W01-x.md").write_text(
            wave(status="invalid").replace("W02", "W01")
        )
        (self.waves / "W02-x.md").write_text(self.prepared(active=True))
        (self.waves / "W03-x.md").write_text(wave().replace("W02", "W03"))
        errors = self.hitl_errors()
        for problem in ("invalid", "does not match", "all `active`"):
            self.assertIn(problem, errors)

    def test_a_carry_cannot_disappear_into_parking(self):
        (self.waves / "W801-x.md").write_text(
            wave(status="draft").replace("W02", "W801")
            + task("E04-T01", executor="agent")
        )
        result = self.run_on(
            task("E04-T01", executor="agent", state="carried→W801"),
            head=wave(status="implemented"),
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("W801", result.stderr)
        self.assertIn("W801", self.hitl_errors())
        self.assertIn("W801", self.next(code=1)[0]["errors"][0])

    def test_hitl_rejects_an_unfinished_demo_in_an_implemented_wave(self):
        (self.waves / "W02-x.md").write_text(
            wave(status="implemented")
            + task("W02-DEMO", state="dropped", executor="agent")
        )
        self.assertIn("finish the demo", self.hitl_errors())

    def test_drafts_keep_partial_work_and_parked_waves_never_run(self):
        path = self.waves / "W02-x.md"
        path.write_text(wave(status="draft") + task("E04-T01", executor="agent"))
        answer, due = self.next()
        self.assertFalse(answer["complete"])
        self.assertIn("plan", due)
        path.write_text(
            wave(status="implemented") + task("E04-T01", state="done", executor="agent")
        )
        parked = self.waves / "W801-y.md"
        parked.write_text(wave(status="draft").replace("W02", "W801"))
        self.assertTrue(self.next()[0]["complete"])
        parked.write_text(wave(status="active").replace("W02", "W801"))
        self.assertIn("parked", self.hitl_errors())
        parked.write_text(wave(status="draft\nactive: true").replace("W02", "W801"))
        self.assertIn("only with", self.hitl_errors())
        self.assertIn(
            "is `todo`",
            self.fails(
                task("E04-T01", executor="agent"), head=wave(status="implemented")
            ),
        )

    def counterexample(self, case, target, *flags):
        """Run the script on a fixture that holds the end state of one
        counterexample of the TLA+ models, and give its errors."""
        result = run_script(
            *flags,
            str(FIXTURES / "counterexamples" / case / "plan" / target),
        )
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stdout, "")
        return " ".join(json.loads(result.stderr.splitlines()[-1])["errors"])

    def test_each_counterexample_of_the_models_fails_on_its_wave_files(self):
        # (fixture, wave file, the rule of the model that breaks, the error)
        cases = [
            (
                "done-wave-with-todo-task",
                "W01-x.md",
                "Lifecycle without RCarry: NoTodoInClosedWave",
                "E01-T02 is `todo` in a wave that is `done`",
            ),
            (
                "carried-task-without-copy",
                "W01-x.md",
                "Lifecycle without RCarryCopy: NoLostTask",
                "no wave file with `id: W02` has a brief for it",
            ),
            (
                "carried-task-without-wave",
                "W01-x.md",
                "Lifecycle without RLastWave: NoLostTask",
                "no wave file with `id: W02` has a brief for it",
            ),
            (
                "task-waits-for-rejected-qa",
                "W01-x.md",
                "Wave without RKeepOpen: StartsAfterVerdict",
                "E02-T01 waits for E01-QA1, which is `rejected`",
            ),
            (
                "demo-misses-a-task",
                "W01-x.md",
                "Wave without RDemoAll: DemoShowsMergedWork",
                "W01-DEMO does not wait for ['E01-T02']",
            ),
            (
                "demo-waits-for-qa",
                "W01-x.md",
                "Wave.noqa: ReviewNeedsNoQa",
                "W01-DEMO names the QA tasks ['E01-QA1']",
            ),
            (
                "done-task-with-todo-blocker",
                "W01-x.md",
                "Wave without RBlockedBy: StartsAfterBlockers",
                "E01-T02 is `done` and its blocker E01-T01 is `todo`",
            ),
            (
                "id-in-two-wave-files",
                "W02-x.md",
                "Sync without RLookup: OneIssue",
                "E01-T01 is also a brief of ['W01-x.md']",
            ),
            (
                "done-qa-without-verdict",
                "W01-x.md",
                "Wave without RClosureVerdict: EpicClosesClean",
                "E01-QA1 is `done` with the verdict '—'",
            ),
        ]
        for case, target, rule, error in cases:
            with self.subTest(case=case, rule=rule):
                self.assertIn(error, self.counterexample(case, f"waves/{target}"))

    def test_each_counterexample_of_the_models_fails_on_its_waves_folder(self):
        cases = [
            (
                "two-active-waves",
                "Lifecycle: OneActive",
                "the waves ['W01', 'W02'] are all `active`",
            ),
            (
                "active-wave-out-of-order",
                "Lifecycle without ROrder: TableOrder",
                "W03 is `active` after ['W02'], which are not closed",
            ),
            (
                "table-disagrees-with-wave-file",
                "the wave table and the front matter give one status",
                "the wave table gives W01 the status `active`",
            ),
        ]
        for case, rule, error in cases:
            with self.subTest(case=case, rule=rule):
                self.assertIn(error, self.counterexample(case, "waves", "--hitl"))
        fixtures = {path.name for path in (FIXTURES / "counterexamples").iterdir()}
        self.assertEqual(len(fixtures), 14)

    def ready(self, issues, status="active"):
        """The answer of --ready for the wave of fixtures/ready and one issue
        list, by ID. The graph file comes from the wave file of the fixture."""
        plan = self.waves / "plan"
        if not plan.exists():
            shutil.copytree(FIXTURES / "ready" / "plan", plan)
        wave_file = plan / "waves" / "W02-x.md"
        wave_file.write_text(
            wave_file.read_text().replace("status: active", f"status: {status}")
        )
        if status == "active":
            written = run_script("--revalidate", str(wave_file))
            self.assertEqual(written.returncode, 0, written.stderr)
        before = sorted(plan.rglob("*"))
        result = run_script(
            "--ready",
            str(wave_file.with_suffix(".graph.json")),
            input=(FIXTURES / "ready" / f"{issues}.json").read_text(),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(plan.rglob("*")), before)
        answer = json.loads(result.stdout)
        self.assertEqual(
            answer["ready"],
            [each["id"] for each in answer["ids"] if each["status"] == "ready"],
        )
        return {each["id"]: each for each in answer["ids"]}

    def test_ready_follows_the_blockers_and_names_each_one(self):
        ids = self.ready("start")
        self.assertEqual(
            {name: each["status"] for name, each in ids.items()},
            {
                "E04-T01": "ready",
                "E04-T02": "blocked",
                "E04-T03": "closed",
                "E04-QA1": "blocked",
                "E05-T01": "blocked",
                "E04-QA2": "blocked",
                "E05-QA1": "blocked",
                "W02-DEMO": "blocked",
            },
        )
        self.assertEqual(ids["E04-T01"]["issue"], 57)
        self.assertEqual(ids["E04-T03"]["executor"], "human")
        self.assertEqual(ids["E04-T02"]["reason"], "waits for E04-T01 (#57)")
        self.assertEqual(
            ids["E04-QA1"]["reason"],
            "waits for E04-T01 (#57); waits for E04-T02 (#58)",
        )

    def test_ready_holds_the_agent_tasks_while_a_human_task_is_open(self):
        # Wave without RNoHumanTriage: StartsInReadyWave
        ids = self.ready("human-task-open")
        self.assertEqual(ids["E04-T03"]["status"], "ready")
        self.assertEqual(ids["E04-T01"]["status"], "blocked")
        self.assertEqual(
            ids["E04-T01"]["reason"], "the wave waits for the human task E04-T03 (#59)"
        )

    def test_ready_shows_a_task_that_an_executor_has(self):
        # Wave without RClaim: OneExecutor
        ids = self.ready("taken")
        self.assertEqual(
            (ids["E04-T01"]["status"], ids["E04-T01"]["reason"]),
            ("taken", "assigned to octocat"),
        )
        self.assertEqual(
            (ids["E04-T02"]["status"], ids["E04-T02"]["reason"]),
            ("taken", "label `1-wip-by-agent`"),
        )

    def test_ready_shows_a_stop_label_as_an_impediment(self):
        # Wave without RClearStop: Ends
        ids = self.ready("stop-labels")
        self.assertEqual(ids["E04-T01"]["status"], "impediment")
        self.assertEqual(
            ids["E04-T01"]["reason"], "the issue has the label `0-impediment`"
        )
        self.assertEqual(
            ids["E05-T01"]["reason"], "the issue has the label `needs-replan`"
        )
        self.assertEqual(ids["E04-T02"]["reason"], "waits for E04-T01 (#57)")

    def test_ready_opens_a_qa_gate_only_on_a_passing_verdict_label(self):
        # Wave without RKeepOpen: StartsAfterVerdict
        rejected = self.ready("qa-rejected-and-closed")
        self.assertEqual(rejected["E05-T01"]["status"], "blocked")
        self.assertEqual(
            rejected["E05-T01"]["reason"],
            "E04-QA1 (#60) is closed without one passing verdict label",
        )
        self.assertEqual(self.ready("qa-accepted")["E05-T01"]["status"], "ready")

    def test_ready_never_offers_a_task_that_the_wave_review_carried(self):
        # Astra A2: the trim commit of Procedure B has a carried line in the
        # active wave, and the demo task no longer waits for that task
        plan = self.waves / "plan"
        shutil.copytree(FIXTURES / "ready" / "plan", plan)
        wave_file = plan / "waves" / "W02-x.md"
        head, _, rest = wave_file.read_text().partition("#### E04-T02:")
        rest = rest.replace("State: todo", "State: carried→W03", 1)
        text = f"{head}#### E04-T02:{rest}"
        trimmed = text.replace(
            '{"id": "E04-T01", "why": "contract"}, {"id": "E04-T02", "why": "contract"}',
            '{"id": "E04-T01", "why": "contract"}',
        )
        self.assertNotEqual(trimmed, text)
        wave_file.write_text(trimmed)
        ids = self.ready("start")
        self.assertEqual(ids["E04-T01"]["status"], "ready")
        self.assertEqual(ids["E04-T02"]["status"], "blocked")
        self.assertEqual(
            ids["E04-T02"]["reason"], "carried to W03: its brief is in that wave"
        )

    def test_ready_refuses_an_issue_without_its_state_labels_and_assignees(self):
        # Astra A8
        self.ready("start")
        graph_file = self.waves / "plan" / "waves" / "W02-x.graph.json"
        good = {"number": 57, "state": "OPEN", "labels": [], "assignees": []}
        wrong = (
            {"number": 57},
            {**good, "state": "MERGED"},
            {**good, "assignees": "sam"},
            {**good, "assignees": [{"name": "sam"}]},
            {**good, "labels": [{"label": "0-impediment"}]},
            {**good, "labels": [None]},
            {**good, "assignees": [None]},
            {**good, "assignees": [{"login": "  "}]},
        )
        for text in (json.dumps([issue]) for issue in wrong):
            result = run_script("--ready", str(graph_file), input=text)
            self.assertEqual(result.returncode, 2, text)
            self.assertIn("issue #57", result.stderr)

    def test_ready_reads_each_close_reason_each_verdict_label_and_each_wip_label(self):
        # Neon N3 and N10
        self.ready("start")
        graph_file = self.waves / "plan" / "waves" / "W02-x.graph.json"

        def answer(**changes):
            issues = json.loads((FIXTURES / "ready" / "qa-accepted.json").read_text())
            for issue in issues:
                issue.update(changes.get(f"n{issue['number']}", {}))
            result = run_script("--ready", str(graph_file), input=json.dumps(issues))
            self.assertEqual(result.returncode, 0, result.stderr)
            return {each["id"]: each for each in json.loads(result.stdout)["ids"]}

        self.assertEqual(answer()["E05-T01"]["status"], "ready")
        both = [{"name": "qa:accepted"}, {"name": "qa:rejected"}]
        self.assertEqual(answer(n60={"labels": both})["E05-T01"]["status"], "blocked")
        duplicate = answer(n60={"stateReason": "DUPLICATE"})
        self.assertIn("closed, but not as completed", duplicate["E05-T01"]["reason"])
        wip = answer(n61={"labels": [{"name": "1-wip-by-cook"}]})
        self.assertEqual(wip["E05-T01"]["reason"], "label `1-wip-by-cook`")

    def test_ready_never_offers_a_qa_task_that_has_its_verdict(self):
        # Row Q4: the issue of a rejected blocking QA task stays open
        ids = self.ready("qa-rejected-and-open")
        self.assertEqual(ids["E04-QA1"]["status"], "blocked")
        self.assertEqual(
            ids["E04-QA1"]["reason"],
            "the QA task already has the verdict label `qa:rejected`",
        )
        self.assertEqual(ids["E05-T01"]["reason"], "waits for E04-QA1 (#60)")

    def test_ready_holds_a_task_whose_blocker_closed_as_not_planned(self):
        # Wave without RCompleted: StartsAfterBlockers
        ids = self.ready("blocker-not-planned")
        self.assertEqual(ids["E04-T01"]["reason"], "not completed")
        self.assertEqual(ids["E04-T02"]["status"], "blocked")
        self.assertIn(
            "E04-T01 (#57) is closed, but not as completed", ids["E04-T02"]["reason"]
        )

    def test_ready_holds_each_agent_task_of_a_wave_that_is_not_active(self):
        # Wave without RAgentReady: StartsInReadyWave
        self.ready("start")
        graph_file = self.waves / "plan" / "waves" / "W02-x.graph.json"
        graph = json.loads(graph_file.read_text())
        graph_file.write_text(
            json.dumps({**graph, "status": "planned", "tbd": ["E05"]})
        )
        ids = self.ready("start", status="planned")
        self.assertEqual(ids["E04-T01"]["status"], "blocked")
        self.assertEqual(
            ids["E04-T01"]["reason"],
            "the wave is `planned`, not `active`; E05 has the executor `tbd`",
        )

    def test_ready_says_which_issue_the_input_does_not_have(self):
        ids = self.ready("issue-not-listed")
        self.assertEqual(ids["E04-T01"]["status"], "blocked")
        self.assertIn("stdin has no issue #41 for E03-T09", ids["E04-T01"]["reason"])

    def test_ready_says_when_a_heading_names_an_issue_of_another_repository(self):
        # A plan uses the issues of its own repository
        plan = self.waves / "plan"
        shutil.copytree(FIXTURES / "ready" / "plan", plan)
        wave_file = plan / "waves" / "W02-x.md"
        wave_file.write_text(
            wave_file.read_text().replace("A task → #57", "A task → #24 (owner/repo)")
        )
        ids = self.ready("start")
        self.assertEqual(ids["E04-T01"]["status"], "blocked")
        self.assertNotIn("issue", ids["E04-T01"])
        self.assertIn("gives its issue as `#24 (owner/repo)`", ids["E04-T01"]["reason"])
        self.assertIn("the heading of E04-T01", ids["E04-T02"]["reason"])

    def test_ready_needs_a_current_graph_file_and_a_json_list(self):
        self.ready("start")
        graph_file = self.waves / "plan" / "waves" / "W02-x.graph.json"

        def run(path, text):
            return run_script("--ready", str(path), input=text)

        self.assertEqual(run(graph_file, "not json").returncode, 2)
        self.assertEqual(run(graph_file, '{"number": 1}').returncode, 2)
        self.assertEqual(run(self.waves / "none.graph.json", "[]").returncode, 2)
        old = json.loads(graph_file.read_text())
        del old["issues"]
        graph_file.write_text(json.dumps(old))
        stale = run(graph_file, "[]")
        self.assertEqual(stale.returncode, 1)
        self.assertIn("is not a current graph file", stale.stderr)

    def test_next_ids_never_names_an_id_that_the_plan_uses(self):
        # ID rule 3: a stale line gives the next epic or decision a used ID
        (self.waves / "W02-x.md").write_text(wave() + task("E04-T01", executor="agent"))
        decisions = self.waves.parent / "decisions.md"
        decisions.write_text("## D001: first\n\n## D007 — seventh\n")
        self.table(("W02", "x", "active"), next_ids="Next IDs: E05, D008")
        self.hitl()
        self.table(
            ("W02", "x", "active"), next_ids="- **Next IDs:** E12, D010; E04-T02"
        )
        self.hitl()
        self.table(("W02", "x", "active"), next_ids="Next IDs: E04, D007")
        errors = self.hitl_errors()
        self.assertIn("`Next IDs` gives E04, and the plan already uses E04", errors)
        self.assertIn("`Next IDs` gives D007, and the plan already uses D007", errors)
        self.assertIn("write `Next IDs: E05, D008`", errors)
        self.table(("W02", "x", "active"), next_ids="Next IDs: E05")
        self.assertIn("`Next IDs` gives no next D ID", self.hitl_errors())
        self.table(("W02", "x", "active"), next_ids="")
        self.assertIn(
            "no `Next IDs:` line; add `Next IDs: E05, D008`", self.hitl_errors()
        )

    def plan(self, *briefs, w01=(), executor="agent"):
        """A plan with W01 `done` and W02 `active`, each ID with its own issue."""

        def numbered(text):
            return re.sub(r"(E0\d-(?:T|QA)\d+|W0\d-DEMO)(: title → #)1", number, text)

        def number(found):
            name = found[1]
            return f"{name}{found[2]}{ISSUES[name]}"

        first = wave(status="done").replace("W02", "W01").replace("E04", "E03")
        (self.waves / "W01-y.md").write_text(numbered(first + "\n".join(w01)))
        path = self.waves / "W02-x.md"
        path.write_text(numbered(wave(executor, executor) + "\n".join(briefs)))
        self.table(("W01", "x", "done"), ("W02", "x", "active"))
        written = run_script(str(path))
        self.assertEqual(written.returncode, 0, written.stderr)

    def next(self, *issues, code=0):
        before = sorted(self.waves.rglob("*"))
        result = run_script("--next", str(self.waves), input=json.dumps(list(issues)))
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(sorted(self.waves.rglob("*")), before)
        answer = json.loads(result.stdout or result.stderr.splitlines()[-1])
        return answer, {each["procedure"]: each for each in answer.get("due", [])}

    def test_next_says_nothing_is_due_while_the_executors_can_work(self):
        self.plan(
            task("E04-T01", executor="agent"),
            task("E04-T02", ["E04-T01"], ["b"], executor="agent"),
            qa("E04-QA1", ["E04-T01", "E04-T02"]),
            w01=[task("E03-T01", state="done", executor="agent")],
        )
        answer, due = self.next(
            issue("E03-T01", closed=True),
            issue("E04-T01", assignees=["one"]),
            issue("E04-T02"),
            issue("E04-QA1"),
        )
        self.assertEqual(due, {})
        self.assertEqual(answer["active"], "W02")
        self.assertFalse(answer["complete"])
        self.assertEqual(answer["waits"], [])
        # T10: nothing is due, and the answer says who has each task
        self.assertEqual(
            answer["taken"],
            [{"id": "E04-T01", "issue": 41, "why": "assigned to one"}],
        )
        # A task that closed on GitHub is not a sync to do: GitHub owns that state
        answer, due = self.next(
            issue("E04-T01", closed=True), issue("E04-T02"), issue("E04-QA1")
        )
        self.assertEqual(due, {})
        self.assertEqual(answer["ready"], [])
        self.assertEqual(answer["validation"], "revalidate")
        self.assertEqual(answer["taken"], [])

    def test_next_gives_the_wave_review_without_a_wait_for_the_qa_tasks(self):
        # Wave without RTransitive: ReviewNeedsNoQa
        self.plan(
            task("E04-T01", executor="agent"),
            task("E04-T02", ["E04-T01"], ["b"], executor="agent"),
            qa("E04-QA1", ["E04-T01"]),
            task("E04-T03", ["E04-QA1"], ["c"], executor="agent"),
            task("E04-T04", ["E04-T03"], ["d"], executor="agent"),
            task(
                "W02-DEMO", ["E04-T02", "E04-T04"], ["docs/demos/**"], executor="agent"
            ),
        )
        stopped = issue("E04-T02", labels=["0-impediment"])
        rest = [issue(name) for name in ("E04-QA1", "E04-T03", "E04-T04", "W02-DEMO")]
        # E04-T02 is stopped, E04-T03 waits for a QA task, and the rest wait for them
        _, due = self.next(issue("E04-T01", closed=True), stopped, *rest)
        self.assertIn("each task of W02 is finished, stopped", due["B"]["why"])
        # One task that an executor can still do holds the review
        _, due = self.next(issue("E04-T01"), stopped, *rest)
        self.assertNotIn("B", due)
        _, due = self.next(issue("E04-T01", closed=True), issue("E04-T02"), *rest)
        self.assertNotIn("B", due)

    def test_next_lists_the_issues_that_wait_for_a_triage(self):
        fix = task("E04-T02", touches=["b"], executor="agent").replace(
            "\n\n```json", "\n- Fixes finding: #71 (the QA agent closes #71)\n\n```json"
        )
        self.plan(task("E04-T01", executor="agent"), fix)
        path = self.waves / "W02-x.md"
        path.write_text(
            path.read_text()
            + "\n## Discoveries\n- E04-T01 (#80): a gap → E04-T02\n"
            + "- E04-T01 (#81): a contract → deferred to the wave review\n"
            + "\n## Learnings\n- #83 is only a note\n"
        )
        briefs = [issue("E04-T01"), issue("E04-T02")]
        answer, due = self.next(
            *briefs,
            {**OPEN, "number": 71, "labels": ["qa-finding"]},
            {**OPEN, "number": 72, "labels": ["qa-finding"]},
            {**OPEN, "number": 73, "labels": ["qa-finding", "qa-recheck"]},
            {**OPEN, "number": 74, "labels": ["qa-finding"], "state": "CLOSED"},
            {**OPEN, "number": 80, "labels": ["discovery"]},
            {**OPEN, "number": 81, "labels": ["needs-replan"]},
            {**OPEN, "number": 82, "labels": ["discovery", "wave:W02"]},
            {**OPEN, "number": 83, "labels": ["needs-replan"]},
            {**OPEN, "number": 84, "labels": ["4-epic", "needs-replan"]},
            {**OPEN, "number": 85, "labels": ["2-type:bug"]},
        )
        self.assertEqual(due["C"]["issues"], [72, 82, 83])
        self.assertEqual([wait["issue"] for wait in answer["waits"]], [84])
        # F7: a finding that has `needs-replan` needs a new fix task
        _, due = self.next(
            *briefs, {**OPEN, "number": 71, "labels": ["qa-finding", "needs-replan"]}
        )
        self.assertEqual(due["C"]["issues"], [71])
        # Sol S1: a record of an earlier wave does not answer a new request
        first = self.waves / "W01-y.md"
        first.write_text(first.read_text() + "\n## Discoveries\n- #90: a gap → Fixed\n")
        replan = {**OPEN, "number": 90, "labels": ["qa-finding", "needs-replan"]}
        _, due = self.next(
            *briefs, replan, {**OPEN, "number": 81, "labels": ["discovery"]}
        )
        self.assertEqual(due["C"]["issues"], [90])

    def test_next_shows_an_open_issue_whose_brief_has_a_final_state(self):
        self.plan(
            task("E04-T01", executor="agent"),
            task("E04-T02", touches=["b"], state="dropped", executor="agent"),
            task("E04-T03", touches=["c"], state="done", executor="agent"),
            w01=[
                task("E03-T01", state="done", executor="agent"),
                task("E03-T02", touches=["b"], state="carried→W02", executor="agent"),
                qa("E03-QA1", ["E03-T01"], state="done", verdict="rejected"),
                qa("E03-QA2", ["E03-T01"], state="done", verdict="accepted"),
            ],
        )
        (self.waves / "W02-x.md").write_text(
            (self.waves / "W02-x.md").read_text()
            + "### E03 (continued from W01) → #1\n\n"
            + task("E03-T02", touches=["e"], executor="agent").replace("#1", "#32")
        )
        run_script(str(self.waves / "W02-x.md"), check=True)
        _, due = self.next(
            issue("E04-T01"),
            issue("E04-T02"),
            # T9: a fix task of the active wave can open again
            issue("E04-T03"),
            issue("E03-T01"),
            issue("E03-T02"),
            # Q4: a blocking QA issue stays open after `rejected`
            issue("E03-QA1", labels=["qa:rejected"]),
            issue("E03-QA2", labels=["qa:accepted"]),
        )
        self.assertEqual(
            {item["id"]: item["issue"] for item in due["sync"]["items"]},
            {"E04-T02": 42, "E03-T01": 31, "E03-QA2": 36},
        )
        why = {item["id"]: item["why"] for item in due["sync"]["items"]}
        self.assertIn("close the issue as not planned", why["E04-T02"])
        self.assertIn("the issue is open, and W01 is `implemented`", why["E03-T01"])

    def test_next_shows_a_brief_that_has_no_issue(self):
        self.plan(task("E04-T01", executor="agent"))
        path = self.waves / "W02-x.md"
        path.write_text(
            path.read_text().replace("E04-T01: title → #41", "E04-T01: title")
        )
        run_script(str(path), check=True)
        _, due = self.next()
        self.assertEqual([item["id"] for item in due["sync"]["items"]], ["E04-T01"])
        self.assertIn("has no issue number for E04-T01", due["sync"]["items"][0]["why"])
        # A plan uses the issues of its own repository: the Coordinator reads this one
        path.write_text(
            path.read_text().replace(
                "E04-T01: title", "E04-T01: title → #24 (owner/repo)"
            )
        )
        run_script(str(path), check=True)
        answer, due = self.next()
        self.assertEqual(due, {})
        self.assertEqual([wait["id"] for wait in answer["waits"]], ["E04-T01"])
        self.assertIn(
            "gives its issue as `#24 (owner/repo)`", answer["waits"][0]["why"]
        )

    def test_next_gives_the_hand_off_when_github_closed_each_human_task(self):
        self.plan(
            task("E04-T01", executor="human"),
            task("E04-T02", ["E04-T01"], ["b"], executor="agent"),
            executor="human",
        )
        answer, due = self.next(issue("E04-T01"), issue("E04-T02"))
        self.assertEqual(due, {})
        self.assertEqual(
            answer["waits"],
            [{"id": "E04-T01", "why": "the wave starts after this human item"}],
        )
        _, due = self.next(issue("E04-T01", closed=True), issue("E04-T02"))
        self.assertIn("each human task of the wave is closed", due["hand-off"]["why"])

    def test_next_says_what_holds_a_wave_in_which_nobody_can_work(self):
        self.plan(
            task("E04-T01", executor="agent"),
            task("E04-T02", ["E04-T01"], ["b"], executor="agent"),
        )
        # E04-T01 closed as not planned, and the plan still names it
        answer, due = self.next(
            issue("E04-T01", closed=True, reason="NOT_PLANNED"), issue("E04-T02")
        )
        self.assertEqual(due, {})
        self.assertEqual([wait["id"] for wait in answer["waits"]], ["E04-T02"])
        self.assertIn("is closed, but not as completed", answer["waits"][0]["why"])

    def test_next_says_when_the_project_is_complete(self):
        (self.waves / "W02-x.md").write_text(
            wave(status="done") + task("E04-T01", state="done", executor="agent")
        )
        self.table(("W02", "x", "done"))
        answer, due = self.next()
        self.assertEqual((answer["active"], answer["complete"], due), (None, True, {}))

    def test_next_fails_on_a_plan_that_hitl_refuses_and_on_a_missing_graph_file(self):
        (self.waves / "W02-x.md").write_text(wave() + task("E04-T01", executor="agent"))
        self.table(("W02", "x", "active"))
        answer, _ = self.next(code=1)
        self.assertIn("W02-x.graph.json does not exist; write it", answer["errors"][0])
        self.table(("W02", "x", "planned"))
        answer, _ = self.next(code=1)
        self.assertIn("the wave table gives W02 the status", answer["errors"][0])

    def test_ready_names_each_id_that_holds_a_blocked_id(self):
        ids = self.ready("human-task-open")
        self.assertEqual(ids["E04-T01"]["waits_for"], ["E04-T03"])
        self.assertEqual(ids["E04-QA1"]["waits_for"], ["E04-T03", "E04-T01", "E04-T02"])
        self.assertNotIn("waits_for", ids["E04-T03"])

    def test_next_and_ready_refuse_terminal_stdin(self):
        self.plan(task("E04-T01", executor="agent"))
        graph_file = self.waves / "W02-x.graph.json"
        for flag, target in (("--next", self.waves), ("--ready", graph_file)):
            with self.subTest(flag=flag):
                master, slave = pty.openpty()
                try:
                    result = subprocess.run(
                        [sys.executable, str(SCRIPT), flag, str(target)],
                        stdin=slave,
                        capture_output=True,
                        text=True,
                        check=False,
                        timeout=5,
                    )
                finally:
                    os.close(slave)
                    os.close(master)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, "")
                answer = json.loads(result.stderr.splitlines()[-1])
                self.assertFalse(answer["ok"])
                message = answer["errors"][0]
                self.assertIn("stdin is a terminal", message)
                self.assertIn(
                    "gh issue list --state all --limit 1000 "
                    "--json number,state,stateReason,labels,assignees | ",
                    message,
                )
                self.assertIn(f"{flag} {target}", message)

    def test_next_and_ready_time_out_on_stalled_pipe(self):
        self.plan(task("E04-T01", executor="agent"))
        graph_file = self.waves / "W02-x.graph.json"
        for flag, target in (("--next", self.waves), ("--ready", graph_file)):
            with self.subTest(flag=flag):
                read_fd, write_fd = os.pipe()
                try:
                    result = subprocess.run(
                        [
                            sys.executable,
                            str(SCRIPT),
                            "--timeout",
                            "0.2s",
                            flag,
                            str(target),
                        ],
                        stdin=read_fd,
                        capture_output=True,
                        text=True,
                        check=False,
                        timeout=5,
                    )
                finally:
                    os.close(read_fd)
                    os.close(write_fd)
                self.assertEqual(result.returncode, 75, result.stderr)
                self.assertEqual(result.stdout, "")
                answer = json.loads(result.stderr.splitlines()[-1])
                self.assertFalse(answer["ok"])
                self.assertIn(
                    "timed out after 0.2s waiting for stdin", answer["errors"][0]
                )
                self.assertIn("retry", answer)

    def test_next_and_ready_refuse_non_utf8_stdin(self):
        self.plan(task("E04-T01", executor="agent"))
        graph_file = self.waves / "W02-x.graph.json"
        bad_json_file = self.waves.parent / "bad-utf8.json"
        bad_json_file.write_bytes(
            b'[{"number": 41, "state": "OPEN", '
            b'"labels": [{"name": "a\xffb"}], "assignees": []}]'
        )
        for flag, target in (("--next", self.waves), ("--ready", graph_file)):
            with self.subTest(flag=flag, source="pipe"):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), flag, str(target)],
                    input=b"\xff\xfe",
                    capture_output=True,
                    check=False,
                    timeout=5,
                )
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b"")
                answer = json.loads(result.stderr.decode("utf-8").splitlines()[-1])
                self.assertFalse(answer["ok"])
                self.assertIn("stdin is not valid UTF-8", answer["errors"][0])
            with self.subTest(flag=flag, source="file"), bad_json_file.open("rb") as fh:
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), flag, str(target)],
                    stdin=fh,
                    capture_output=True,
                    check=False,
                    timeout=5,
                )
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b"")
                answer = json.loads(result.stderr.decode("utf-8").splitlines()[-1])
                self.assertFalse(answer["ok"])
                self.assertIn("stdin is not valid UTF-8", answer["errors"][0])

    def test_check_models_mise_times_out_with_clear_error(self):
        fake_bin = self.waves.parent / "bin"
        fake_bin.mkdir()
        fake_mise = fake_bin / "mise"
        fake_mise.write_text("#!/bin/sh\nsleep 10\n", encoding="utf-8")
        fake_mise.chmod(fake_mise.stat().st_mode | stat.S_IEXEC)
        env = {**os.environ, "PATH": f"{fake_bin}:{os.environ.get('PATH', '')}"}
        probe = (
            "import importlib.util, sys; "
            f"spec = importlib.util.spec_from_file_location('cm', {str(CHECK_MODELS)!r}); "
            "mod = importlib.util.module_from_spec(spec); "
            "spec.loader.exec_module(mod); "
            "mod.mise('where', 'tlc', timeout=0.2)"
        )
        result = subprocess.run(
            [sys.executable, "-c", probe],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            env=env,
            check=False,
            timeout=5,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("mise where tlc timed out after 0.2s", result.stderr)

    def test_check_models_download_enforces_overall_deadline(self):
        probe = (
            "import http.server, importlib.util, threading, time\n"
            "from pathlib import Path\n"
            f"spec = importlib.util.spec_from_file_location('cm', {str(CHECK_MODELS)!r})\n"
            "mod = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(mod)\n"
            "class Trickle(http.server.BaseHTTPRequestHandler):\n"
            "    def log_message(self, *args): pass\n"
            "    def do_GET(self):\n"
            "        self.send_response(200)\n"
            "        self.send_header('Content-Length', '100000')\n"
            "        self.end_headers()\n"
            "        for _ in range(100):\n"
            "            try:\n"
            "                self.wfile.write(b'x')\n"
            "                self.wfile.flush()\n"
            "            except OSError:\n"
            "                break\n"
            "            time.sleep(0.05)\n"
            "srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Trickle)\n"
            "threading.Thread(target=srv.serve_forever, daemon=True).start()\n"
            "try:\n"
            f"    dest = Path({str(self.waves.parent / 'dl')!r})\n"
            "    dest.mkdir()\n"
            "    url = f'http://127.0.0.1:{srv.server_address[1]}/tla.jar'\n"
            "    mod.downloaded(url, '0' * 64, dest, timeout=0.25)\n"
            "finally:\n"
            "    srv.shutdown()\n"
            "    srv.server_close()\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", probe],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("timed out after 0.25s", result.stderr)
        self.assertEqual(list((self.waves.parent / "dl").glob("*.part")), [])


if __name__ == "__main__":
    unittest.main()
