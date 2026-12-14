"""Regression cases for the project graph and Beads lifecycle."""

import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from test_plan_graph import project


class Planning(unittest.TestCase):
    def test_dropped_wave_requires_a_disposition_for_each_live_item(self):
        from project_graph import validate_project

        g = project()
        g["waves"][0].update(status="dropped", active=False)
        validate_project(g, published=True)  # Previously accepted, still readable.
        for item in g["occurrences"]:
            item.update(state="dropped", reason="Scope cancelled")
        validate_project(g)
        for item in g["occurrences"]:
            with self.subTest(key=item["id"]):
                item["state"] = "live"
                del item["reason"]
                with self.assertRaisesRegex(ValueError, f"W01:.*{item['id']}"):
                    validate_project(g)
                item.update(state="dropped", reason="Scope cancelled")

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

    def test_dropped_consumer_keeps_its_original_gate(self):
        from project_graph import successor_map

        g = project()
        task = "E01-T02"
        g["tasks"][task]["blocked_by"] = [{"id": "E01-QA1", "why": "gate"}]
        g["tasks"]["E01-QA2"] = dict(g["tasks"]["E01-QA1"], replaces="E01-QA1")
        item = next(o for o in g["occurrences"] if o["id"] == task)
        with self.assertRaisesRegex(ValueError, "rewrite all consumers"):
            successor_map(g)
        item.update(state="dropped", reason="out of scope")
        self.assertEqual(successor_map(g), {"E01-QA1": "E01-QA2"})

    def test_terminal_waves_and_replacement_edges_survive_replanning(self):
        from publication import evolution

        old = project()
        for status in ("implemented", "dropped"):
            original = deepcopy(old)
            original["waves"][0].update(status=status, active=False)
            with self.assertRaisesRegex(ValueError, "terminal"):
                evolution(original, old, [], "a" * 40)
        old["tasks"]["E01-T02"]["blocked_by"] = [{"id": "E01-QA1", "why": "gate"}]
        revised = deepcopy(old)
        revised["tasks"]["E01-QA2"] = dict(old["tasks"]["E01-QA1"], replaces="E01-QA1")
        edge = revised["tasks"]["E01-T02"]["blocked_by"]
        edge.clear()
        with self.assertRaisesRegex(ValueError, "E01-T02.*E01-QA2"):
            evolution(old, revised, [], "a" * 40)
        no_successor = deepcopy(old)
        no_successor["tasks"]["E01-T02"]["blocked_by"] = []
        rejection = {
            "request": {"target": "E01-QA1"},
            "result": {"kind": "verdict", "verdict": "rejected"},
        }
        with self.assertRaisesRegex(ValueError, "E01-T02.*E01-QA1"):
            evolution(old, no_successor, [rejection], "a" * 40)
        edge.append({"id": "E01-QA2", "why": "gate"})
        evolution(old, revised, [], "a" * 40)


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

    def test_migration_checks_the_original_wave_table_before_deactivation(self):
        summary = self.root / "01-project.md"
        original = summary.read_text()
        for status in ("dropped", "ready"):
            with self.subTest(status=status):
                summary.write_text(original.replace("ready (active)", status))
                with self.assertRaisesRegex(ValueError, "01-project.md:.*W02"):
                    self.convert(export=True)
        summary.write_text(original)
        self.assertFalse(self.convert(export=True)["waves"][0]["active"])

    def prepend_draft(self):
        summary = self.root / "01-project.md"
        summary.write_text(
            summary.read_text().replace(
                "| W02 | ready (active)", "| W01 | draft |\n| W02 | ready"
            )
        )
        self.path.write_text(self.path.read_text().replace("active: true\n", ""))

    def test_done_in_continued_epic(self):
        text = self.path.read_text()
        end = text.index("#### E04-T02")
        (self.path.parent / "W01-start.md").write_text(
            text[:end]
            .replace("W02", "W01")
            .replace("ready\nactive: true", "draft")
            .replace("State: todo", "State: done")
        )
        self.path.write_text(
            text[: text.index("### E04:")]
            + "### E04 (continued from W01)\n"
            + text[end:]
        )
        self.prepend_draft()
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

    def test_repeated_epic_preserves_counters_and_human_continuation(self):
        text = self.path.read_text()
        earlier = (
            text[: text.index("#### E04-T02")]
            .replace("W02", "W01")
            .replace("ready\nactive: true", "draft")
            .replace("E04-T01", "E04-T09")
            .replace("State: todo", "State: done")
            .replace("#41", "#99")
        )
        (self.path.parent / "W01-start.md").write_text(earlier)
        self.prepend_draft()
        text = self.path.read_text()
        self.assertEqual(self.convert()["epics"]["E04"]["next"]["task"], 10)
        human = text[: text.index("### E04:")].replace(
            "executor: agent", "executor: human"
        )
        human += "### E04 (continued from W01)\n- Executor: human\n"
        human += (
            text[text.index("#### E04-T01") :]
            .replace("Executor: agent", "Executor: human", 1)
            .replace("- Today:", "- Human: pat\n- Today:", 1)
        )
        self.path.write_text(human)
        self.assertEqual(self.convert()["epics"]["E04"]["executor"], "human")

    def test_carried_finding_is_mapped_once_by_exact_issue(self):
        text = self.path.read_text().replace(
            "- Today:", "- Fixes finding: #7\n- Today:", 1
        )
        self.path.write_text(text)
        end = text.index("#### E04-T02")
        (self.path.parent / "W01-start.md").write_text(
            text[:end]
            .replace("W02", "W01")
            .replace("ready\nactive: true", "draft")
            .replace("State: todo", "State: carried→W02")
        )
        self.prepend_draft()
        decisions = self.root / "decisions.md"
        first = decisions.read_text()
        decisions.write_text(
            first.replace("French", "Fix #7")
            + first.replace("D001", "D002").replace("French", "Fix #71")
        )
        summary = self.root / "01-project.md"
        summary.write_text(summary.read_text().replace("D002", "D003"))
        g = self.convert()
        self.assertEqual(list(g["reports"]), ["E04-F01"])
        self.assertEqual(g["reports"]["E04-F01"]["decision"], "D001")

    def test_legacy_dispositions_match_mapped_reports(self):
        self.path.write_text(
            self.path.read_text().replace(
                "- Today:", "- Fixes finding: #7\n- Today:", 1
            )
            + "\n## Discoveries\n- E04-T02, issue #80: off scope\n"
        )
        decisions = self.root / "decisions.md"
        text = decisions.read_text()
        decisions.write_text(
            text.replace("French", "Waive #7")
            + text.replace("D001", "D002").replace("French", "Drop #80")
        )
        summary = self.root / "01-project.md"
        summary.write_text(summary.read_text().replace("D002", "D003"))
        for n in (7, 80):
            self.issues.append(
                dict(
                    self.issues[0], number=n, state="CLOSED", stateReason="NOT_PLANNED"
                )
            )
        reports = self.convert(export=True)["reports"]
        self.assertEqual(reports["E04-F01"]["decision"], "D001")
        self.assertEqual(reports["E04-X01"]["decision"], "D002")
        decisions.write_text(
            decisions.read_text().replace("Drop #80", "Investigate #80")
        )
        with self.assertRaisesRegex(ValueError, "missing disposition"):
            self.convert(export=True)

    def test_open_triage_must_match_the_record_kind(self):
        task = next(i for i in self.issues if i["number"] == 41)
        for label in ("qa-finding", "discovery", "needs-replan"):
            task["labels"] = [label]
            with (
                self.subTest(label=label),
                self.assertRaisesRegex(ValueError, "#41.*triage"),
            ):
                self.convert(export=True)
        task["labels"] = []
        next(i for i in self.issues if i["number"] == 4)["labels"] = ["needs-replan"]
        self.convert(export=True)

    def test_dropped_qa_does_not_require_a_waiver(self):
        text = self.path.read_text()
        before, after = text.split("#### E04-QA1", 1)
        self.path.write_text(
            before
            + "#### E04-QA1"
            + after.replace("State: todo", "State: dropped", 1).replace(
                "- Procedure: qa", "- Reason: Epic dropped\n- Procedure: qa", 1
            )
        )
        issue = next(i for i in self.issues if i["number"] == 45)
        issue.update(state="CLOSED", stateReason="NOT_PLANNED")
        graph = self.convert(export=True)
        self.assertEqual(
            next(o for o in graph["occurrences"] if o["id"] == "E04-QA1")["state"],
            "dropped",
        )
        self.assertFalse(any(d.get("pm_approved") for d in graph["decisions"]))

    def test_done_task_cannot_be_seeded_as_a_drop(self):
        self.path.write_text(
            self.path.read_text().replace("State: todo", "State: done", 1)
        )
        decisions = self.root / "decisions.md"
        decisions.write_text(
            decisions.read_text()
            .replace("Decision: French", "Decision: replaced by #12")
            .replace("W02, E04", "E04-T01")
        )
        issue = next(i for i in self.issues if i["number"] == 41)
        for reason in ("DUPLICATE", "NOT_PLANNED"):
            issue.update(state="CLOSED", stateReason=reason)
            with (
                self.subTest(reason=reason),
                self.assertRaisesRegex(ValueError, "E04-T01:.*dropped"),
            ):
                self.convert(export=True)

    def test_completed_human_uses_designated_evidence(self):
        text = (
            self.path.read_text()
            .replace("executor: agent", "executor: human")
            .replace("Executor: agent", "Executor: human", 2)
        )
        self.path.write_text(
            text.replace("- Today:", "- Human: pat\n- Today:", 1).replace(
                "State: todo", "State: done", 1
            )
        )
        issue = next(i for i in self.issues if i["number"] == 41)
        issue.update(
            state="CLOSED",
            stateReason="COMPLETED",
            comments=[{"author": "pat", "date": "today", "body": "approved"}],
        )
        self.assertEqual(self.convert(export=True)["tasks"]["E04-T01"]["human"], "pat")
        issue["comments"][0]["author"] = "someone_else"
        with self.assertRaisesRegex(ValueError, "completion proof"):
            self.convert(export=True)

    def test_legacy_qa_output_survives_conversion_and_rendering(self):
        from projections import render_project

        field = "- Output after the QA issue is ready: "
        source = self.path.read_text()
        line = next(line for line in source.splitlines() if line.startswith(field))
        g = self.convert(export=True)
        brief = g["tasks"]["E04-QA1"]
        self.assertEqual(brief["output"], line.removeprefix(field))
        self.assertEqual(brief["evidence"], "report")
        self.assertIn(line, brief["legacy"])
        self.assertIn(
            brief["output"], render_project(g)["plan/waves/W02-languages.md"].decode()
        )
        self.path.write_text(source.replace(line + "\n", ""))
        self.assertNotIn("output", self.convert()["tasks"]["E04-QA1"])

    def test_unmapped_lines(self):
        text = self.path.read_text()
        for mark, line in [
            ("- Context:", "- Unknown QA output: relay"),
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
            with self.assertRaisesRegex(
                ValueError, "E04-QA1: missing or conflicting verdict"
            ):
                self.convert(export=True)
        for label in ("qa:accepted", "qa:rejected"):
            qa["labels"] = [label]
            self.convert(export=True)
        qa.update(state="open", stateReason="", labels=["qa:rejected", "qa:accepted"])
        with self.assertRaisesRegex(ValueError, "verdict"):
            self.convert(export=True)
        qa.update(state="closed")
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

        # Membership alone is inert. Actual work still has to close in Beads.
        g["waves"][0]["status"] = "dropped"
        g["reports"]["E01-F01"] = {"kind": "finding"}
        rows["E01-F01"] = {"status": "closed"}
        for k in [*g["tasks"], "E01-F01"]:
            with self.subTest(item=k):
                rows[k]["status"] = "deferred"
                self.assertFalse(inventory(g, rows, {"ready": []})["complete"])
                rows[k]["status"] = "closed"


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
                evolution(g, revised, [event], "a" * 40)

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

    def test_retry_permission_and_epic_permission_have_separate_counters(self):
        from quality import rejection_count

        def entry(kind, **fields):
            return {
                "request": {"target": "E01-QA1"},
                "result": dict(kind=kind, **fields),
            }

        events = [
            entry("verdict", verdict="rejected"),
            entry("candidate-qa", verdict="rejected"),
        ]
        retry = entry("permission", retry="c2")
        decision = entry("permission", retry=None)
        self.assertEqual(rejection_count([*events, retry], "E01", "verdict"), 1)
        self.assertEqual(rejection_count([*events, retry], "E01", "candidate-qa"), 0)
        self.assertEqual(rejection_count([*events, decision], "E01", "candidate-qa"), 1)
        self.assertEqual(rejection_count([*events, decision], "E01", "verdict"), 0)

    def test_seeded_rejection_counts_as_published_only(self):
        from quality import rejection_count

        events = [
            {
                "request": {"target": "E01-QA1"},
                "result": {"kind": "seed", "verdict": "rejected"},
            }
        ]
        self.assertEqual(rejection_count(events, "E01", "verdict"), 1)
        self.assertEqual(rejection_count(events, "E01", "candidate-qa"), 0)

    def test_old_epic_remains_with_its_work_and_qa_can_continue(self):
        from beads_projection import intent
        from project_graph import validate_project

        g = project()
        w2 = g["waves"][1]
        w2["epics"] = ["E01"]
        for o in g["occurrences"]:
            t = g["tasks"][o["id"]]
            o.update(
                state="done", snapshot=deepcopy(t), title=t["title"], revision="a" * 40
            )
        self.assertEqual(intent(g, {})["E01"]["parent"], "W01")
        w2.update(id="W800")
        self.assertEqual(intent(g, {})["E01"]["parent"], "W01")
        w2.update(id="W02", status="ready", goal="Continue", exit=["Done"])
        g["epics"]["E01"].update(exception="Approved split")
        g["epics"]["E01"]["next"]["qa"] = 3
        initial = g["tasks"]["E01-QA1"]
        g["tasks"]["E01-QA2"] = dict(initial, final=True)
        initial.update(final=False, verifies=["E01-T01"])
        g["tasks"]["W01-DEMO"]["blocked_by"] = [{"id": "E01-T01", "why": "completed"}]
        g["tasks"]["W02-DEMO"] = dict(
            g["tasks"]["W01-DEMO"],
            blocked_by=[{"id": k, "why": "later"} for k in ["E01-T02", "E01-T03"]],
        )
        for o in g["occurrences"]:
            if o["id"] in ("E01-T02", "E01-T03"):
                o.update(state="carried", destination="W02")
        for key in ("E01-T02", "E01-T03", "E01-QA2", "W02-DEMO"):
            g["occurrences"].append({"id": key, "wave": "W02", "state": "live"})
        validate_project(g, preparing="W01")
        g["tasks"]["E01-QA2"]["verifies"] = ["E01-T02", "E01-T03"]
        with self.assertRaisesRegex(ValueError, "final QA coverage"):
            validate_project(g, preparing="W01")

    def test_final_qa_in_later_wave_without_carried_task(self):
        from project_graph import validate_project

        g = project()
        g["waves"][1]["epics"] = ["E01"]
        for o in g["occurrences"]:
            if o["id"].startswith("E01-"):
                t = g["tasks"][o["id"]]
                o.update(
                    state="done",
                    snapshot=deepcopy(t),
                    title=t["title"],
                    revision="a" * 40,
                )
        g["epics"]["E01"]["next"]["qa"] += 1
        initial = g["tasks"]["E01-QA1"]
        g["tasks"]["E01-QA2"] = dict(initial, replaces="E01-QA1")
        occurrence = {"id": "E01-QA2", "wave": "W02", "state": "live"}
        g["occurrences"].append(occurrence)
        validate_project(g, preparing="W01")
        del g["tasks"]["E01-QA2"]["replaces"]
        initial["final"] = False
        validate_project(g, preparing="W01")
        g["waves"].append(dict(g["waves"][1], id="W03", slug="later"))
        g["project"]["next"]["wave"] = 4
        occurrence["wave"] = "W03"
        validate_project(g, preparing="W01")
        for wid, status in (("W03", "dropped"), ("W800", "draft")):
            g["waves"][-1].update(id=wid, status=status)
            occurrence["wave"] = wid
            with self.assertRaisesRegex(ValueError, "final QA coverage"):
                validate_project(g, preparing="W01")

    def test_numeric_decision_order(self):
        from project_graph import validate_project

        g = project()
        g["project"]["next"]["decision"] = 1001
        g["decisions"].extend(
            [
                dict(g["decisions"][0], id="D999"),
                dict(g["decisions"][0], id="D1000", supersedes="D999"),
            ]
        )
        validate_project(g)


class PublicationSafety(unittest.TestCase):
    def test_completed_snapshot_binds_brief_and_revision(self):
        from publication import evolution

        old = project()
        key = "E01-T02"
        base = "a" * 40
        for field in ("acceptance", "blocked_by", "revision", "unchanged"):
            g = deepcopy(old)
            brief = deepcopy(g["tasks"][key])
            item = next(o for o in g["occurrences"] if o["id"] == key)
            item.update(
                state="done", title=brief["title"], snapshot=brief, revision=base
            )
            if field == "unchanged":
                evolution(old, g, [], base)
                continue
            if field == "revision":
                item["revision"] = "b" * 40
            else:
                brief[field] = [] if field == "blocked_by" else ["wrong"]
            with (
                self.subTest(field=field),
                self.assertRaisesRegex(ValueError, "completion snapshot"),
            ):
                evolution(old, g, [], base)

    def test_recorded_verdict_waiver_cannot_erase_record_obligation(self):
        from unittest.mock import Mock

        from project_graph import canonical
        from quality import quality_event

        g = project()
        k = "E01-QA1"
        g["project"]["policy"]["record_pr"] = True
        g["decisions"][0].update(targets=[k], pm_approved=True)
        request = {
            "kind": "waive",
            "key": "waive",
            "target": k,
            "actor": "chef",
            "evidence": "approved",
            "payload": {"decision": "D001", "pm_approved": True},
        }
        for verdict in ("accepted", "rejected"):
            if verdict == "rejected":
                g["tasks"]["E01-QA2"] = dict(g["tasks"][k], replaces=k)
            event = {
                "seq": 0,
                "on": k,
                "request": {"target": k, "key": "v1"},
                "result": {"kind": "verdict", "key": "v1", "verdict": verdict},
            }
            rows = {
                k: {
                    "status": "closed",
                    "comments": [
                        {"author": "coordinator", "text": "RWP " + canonical(event)}
                    ],
                }
            }
            with (
                self.subTest(verdict=verdict),
                self.assertRaisesRegex(ValueError, "recorded verdict"),
            ):
                quality_event(
                    Mock(), Mock(), g, rows, request, {"coordinator": "chef"}, False
                )

    def test_accepted_decisions_follow_task_scope(self):
        from execution import qa_scope
        from project_graph import mandate_decisions, wave_input
        from projections import render_project

        g = project()
        key = "E01-T02"
        before = mandate_decisions(g, {key})
        original = qa_scope(g, "E01", [])
        wave = g["waves"][0]
        digest = wave_input(g, wave)
        link = b"[D002](../decisions.md#d002)"
        view = "plan/waves/W01-languages.md"
        decision: dict = dict(g["decisions"][0], id="D002", status="proposed")
        g["decisions"].append(decision)
        g["project"]["next"]["decision"] += 1
        self.assertEqual(mandate_decisions(g, {key}), before)
        self.assertEqual(qa_scope(g, "E01", []), original)
        decision["status"] = "accepted"
        for target in ("PROJECT", "W01", "E01", key, "E01-T01", "E01-T01-S1"):
            with self.subTest(target=target):
                decision["targets"] = [target]
                self.assertNotEqual(mandate_decisions(g, {key}), before)
                self.assertNotEqual(qa_scope(g, "E01", []), original)
                self.assertNotEqual(wave_input(g, wave), digest)
                self.assertIn(link, render_project(g)[view])
        decision["targets"] = ["W02"]
        self.assertEqual(mandate_decisions(g, {key}), before)
        self.assertEqual(qa_scope(g, "E01", []), original)
        self.assertEqual(wave_input(g, wave), digest)
        self.assertNotIn(link, render_project(g)[view])

    def test_verdict_requires_the_scope_at_claim(self):
        from unittest.mock import Mock

        from execution import qa_scope
        from project_graph import canonical
        from quality import quality_event

        g = project()
        key = "E01-QA1"
        claimed = qa_scope(g, "E01", [], key)
        claim = {
            "seq": 0,
            "on": key,
            "request": {"target": key, "key": "claim"},
            "result": {"kind": "claim", "scope": claimed},
        }
        comment = {"author": "coordinator", "text": "RWP " + canonical(claim)}
        rows = {key: {"comments": [comment]}}
        request = {
            "target": key,
            "key": "v1",
            "kind": "verdict",
            "actor": "qa",
            "evidence": "proof",
            "payload": {"revision": "a" * 40, "verdict": "accepted", "findings": []},
        }
        g["tasks"]["E01-T02"]["acceptance"] = ["New requirement"]
        with self.assertRaisesRegex(ValueError, "QA scope changed"):
            quality_event(Mock(), Mock(), g, rows, request, {}, True)

        # Intermediate QA covers only the named deliveries.
        g["tasks"][key].update(final=False, verifies=["E01-T01"])
        partial = qa_scope(g, "E01", [], key)
        g["tasks"]["E01-T02"]["acceptance"] = ["Other work"]
        self.assertEqual(partial, qa_scope(g, "E01", [], key))
        g["tasks"]["E01-T01"]["acceptance"] = ["Changed contract"]
        self.assertNotEqual(partial, qa_scope(g, "E01", [], key))

    def test_reopening_overlap_holds_only_conflicting_work(self):
        from execution import holds_for
        from project_graph import wave_input

        g = project()
        w = g["waves"][0]
        fix, successor = "E01-T01", "E01-T02"
        rows = {k: {"status": "open"} for k in [*g["tasks"], "E01"]}
        rows[successor].update(status="in_progress", assignee="alice")
        w["validated_with"] = g["schema_version"]
        for pattern, held in (("src/0", True), ("src/**", True), ("src/other", False)):
            g["tasks"][successor]["touches"] = [pattern]
            w["validation_sha256"] = wave_input(g, w)
            holds = holds_for(g, rows)
            self.assertEqual(fix in holds, held)
            self.assertEqual(holds[successor], ["taken"])
        rows[successor]["status"] = "closed"
        self.assertNotIn(fix, holds_for(g, rows))

    def test_reopening_overlap_survives_canonical_serialization(self):
        from execution import holds_for
        from project_graph import canonical
        from publication import prepare

        g = project()
        g["tasks"]["E01-T01"]["touches"] = ["src/**"]
        g["tasks"] = dict(reversed(g["tasks"].items()))
        prepare(g, "W01", True)
        rows: dict = {k: {"status": "open"} for k in [*g["tasks"], "E01"]}
        rows["E01-T02"].update(status="in_progress", assignee="alice")
        rows["E01-T03"].update(status="in_progress", assignee="bob")
        original = holds_for(g, rows)
        self.assertEqual(original, holds_for(json.loads(canonical(g)), rows))
        self.assertEqual(original["E01-T01"], ["overlap E01-T02", "overlap E01-T03"])
