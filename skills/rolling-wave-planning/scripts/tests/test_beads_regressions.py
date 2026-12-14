"""Regression cases for the project graph and Beads lifecycle."""

import json
import tempfile
import unittest
from pathlib import Path

from test_plan_graph import project


class Planning(unittest.TestCase):
    def test_receipt_excludes_epic_counters_only(self):
        from project_graph import wave_input

        g = project()
        w = g["waves"][0]
        digest = wave_input(g, w)
        g["epics"]["E01"]["next"]["task"] += 1
        self.assertEqual(wave_input(g, w), digest)
        g["epics"]["E01"]["outcome"] = "New outcome"
        self.assertNotEqual(wave_input(g, w), digest)

    def test_plan_validates_successors_before_publication(self):
        from project_graph import validate_project

        g = project()
        g["tasks"]["E01-QA1"]["replaces"] = "E01-QA0"
        with self.assertRaisesRegex(ValueError, "invalid QA successor"):
            validate_project(g, preparing="W01")
        g = project()
        g["tasks"]["E01-QA2"] = dict(g["tasks"]["E01-QA1"], replaces="E01-QA1")
        g["epics"]["E01"]["next"]["qa"] += 1
        g["occurrences"].append({"id": "E01-QA2", "wave": "W01", "state": "live"})
        g["tasks"]["E01-T02"]["blocked_by"][0]["id"] = "E01-QA1"
        with self.assertRaisesRegex(ValueError, "rewrite all consumers"):
            validate_project(g)
        g["tasks"]["E01-T02"]["blocked_by"][0]["id"] = "E01-T01"
        validate_project(g, preparing="W01")


class Migration(unittest.TestCase):
    def setUp(self):
        from test_plan_graph import acme_plan

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path, raw = acme_plan(Path(folder.name))
        self.root = self.path.parents[1]
        self.issues = [
            dict(i, title="t", body="", comments=[], prs=[]) for i in json.loads(raw)
        ]

    def convert(self, *, export=False):
        from legacy_import import convert, tree

        data = {
            "repository": "example/acme",
            "head": "a" * 40,
            "complete": True,
            "issues": self.issues,
        }
        return convert(
            self.root, tree(self.root), json.dumps(data).encode() if export else None
        )

    def test_done_in_continued_epic(self):
        text = self.path.read_text()
        end = text.index("#### E04-T02")
        (self.path.parent / "W01-start.md").write_text(
            text[:end]
            .replace("W02", "W01")
            .replace("ready", "draft")
            .replace("State: todo", "State: done")
        )
        self.path.write_text(
            text[: text.index("### E04:")]
            + "### E04 (continued from W01)\n"
            + text[end:]
        )
        summary = self.root / "01-project.md"
        summary.write_text(
            summary.read_text().replace("| W02 |", "| W01 | draft |\n| W02 |")
        )
        g = self.convert()
        o = g["occurrences"][0]
        self.assertEqual(o["state"], "done")
        self.assertEqual(o["title"], o["snapshot"]["title"])
        self.assertTrue(o["revision"])
        self.assertEqual(g["migration"]["states"]["E04-T01"], "done")

    def test_human_requires_named_owner(self):
        text = (
            self.path.read_text()
            .replace("executor: agent", "executor: human")
            .replace("Executor: agent", "Executor: human", 2)
        )
        self.path.write_text(text)
        with self.assertRaisesRegex(ValueError, r"W02-languages.md:\d+: .*Human"):
            self.convert()
        self.path.write_text(text.replace("- Today:", "- Human: pat\n- Today:", 1))
        self.assertEqual(self.convert()["tasks"]["E04-T01"]["human"], "pat")

    def test_unmapped_lines(self):
        text = self.path.read_text()
        for mark, line in [
            ("- Context:", "- Output after the QA issue is ready: relay"),
            ("- Problem:", "free prose"),
            ("#### E04-T01", "  stray"),
            ("## Epics", "## Learnings\n- loose text"),
            ("## Demo", "## Changes since original plan\nnew rule"),
        ]:
            new = text.replace(mark, line + "\n" + mark)
            self.path.write_text(new)
            number = new.splitlines().index(line.splitlines()[-1]) + 1
            with (
                self.subTest(line=line),
                self.assertRaisesRegex(
                    ValueError, f"W02-languages.md:{number}: unmapped"
                ),
            ):
                self.convert()

    def test_closed_qa_needs_passing_proof_or_pm_waiver(self):
        qa = next(i for i in self.issues if i["number"] == 45)
        qa.update(
            state="closed",
            stateReason="completed",
            comments=[{"author": "qa", "date": "today", "body": "notes"}],
        )
        for labels in ([], ["qa:accepted", "qa:rejected"]):
            qa["labels"] = labels
            with self.assertRaisesRegex(ValueError, "E04-QA1: missing passing verdict"):
                self.convert(export=True)
        qa["labels"] = ["qa:accepted"]
        self.convert(export=True)
        qa.update(labels=[], stateReason="not_planned")
        decisions = self.root / "decisions.md"
        decisions.write_text(
            decisions.read_text()
            .replace("Decision: French", "Decision: PM approved waiver")
            .replace("W02, E04", "E04-QA1")
        )
        self.assertTrue(self.convert(export=True)["decisions"][0]["pm_approved"])


