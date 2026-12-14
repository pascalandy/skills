"""Regression cases for the project graph and Beads lifecycle."""

import unittest

from test_plan_graph import project


class Planning(unittest.TestCase):
    def test_dropped_wave_requires_a_disposition_for_each_live_item(self):
        from project_graph import validate_project

        g = project()
        g["waves"][0].update(status="dropped", active=False)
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
