"""Public integration fixtures. Set RWP_BR_REQUIRED=1 to require the pinned CLI."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any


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
                cwd=self.root,
                check=False,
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
