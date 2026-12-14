"""Regression cases for the project graph and Beads lifecycle."""

import json
import tempfile
import unittest
from copy import deepcopy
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

    def test_terminal_waves_and_replacement_edges_survive_replanning(self):
        from publication import evolution

        old = project()
        for status in ("implemented", "dropped"):
            original = deepcopy(old)
            original["waves"][0].update(status=status, active=False)
            with self.assertRaisesRegex(ValueError, "terminal"):
                evolution(original, old, [])
        old["tasks"]["E01-T02"]["blocked_by"] = [{"id": "E01-QA1", "why": "gate"}]
        revised = deepcopy(old)
        revised["tasks"]["E01-QA2"] = dict(old["tasks"]["E01-QA1"], replaces="E01-QA1")
        edge = revised["tasks"]["E01-T02"]["blocked_by"]
        edge.clear()
        with self.assertRaisesRegex(ValueError, "E01-T02.*E01-QA2"):
            evolution(old, revised, [])
        no_successor = deepcopy(old)
        no_successor["tasks"]["E01-T02"]["blocked_by"] = []
        rejection = {
            "request": {"target": "E01-QA1"},
            "result": {"kind": "verdict", "verdict": "rejected"},
        }
        with self.assertRaisesRegex(ValueError, "E01-T02.*E01-QA1"):
            evolution(old, no_successor, [rejection])
        edge.append({"id": "E01-QA2", "why": "gate"})
        evolution(old, revised, [])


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

    def test_unmapped_triage_is_refused(self):
        extra = dict(self.issues[0], number=999, state="OPEN", stateReason="")
        self.issues.append(extra)
        for label in ("qa-finding", "discovery"):
            extra["labels"] = [label]
            with self.assertRaisesRegex(ValueError, "#999.*triage"):
                self.convert(export=True)
        extra["labels"] = ["unrelated"]
        self.convert(export=True)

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


class Scheduling(unittest.TestCase):
    def test_review_propagates_stops_and_reports_unresolved_waits(self):
        from project_graph import wave_input
        from publication import inventory

        g = project()
        w = g["waves"][0]
        w["validated_with"] = g["schema_version"]
        w["validation_sha256"] = wave_input(g, w)
        rows = {k: {"status": "open"} for k in [*g["tasks"], "E01"]}
        status = {"ready": [], "holds": {"E01-T01": ["stop"]}}
        self.assertIn({"procedure": "B"}, inventory(g, rows, status)["due"])
        status["holds"] = {"E01-T01": ["operator"]}
        result = inventory(g, rows, status)
        self.assertFalse(result["due"])
        self.assertTrue(
            any(
                item["id"] == "E01-T01" and "operator" in item["why"]
                for item in result["waits"]
            )
        )
        g["tasks"]["E01-T01"]["blocked_by"] = [{"id": "E01-QA1", "why": "must pass"}]
        g["tasks"]["E01-QA1"]["verifies"] = []
        w["validation_sha256"] = wave_input(g, w)
        self.assertIn(
            {"procedure": "B"}, inventory(g, rows, {"ready": ["E01-QA1"]})["due"]
        )

    def test_failed_needs_and_stopped_human_trigger_review(self):
        from project_graph import wave_input
        from publication import inventory

        g = project()
        w = g["waves"][0]
        w["validated_with"] = g["schema_version"]
        rows = {k: {"status": "open"} for k in [*g["tasks"], "E01"]}
        for executor, reason in (("agent", "needs"), ("human", "stop")):
            g["tasks"]["E01-T01"]["executor"] = executor
            w["validation_sha256"] = wave_input(g, w)
            status = {"ready": [], "holds": {"E01-T01": [reason]}}
            self.assertIn({"procedure": "B"}, inventory(g, rows, status)["due"])
            w["validation_sha256"] = "0" * 64
            self.assertNotIn({"procedure": "B"}, inventory(g, rows, status)["due"])

    def test_parked_and_dropped_membership_does_not_block_completion(self):
        from publication import inventory

        g = project()
        g["waves"][0].update(status="implemented", active=False)
        g["waves"][1].update(id="W800", epics=["E01", "E02"])
        g["epics"]["E02"] = deepcopy(g["epics"]["E01"])
        rows = {k: {"status": "closed"} for k in [*g["tasks"], "E01"]}
        rows["E02"] = {"status": "deferred"}
        for wid, state in (("W800", "draft"), ("W02", "dropped")):
            g["waves"][1].update(id=wid, status=state)
            result = inventory(g, rows, {"ready": []})
            self.assertEqual(
                (result["epic_count"], result["upcoming_epic_count"]), (1, 0)
            )
            self.assertTrue(result["complete"])
            rows["E01"]["status"] = "deferred"
            self.assertFalse(inventory(g, rows, {"ready": []})["complete"])
            rows["E01"]["status"] = "closed"