class Readiness(unittest.TestCase):
    def test_closed_qa_gate_requires_passing_evidence(self):
        from execution import holds_for
        from project_graph import canonical, wave_input

        g = project()
        dep, task = "E01-QA1", "E01-T02"
        g["tasks"][dep]["verifies"] = ["E01-T01"]
        g["tasks"][task]["blocked_by"][0]["id"] = dep
        w = g["waves"][0]
        w["validated_with"] = g["schema_version"]
        w["validation_sha256"] = wave_input(g, w)
        rows: dict = {k: {"status": "open"} for k in g["tasks"]}
        for kind, verdict, held in [
            ("seed", None, True),
            ("seed", "rejected", True),
            ("seed", "accepted", False),
            ("verdict", "accepted-with-findings", False),
            ("waive", None, False),
        ]:
            entry = {
                "seq": 0,
                "on": dep,
                "request": {"target": dep, "key": "proof"},
                "result": {"kind": kind, "verdict": verdict},
            }
            rows[dep] = {
                "status": "closed",
                "comments": [
                    {"author": "coordinator", "text": "RWP " + canonical(entry)}
                ],
            }
            with self.subTest(kind=kind, verdict=verdict):
                self.assertEqual(task in holds_for(g, rows), held)
                if verdict == "rejected":
                    rows[dep]["status"] = "deferred"
                    self.assertIn("rejected", holds_for(g, rows).get(dep, []))

    def test_closed_claim_cannot_be_released(self):
        from unittest.mock import Mock

        from execution import release

        br = Mock()
        row = {"status": "closed", "assignee": "alice", "id": "1"}
        proof = {
            "session": "s",
            "terminal": True,
            "watches_released": True,
            "transfer": "none",
            "branch": "work",
        }
        with self.assertRaisesRegex(ValueError, "unproven"):
            release(br, row, proof, {"assignee": "alice", "session": "s"})
        br.call.assert_not_called()


class Quality(unittest.TestCase):
    def test_payload_cannot_grant_pm_approval(self):
        from quality import decision

        g = project()
        proof = {"decision": "D001", "pm_approved": True}
        with self.assertRaisesRegex(ValueError, "scoped PM decision"):
            decision(g, "E01", proof)
        g["decisions"][0]["pm_approved"] = True
        decision(g, "E01", proof)

    def test_recheck_requires_triage(self):
        from unittest.mock import Mock

        from quality import quality_event

        repo = Mock(default="a" * 40)
        k = "E01-F01"
        req = {
            "key": "test",
            "actor": "qa",
            "target": k,
            "kind": "recheck",
            "payload": {"revision": repo.default, "passed": True},
            "evidence": "checked",
        }
        rows = {k: {"id": k, "status": "deferred"}}
        with self.assertRaisesRegex(ValueError, "triage"):
            quality_event(Mock(), repo, project(), rows, req, {}, False)

    def test_f7_precedes_pending_recheck(self):
        from publication import inventory

        g = project()
        k = "E01-F01"
        rows: dict = {key: {"status": "open"} for key in [*g["tasks"], "E01", k]}
        rows[k]["labels"] = ["rwp-finding", "qa-recheck"]
        triage = {"procedure": "C", "items": [k]}
        self.assertNotIn(triage, inventory(g, rows, {"ready": []})["due"])
        rows[k]["labels"].append("needs-replan")
        self.assertIn(triage, inventory(g, rows, {"ready": []})["due"])
