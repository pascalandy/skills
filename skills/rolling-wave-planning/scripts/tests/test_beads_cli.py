"""Public integration fixtures. Set RWP_BR_REQUIRED=1 to require the pinned CLI."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, text=True, capture_output=True, timeout=20
    ).stdout.strip()


class Live(unittest.TestCase):
    def setUp(self) -> None:
        if not shutil.which("br") and not os.getenv("RWP_BR_REQUIRED"):
            self.skipTest("requires br 0.7.6")
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "config", "user.email", "test@example.org")
        self.assertEqual(
            subprocess.check_output(
                ["br", "--version"], text=True, cwd=self.root, timeout=5
            ).strip(),
            "br 0.7.6",
        )

    def test_adaptor_probe(self) -> None:
        def br(*args: str, body: str = "", fail: bool = False) -> Any:
            result = subprocess.run(
                ["br", *args, "--actor", "coordinator", "--json"],
                check=False,
                cwd=self.root,
                input=body,
                text=True,
                capture_output=True,
                timeout=30,
                env={
                    k: v
                    for k, v in os.environ.items()
                    if not k.startswith(("BEADS_", "BR_"))
                },
            )
            self.assertEqual(bool(result.returncode), fail, result.stderr)
            if not fail:
                return json.loads(result.stdout)

        br("init", "--prefix", "acme")
        self.assertEqual(br("where")["path"], str(self.root / ".beads"))
        parent = []
        body = "l'été\n$(touch broken) à Montréal"
        for key in ("PROJECT", "W01", "E01", "E01-T01", "E01-T01-S1"):
            uid = br(
                "create",
                "--title",
                key,
                "-s",
                "deferred",
                "--external-ref",
                "rwp:ACME:" + key,
                "--description-file",
                "-",
                *parent,
                body=body,
            )["id"]
            parent = ["--parent", uid]
        leaf = uid
        task_id = br("show", leaf)[0]["parent"]
        br("create", "dup", "--external-ref", "rwp:ACME:PROJECT", fail=True)
        listing = br("list", "--all", "--limit", "0")
        self.assertEqual(
            (listing["total"], len(listing["issues"]), listing["has_more"]),
            (5, 5, False),
        )
        self.assertEqual(br("show", leaf)[0]["description"], body)
        self.assertFalse((self.root / "broken").exists())
        br("update", leaf, "-s", "open")
        other = br("create", "next", "--deps", "blocks:" + leaf)["id"]

        def ready() -> list:
            return [i["id"] for i in br("ready")]

        self.assertEqual(ready(), [leaf])
        # Epic closure checks children. A task has separate step requirements.
        epic = br("show", task_id)[0]["parent"]
        br("update", epic, "--type", "epic")
        br("close", epic, fail=True)
        br("close", leaf)
        self.assertEqual(ready(), [other])
        br("reopen", leaf)
        self.assertEqual(ready(), [leaf])
        br("sync", "--flush-only")
        target = self.root / "fresh"
        target.mkdir()
        git(target, "init", "-q")
        (target / ".beads").mkdir()
        for file in ("metadata.json", "config.yaml", "issues.jsonl"):
            shutil.copy(self.root / ".beads" / file, target / ".beads" / file)
        self.root = target
        br("sync", "--import-only")
        self.assertEqual(ready(), [leaf])
        child = br("show", leaf)[0]
        self.assertEqual(
            (child["parent"], child["external_ref"]), (task_id, "rwp:ACME:E01-T01-S1")
        )
        self.assertEqual(child["dependencies"][0]["dependency_type"], "parent-child")

    def test_adaptor_transport(self) -> None:
        from beads_cli import workspace

        with (
            patch.dict(os.environ, BEADS_DB=str(self.root / "wrong")),
            self.assertRaisesRegex(ValueError, "overrides"),
            workspace("ACME"),
        ):
            self.fail()
        with workspace("ACME") as br:
            desc = "l'été\n$(touch no)"
            uid = br.call(
                "create", "--title", "literal", "--description-file", "-", body=desc
            )["id"]
            self.assertEqual(br.show(uid)["description"], desc)
            self.assertFalse((br.root / "no").exists())
            files = br.flush()
            with (
                patch.object(
                    br,
                    "call",
                    return_value={"total": 2, "issues": [], "has_more": True},
                ),
                self.assertRaisesRegex(ValueError, "incomplete"),
            ):
                br.inventory()
        with workspace("ACME", files) as br:
            self.assertEqual(br.inventory()[uid]["description"], desc)

    def test_adaptor_apply(self) -> None:
        from beads_cli import workspace
        from beads_projection import apply_beads_changes
        from test_plan_graph import project

        g = project()
        with workspace("ACME") as br:
            prior = apply_beads_changes(br, g, {}, br.inventory(), release=("E01-T01",))
            uid = prior["bindings"]["E01-T01"]
            self.assertEqual([r["id"] for r in br.call("ready")], [uid])
            self.assertEqual(br.show(prior["bindings"]["E01-T01-S1"])["parent"], uid)
            files = br.flush()
        with workspace("ACME", files) as br:
            self.assertEqual(apply_beads_changes(br, g, prior, br.inventory()), prior)
            self.assertEqual(br.flush(), files)
            g["tasks"]["E01-T01"]["title"] = "D'été"
            apply_beads_changes(br, g, prior, br.inventory())
            self.assertEqual(br.show(uid)["title"], "D'été")

    def test_guarded_rewrite(self) -> None:
        from beads_cli import TextRefusal, workspace
        from beads_projection import apply_beads_changes, intent
        from project_graph import sha
        from test_plan_graph import project

        g = project()
        key = "E01-T02"
        g["tasks"][key]["after"] = "long " * 500
        with workspace("ACME") as br:
            prior = apply_beads_changes(br, g, {}, br.inventory())
            old = br.inventory()
            g["tasks"][key]["after"] = "short"
            with self.assertRaises(TextRefusal):
                apply_beads_changes(br, g, prior, old)
            g["decisions"].append(
                dict(
                    g["decisions"][0],
                    id="D002",
                    targets=[key],
                    field="description",
                    before_sha256=sha(prior["owned"][key]["description"].encode()),
                    after_sha256=sha(intent(g, prior)[key]["description"].encode()),
                )
            )
            apply_beads_changes(br, g, prior, br.inventory())
            uid = prior["bindings"][key]
            self.assertEqual(br.show(uid)["dependencies"], old[uid]["dependencies"])

    def test_adaptor_ready(self) -> None:
        from beads_cli import workspace
        from beads_projection import apply_beads_changes
        from execution import claim, reconcile
        from project_graph import wave_input
        from test_plan_graph import project

        g = project()
        k = "E01-T01"
        g["tasks"][k]["needs"] = [{"what": "French", "check": "test -f fr.json"}]
        w = g["waves"][0]
        w["validated_with"] = g["schema_version"]
        w["validation_sha256"] = wave_input(g, w)
        with workspace("ACME") as br:
            m = apply_beads_changes(br, g, {}, br.inventory())
            self.assertEqual(reconcile(br, g, m)["ready"], [k])

            def request(code: int) -> dict:
                head = str(code) * 40
                key = f"claim-{code}"
                auth = {
                    "sessions": {
                        "alice": {"live": True, "id": "s", "target": k, "request": key}
                    },
                    "proof": {
                        key: {
                            "evidence": key,
                            "executor": "alice",
                            "session": "s",
                            "request": key,
                            "target": k,
                            "head": head,
                            "check": "test -f fr.json",
                            "exit": code,
                        }
                    },
                }
                return claim(
                    br,
                    g,
                    m,
                    {
                        "target": k,
                        "executor": "alice",
                        "head": head,
                        "key": key,
                        "needs": [
                            {
                                "what": "French",
                                "check": "test -f fr.json",
                                "exit": code,
                                "evidence": key,
                            }
                        ],
                    },
                    head,
                    auth,
                )

            self.assertTrue(request(1)["held"])
            self.assertEqual(reconcile(br, g, m)["ready"], [])
            files = br.flush()
        with workspace("ACME", files) as br:
            self.assertEqual(reconcile(br, g, m, write=False)["holds"][k], ["needs"])
            self.assertEqual(request(0)["assignee"], "alice")
            self.assertEqual(request(0)["assignee"], "alice")
            self.assertEqual(reconcile(br, g, m)["ready"], [])


class Diff(unittest.TestCase):
    def test_adaptor_diff(self) -> None:
        from beads_projection import external, intent, plan_beads_changes
        from test_plan_graph import project

        g = project()
        owned = intent(g, {})
        ids = {k: "acme-" + str(i) for i, k in enumerate(owned)}
        observed = {
            ids[k]: {
                "id": ids[k],
                "title": v["title"],
                "description": v["description"],
                "issue_type": v["type"],
                "parent": ids.get(v["parent"]),
                "external_ref": external(g, k),
                "status": "open",
                "labels": [v["label"], "keep"],
                "dependencies": [
                    {"id": ids[d], "dependency_type": kind}
                    for d, kind in v["edges"].items()
                ],
            }
            for k, v in owned.items()
        }
        prior = {"bindings": ids, "owned": owned}
        observed["foreign"] = {"id": "foreign"}
        self.assertEqual(plan_beads_changes(g, prior, observed), [])
        task = observed[ids["E01-T01"]]
        task["assignee"] = "alice"
        for o in g["occurrences"]:
            if o["id"].startswith("E01-"):
                o["wave"] = "W02"
        with self.assertRaisesRegex(ValueError, "unsafe parent change"):
            plan_beads_changes(g, prior, observed)
        task["status"] = "closed"
        self.assertEqual(
            [op["field"] for op in plan_beads_changes(g, prior, observed)], ["parent"]
        )
        for o in g["occurrences"]:
            o["wave"] = "W01"
        g["tasks"]["E01-T01"]["title"] = "Rename"
        with self.assertRaisesRegex(ValueError, "closed history"):
            plan_beads_changes(g, prior, observed)
        task["status"] = "open"
        self.assertEqual(
            [op["field"] for op in plan_beads_changes(g, prior, observed)], ["title"]
        )
        g["tasks"]["E01-T01"]["after"] = "Different scope"
        with self.assertRaisesRegex(ValueError, "alice"):
            plan_beads_changes(g, prior, observed)
        del observed[ids["E01-T02"]]
        with self.assertRaisesRegex(ValueError, "identity"):
            plan_beads_changes(g, prior, observed)