class HistoricalQA(unittest.TestCase):
    def test_dropping_qa_cannot_hide_a_record(self):
        from publication import evolution

        g = project()
        old = "E01-QA1"
        revised = deepcopy(g)
        revised["tasks"]["E01-QA2"] = dict(g["tasks"][old], replaces=old)
        for o in revised["occurrences"]:
            if o["id"] == old:
                o.update(state="dropped", reason="replaced")
        for kind in ("seed", "verdict"):
            event = {
                "request": {"target": old},
                "result": {"kind": kind, "verdict": "rejected"},
            }
            with self.assertRaisesRegex(ValueError, "recorded verdict"):
                evolution(g, revised, [event])

    def test_record_obligations_include_replaced_qa(self):
        from unittest.mock import Mock

        from project_graph import canonical
        from quality import epic_closable

        g = project()
        g["project"]["policy"]["record_pr"] = True
        old, new = "E01-QA1", "E01-QA2"
        g["tasks"][new] = dict(g["tasks"][old], replaces=old)
        g["occurrences"].append({"id": new, "wave": "W01", "state": "live"})
        rows = {k: {"status": "closed", "comments": []} for k in [*g["tasks"], "E01"]}
        event = {
            "seq": 0,
            "on": old,
            "request": {"target": old, "key": "attempt"},
            "result": {
                "kind": "verdict",
                "verdict": "rejected",
                "key": "attempt",
                "revision": "a" * 40,
            },
        }
        rows[old]["comments"].append(
            {"author": "coordinator", "text": "RWP " + canonical(event)}
        )
        self.assertIn(old + " record PR", epic_closable(g, rows, "E01", Mock()))

    def test_historical_record_requires_matching_verdict_and_revision(self):
        from unittest.mock import Mock

        from project_graph import canonical
        from quality import epic_closable, quality_event

        g = project()
        g["project"]["policy"]["record_pr"] = True
        qa = "E01-QA1"
        rows = {k: {"status": "closed", "comments": []} for k in [*g["tasks"], "E01"]}
        seed = {
            "seq": 0,
            "on": qa,
            "request": {"target": qa, "key": "legacy-45"},
            "result": {"kind": "seed", "verdict": "accepted", "number": 45},
        }
        rows[qa]["comments"].append(
            {"author": "coordinator", "text": "RWP " + canonical(seed)}
        )
        repo = Mock(default="b" * 40)
        pr = {
            "repository": "example/acme",
            "number": 4,
            "url": "https://github.com/example/acme/pull/4",
            "head": "a" * 40,
            "reviewed": "a" * 40,
            "merged": "b" * 40,
        }
        payload = {
            "verdict_key": "legacy-45",
            "revision": "a" * 40,
            "matches_evidence": True,
            "pr": pr,
        }
        request = {
            "actor": "recorder",
            "kind": "record-pr",
            "key": "qa-proof",
            "evidence": "verified",
            "target": qa,
            "payload": payload,
        }
        self.assertIn(qa + " record PR", epic_closable(g, rows, "E01", repo))
        with self.assertRaisesRegex(ValueError, "wrong QA record"):
            quality_event(
                Mock(),
                repo,
                g,
                rows,
                dict(request, payload=dict(payload, verdict_key="legacy-46")),
                {},
                False,
            )
        proof = quality_event(Mock(), repo, g, rows, request, {}, False)
        record = {"seq": 1, "on": qa, "request": request, "result": proof}
        rows[qa]["comments"].append(
            {"author": "coordinator", "text": "RWP " + canonical(record)}
        )
        missing = epic_closable(g, rows, "E01", repo)
        self.assertNotIn(qa + " record PR", missing)
        self.assertIn("independent final QA", missing)

    def test_historical_successor_keeps_the_original_fix_after_f7(self):
        from unittest.mock import Mock, patch

        from quality import reconcile_epics

        g = project()
        old, new, finding = "E01-QA1", "E01-QA2", "E01-F01"
        g["tasks"][new] = dict(g["tasks"][old], replaces=old)
        g["tasks"]["E01-T01"]["fixes"] = finding
        g["reports"][finding] = {"fix": "E01-T04"}
        events = [
            {
                "request": {"target": old},
                "result": {
                    "kind": "verdict",
                    "verdict": "rejected",
                    "findings": [finding],
                },
            },
            {
                "request": {"target": new},
                "result": {"kind": "verdict", "verdict": "accepted"},
            },
        ]
        rows = {old: {"status": "closed"}, "E01": {"status": "deferred"}}
        with (
            patch("quality.execution_snapshot", return_value=rows),
            patch("quality.ledger", return_value=events),
            patch("quality.epic_closable", return_value=["fresh final QA"]),
        ):
            verdict = reconcile_epics(Mock(), g, Mock())
            self.assertEqual(verdict["E01"], ["fresh final QA"])
            del g["tasks"]["E01-T01"]["fixes"]
            with self.assertRaisesRegex(ValueError, "missing fix"):
                reconcile_epics(Mock(), g, Mock())
