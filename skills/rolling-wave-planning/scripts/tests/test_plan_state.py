"""Run plan_state.py on plan folders written in a temporary folder.

Each test names the invariant (`INV_NN`) of references/state-machines.md, or
the rule of the TLA+ models in tla/, that it proves on the script.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "plan_state.py"


def task(brief_id, state="todo", executor="agent", blocked_by=(), issue=None, extra=""):
    block = {
        "id": brief_id,
        "blocked_by": [{"id": each, "why": "contract"} for each in blocked_by],
        "needs": [],
        "touches": [f"src/{brief_id}.ts"],
    }
    arrow = f" → #{issue}" if issue else ""
    return (
        f"#### {brief_id}: title{arrow}\n"
        f"- Kind: feature · Executor: {executor} · State: {state}\n{extra}"
        f"\n```json\n{json.dumps(block)}\n```\n"
    )


def qa(brief_id, verifies, state="todo", verdict="—", issue=None, extra=""):
    block = {"id": brief_id, "verifies": list(verifies), "needs": []}
    arrow = f" → #{issue}" if issue else ""
    return (
        f"#### {brief_id}: QA: epic{arrow}\n"
        f"- Kind: qa · Executor: QA agent on the QA machine · State: {state} · "
        f"Verdict: {verdict}\n{extra}\n```json\n{json.dumps(block)}\n```\n"
    )


def head(
    wave_id: str,
    status: str = "active",
    executor: str | None = "agent",
    epic: str | None = "agent",
    version: str | None = "5.0.0",
) -> str:
    lines = ["---", f"id: {wave_id}", f"status: {status}"]
    lines += [f'skill_version: "{version}"'] if version else []
    lines += [f"executor: {executor}"] if executor else []
    lines += ["---", "", f"# {wave_id}: x", ""]
    if epic:
        lines += ["### E04: epic → #1", f"- Executor: {epic}"]
    return "\n".join(lines) + "\n\n"


def issue(number, title, state="OPEN", reason="", labels=(), assignees=()):
    return {
        "number": number,
        "title": title,
        "state": state,
        "stateReason": reason,
        "labels": [{"name": name} for name in labels],
        "assignees": [{"login": login} for login in assignees],
    }


class PlanState(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.plan = Path(folder.name) / "plan"
        (self.plan / "waves").mkdir(parents=True)
        (self.plan / "decisions.md").write_text("## D001: initial waves\n")
        self.rows: dict[str, str] = {}
        self.next_ids = "E05, D002"

    def write(self, wave_id, text, status=None):
        """Write a wave file and its row; the row takes the front matter status."""
        (self.plan / "waves" / f"{wave_id}-x.md").write_text(text)
        self.rows[wave_id] = status or text.split("status: ")[1].split("\n")[0]

    def run_script(self, *flags, issues=None):
        rows = "\n".join(
            f"| {wave_id} | x | goal | {status} | [{wave_id}](waves/{wave_id}-x.md) |"
            for wave_id, status in self.rows.items()
        )
        (self.plan / "01-project.md").write_text(
            f"# ACME: Project\n\nNext IDs: {self.next_ids}\n\n## Waves\n"
            f"| ID | Name | Goal | Status | File |\n|---|---|---|---|---|\n{rows}\n"
        )
        args = [sys.executable, str(SCRIPT), *flags]
        if issues is not None:
            path = self.plan.parent / "issues.json"
            path.write_text(json.dumps(issues))
            args += ["--issues", str(path)]
        before = sorted(self.plan.rglob("*"))
        result = subprocess.run(
            [*args, str(self.plan)], capture_output=True, text=True, check=False
        )
        self.assertEqual(sorted(self.plan.rglob("*")), before, "it wrote a file")
        return result

    def passes(self, *flags, issues=None):
        result = self.run_script(*flags, issues=issues)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def fails(self, *flags, issues=None):
        result = self.run_script(*flags, issues=issues)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stdout, "")
        return " ".join(json.loads(result.stderr.splitlines()[-1])["errors"])

    def next(self, issues=()):
        return self.passes("--next", issues=list(issues))

    def test_inv_01_the_wave_table_and_the_front_matter_agree(self):
        self.write("W01", head("W01") + task("E04-T01"), status="planned")
        self.assertIn("INV_01 the front matter says `active`", self.fails())
        self.rows["W01"] = "active"
        self.rows["W02"] = "proposed"
        self.assertIn("names W02, which has no wave file", self.fails())

    def test_inv_02_one_wave_is_active_and_at_most_one_is_planned(self):
        """TLA rule OneActive."""
        self.write("W01", head("W01") + task("E04-T01"))
        self.write("W02", head("W02", epic=None) + task("E05-T01"))
        self.assertIn("INV_02 ['W01', 'W02'] are active", self.fails())
        self.write("W02", head("W02", status="planned", epic=None))
        self.write("W03", head("W03", status="planned", epic=None))
        self.assertIn("INV_02 ['W02', 'W03'] are planned", self.fails())
        self.write("W01", head("W01", status="done") + task("E04-T01", state="done"))
        self.write("W03", head("W03", status="proposed", epic=None))
        self.assertIn("no wave is active, but some waves", self.fails())

    def test_a_plan_whose_waves_are_all_done_is_finished(self):
        """TLA rule Progress: no wave stays active after the last one."""
        self.write("W01", head("W01", status="done") + task("E04-T01", state="done"))
        self.write("W02", head("W02", status="dropped", epic=None))
        answer = self.next()
        self.assertTrue(answer["finished"])
        self.assertEqual(answer["procedure"], [])

    def test_inv_03_and_inv_04_tasks_live_only_where_agents_reach_them(self):
        """TLA rule NoOrphanTask."""
        self.write("W01", head("W01") + task("E04-T01"))
        self.write("W02", head("W02", status="planned", epic=None) + task("E05-T01"))
        self.assertIn("INV_03 is a brief in a planned wave", self.fails())
        self.write("W02", head("W02", status="planned", epic=None))
        self.write("W00", head("W00", status="done") + task("E04-T09"))
        self.assertIn("INV_04 is todo in a done wave", self.fails())

    def test_inv_05_a_carried_task_has_its_copy_in_a_later_wave(self):
        done = head("W01", status="done") + task("E04-T01", state="carried→W02")
        self.write("W01", done)
        self.write("W02", head("W02", epic=None) + task("E05-T01"))
        self.assertIn("INV_05 is carried→W02", self.fails())
        receiving = head("W02", epic=None) + "### E04 (continued from W01) → #1\n\n"
        self.write("W02", receiving + task("E04-T01"))
        self.passes()

    def test_inv_06_a_qa_state_and_its_verdict_agree(self):
        base = head("W01") + task("E04-T01", state="done")
        self.write("W01", base + qa("E04-QA1", ["E04-T01"], state="done"))
        self.assertIn("INV_06 is done with the verdict '—'", self.fails())
        self.write("W01", base + qa("E04-QA1", ["E04-T01"], state="waived"))
        self.assertIn("is waived without a decision", self.fails())
        self.write("W01", base + qa("E04-QA1", ["E04-T01"], "waived", "— (D001)"))
        self.passes()
        self.write("W01", base.replace("State: done", "State: waived"))
        self.assertIn("only a QA task can be waived", self.fails())

    def test_inv_07_a_rejected_qa_task_has_one_re_qa_task(self):
        """TLA rule NoDeadlock of RWPQA: a rejected QA task without a finding."""
        rejected = qa("E04-QA1", ["E04-T01"], state="done", verdict="rejected")
        base = head("W01") + task("E04-T01", state="done") + rejected
        self.write("W01", base)
        self.assertIn("INV_07 is rejected and has 0 re-QA tasks", self.fails())
        reqa = qa("E04-QA2", ["E04-T01"], extra="- Re-QA of: E04-QA1\n")
        self.write("W01", base + reqa)
        self.passes()
        self.write("W01", base.replace('"5.0.0"', '"4.1.0"'))
        self.assertEqual(self.next()["procedure"][0]["rejected"], ["E04-QA1"])

    def test_inv_08_next_ids_is_current(self):
        self.write("W01", head("W01") + task("E04-T01"))
        self.next_ids = "E03, D001"
        errors = self.fails()
        self.assertIn("gives E3, but E05 is the next free ID", errors)
        self.assertIn("gives D1, but D002 is the next free ID", errors)
        self.next_ids = "E05, D002"
        ids = self.next()["next_ids"]
        self.assertEqual(ids["tasks"]["E04"], {"task": "E04-T02", "qa": "E04-QA1"})

    def test_each_executor_rule_of_plan_graph_applies_to_every_wave(self):
        self.write("W01", head("W01") + task("E04-T01", executor="humna"))
        self.write("W02", head("W02", status="planned", executor=None, epic=None))
        errors = self.fails()
        self.assertIn("E04-T01 has `Executor: humna`", errors)
        self.assertIn("the front matter has no `executor`", errors)
        self.write("W01", head("W01", executor="human") + task("E04-T01"))
        self.write("W02", head("W02", status="planned", epic=None))
        self.assertIn("the wave declares `human`", self.fails())

    def test_inv_09_an_open_issue_fits_a_permitted_transition(self):
        """TLA rule NoOrphanTask: a fix task opened again after its wave closed."""
        self.write("W01", head("W01", status="done") + task("E04-T01", "done", issue=7))
        self.write("W02", head("W02", epic=None) + task("E05-T01", "dropped", issue=8))
        errors = self.fails(issues=[issue(7, "[E04-T01] t"), issue(8, "[E05-T01] t")])
        self.assertIn("INV_09 issue #7 is open, but its wave is done", errors)
        self.assertIn("is dropped, but issue #8 is open", errors)

    def test_inv_10_agents_start_only_after_each_human_task(self):
        """TLA rule ReadyWhileStarted."""
        self.write(
            "W01",
            head("W01", executor="human", epic="human")
            + task("E04-T01", issue=7)
            + task("E04-T02", executor="human", issue=8),
        )
        closed = issue(7, "[E04-T01] t", state="CLOSED", reason="COMPLETED")
        errors = self.fails(issues=[closed, issue(8, "[E04-T02] t")])
        self.assertIn("INV_10 agents closed ['E04-T01']", errors)

    def test_hand_off_waits_for_each_human_task_and_each_tbd(self):
        human = task("E04-T02", executor="human")
        self.write(
            "W01", head("W01", executor="human", epic="human") + task("E04-T01") + human
        )
        self.write("W02", head("W02", status="planned", executor="tbd", epic="tbd"))
        answer = self.next()
        self.assertFalse(answer["agent_ready"])
        self.assertEqual(answer["ready"], [])
        self.assertEqual(answer["human"], ["E04-T02"])
        self.assertEqual(answer["procedure"][-1]["step"], "hand-off")
        later = {each["wave"]: each["unresolved"] for each in answer["waves"]}
        self.assertEqual(
            later["W02"],
            [{"id": "W02", "executor": "tbd"}, {"id": "E04", "executor": "tbd"}],
        )
        self.write(
            "W01",
            head("W01", executor="human", epic="human")
            + task("E04-T01")
            + human.replace("State: todo", "State: done"),
        )
        answer = self.next()
        self.assertTrue(answer["agent_ready"])
        self.assertEqual(answer["ready"], ["E04-T01"])

    def test_a_carried_human_task_counts_only_in_its_receiving_wave(self):
        carried = task("E04-T02", executor="human", state="carried→W02")
        self.write(
            "W01", head("W01", status="done", executor="human", epic="human") + carried
        )
        receiving = head("W02", executor="human", epic=None)
        receiving += "### E04 (continued from W01) → #1\n\n"
        self.write("W02", receiving + task("E04-T02", executor="human"))
        answer = self.next()
        unresolved = {each["wave"]: each["unresolved"] for each in answer["waves"]}
        self.assertEqual(unresolved["W01"], [])
        self.assertEqual([item["id"] for item in unresolved["W02"]], ["E04-T02"])

    def test_ready_needs_closed_blockers_no_taker_and_no_stop(self):
        """TLA rule OneRunner: an assigned issue is never ready again."""
        self.write(
            "W01",
            head("W01")
            + task("E04-T01", issue=7)
            + task("E04-T02", blocked_by=["E04-T01"], issue=8)
            + task("E04-T03", issue=9)
            + task("E04-T04", issue=10)
            + qa("E04-QA1", ["E04-T03"], issue=11),
        )
        answer = self.next(
            [
                issue(7, "[E04-T01] t", assignees=["bot"]),
                issue(8, "[E04-T02] t"),
                issue(9, "[E04-T03] t", state="CLOSED", reason="COMPLETED"),
                issue(10, "[E04-T04] t", labels=["0-impediment"]),
                issue(11, "[E04-QA1] QA", labels=["qa:rejected"]),
            ]
        )
        self.assertEqual(answer["ready"], [])
        self.assertEqual(answer["stopped"], ["E04-T04"])
        self.assertEqual(answer["sync"][0]["id"], "E04-T03")
        self.assertEqual(answer["procedure"][0]["step"], "sync")

    def test_an_issue_of_another_repository_is_external_never_ready(self):
        """Seen in a real plan: the snapshot holds no state for that issue."""
        other = task("E04-T01").replace(
            "#### E04-T01: title", "#### E04-T01: title → #24 (acme/website)"
        )
        self.write("W01", head("W01") + other)
        answer = self.next([issue(24, "[E04-T01] same number, other repo")])
        self.assertEqual(answer["ready"], [])
        self.assertEqual(
            answer["external"], [{"id": "E04-T01", "issue": 24, "repo": "acme/website"}]
        )

    def test_triage_is_due_for_each_issue_that_no_brief_or_discovery_line_cites(self):
        self.write("W01", head("W01") + task("E04-T01", issue=7))
        issues = [
            issue(7, "[E04-T01] t"),
            issue(20, "Finding (E04-QA1): x", labels=["qa-finding"]),
        ]
        step = self.next(issues)["procedure"][0]
        self.assertEqual((step["step"], step["issues"]), ("C", [20]))
        deferred = "\n## Discoveries\n- E04-T01 (#20): x → deferred, D001\n"
        self.write("W01", head("W01") + task("E04-T01", issue=7) + deferred)
        self.assertEqual(self.next(issues)["procedure"], [])
        fix = task("E04-T02", issue=21, extra="- Fixes finding: #20\n")
        self.write("W01", head("W01") + task("E04-T01", issue=7) + fix)
        self.assertEqual(self.next(issues)["procedure"], [])
        issues[1]["labels"].append({"name": "needs-replan"})
        step = self.next(issues)["procedure"][0]
        self.assertEqual((step["step"], step["issues"]), ("C", [20]))

    def test_the_review_is_due_when_each_task_is_finished_or_waits_for_a_stop(self):
        self.write(
            "W01",
            head("W01")
            + task("E04-T01", issue=7)
            + task("E04-T02", blocked_by=["E04-T01"], issue=8)
            + qa("E04-QA1", ["E04-T02"], issue=9)
            + task("W01-DEMO", blocked_by=["E04-T01", "E04-T02"], issue=10),
        )
        issues = [
            issue(7, "[E04-T01] t", labels=["needs-replan"]),
            issue(8, "[E04-T02] t"),
            issue(9, "[E04-QA1] QA"),
            issue(10, "[W01-DEMO] demo"),
        ]
        steps = [each["step"] for each in self.next(issues)["procedure"]]
        # needs-replan is a triage trigger too (Procedure C)
        self.assertEqual(steps, ["C", "B"])
        issues[0] = issue(7, "[E04-T01] t")
        self.assertEqual(self.next(issues)["procedure"], [])

    def test_usage_errors(self):
        self.write("W01", head("W01") + task("E04-T01"))
        self.assertEqual(self.run_script("--next").returncode, 2)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.plan / "waves")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
