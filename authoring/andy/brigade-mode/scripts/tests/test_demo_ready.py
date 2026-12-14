"""The launch check of a `WNN-DEMO` batch in the nachos route.

The Head Chef launches the demo batch of a wave only when `plan_graph.py
--ready` of rolling-wave-planning answers `ready` for the demo task. It copies
`plan/` at `origin/HEAD` into its work folder, writes the graph of the wave
file there, and pipes the issue list into `--ready` (Launch in
playbooks/nachos/sop/head-chef.md). These tests drive those command lines
on the plans of counterexample C1 in
docs/ideas/references/2026-12-05-minestrone-wave-cycle/report.md, where a
triage adds a task to the wave after Align.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, initialize, invariant, rule

SCRIPT = (
    Path(__file__).resolve().parents[3] / "rolling-wave-planning/scripts/plan_graph.py"
)
DEMO = "W01-DEMO"
FIRST = 101
QA = "E01-QA1"


def test_head_chef_requires_matching_planning_release():
    brigade = Path(__file__).resolve().parents[2] / "SKILL.md"
    version = next(
        line.split('"')[1]
        for line in brigade.read_text().splitlines()
        if line.startswith("version:")
    )
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--release", "--brigade-version", version],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout)["version"] == version


def brief(brief_id: str, number: int | str, line: str, block: dict) -> str:
    checks = (
        "- Procedure: verify\n- QA scenarios:\n  - [ ] result\n"
        if "verifies" in block
        else ("- Procedure: demo\n" if brief_id == DEMO else "")
        + "- Today: x\n- After: y\n- Acceptance:\n  - [ ] y\n- Verify: fast\n"
    )
    return f"#### {brief_id}: x → #{number}\n- {line}\n{checks}\n```json\n{json.dumps(block)}\n```\n"


def task(brief_id: str, number: int | str, blocked_by: list[str]) -> str:
    block = {
        "id": brief_id,
        "blocked_by": [{"id": blocker, "why": "contract"} for blocker in blocked_by],
        "needs": [],
        "touches": [f"src/{brief_id}.ts"],
    }
    return brief(
        brief_id, number, "Kind: feature · Executor: agent · State: todo", block
    )


class Plan:
    """The committed plan of wave W01: tasks of epic E01, the QA task E01-QA1
    that verifies E01-T01 and gates E01-T02, and the demo task. As a triage
    must (state-machines.md D2), the demo task waits on every task."""

    def __init__(self, folder: Path) -> None:
        self.trunk = folder / "trunk" / "plan"
        self.work = folder / "head-chef" / "plan"
        self.wave = self.trunk / "waves" / "W01-x.md"
        self.wave.parent.mkdir(parents=True)
        self.tasks = ["E01-T01", "E01-T02"]
        self.closed: dict[str, list[str]] = {}
        self.elsewhere: dict[str, str] = {}

    def number(self, brief_id: str) -> int:
        return {QA: 90, DEMO: 99}.get(brief_id) or FIRST + self.tasks.index(brief_id)

    def add_task(self) -> str:
        """A triage adds a fix task to the active wave and to the demo's blockers."""
        new = f"E01-T{len(self.tasks) + 1:02d}"
        self.tasks.append(new)
        return new

    def close(self, brief_id: str, *labels: str) -> None:
        """A merged PR closes the issue of its task as completed."""
        self.closed[brief_id] = list(labels)

    def commit(self) -> None:
        """Head Chef's plan PR: the wave file and its graph file."""
        head = (
            "---\nid: W01\nproject: ACME\nstatus: active\nlabel: wave:W01\n"
            'skill_version: "4.2.0"\nexecutor: agent\n---\n\n# W01: x\n\n## Epics\n\n'
            "### E01: An outcome → #1\n- Executor: agent\n- Full check: suite\n"
        )
        briefs = [
            task(
                t,
                self.elsewhere.get(t) or self.number(t),
                [QA] if t == "E01-T02" else [],
            )
            for t in self.tasks
        ]
        briefs.append(
            brief(
                QA,
                self.number(QA),
                "Kind: qa · Executor: QA agent on the QA machine · State: todo · Verdict: —",
                {"id": QA, "verifies": ["E01-T01"], "needs": []},
            )
        )
        briefs.append(
            brief(
                "E01-QA2",
                91,
                "Kind: qa · State: todo · Verdict: —\n- Final epic QA: combined",
                {"id": "E01-QA2", "verifies": self.tasks, "needs": []},
            )
        )
        demo = {
            "id": DEMO,
            "blocked_by": [{"id": t, "why": "demo"} for t in self.tasks],
            "needs": [],
            "touches": ["docs/demos/**"],
        }
        briefs.append(
            brief(
                DEMO,
                self.number(DEMO),
                "Kind: demo · Executor: agent · State: todo",
                demo,
            )
        )
        self.wave.write_text(head + "".join(briefs), encoding="utf-8")
        subprocess.run(
            [sys.executable, str(SCRIPT), "--revalidate", str(self.wave)],
            check=True,
            capture_output=True,
        )

    def issues(self) -> list[dict]:
        """What `gh issue list --state all --json number,state,stateReason,labels,assignees` gives."""
        return [
            {
                "number": self.number(brief_id),
                "state": "CLOSED" if brief_id in self.closed else "OPEN",
                "stateReason": "COMPLETED" if brief_id in self.closed else "",
                "labels": [{"name": label} for label in self.closed.get(brief_id, [])],
                "assignees": [],
            }
            for brief_id in [*self.tasks, QA, DEMO]
            if brief_id not in self.elsewhere
        ]

    def demo(self) -> dict:
        """The answer of the Head Chef's launch check for the demo task."""
        shutil.rmtree(self.work.parent, ignore_errors=True)
        shutil.copytree(self.trunk, self.work)
        wave = self.work / "waves" / self.wave.name
        written = subprocess.run(
            [sys.executable, str(SCRIPT), str(wave)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert written.returncode == 0, written.stdout + written.stderr
        answered = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--ready",
                str(wave.with_suffix(".graph.json")),
            ],
            input=json.dumps(self.issues()),
            capture_output=True,
            text=True,
            check=False,
        )
        assert answered.returncode == 0, answered.stdout + answered.stderr
        return next(
            each for each in json.loads(answered.stdout)["ids"] if each["id"] == DEMO
        )


def test_the_demo_waits_for_a_task_that_a_triage_added_after_align(
    tmp_path: Path,
) -> None:
    """C1: Align saw E01-T01 and E01-T02. Both merged, and the QA task passed
    with a finding, whose triage added E01-T03. The route at 37fc2011 launched
    the demo batch on the dependencies it stored at Align."""
    plan = Plan(tmp_path)
    plan.commit()
    stored_at_align = list(plan.tasks)
    plan.close("E01-T01")
    plan.close(QA, "qa:accepted-with-findings")
    fix = plan.add_task()
    plan.commit()
    plan.close("E01-T02")

    assert all(t in plan.closed for t in stored_at_align)
    answer = plan.demo()
    assert answer["status"] == "blocked"
    assert answer["reason"] == f"waits for {fix} (#{plan.number(fix)})"

    plan.close(fix)
    assert plan.demo()["status"] == "ready"


def test_the_demo_waits_on_its_own_repository_before_another_one(
    tmp_path: Path,
) -> None:
    """A task of the wave can live in another repository, as in a real plan
    of andy-conseils-core. `--ready` reads only the issues of the plan's
    repository and names each blocker it cannot clear. Once it names only
    blockers in another repository, the Head Chef checks each with `gh issue
    view` and launches when each closed as completed."""
    plan = Plan(tmp_path)
    fix = plan.add_task()
    plan.elsewhere[fix] = "24 (acme/site)"
    plan.commit()
    plan.close("E01-T01")
    plan.close(QA, "qa:accepted")
    elsewhere = (
        f"the heading of {fix} gives its issue as `#24 (acme/site)`: the script "
        "reads only `→ #57`, an issue of the repository of the plan"
    )

    answer = plan.demo()
    assert answer["status"] == "blocked"
    assert answer["reason"] == f"waits for E01-T02 (#102); {elsewhere}"

    plan.close("E01-T02")
    answer = plan.demo()
    assert answer["status"] == "blocked"
    assert answer["reason"] == elsewhere


class DemoLaunchCheck(RuleBasedStateMachine):
    """Rules are actions of WaveCycle.tla: TriageAddsFix (a triage adds a task
    to the active wave) and CookMerge (a merge closes the issue of a task).
    The invariants are DemoAfterWave, and the converse that DemoStop and
    ReviewStarts need: once every task merged, the demo batch can launch."""

    @initialize()
    def align(self) -> None:
        self.folder = Path(tempfile.mkdtemp(prefix="demo-ready-"))
        self.plan = Plan(self.folder)
        self.plan.close(QA, "qa:accepted")
        self.plan.commit()

    @rule()
    def triage_adds_a_task(self) -> None:
        if len(self.plan.tasks) < 5:
            self.plan.add_task()
            self.plan.commit()

    @rule(data=st.data())
    def cook_merges(self, data: st.DataObject) -> None:
        open_tasks = [t for t in self.plan.tasks if t not in self.plan.closed]
        if open_tasks:
            self.plan.close(data.draw(st.sampled_from(open_tasks)))

    @invariant()
    def demo_after_wave(self) -> None:
        if not hasattr(self, "plan"):
            return
        every_task_merged = all(t in self.plan.closed for t in self.plan.tasks)
        assert (self.plan.demo()["status"] == "ready") == every_task_merged

    def teardown(self) -> None:
        if hasattr(self, "folder"):
            shutil.rmtree(self.folder)


DemoLaunchCheck.TestCase.settings = settings(
    max_examples=20, stateful_step_count=6, deadline=None, database=None
)
test_the_demo_launch_check_follows_the_committed_plan = DemoLaunchCheck.TestCase


def test_beads_demo_uses_the_accepted_plan_before_issue_access(tmp_path: Path) -> None:
    """No fallback to issue reads while an opted-in plan is incomplete."""
    import os

    def git(*args: str) -> None:
        subprocess.run(
            ["git", *args], cwd=tmp_path, check=True, capture_output=True, timeout=10
        )

    git("init", "-q", "-b", "main")
    git("init", "--bare", "-q", "-b", "main", "origin.git")
    git("remote", "add", "origin", str(tmp_path / "origin.git"))
    marker = {
        "backend": "beads",
        "project": "ACME",
        "plan_ref": "refs/heads/rwp/ACME",
        "minimum_reader": "5.0.0",
    }
    (tmp_path / ".rwp.json").write_text(json.dumps(marker))
    git("add", ".rwp.json")
    git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.org",
        "commit",
        "-qm",
        "opt in",
    )
    git("push", "origin", "main")
    recorder = tmp_path / "gh"
    recorder.write_text("#!/bin/sh\necho called >> provider.log\nexit 1\n")
    recorder.chmod(0o700)
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--route-project", str(tmp_path)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
        env={**os.environ, "PATH": str(tmp_path) + os.pathsep + os.environ["PATH"]},
    )
    assert result.returncode == 1 and not result.stdout
    assert "hold dispatch" in result.stderr
    assert not (tmp_path / "provider.log").exists()
    route = Path(__file__).resolve().parents[2] / "playbooks/nachos/sop/head-chef.md"
    assert "--project-ready" in route.read_text()
