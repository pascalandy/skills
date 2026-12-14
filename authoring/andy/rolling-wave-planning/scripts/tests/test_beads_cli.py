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

    def bootstrap(self, workflow: str = "standalone") -> Path:
        from publication import encode
        from test_plan_graph import CURRENT, project

        repo = self.root
        (repo / "plan").mkdir()
        (repo / "plan/00-business-case.md").write_bytes(b"BC")
        (repo / ".rwp.json").write_bytes(
            encode(
                {
                    "backend": "beads",
                    "minimum_reader": CURRENT,
                    "project": "ACME",
                    "plan_ref": "refs/heads/rwp/ACME",
                    "workflow": workflow,
                }
            )
        )
        git(repo, "add", "plan", ".rwp.json")
        git(repo, "commit", "-qm", "seed")
        remote = repo / "origin.git"
        git(repo, "init", "--bare", "-b", "main", str(remote))
        git(repo, "remote", "add", "origin", str(remote))
        git(repo, "push", "-q", "origin", "main")
        graph = repo / "plan/project.graph.json"
        graph.write_bytes(encode(project()))
        self.cli("--prepare-project", graph, "--wave", "W01")
        return graph

    def cli(
        self,
        mode: str,
        graph: Path,
        *flags: str,
        request: dict | None = None,
        fail: str = "",
    ) -> dict:
        from test_plan_graph import run_script

        result = run_script(
            mode,
            str(graph),
            *flags,
            input=json.dumps(request) if request else None,
            timeout=40,
        )
        self.assertEqual(result.returncode, 1 if fail else 0, result.stderr)
        if fail:
            self.assertEqual(result.stdout, "")
            self.assertIn(fail, result.stderr)
        return json.loads(result.stderr.splitlines()[-1] if fail else result.stdout)

    def opt_in_graph(self, workflow):
        from publication import encode
        from test_plan_graph import project

        root = self.root
        graph = root / "plan/project.graph.json"
        graph.parent.mkdir()
        (graph.parent / "00-business-case.md").write_bytes(b"BC")
        git(root, "init", "-q", "--bare", "-b", "main", "origin.git")
        git(root, "remote", "add", "origin", str(root / "origin.git"))
        g = project()

        def approve():
            graph.write_bytes(encode(g))
            self.cli("--prepare-project", graph, "--wave", "W01")
            git(root, "add", "plan")
            git(root, "commit", "-qm", "approve graph")
            git(root, "push", "-q", "origin", "main")
            return graph.read_bytes()

        stale = approve()
        g["tasks"]["E01-T01"]["acceptance"].append("Persist the choice")
        approved = approve()
        graph.rename(root / "saved")
        git(root, "add", "-u", "plan")
        (root / ".rwp.json").write_bytes(
            encode(
                {
                    "backend": "beads",
                    "project": "ACME",
                    "plan_ref": "refs/heads/rwp/ACME",
                    "minimum_reader": g["schema_version"],
                    "workflow": workflow,
                }
            )
        )
        git(root, "add", ".rwp.json")
        git(root, "commit", "-qm", "enable Beads")
        git(root, "commit", "--allow-empty", "-qm", "unrelated update")
        git(root, "push", "-q", "origin", "main")
        return graph, stale, approved

    def test_nachos_checks_approved_graph_at_reservation_and_staging(self):
        self.registry()
        graph, stale, approved = self.opt_in_graph("nachos")
        graph.write_bytes(stale)
        self.cli(
            "--stage-project", graph, "--expected-head", "absent", fail="approved graph"
        )
        self.assertFalse(git(self.root, "ls-remote", "origin", "refs/heads/rwp/*"))
        graph.write_bytes(approved)
        base = self.cli("--stage-project", graph, "--expected-head", "absent")["head"]
        graph.write_bytes(stale)
        self.cli(
            "--stage-project", graph, "--expected-head", base, fail="approved graph"
        )
        self.assertFalse(
            git(self.root, "ls-remote", "origin", "refs/heads/plan-review/*")
        )
        graph.write_bytes(approved)
        self.assertIn(
            "candidate", self.cli("--stage-project", graph, "--expected-head", base)
        )

    def test_opt_in_uses_last_approved_graph(self):
        root = self.root
        graph, stale, approved = self.opt_in_graph("standalone")
        graph.write_bytes(stale)
        self.cli(
            "--publish-project",
            graph,
            "--expected-head",
            "absent",
            fail="approved graph",
        )
        self.assertFalse(git(root, "ls-remote", "origin", "refs/heads/rwp/*"))
        graph.write_bytes(approved)
        published = self.cli("--publish-project", graph, "--expected-head", "absent")
        fresh = root / "fresh"
        git(root, "clone", "-q", "-b", "rwp/ACME", str(root / "origin.git"), str(fresh))
        self.assertEqual((fresh / "plan/project.graph.json").read_bytes(), approved)
        self.assertEqual(self.cli("--route-project", fresh)["head"], published["head"])

    def test_adaptor_publish(self) -> None:
        graph = self.bootstrap()
        initial = ("--expected-head", "absent")
        preview = self.cli("--publish-project", graph, *initial, "--dry-run")
        self.assertFalse(preview["agent_ready"])
        self.assertEqual(preview["ready"], [])
        self.assertTrue(preview["operations"])
        self.assertFalse(git(self.root, "ls-remote", "origin", "refs/heads/rwp/*"))
        result = self.cli("--publish-project", graph, *initial)
        head = result["head"]
        self.assertEqual(result["ready"], ["E01-T01"])
        self.cli("--publish-project", graph, *initial, fail="stale")
        fresh = self.root / "fresh"
        git(
            self.root,
            "clone",
            "-q",
            "-b",
            "rwp/ACME",
            str(self.root / "origin.git"),
            str(fresh),
        )
        path = fresh / "plan/project.graph.json"
        pin = ("--expected-head", head)
        self.assertEqual(self.cli("--project-ready", path, *pin)["ready"], ["E01-T01"])
        self.assertNotIn("changes", self.cli("--publish-project", path, *pin))
        file = fresh / ".beads/issues.jsonl"
        file.write_bytes(file.read_bytes() + b"\n")
        self.cli("--project-ready", path, *pin, fail="dirty projection")

    def registry(self) -> tuple[Path, dict]:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name).resolve() / "registry.json"
        patcher = patch.dict(os.environ, RWP_REGISTRY=str(path))
        patcher.start()
        self.addCleanup(patcher.stop)
        log = path.with_suffix(".jsonl")
        log.write_text("")
        log.chmod(0o600)
        auth = {
            "project": "ACME",
            "coordinator": "chef",
            "session_log": str(log),
            "sessions": {},
            "proofs": {},
        }
        path.write_text(json.dumps(auth))
        path.chmod(0o600)
        return path, auth

    def test_reviewed_publication(self) -> None:
        path, auth = self.registry()
        graph = self.bootstrap("nachos")
        self.cli("--publish-project", graph, "--expected-head", "absent", fail="stage")
        reserve = self.cli("--stage-project", graph, "--expected-head", "absent")
        git(
            self.root,
            "commit",
            "--allow-empty",
            "-qm",
            "unrelated change during planning",
        )
        git(self.root, "push", "origin", "main")
        preview = self.cli(
            "--stage-project", graph, "--expected-head", reserve["head"], "--dry-run"
        )
        self.assertFalse(preview["agent_ready"])
        self.assertEqual(preview["ready"], [])
        self.assertNotIn({"procedure": "hand-off"}, preview.get("due", []))
        self.assertFalse(any(w["agent_ready"] for w in preview.get("waves", [])))
        self.assertFalse(
            git(self.root, "ls-remote", "origin", "refs/heads/plan-review/*")
        )
        stage = self.cli("--stage-project", graph, "--expected-head", reserve["head"])
        self.assertEqual(
            git(self.root, "rev-parse", stage["candidate"] + "^"), reserve["head"]
        )
        self.assertFalse(stage["agent_ready"])
        self.cli(
            "--project-ready",
            graph,
            "--expected-head",
            reserve["head"],
            fail="unapproved",
        )
        head = stage["candidate"]
        git(self.root, "push", "origin", head + ":refs/heads/rwp/ACME")
        auth["plan_review"] = {
            "head": head,
            "candidate": head,
            "reviews": [2, 1],
            "checks": True,
            "signoff": True,
            "judgment": True,
            "merged": True,
        }
        path.write_text(json.dumps(auth))
        self.cli("--publish-project", graph, "--expected-head", head, fail="gates")
        auth["plan_review"]["reviews"] = [1, 2]
        path.write_text(json.dumps(auth))
        self.assertTrue(
            self.cli("--publish-project", graph, "--expected-head", head)["agent_ready"]
        )
        self.assertEqual(self.cli("--route-project", self.root)["head"], head)

        request = {
            "key": "claim",
            "target": "E01-T01",
            "executor": "alice",
            "head": head,
            "needs": [],
        }
        auth["sessions"]["alice"] = {
            "id": "s",
            "live": True,
            "target": "E01-T01",
            "request": "claim",
        }
        path.write_text(json.dumps(auth))
        flags = ("--expected-head", head, "--session-log", auth["session_log"])
        claim = self.cli("--claim-project", graph, *flags, request=request)
        self.assertEqual(
            self.cli("--claim-project", graph, *flags, request=request)["head"],
            claim["head"],
        )
        self.cli(
            "--claim-project",
            graph,
            *flags,
            request=dict(request, key="stale"),
            fail="stale request",
        )

        self.head = claim["head"]
        self.auth, self.registry_path, self.graph = auth, path, graph
        result = self.event(
            "E01-T01", "alice", "step", {"step": "E01-T01-S1", "commit": "a" * 40}
        )
        replay = self.cli(
            "--record-event",
            graph,
            "--expected-head",
            claim["head"],
            request=self.request,
        )
        self.assertEqual(replay["result"], result["result"])

    def test_nachos_failed_stage_and_abandon(self):
        from argparse import Namespace

        from plan_ref import Repo
        from publication import run_project

        path, auth = self.registry()
        review = path.with_name(path.name + ".review")
        graph = self.bootstrap("nachos")
        args = Namespace(
            project_mode="stage-project",
            path=str(graph),
            dry_run=False,
            expected_head="absent",
            issue_export=None,
            timeout=30,
        )

        def failed_push():
            with (
                patch.object(Repo, "push", side_effect=ValueError("offline")),
                self.assertRaisesRegex(ValueError, "offline"),
            ):
                run_project(args)

        failed_push()
        self.assertEqual(
            json.loads(review.read_bytes())["reserving"],
            git(self.root, "rev-parse", "HEAD"),
        )
        base = args.expected_head = run_project(args)["head"]
        reserved = review.read_bytes()
        failed_push()
        self.assertEqual(review.read_bytes(), reserved)
        candidate = run_project(args)["candidate"]
        self.assertEqual(json.loads(review.read_bytes())["baseline"], base)
        auth["abandon_review"] = {"candidate": "other", "base": base, "merged": False}
        path.write_text(json.dumps(auth))
        with self.assertRaisesRegex(ValueError, "pending"):
            run_project(args)
        auth["abandon_review"]["candidate"] = candidate
        path.write_text(json.dumps(auth))
        args.dry_run = True
        run_project(args)
        self.assertEqual(json.loads(review.read_bytes())["pending"], candidate)
        args.dry_run = False
        self.assertFalse(run_project(args)["agent_ready"])
        self.assertEqual(review.read_bytes(), reserved)
        g = json.loads(graph.read_text())
        g["waves"][1]["title"] = "Revised draft"
        graph.write_text(json.dumps(g))
        new = run_project(args)["candidate"]
        self.assertNotEqual(new, candidate)
        git(self.root, "push", "origin", new + ":refs/heads/rwp/ACME")
        auth["abandon_review"]["candidate"] = new
        path.write_text(json.dumps(auth))
        args.expected_head = new
        with self.assertRaisesRegex(ValueError, "pending"):
            run_project(args)

    def test_nachos_reservation_survives_interruption(self):
        from argparse import Namespace

        from plan_ref import Repo
        from publication import run_project

        self.registry()
        graph = self.bootstrap("nachos")
        args = Namespace(
            project_mode="stage-project",
            path=str(graph),
            dry_run=False,
            expected_head="absent",
            issue_export=None,
            timeout=30,
        )
        push = Repo.push

        def interrupt(repo, *args, **kwargs):
            push(repo, *args, **kwargs)
            raise InterruptedError("lost after reserve")

        with patch.object(Repo, "push", interrupt), self.assertRaises(InterruptedError):
            run_project(args)
        base = git(self.root, "rev-parse", "HEAD")
        git(self.root, "commit", "--allow-empty", "-qm", "another delivery")
        git(self.root, "push", "origin", "main")
        self.assertEqual(run_project(args)["head"], base)
        args.expected_head = base
        self.assertEqual(run_project(args)["base"], base)

    def test_nachos_source_changed_after_review(self):
        from project_graph import sha
        from publication import encode

        path, auth = self.registry()
        graph = self.bootstrap("nachos")
        reserve = self.cli("--stage-project", graph, "--expected-head", "absent")

        def merge(base):
            staged = self.cli("--stage-project", graph, "--expected-head", base)
            head = staged["candidate"]
            git(self.root, "push", "origin", head + ":refs/heads/rwp/ACME")
            auth["plan_review"] = {
                "head": head,
                "candidate": head,
                "reviews": [1, 2],
                "signoff": True,
                "checks": True,
                "judgment": True,
                "merged": True,
            }
            path.write_text(json.dumps(auth))
            return head

        first = merge(reserve["head"])
        source = graph.parent / "00-business-case.md"
        source.write_bytes(b"New approved scope")
        git(self.root, "add", "plan/00-business-case.md")
        git(self.root, "commit", "-qm", "update business case")
        git(self.root, "push", "origin", "main")
        recovery = self.cli("--publish-project", graph, "--expected-head", first)
        self.assertFalse(recovery["agent_ready"])
        self.assertEqual(recovery["ready"], [])
        self.assertEqual(recovery["recovery_base"], first)
        self.cli("--project-ready", graph, "--expected-head", first, fail="unapproved")
        g = json.loads(graph.read_bytes())
        g["project"]["source_sha256"] = sha(source.read_bytes())
        graph.write_bytes(encode(g))
        self.cli("--prepare-project", graph, "--wave", "W01")
        second = merge(first)
        self.cli("--project-ready", graph, "--expected-head", second, fail="unapproved")
        self.assertTrue(
            self.cli("--publish-project", graph, "--expected-head", second)[
                "agent_ready"
            ]
        )

    def test_resolve_imported_stop_independently(self):
        from project_graph import sha
        from publication import encode

        self.registry_path, self.auth = self.registry()
        self.graph = self.bootstrap()
        g = json.loads(self.graph.read_bytes())
        key = "E01-T01"
        issue = {
            "number": 41,
            "state": "open",
            "state_reason": None,
            "title": "Picker",
            "body": "Task",
            "labels": ["0-impediment", "feature"],
            "assignees": [],
            "prs": [],
            "comments": [],
        }
        archive = self.root / "history.json"
        archive.write_bytes(
            encode(
                {
                    "repository": "example/acme",
                    "head": "a" * 40,
                    "complete": True,
                    "issues": [issue],
                }
            )
        )
        g["migration"] = {
            "issues": {key: 41},
            "states": {key: "todo"},
            "source": {},
            "indexes": {},
            "head": "a" * 40,
            "preview_only": False,
            "export_sha256": sha(archive.read_bytes()),
        }
        self.graph.write_bytes(encode(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        initial = self.cli(
            "--publish-project",
            self.graph,
            "--expected-head",
            "absent",
            "--issue-export",
            str(archive),
        )
        self.head = initial["head"]
        self.assertIn("stop", initial["holds"][key])
        uid = json.loads(git(self.root, "show", self.head + ":plan/publication.json"))[
            "bindings"
        ][key]
        self.event(key, "chef", "hold", {"reason": "separate hold"})
        self.event(
            key, "alice", "resolve-impediment", {"reason": "done"}, fail="Coordinator"
        )
        outcome = self.event(
            key, "chef", "resolve-impediment", {"reason": "upstream restored"}
        )
        self.assertEqual(outcome["holds"][key], ["operator"])
        self.assertEqual(
            self.event(key, "chef", "resume", {"reason": "approved"})["ready"], [key]
        )
        self.assertEqual(self.assign(key, "alice")["result"]["bead"], uid)

    def test_seed_closed_reports_and_waiver(self):
        from beads_cli import workspace
        from beads_projection import apply_beads_changes, execution_snapshot
        from execution import last, ledger
        from project_graph import sha
        from publication import encode, seed
        from test_plan_graph import project

        g = project()
        qa = "E01-QA1"
        g["decisions"][0].update(
            targets=[qa], pm_approved=True, consequences="PM approved waiver"
        )
        for prefix, kind in (("X", "discovery"), ("F", "finding")):
            g["epics"]["E01"]["next"][kind] = 2
            g["reports"]["E01-" + prefix + "01"] = {
                "kind": kind,
                "origin": "E01-T01",
                "epic": "E01",
                "wave": "W01",
                "evidence": "legacy",
                "decision": "D001",
            }
        refs = {
            qa: 1,
            "E01-F01": 2,
            "E01-X01": 3,
            "E01-T01": 4,
            "E01-T02": 5,
            "E01-T03": 6,
        }
        issues = [
            {
                "number": n,
                "title": k,
                "body": "",
                "state": "closed",
                "state_reason": "not_planned" if k == qa else "completed",
                "comments": [],
                "prs": [],
                "labels": [],
                "assignees": [],
            }
            for k, n in refs.items()
        ]
        archive = self.root / "export.json"
        archive.write_bytes(
            encode(
                {
                    "repository": "example/acme",
                    "head": "a" * 40,
                    "complete": True,
                    "issues": issues,
                }
            )
        )
        g["migration"] = {
            "issues": refs,
            "states": {},
            "source": {},
            "indexes": {},
            "head": "a" * 40,
            "preview_only": False,
            "export_sha256": sha(archive.read_bytes()),
        }
        with workspace("ACME") as br:
            apply_beads_changes(br, g, {}, br.inventory())
            seed(br, g, archive)
            rows = execution_snapshot(g, br.inventory())
            self.assertEqual([rows[k]["status"] for k in refs], ["closed"] * len(refs))
            self.assertEqual(last(ledger(rows), qa, "waive")["kind"], "waive")

        g["decisions"][0].pop("pm_approved")
        next(o for o in g["occurrences"] if o["id"] == qa).update(
            state="dropped", reason="Epic dropped"
        )
        with workspace("ACME") as br:
            apply_beads_changes(br, g, {}, br.inventory())
            seed(br, g, archive)
            rows = execution_snapshot(g, br.inventory())
            self.assertEqual(last(ledger(rows), qa, "drop", "waive")["kind"], "drop")

    def test_retry_keeps_epic_replan_label(self):
        from beads_cli import workspace
        from beads_projection import apply_beads_changes, execution_snapshot, update
        from plan_ref import Repo
        from quality import quality_event
        from test_plan_graph import project

        g = project()
        g["decisions"][0]["pm_approved"] = True
        with workspace("ACME") as br:
            m = apply_beads_changes(br, g, {}, br.inventory())
            uid = m["bindings"]["E01"]
            update(br, uid, "--add-label", "needs-replan")
            payload = {"decision": "D001", "pm_approved": True, "retry": "candidate-2"}
            req = {
                "key": "allow",
                "target": "E01",
                "kind": "permission",
                "actor": "chef",
                "evidence": "decision",
                "payload": payload,
            }
            repo = Repo(self.root, 30)
            quality_event(
                br,
                repo,
                g,
                execution_snapshot(g, br.inventory()),
                req,
                {"coordinator": "chef"},
                False,
            )
            self.assertIn("needs-replan", br.show(uid)["labels"])
            del payload["retry"]
            quality_event(
                br,
                repo,
                g,
                execution_snapshot(g, br.inventory()),
                req,
                {"coordinator": "chef"},
                False,
            )
            self.assertNotIn("needs-replan", br.show(uid)["labels"])

    def test_seeded_successor_closes_rejected_gate(self):
        from beads_cli import workspace
        from beads_projection import apply_beads_changes
        from plan_ref import Repo
        from project_graph import sha
        from publication import encode, seed
        from quality import reconcile_epics
        from test_plan_graph import project

        g = project()
        old, new = "E01-QA1", "E01-QA2"
        g["tasks"][new] = dict(g["tasks"][old], replaces=old)
        g["occurrences"].append({"id": new, "wave": "W01", "state": "live"})
        g["epics"]["E01"]["next"]["qa"] += 1
        refs = {k: i + 1 for i, k in enumerate(g["tasks"]) if k != "W01-DEMO"}
        archive = self.root / "records.json"
        for state in ("open", "closed"):
            issues = [
                {
                    "number": n,
                    "title": key,
                    "body": "",
                    "state": state if key == old else "closed",
                    "state_reason": None,
                    "comments": [],
                    "prs": [],
                    "assignees": [],
                    "labels": ["qa:rejected"]
                    if key == old
                    else ["qa:accepted"]
                    if key == new
                    else [],
                }
                for key, n in refs.items()
            ]
            archive.write_bytes(
                encode(
                    {
                        "repository": "example/acme",
                        "head": "a" * 40,
                        "complete": True,
                        "issues": issues,
                    }
                )
            )
            g["migration"] = {
                "issues": refs,
                "states": {},
                "source": {},
                "indexes": {},
                "head": "a" * 40,
                "preview_only": False,
                "export_sha256": sha(archive.read_bytes()),
            }
            with self.subTest(state=state), workspace("ACME") as br:
                m = apply_beads_changes(br, g, {}, br.inventory())
                seed(br, g, archive)
                reconcile_epics(br, g, Repo(self.root, 30))
                self.assertEqual(br.show(m["bindings"][old])["status"], "closed")

    def test_manual_block_prevents_human_step_and_completion(self):
        from beads_cli import workspace
        from beads_projection import apply_beads_changes
        from events import record_event
        from plan_ref import Repo
        from project_graph import canonical, sha
        from publication import prepare
        from test_plan_graph import project

        g = project()
        key = "E01-T01"
        g["waves"][0]["executor"] = g["epics"]["E01"]["executor"] = "human"
        g["tasks"][key].update(executor="human", human="pat")
        prepare(g, "W01", True)
        repo = Repo(self.root, 30)
        repo.head = "a" * 40
        with workspace("ACME") as br:
            m = apply_beads_changes(br, g, {}, br.inventory())
            other = br.call("create", "Manual prerequisite")["id"]

            def send(kind, payload):
                request = {
                    "target": key,
                    "actor": "pat",
                    "key": payload.get("step", kind),
                    "kind": kind,
                    "payload": payload,
                    "evidence": "approved",
                }
                proof = {"head": repo.head, "sha256": sha(canonical(request).encode())}
                return record_event(
                    br, g, m, request, {"proofs": {request["key"]: proof}}, repo
                )

            br.call("dep", "add", m["bindings"][key], other, "--type", "blocks")
            step = {"step": key + "-S1", "commit": "a" * 40}
            with self.assertRaisesRegex(ValueError, "prerequisite"):
                send("step", step)
            br.call("close", other, "--reason", "done")
            send("step", step)
            send("step", dict(step, step=key + "-S2"))
            br.call("reopen", other)
            with self.assertRaisesRegex(ValueError, "prerequisite"):
                send("complete", {"outcome": "done", "accepted": True})

    def test_concurrent_bootstrap(self) -> None:
        from concurrent.futures import ThreadPoolExecutor

        from test_plan_graph import run_script

        graph = self.bootstrap()

        def publish(_: int):
            return run_script(
                "--publish-project", str(graph), "--expected-head", "absent", timeout=45
            )

        with ThreadPoolExecutor(2) as pool:
            responses = list(pool.map(publish, range(2)))
        self.assertEqual(sorted(r.returncode for r in responses), [0, 1])
        accepted = next(
            json.loads(r.stdout)["head"] for r in responses if r.returncode == 0
        )
        self.assertEqual(self.cli("--route-project", self.root)["head"], accepted)

    def start(self) -> None:
        self.registry_path, self.auth = self.registry()
        self.graph = self.bootstrap()
        self.head = self.cli(
            "--publish-project", self.graph, "--expected-head", "absent"
        )["head"]

    def assign(self, key: str, actor: str, *, fail: str = "") -> dict:
        request = {
            "key": key + "-" + actor + "-" + self.head,
            "target": key,
            "executor": actor,
            "head": self.head,
            "needs": [],
        }
        self.auth["sessions"][actor] = {
            "live": True,
            "target": key,
            "id": "session-" + actor,
            "request": request["key"],
        }
        self.registry_path.write_text(json.dumps(self.auth))
        data = self.cli(
            "--claim-project",
            self.graph,
            "--expected-head",
            self.head,
            "--session-log",
            self.auth["session_log"],
            request=request,
            fail=fail,
        )
        if not fail:
            self.head = data["head"]
        return data

    def event(
        self,
        key: str,
        actor: str,
        kind: str,
        payload: dict,
        fail: str = "",
        *,
        needs: list | None = None,
    ) -> dict:
        from project_graph import canonical, sha

        self.request = {
            "key": kind + "-" + key + "-" + self.head,
            "target": key,
            "actor": actor,
            "kind": kind,
            "payload": payload,
            "evidence": "https://example.org/run",
        }
        if needs is not None:
            self.request["needs"] = needs
        self.auth["proofs"][self.request["key"]] = {
            "head": self.head,
            "sha256": sha(canonical(self.request).encode()),
        }
        self.registry_path.write_text(json.dumps(self.auth))
        data = self.cli(
            "--record-event",
            self.graph,
            "--expected-head",
            self.head,
            *(["--session-log", self.auth["session_log"]] if needs is not None else []),
            request=self.request,
            fail=fail,
        )
        if not fail:
            self.head = data["head"]
        return data

    def pr(self, n: int) -> dict:
        return {
            "pr": {
                "repository": "example/acme",
                "number": n,
                "url": f"https://github.com/example/acme/pull/{n}",
                "head": "e" * 40,
                "reviewed": "e" * 40,
                "merged": git(self.root, "rev-parse", "HEAD"),
            }
        }

    def test_human_needs_per_event(self):
        from publication import encode
        from test_plan_graph import project

        self.registry_path, self.auth = self.registry()
        self.graph = self.bootstrap()
        g = project()
        key = "E01-T01"
        check = {"what": "Signoff", "check": "test -f approved.txt"}
        g["waves"][0]["executor"] = g["epics"]["E01"]["executor"] = "human"
        g["tasks"][key].update(executor="human", human="pat", needs=[check])
        self.graph.write_bytes(encode(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        self.head = self.cli(
            "--publish-project", self.graph, "--expected-head", "absent"
        )["head"]
        for n in (1, 2, 3):
            kind = "step" if n < 3 else "complete"
            payload = (
                {"step": key + f"-S{n}", "commit": "e" * 40}
                if n < 3
                else {"outcome": "checked", "accepted": True}
            )
            request = f"{kind}-{key}-{self.head}"
            self.auth["sessions"]["pat"] = {
                "id": "pat-run",
                "live": True,
                "target": key,
                "request": request,
            }
            self.event(key, "pat", kind, payload, fail="needs")

            cases = [
                ("failed", "pat", 1, "failed needs"),
                ("wrong", "alice", 0, "untrusted needs"),
            ]
            if n > 1:
                cases.append(("ok1", "pat", 0, "untrusted needs"))
            cases.append((f"ok{n}", "pat", 0, ""))
            for token, actor, code, error in cases:
                proof = {
                    "evidence": token,
                    "executor": actor,
                    "session": "pat-run",
                    "request": request,
                    "target": key,
                    "head": self.head,
                    "check": check["check"],
                    "exit": code,
                }
                Path(self.auth["session_log"]).write_text(json.dumps(proof) + "\n")
                self.event(
                    key,
                    "pat",
                    kind,
                    payload,
                    fail=error,
                    needs=[dict(check, exit=code, evidence=token)],
                )

    def test_human_completion_respects_validation_and_gates(self):
        from publication import encode
        from test_plan_graph import project

        self.registry_path, self.auth = self.registry()
        self.graph = self.bootstrap()
        g = project()
        g["waves"][0]["executor"] = g["epics"]["E01"]["executor"] = "human"
        first, second = "E01-T01", "E01-T02"
        for key in (first, second):
            g["tasks"][key].update(executor="human", human="pat")
        self.graph.write_bytes(encode(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        self.head = self.cli(
            "--publish-project", self.graph, "--expected-head", "absent"
        )["head"]
        proof = {"outcome": "checked", "accepted": True}
        self.event(second, "pat", "complete", proof, fail="prerequisite")
        steps = [{"step": first + f"-S{n}", "commit": str(n) * 40} for n in (1, 2)]
        self.event(first, "alice", "step", steps[0], fail="designated")
        self.event(first, "pat", "step", steps[1], fail="order")
        self.event(first, "pat", "step", steps[0])
        self.event(first, "pat", "complete", proof, fail="unfinished steps")
        self.event(first, "pat", "step", steps[1])
        self.event(first, "pat", "complete", proof)
        self.event(second, "pat", "complete", proof)

    def test_discovery_triage_preserves_evidence(self):
        from beads_cli import TRACKED, workspace
        from beads_projection import execution_snapshot
        from plan_ref import Repo
        from publication import encode

        self.start()
        report = self.event(
            "E01-T01",
            "chef",
            "discovery",
            {"summary": "A much longer explanation of this discovery"},
        )["result"]
        key = report.pop("id")
        g = json.loads(self.graph.read_bytes())
        g["epics"]["E01"]["next"]["discovery"] += 1
        g["project"]["next"]["decision"] += 1
        g["decisions"].append(
            dict(g["decisions"][0], id="D002", targets=[key], status="proposed")
        )
        g["reports"][key] = dict(report, decision="D002")

        def publish(fail=""):
            self.graph.write_bytes(encode(g))
            self.cli("--prepare-project", self.graph, "--wave", "W01")
            return self.cli(
                "--publish-project", self.graph, "--expected-head", self.head, fail=fail
            )

        publish("accepted triage")
        g["decisions"][-1]["status"] = "accepted"
        g["reports"][key]["evidence"] += "/forged"
        publish("report evidence")
        g["reports"][key]["evidence"] = report["evidence"]
        result = publish()
        self.assertFalse(
            any(
                op["key"] == key and op["field"] == "description"
                for op in result["operations"]
            )
        )
        repo = Repo(self.root, 30)
        repo.fetch()
        with workspace("ACME", repo.files(repo.head, *TRACKED)) as br:
            row = execution_snapshot(g, br.inventory())[key]
            self.assertEqual(row["status"], "closed")
            self.assertEqual(row["description"], "- Evidence: " + report["evidence"])

    def test_registry_must_match_project_for_claim_event_and_replay(self):
        self.start()
        key = "E01-T01"
        self.auth["project"] = "OTHER"
        self.assign(key, "alice", fail="registry")
        self.assertEqual(self.cli("--route-project", self.root)["head"], self.head)
        self.auth["project"] = "ACME"
        self.assign(key, "alice")
        step = {"step": key + "-S1", "commit": "1" * 40}
        self.auth["project"] = "OTHER"
        self.event(key, "alice", "step", step, fail="registry")
        self.assertEqual(self.cli("--route-project", self.root)["head"], self.head)
        self.auth["project"] = "ACME"
        base = self.head
        self.event(key, "alice", "step", step)
        self.auth["project"] = "OTHER"
        self.registry_path.write_text(json.dumps(self.auth))
        self.cli(
            "--record-event",
            self.graph,
            "--expected-head",
            base,
            request=self.request,
            fail="registry",
        )

    def test_subtask_decision_requires_revalidation_before_claim(self):
        self.start()
        g = json.loads(self.graph.read_bytes())
        d = dict(
            g["decisions"][0],
            id="D002",
            targets=["E01-T01"],
            consequences="Require German",
        )
        g["decisions"].append(d)
        g["project"]["next"]["decision"] += 1
        pin = ("--expected-head", self.head)
        for target in ("E01-T01", "E01-T01-S1"):
            with self.subTest(target=target):
                d["targets"] = [target]
                self.graph.write_text(json.dumps(g))
                self.cli("--publish-project", self.graph, *pin, fail="stale validation")
                self.assertEqual(
                    self.cli("--route-project", self.root)["head"], self.head
                )

        self.cli("--revalidate-project", self.graph, "--wave", "W01")
        self.head = self.cli("--publish-project", self.graph, *pin)["head"]
        markdown = git(
            self.root / "origin.git", "show", self.head + ":plan/waves/W01-languages.md"
        )
        self.assertIn("[D002](../decisions.md#d002)", markdown)
        self.assertEqual(self.assign("E01-T01", "alice")["result"]["assignee"], "alice")

    def test_accepted_decision_cannot_change_claimed_work(self):
        self.start()
        self.assign("E01-T01", "alice")
        g = json.loads(self.graph.read_bytes())
        d = dict(
            g["decisions"][0],
            id="D002",
            targets=["E01-T02"],
            consequences="Change the fallback",
        )
        g["decisions"].append(d)
        g["project"]["next"]["decision"] += 1

        def publish(fail=""):
            self.graph.write_text(json.dumps(g))
            self.cli("--prepare-project", self.graph, "--wave", "W01")
            return self.cli(
                "--publish-project", self.graph, "--expected-head", self.head, fail=fail
            )

        self.head = publish()["head"]
        d.update(targets=["E01-T01"], consequences="Remove the picker")
        publish("alice")
        self.assertEqual(self.cli("--route-project", self.root)["head"], self.head)

    def test_adaptor_trace(self) -> None:
        self.start()
        first = self.head
        key = "E01-T01"
        claim = self.assign(key, "alice")
        self.assertIn(first + "/plan/project.graph.json", claim["result"]["pr_body"])
        self.event(key, "alice", "complete", self.pr(1), fail="unfinished steps")
        self.event(
            key,
            "alice",
            "step",
            {"step": key + "-S2", "commit": "a" * 40},
            fail="order",
        )
        self.event(key, "alice", "step", {"step": key + "-S1", "commit": "a" * 40})
        g = json.loads(self.graph.read_bytes())
        g["waves"][1]["title"] = "Copy revised"
        self.graph.write_text(json.dumps(g))
        result = self.cli("--publish-project", self.graph, "--expected-head", self.head)
        self.head = result["head"]
        self.assertEqual(result["taken"], [{"id": key, "assignee": "alice"}])
        self.event(key, "alice", "step", {"step": key + "-S2", "commit": "b" * 40})
        stale = self.pr(1)
        stale["pr"]["reviewed"] = "f" * 40
        self.event(key, "alice", "complete", stale, fail="reviewed head")
        base = self.head
        result = self.event(key, "alice", "complete", self.pr(1))
        self.assertEqual(result["ready"], ["E01-T02", "E01-T03"])
        replay = self.cli(
            "--record-event", self.graph, "--expected-head", base, request=self.request
        )
        self.assertEqual(replay["result"], result["result"])
        self.assertEqual(replay["head"], self.head)
        self.auth["sessions"]["bob"] = {"live": True, "target": key, "id": "b"}
        proof = {
            "terminal": True,
            "watches_released": True,
            "session": "session-alice",
            "successor": "bob",
            "revision": self.head,
            "acknowledged": True,
        }
        self.event(key, "chef", "transfer", proof, fail="incomplete transfer")
        self.event(
            key,
            "chef",
            "release",
            dict(proof, branch="work", transfer="none"),
            fail="unproven",
        )

    def implemented(self) -> None:
        self.start()
        for n in (1, 2, 3):
            key = f"E01-T0{n}"
            self.assign(key, "alice")
            if n == 1:
                for j in (1, 2):
                    self.event(
                        key,
                        "alice",
                        "step",
                        {"step": key + f"-S{j}", "commit": str(j) * 40},
                    )
            git(self.root, "commit", "--allow-empty", "-qm", key)
            git(self.root, "push", "origin", "main")
            self.outcome = self.event(key, "alice", "complete", self.pr(n))

    def test_replay_from_pinned_checkout(self):
        self.start()

        def checkout(name):
            root = self.root / name
            git(
                self.root,
                "clone",
                "-q",
                "-b",
                "rwp/ACME",
                str(self.root / "origin.git"),
                str(root),
            )
            self.graph = root / "plan/project.graph.json"

        checkout("before-claim")
        key = "E01-T01"
        base = self.head
        claimed = self.assign(key, "alice")
        req = {
            "key": self.auth["sessions"]["alice"]["request"],
            "executor": "alice",
            "head": base,
            "target": key,
            "needs": [],
        }
        replay = self.cli(
            "--claim-project",
            self.graph,
            "--expected-head",
            base,
            "--session-log",
            self.auth["session_log"],
            request=req,
        )
        self.assertEqual(replay["head"], claimed["head"])
        checkout("before-step")
        base = self.head
        first = self.event(
            key, "alice", "step", {"step": key + "-S1", "commit": "a" * 40}
        )
        replay = self.cli(
            "--record-event", self.graph, "--expected-head", base, request=self.request
        )
        self.assertEqual(replay["result"], first["result"])
        (self.graph.parents[1] / ".beads/issues.jsonl").write_text("changed")
        self.cli(
            "--record-event",
            self.graph,
            "--expected-head",
            base,
            request=self.request,
            fail="dirty projection",
        )

    def test_replay_reports_live_owner_and_session(self):
        self.start()
        key = "E01-T01"
        base = self.head
        first = self.assign(key, "alice")
        claim = {
            "key": self.auth["sessions"]["alice"]["request"],
            "target": key,
            "executor": "alice",
            "head": base,
            "needs": [],
        }

        def retry():
            replay = self.cli(
                "--claim-project",
                self.graph,
                "--expected-head",
                base,
                "--session-log",
                self.auth["session_log"],
                request=claim,
            )
            self.assertEqual(replay["result"], first["result"])
            return replay["assignment"]

        self.assertTrue(retry()["current"])
        self.auth["sessions"]["bob"] = {
            "target": key,
            "id": "session-bob",
            "live": True,
        }
        proof = {
            "session": "session-alice",
            "terminal": True,
            "watches_released": True,
            "acknowledged": True,
            "revision": self.head,
            "successor": "bob",
        }
        self.event(key, "chef", "transfer", proof, fail="transfer log")
        proof["transfer_log"] = "run/checked"
        self.event(key, "chef", "transfer", proof, fail="outgoing session")
        self.auth["sessions"]["alice"].update(live=False, id="another-session")
        self.event(key, "chef", "transfer", proof, fail="outgoing session")
        self.auth["sessions"]["alice"]["id"] = "session-alice"
        self.event(key, "chef", "transfer", proof)
        self.assertEqual(
            retry(), {"current": False, "assignee": "bob", "session": "session-bob"}
        )
        end = dict(proof, session="session-bob", branch="work", transfer="none")
        self.event(key, "chef", "release", end, fail="outgoing session")
        self.auth["sessions"]["bob"]["live"] = False
        self.event(key, "chef", "release", end)
        self.assertEqual(retry(), {"current": False, "assignee": None, "session": None})
        self.assign(key, "alice")
        self.assertFalse(retry()["current"])
        for n in (1, 2):
            self.event(
                key, "alice", "step", {"step": key + f"-S{n}", "commit": str(n) * 40}
            )
        self.event(key, "alice", "complete", self.pr(1))
        self.assertEqual(retry(), {"current": False, "assignee": None, "session": None})

    def test_evidence_must_cover_delivery_and_belong_to_main(self):
        self.implemented()
        qa = "E01-QA1"
        claim = self.assign(qa, "qa")
        self.assertEqual(claim["ready"], ["W01-DEMO"])
        self.assertIn({"procedure": "hand-off"}, claim["due"])
        old = git(self.root, "rev-parse", "HEAD^")
        tree = git(self.root, "rev-parse", "HEAD^{tree}")
        detached = git(self.root, "commit-tree", tree, "-p", "HEAD", "-m", "not merged")
        for rev in (old, detached):
            with self.subTest(revision=rev):
                self.event(
                    qa,
                    "qa",
                    "verdict",
                    {"revision": rev, "verdict": "accepted", "findings": []},
                    fail="stale verdict",
                )
                self.event(
                    "E01",
                    "alice",
                    "full",
                    {"command": "just full", "revision": rev, "exit": 0},
                    fail="Full command or revision mismatch",
                )

    def test_evidence_survives_record_and_unrelated_pr(self):
        from beads_cli import TRACKED, workspace
        from beads_projection import execution_snapshot
        from plan_ref import Repo
        from publication import encode

        self.implemented()
        g = json.loads(self.graph.read_bytes())
        g["project"]["policy"]["record_pr"] = True
        self.graph.write_bytes(encode(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        self.head = self.cli(
            "--publish-project", self.graph, "--expected-head", self.head
        )["head"]
        qa = "E01-QA1"
        head = git(self.root, "rev-parse", "HEAD")
        self.assign(qa, "qa")
        git(self.root, "commit", "--allow-empty", "-qm", "another Epic lands during QA")
        git(self.root, "push", "origin", "main")
        verdict = self.event(
            qa,
            "qa",
            "verdict",
            {"revision": head, "verdict": "accepted", "findings": []},
        )
        result = self.event(
            "E01",
            "alice",
            "full",
            {"command": "just full", "revision": head, "exit": 0},
        )
        self.assertEqual(result["closure"]["E01"], [qa + " record PR"])

        def advance(path):
            file = self.root / path
            file.parent.mkdir(exist_ok=True)
            file.write_text(path)
            git(self.root, "add", path)
            git(self.root, "commit", "-qm", path)
            git(self.root, "push", "origin", "main")

        advance("src/0")
        receipt = dict(
            self.pr(4), verdict_key=verdict["result"]["key"], matches_evidence=True
        )
        result = self.event(qa, "alice", "record-pr", receipt)
        self.assertEqual(result["closure"]["E01"], [])
        advance("demo/show")
        result = self.event("W01-DEMO", "chef", "hold", {"reason": "pause"})
        self.assertEqual(result["closure"]["E01"], [])
        repo = Repo(self.root, 30)
        repo.fetch()
        with workspace("ACME", repo.files(self.head, *TRACKED)) as br:
            self.assertEqual(
                execution_snapshot(g, br.inventory())["E01"]["status"], "closed"
            )
            from execution import ledger
            from quality import covers_delivery, epic_closable

            rows = execution_snapshot(g, br.inventory())
            events = ledger(rows)
            self.assertFalse(
                covers_delivery(
                    repo, "E01", events, git(self.root, "rev-parse", head + "^")
                )
            )
            tree = git(self.root, "rev-parse", head + "^{tree}")
            detached = git(self.root, "commit-tree", tree, "-p", head, "-m", "unmerged")
            self.assertFalse(covers_delivery(repo, "E01", events, detached))
            g["epics"]["E01"]["next"]["task"] += 1
            self.assertEqual(epic_closable(g, rows, "E01", repo), [])
            g["project"].update(
                source_sha256="b" * 64, qa="Later Wave", qa_environment="New lab"
            )
            self.assertEqual(epic_closable(g, rows, "E01", repo), [])
            g["tasks"][qa]["scenarios"].append("New check")
            self.assertIn("independent final QA", epic_closable(g, rows, "E01", repo))
        advance("src/1")
        result = self.event("W01-DEMO", "chef", "resume", {"reason": "ready"})
        self.assertEqual(result["closure"]["E01"], [])

    def test_passing_qa_survives_finding_triage(self):
        from publication import encode

        self.implemented()
        qa = "E01-QA1"
        self.assign(qa, "qa")
        rev = git(self.root, "rev-parse", "HEAD")
        report = self.event(
            qa, "qa", "qa-finding", {"summary": "Intermittent fallback"}
        )["result"]
        key = report.pop("id")
        self.event(
            qa,
            "qa",
            "verdict",
            {
                "revision": rev,
                "verdict": "accepted-with-findings",
                "findings": [key],
            },
        )
        g = json.loads(self.graph.read_bytes())
        g["epics"]["E01"]["next"]["finding"] += 1
        g["project"]["next"]["decision"] += 1
        g["decisions"].append(dict(g["decisions"][0], id="D002", targets=[key]))
        g["reports"][key] = dict(report, decision="D002")
        self.graph.write_bytes(encode(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        self.head = self.cli(
            "--publish-project", self.graph, "--expected-head", self.head
        )["head"]
        pending = self.event(
            "E01", "alice", "full", {"command": "just full", "revision": rev, "exit": 0}
        )
        self.assertIn(key + " finding", pending["closure"]["E01"])
        git(
            self.root,
            "commit",
            "--allow-empty",
            "-qm",
            "another Epic lands during recheck",
        )
        git(self.root, "push", "origin", "main")
        self.event(
            key,
            "qa",
            "recheck",
            {"revision": git(self.root, "rev-parse", rev + "^"), "passed": True},
            fail="invalid reproduction revision",
        )
        done = self.event(key, "qa", "recheck", {"revision": rev, "passed": True})
        self.assertEqual(done["closure"]["E01"], [])

    def imported_fix(self, state):
        from project_graph import sha
        from publication import encode

        self.registry_path, self.auth = self.registry()
        self.graph = self.bootstrap()
        g = json.loads(self.graph.read_bytes())
        fix, finding = "E01-T01", "E01-F01"
        g["epics"]["E01"]["next"]["finding"] = 2
        g["decisions"][0]["targets"].append(finding)
        g["reports"][finding] = {
            "kind": "finding",
            "wave": "W01",
            "epic": "E01",
            "origin": fix,
            "fix": fix,
            "decision": "D001",
            "evidence": "#7",
        }
        brief = g["tasks"][fix]
        brief.update(fixes=finding, steps=[])
        occurrence = next(o for o in g["occurrences"] if o["id"] == fix)
        rev = git(self.root, "rev-parse", "HEAD")
        issue = {
            "number": 41,
            "state": "closed",
            "state_reason": "completed",
            "labels": [],
            "comments": [],
            "prs": [],
            "title": "Fix",
            "body": "",
            "assignees": [],
        }
        if state == "done":
            occurrence.update(
                state=state, title=brief["title"], snapshot=brief, revision=rev
            )
            issue["prs"] = [self.pr(41)["pr"]]
        else:
            occurrence.update(state=state, reason="cancelled")
            issue["state_reason"] = "not_planned"
        report = dict(
            issue,
            number=7,
            state="open",
            state_reason=None,
            labels=["qa-finding"],
            prs=[],
        )
        export = self.root / "history.json"
        export.write_bytes(
            encode(
                {
                    "head": rev,
                    "repository": "example/acme",
                    "complete": True,
                    "issues": [issue, report],
                }
            )
        )
        g["migration"] = {
            "head": rev,
            "export_sha256": sha(export.read_bytes()),
            "source": {},
            "indexes": {},
            "preview_only": False,
            "states": {fix: state},
            "issues": {fix: 41, finding: 7},
        }
        g["epics"]["E01"]["exception"] = "Approved two-task follow-up"
        self.graph.write_bytes(encode(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        self.head = self.cli(
            "--publish-project",
            self.graph,
            "--expected-head",
            "absent",
            "--issue-export",
            str(export),
        )["head"]
        return fix, finding, rev

    def test_dropped_fix_stays_closed(self):
        fix, finding, rev = self.imported_fix("dropped")
        self.event(
            finding,
            "qa",
            "recheck",
            {"revision": rev, "passed": False},
            fail="unfinished fix",
        )
        self.event(fix, "chef", "reopen", {"reason": "follow up"}, fail="active fix")
        self.assertNotIn(
            fix,
            self.cli("--publish-project", self.graph, "--expected-head", self.head)[
                "ready"
            ],
        )

    def test_accepted_history_survives_reopened_fix(self):
        fix, finding, rev = self.imported_fix("done")
        self.event(finding, "qa", "recheck", {"revision": rev, "passed": False})
        g = json.loads(self.graph.read_bytes())
        g["waves"][1]["title"] = "Amended draft"
        self.graph.write_text(json.dumps(g))
        result = self.cli("--publish-project", self.graph, "--expected-head", self.head)
        self.assertIn(fix, result["ready"])
        self.head = result["head"]
        self.assign(fix, "alice")
        self.event(fix, "alice", "complete", self.pr(42))
        self.event(fix, "chef", "reopen", {"reason": "QA reproduced"})
        self.assertIn(
            fix,
            self.cli("--publish-project", self.graph, "--expected-head", self.head)[
                "ready"
            ],
        )

    def test_f7_requires_new_fix_and_keeps_implemented_history(self):
        from copy import deepcopy

        from beads_cli import workspace
        from beads_projection import apply_beads_changes, execution_snapshot, update
        from execution import append
        from plan_ref import Repo
        from quality import quality_event, reconcile_triage
        from test_plan_graph import project

        g = project()
        key, old_fix, new_fix = "E01-F01", "E01-T01", "E01-T04"
        g["waves"][0].update(active=False, status="implemented")
        g["reports"][key] = {
            "kind": "finding",
            "origin": "E01-QA1",
            "epic": "E01",
            "wave": "W01",
            "evidence": "run",
            "decision": "D001",
            "fix": old_fix,
        }
        g["tasks"][old_fix].update(fixes=key, steps=[])
        repo = Repo(self.root, 30)
        git(self.root, "commit", "--allow-empty", "-qm", "delivered fix")
        repo.default = git(self.root, "rev-parse", "HEAD")
        request = {
            "target": key,
            "kind": "recheck",
            "key": "repro",
            "actor": "qa",
            "payload": {"revision": repo.default, "passed": False},
            "evidence": "repro",
        }
        with workspace("ACME") as br:
            m = apply_beads_changes(br, g, {}, br.inventory())
            ids = m["bindings"]
            update(br, ids[old_fix], "--status", "open")
            update(br, ids[old_fix], "--claim", actor="alice")
            with self.assertRaisesRegex(ValueError, "unfinished fix"):
                quality_event(
                    br,
                    repo,
                    g,
                    execution_snapshot(g, br.inventory()),
                    request,
                    {},
                    False,
                )
            self.assertEqual(br.show(ids[old_fix])["assignee"], "alice")
            br.call("close", ids[old_fix], "--reason", "delivered")
            append(
                br,
                execution_snapshot(g, br.inventory()),
                {"target": old_fix, "key": "delivery", "kind": "complete"},
                {"kind": "complete", "actor": "alice"},
            )
            update(br, ids[key], "--add-label", "qa-recheck")
            result = quality_event(
                br, repo, g, execution_snapshot(g, br.inventory()), request, {}, False
            )
            self.assertTrue(result["triage"])
            rows = execution_snapshot(g, br.inventory())
            reconcile_triage(br, g, g, rows)
            self.assertIn("needs-replan", br.show(ids[key])["labels"])
            revised = deepcopy(g)
            revised["reports"][key]["decision"] = "D002"
            with self.assertRaisesRegex(ValueError, "new fix"):
                reconcile_triage(br, revised, g, rows)
            revised["reports"][key]["fix"] = new_fix
            revised["tasks"][new_fix] = dict(g["tasks"][old_fix], title="Follow up")
            revised["occurrences"].append(
                {"id": new_fix, "state": "live", "wave": "W02"}
            )
            revised["waves"][1]["epics"] = ["E01"]
            revised["decisions"].append(
                dict(g["decisions"][0], id="D002", targets=[key])
            )
            apply_beads_changes(br, revised, m, br.inventory())
            reconcile_triage(
                br, revised, g, execution_snapshot(revised, br.inventory())
            )
            self.assertNotIn("needs-replan", br.show(ids[key])["labels"])
            self.assertEqual(br.show(ids[old_fix])["status"], "closed")

    def test_adaptor_qa(self) -> None:
        self.implemented()
        self.assertEqual(self.outcome["ready"], ["E01-QA1", "W01-DEMO"])
        qa = "E01-QA1"
        claim = self.assign(qa, "qa")
        original = self.graph.read_bytes()
        graph = json.loads(original)
        graph["epics"]["E01"]["outcome"] = "Support a third language"
        self.graph.write_text(json.dumps(graph))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        self.cli(
            "--publish-project",
            self.graph,
            "--expected-head",
            self.head,
            fail="scope claimed by qa",
        )
        self.graph.write_bytes(original)
        head = git(self.root, "rev-parse", "HEAD")
        payload = {"revision": head, "verdict": "rejected", "findings": []}
        self.event(qa, "qa", "verdict", payload, fail="linked finding")
        payload["verdict"] = "accepted"
        result = self.event(qa, "qa", "verdict", payload)
        self.assertEqual(result["result"]["scope"], claim["result"]["scope"])
        self.assertEqual(result["closure"]["E01"], ["Full check"])
        result = self.event(
            "E01",
            "alice",
            "full",
            {"command": "just full", "revision": head, "exit": 0},
        )
        self.assertEqual(result["closure"]["E01"], [])
        self.assertEqual(result["ready"], ["W01-DEMO"])
        from beads_cli import TRACKED, workspace
        from plan_ref import Repo

        repo = Repo(self.root, 30)
        repo.fetch()
        with workspace("ACME", repo.files(self.head, *TRACKED)) as br:
            self.assertEqual(
                next(
                    r["status"]
                    for r in br.inventory().values()
                    if r["external_ref"] == "rwp:ACME:E01"
                ),
                "closed",
            )

    def test_new_decision_invalidates_passed_qa_and_full(self):
        self.implemented()
        self.assign("E01-QA1", "qa")
        rev = git(self.root, "rev-parse", "HEAD")
        self.event(
            "E01-QA1",
            "qa",
            "verdict",
            {"revision": rev, "verdict": "accepted", "findings": []},
        )
        closed = self.event(
            "E01", "alice", "full", {"command": "just full", "revision": rev, "exit": 0}
        )
        self.assertEqual(closed["closure"]["E01"], [])
        g = json.loads(self.graph.read_bytes())
        g["decisions"].append(
            dict(
                g["decisions"][0],
                id="D002",
                targets=["E01-T01"],
                consequences="Require German",
            )
        )
        g["project"]["next"]["decision"] += 1
        self.graph.write_text(json.dumps(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        published = self.cli(
            "--publish-project", self.graph, "--expected-head", self.head
        )
        read = self.cli(
            "--project-next", self.graph, "--expected-head", published["head"]
        )
        for result in (published, read):
            self.assertEqual(
                result["closure"]["E01"], ["independent final QA", "Full check"]
            )
            self.assertFalse(result["complete"])

        # Keep the first verdict as history and prove the changed mandate.
        qa = "E01-QA2"
        g["tasks"][qa] = dict(g["tasks"]["E01-QA1"], title="Verify German")
        g["epics"]["E01"]["next"]["qa"] += 1
        g["occurrences"].append({"id": qa, "wave": "W01", "state": "live"})
        self.graph.write_text(json.dumps(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        self.head = self.cli(
            "--publish-project", self.graph, "--expected-head", published["head"]
        )["head"]
        self.assign(qa, "qa")
        fresh = self.event(
            qa,
            "qa",
            "verdict",
            {"revision": rev, "verdict": "accepted", "findings": []},
        )
        self.assertEqual(fresh["closure"]["E01"], ["Full check"])
        full = self.event(
            "E01", "alice", "full", {"command": "just full", "revision": rev, "exit": 0}
        )
        self.assertEqual(full["closure"]["E01"], [])

    def test_rejection_and_triage(self) -> None:
        self.implemented()
        qa = "E01-QA1"
        head = git(self.root, "rev-parse", "HEAD")
        payload = {"revision": head, "verdict": "rejected", "findings": []}
        for i in range(2):
            result = self.event(qa, "test" + str(i), "candidate-qa", payload)
            self.assertEqual(result["result"]["paused"], i == 1)
        self.event(qa, "qa", "candidate-qa", payload, fail="paused")
        self.assign(qa, "qa")
        report = self.event(qa, "qa", "qa-finding", {"summary": "English appeared"})
        finding = report["result"]["id"]
        self.assertEqual(finding, "E01-F01")
        self.assertEqual(report["due"][0], {"procedure": "C", "items": [finding]})
        payload["findings"] = [finding]
        result = self.event(qa, "qa", "verdict", payload)
        self.assertIn(finding + " finding", result["closure"]["E01"])
        self.assertEqual(result["ready"], ["W01-DEMO"])

    def test_drop_wave_requires_dispositions_before_publication(self):
        self.start()
        g = json.loads(self.graph.read_bytes())
        g["waves"][0]["active"] = False
        self.graph.write_text(json.dumps(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        head = self.cli("--publish-project", self.graph, "--expected-head", self.head)[
            "head"
        ]
        pin = ("--expected-head", head)
        g = json.loads(self.graph.read_bytes())
        for wave in g["waves"]:
            wave["status"] = "dropped"
        self.graph.write_text(json.dumps(g))
        self.cli("--publish-project", self.graph, *pin, fail="W01: resolve live item")
        self.assertEqual(self.cli("--route-project", self.root)["head"], head)

        for item in g["occurrences"]:
            item.update(state="dropped", reason="Scope cancelled")
        self.graph.write_text(json.dumps(g))
        result = self.cli("--publish-project", self.graph, *pin)
        self.assertTrue(result["complete"])
        self.assertTrue(
            self.cli("--project-next", self.graph, "--expected-head", result["head"])[
                "complete"
            ]
        )

    def test_dropped_epic_and_continuation(self):
        from beads_cli import workspace
        from beads_projection import apply_beads_changes, execution_snapshot
        from events import reconcile_waves
        from plan_ref import Repo
        from quality import reconcile_epics
        from test_plan_graph import project

        g = project()
        g["tasks"] = {}
        g["occurrences"] = []
        g["waves"][0].update(active=False, status="dropped")
        with workspace("ACME") as br:
            apply_beads_changes(br, g, {}, br.inventory())
            reconcile_epics(br, g, Repo(self.root, 30))
            reconcile_waves(br, g)
            rows = execution_snapshot(g, br.inventory())
            self.assertEqual(rows["E01"]["status"], "closed")
            self.assertEqual(rows["W01"]["status"], "closed")

    def test_closed_epic_reopens_for_real_followup(self):
        from beads_cli import TRACKED, workspace
        from plan_ref import Repo
        from publication import encode

        self.implemented()
        head = git(self.root, "rev-parse", "HEAD")
        self.assign("E01-QA1", "qa")
        self.event(
            "E01-QA1",
            "qa",
            "verdict",
            {"revision": head, "verdict": "accepted", "findings": []},
        )
        self.event(
            "E01",
            "alice",
            "full",
            {"command": "just full", "revision": head, "exit": 0},
        )
        repo = Repo(self.root, 30)
        repo.fetch()
        manifest = json.loads(
            repo.files(self.head, "plan/publication.json")["plan/publication.json"]
        )
        uid = manifest["bindings"]["E01"]
        with workspace("ACME", repo.files(self.head, *TRACKED)) as br:
            self.assertEqual(br.show(uid)["status"], "closed")
        g = json.loads(self.graph.read_bytes())
        for o in g["occurrences"]:
            if o["id"].startswith("E01-"):
                t = g["tasks"][o["id"]]
                o.update(state="done", title=t["title"], snapshot=t, revision=self.head)
        g["waves"][1].update(
            epics=["E01"], status="ready", goal="Follow up", exit=["Fallback fixed"]
        )
        g["epics"]["E01"].update(exception="Approved one-task follow-up")
        g["epics"]["E01"]["next"].update(task=5, qa=3)
        g["tasks"]["E01-T04"] = dict(
            g["tasks"]["E01-T02"], title="Follow-up", blocked_by=[]
        )
        g["tasks"]["E01-QA2"] = dict(g["tasks"]["E01-QA1"], verifies=["E01-T04"])
        g["tasks"]["W02-DEMO"] = dict(
            g["tasks"]["W01-DEMO"], blocked_by=[{"id": "E01-T04", "why": "demo"}]
        )
        for key in ("E01-T04", "E01-QA2", "W02-DEMO"):
            g["occurrences"].append({"id": key, "wave": "W02", "state": "live"})
        self.graph.write_bytes(encode(g))
        for wid in ("W01", "W02"):
            self.cli("--prepare-project", self.graph, "--wave", wid)
        result = self.cli("--publish-project", self.graph, "--expected-head", self.head)
        self.assertEqual(
            [op["key"] for op in result["operations"] if op["action"] == "reopen"],
            ["E01"],
        )
        repo.fetch()
        with workspace("ACME", repo.files(result["head"], *TRACKED)) as br:
            row = br.show(uid)
            self.assertEqual(row["parent"], manifest["bindings"]["W02"])
            self.assertEqual(row["status"], "deferred")

    def test_demo_scope_survives_release(self):
        from publication import encode

        self.implemented()
        key = "W01-DEMO"
        scope = self.assign(key, "first")["result"]["scope"]
        g = json.loads(self.graph.read_bytes())
        g["waves"][0]["demo_scope"] = scope
        g["epics"]["E01"]["next"].update(task=5, qa=3)
        g["tasks"]["E01-T04"] = dict(
            g["tasks"]["E01-T02"], title="Later work", touches=["src/later"]
        )
        g["tasks"]["E01-QA2"] = dict(
            g["tasks"]["E01-QA1"], verifies=[*scope, "E01-T04"]
        )
        for k in ("E01-T04", "E01-QA2"):
            g["occurrences"].append({"id": k, "wave": "W01", "state": "live"})
        self.graph.write_bytes(encode(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        self.head = self.cli(
            "--publish-project", self.graph, "--expected-head", self.head
        )["head"]
        proof = {
            "session": "session-first",
            "terminal": True,
            "watches_released": True,
            "branch": "demo",
            "transfer": "none",
        }
        self.auth["sessions"]["first"]["live"] = False
        proof["transfer_log"] = "demo/release"
        self.event(key, "chef", "release", proof)
        original = self.graph.read_bytes()
        del g["waves"][0]["demo_scope"]
        g["tasks"][key]["blocked_by"].append({"id": "E01-T04", "why": "late addition"})
        self.graph.write_bytes(encode(g))
        self.cli("--prepare-project", self.graph, "--wave", "W01")
        self.cli(
            "--publish-project",
            self.graph,
            "--expected-head",
            self.head,
            fail="frozen demo",
        )
        self.graph.write_bytes(original)
        self.assertEqual(self.assign(key, "second")["result"]["scope"], scope)

    def test_adaptor_demo(self) -> None:
        self.implemented()
        demo = "W01-DEMO"
        claim = self.assign(demo, "show")
        self.assertEqual(claim["result"]["scope"], ["E01-T01", "E01-T02", "E01-T03"])
        record = dict(self.pr(9), record="demo.md", index="index.md")
        self.event(demo, "show", "demo", record, fail="visible")
        result = self.event(
            demo, "show", "demo", dict(record, no_visible_change="internal support")
        )
        self.assertEqual(result["due"][0]["procedure"], "B")
        pending = json.loads(self.graph.read_bytes())
        pending["waves"][0].update(
            active=False, status="implemented", checkpoint="D002"
        )
        pending["decisions"].append(
            dict(
                pending["decisions"][0],
                id="D002",
                title="PM review",
                targets=["W01"],
                pm_approved=True,
            )
        )
        pending["project"]["next"]["decision"] = 3
        original = self.graph.read_bytes()
        self.graph.write_text(json.dumps(pending))
        self.cli(
            "--publish-project",
            self.graph,
            "--expected-head",
            self.head,
            fail="finish or carry E01-QA1",
        )
        self.graph.write_bytes(original)
        self.assertIn(
            "E01-QA1",
            self.cli("--project-ready", self.graph, "--expected-head", self.head)[
                "ready"
            ],
        )
        self.assign("E01-QA1", "qa")
        head = git(self.root, "rev-parse", "HEAD")
        self.event(
            "E01-QA1",
            "qa",
            "verdict",
            {"revision": head, "verdict": "accepted", "findings": []},
        )
        graph = json.loads(self.graph.read_bytes())
        graph["waves"][1]["status"] = "dropped"
        graph["waves"][0].update(active=False, status="implemented", checkpoint="D002")
        self.graph.write_text(json.dumps(graph))
        self.cli(
            "--publish-project",
            self.graph,
            "--expected-head",
            self.head,
            fail="checkpoint",
        )
        graph["decisions"].append(
            dict(
                graph["decisions"][0],
                id="D002",
                title="PM review",
                targets=["W01"],
                pm_approved=True,
            )
        )
        graph["project"]["next"]["decision"] = 3
        self.graph.write_text(json.dumps(graph))
        self.head = self.cli(
            "--publish-project", self.graph, "--expected-head", self.head
        )["head"]

        def wave_state() -> str:
            from beads_cli import TRACKED, workspace
            from plan_ref import Repo

            repo = Repo(self.root, 30)
            repo.fetch()
            with workspace("ACME", repo.files(self.head, *TRACKED)) as br:
                return next(
                    r["status"]
                    for r in br.inventory().values()
                    if r["external_ref"] == "rwp:ACME:W01"
                )

        self.assertEqual(wave_state(), "deferred")
        self.event(
            "E01",
            "alice",
            "full",
            {"command": "just full", "revision": head, "exit": 0},
        )
        self.assertEqual(wave_state(), "closed")
        git(self.root, "commit", "--allow-empty", "-qm", "unrelated delivery")
        git(self.root, "push", "origin", "main")
        result = self.event(
            "E01",
            "alice",
            "full",
            {
                "command": "just full",
                "revision": git(self.root, "rev-parse", "HEAD"),
                "exit": 0,
            },
        )
        self.assertEqual(result["closure"]["E01"], [])
        self.assertEqual(wave_state(), "closed")
        self.assertTrue(result["complete"])
        (self.root / "src").mkdir()
        (self.root / "src/0").write_text("changed")
        git(self.root, "add", "src/0")
        git(self.root, "commit", "-qm", "later work on the same path")
        git(self.root, "push", "origin", "main")
        read = self.cli("--project-next", self.graph, "--expected-head", self.head)
        self.assertEqual(read["closure"]["E01"], [])
        self.assertTrue(read["complete"])

    def test_migrated_rejected_qa_can_publish_a_successor(self):
        from project_graph import sha
        from publication import encode

        path = self.bootstrap()
        g = json.loads(path.read_bytes())
        qa = "E01-QA1"
        brief = g["tasks"][qa]
        rev = git(self.root, "rev-parse", "HEAD")
        history = next(o for o in g["occurrences"] if o["id"] == qa)
        history.update(state="done", snapshot=brief, title=brief["title"], revision=rev)
        archive = self.root / "historical.json"
        record = {
            "title": qa,
            "body": "Rejected QA",
            "number": 1,
            "labels": ["qa:rejected"],
            "state": "open",
            "state_reason": None,
            "comments": [],
            "assignees": [],
            "prs": [],
        }
        archive.write_bytes(
            encode(
                {
                    "repository": "example/acme",
                    "head": rev,
                    "complete": True,
                    "issues": [record],
                }
            )
        )
        g["migration"] = {
            "issues": {qa: 1},
            "states": {qa: "done"},
            "source": {},
            "indexes": {},
            "head": rev,
            "preview_only": False,
            "export_sha256": sha(archive.read_bytes()),
        }
        # A completed verdict may stay open for its successor, but cannot be erased at cutover.
        invalid = json.loads(encode(g))
        dropped = next(o for o in invalid["occurrences"] if o["id"] == qa)
        dropped.clear()
        dropped.update(id=qa, wave="W01", state="dropped", reason="superseded")
        invalid["tasks"]["E01-QA2"] = dict(brief, replaces=qa)
        invalid["occurrences"].append({"id": "E01-QA2", "wave": "W01", "state": "live"})
        invalid["epics"]["E01"]["next"]["qa"] += 1
        path.write_bytes(encode(invalid))
        self.cli("--prepare-project", path, "--wave", "W01")
        self.cli(
            "--publish-project",
            path,
            "--expected-head",
            "absent",
            "--issue-export",
            str(archive),
            fail="recorded verdict",
        )
        self.assertFalse(git(self.root, "ls-remote", "origin", "refs/heads/rwp/*"))

        path.write_bytes(encode(g))
        self.cli("--prepare-project", path, "--wave", "W01")
        first = self.cli(
            "--publish-project",
            path,
            "--expected-head",
            "absent",
            "--issue-export",
            str(archive),
        )
        self.assertNotIn(qa, first["ready"])
        successor = "E01-QA2"
        g["tasks"][successor] = dict(brief, replaces=qa)
        g["occurrences"].append({"id": successor, "wave": "W01", "state": "live"})
        g["epics"]["E01"]["next"]["qa"] += 1
        path.write_bytes(encode(g))
        self.cli("--prepare-project", path, "--wave", "W01")
        second = self.cli("--publish-project", path, "--expected-head", first["head"])
        self.assertNotEqual(first["head"], second["head"])
        self.assertNotIn(qa, second["ready"])

    def test_revalidate_published_receipt_missing_subtask_decision(self):
        from argparse import Namespace

        from publication import run_project

        self.start()
        g = json.loads(self.graph.read_bytes())
        g["decisions"].append(
            dict(g["decisions"][0], id="D002", targets=["E01-T01-S1"])
        )
        g["project"]["next"]["decision"] += 1
        self.graph.write_text(json.dumps(g))
        # Simulate the prior reader, which kept the original receipt for this edit.
        args = Namespace(
            project_mode="publish-project",
            path=str(self.graph),
            dry_run=False,
            expected_head=self.head,
            issue_export=None,
            timeout=30,
        )
        with patch(
            "project_graph.wave_input", return_value=g["waves"][0]["validation_sha256"]
        ):
            self.head = run_project(args)["head"]
        pin = ("--expected-head", self.head)
        read = self.cli("--project-next", self.graph, *pin)
        self.assertEqual(read["waves"][0]["validation"], "revalidate")
        self.assertFalse(read["agent_ready"])
        self.assertEqual(read["ready"], [])
        self.assign("E01-T01", "alice", fail="revalidate")
        self.cli("--revalidate-project", self.graph, "--wave", "W01")
        self.assertEqual(
            self.cli("--publish-project", self.graph, *pin)["ready"], ["E01-T01"]
        )

    def test_reader_upgrade_revalidates_published_holds(self):
        import test_plan_graph
        from test_plan_graph import SCRIPT

        self.start()
        self.event("E01-T02", "chef", "hold", {"reason": "await operator"})
        pin = ("--expected-head", self.head)
        graph = json.loads(self.graph.read_bytes())
        version = graph["schema_version"]
        major, minor, level = version.split(".")
        upgraded = f"{major}.{minor}.{int(level) + 1}"
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / "rolling-wave-planning"
            shutil.copytree(
                SCRIPT.parents[1],
                package,
                ignore=shutil.ignore_patterns("__pycache__", ".ruff_cache"),
            )
            # Simulate a reader that renamed one reason without changing its meaning.
            rules = package / "scripts/execution.py"
            rules.write_text(
                rules.read_text().replace(
                    'reasons.append("operator")', 'reasons.append("operator pause")'
                )
            )
            with patch.object(
                test_plan_graph, "SCRIPT", package / "scripts/plan_graph.py"
            ):
                self.cli(
                    "--project-ready", self.graph, *pin, fail="hold manifest drift"
                )
            for name in (
                "SKILL.md",
                "references/graph.schema.json",
                "references/project-graph.schema.json",
            ):
                path = package / name
                path.write_text(path.read_text().replace(version, upgraded))
            with patch.object(
                test_plan_graph, "SCRIPT", package / "scripts/plan_graph.py"
            ):
                self.assertEqual(
                    self.cli("--route-project", self.root)["head"], self.head
                )
                for mode in ("--project-hitl", "--project-ready", "--project-next"):
                    status = self.cli(mode, self.graph, *pin)
                    self.assertFalse(status["agent_ready"])
                    self.assertEqual(status["ready"], [])
                    self.assertEqual(status["waves"][0]["validation"], "revalidate")
                self.event(
                    "E01-T01", "chef", "hold", {"reason": "upgrade"}, fail="revalidate"
                )
                self.cli("--publish-project", self.graph, *pin, fail="revalidate")
                self.assertEqual(
                    git(
                        self.root, "ls-remote", "origin", "refs/heads/rwp/ACME"
                    ).split()[0],
                    self.head,
                )
                self.cli("--revalidate-project", self.graph, "--wave", "W01")
                revised = json.loads(self.graph.read_bytes())
                self.assertEqual(revised["schema_version"], upgraded)
                self.assertEqual(
                    revised["waves"][0]["planned_with"],
                    graph["waves"][0]["planned_with"],
                )
                self.assertEqual(revised["waves"][0]["validated_with"], upgraded)
                published = self.cli("--publish-project", self.graph, *pin)
                self.assertNotEqual(published["head"], self.head)
                self.assertEqual(published["ready"], ["E01-T01"])
                self.assertEqual(published["holds"]["E01-T02"], ["operator pause"])
                self.assertTrue(
                    self.cli(
                        "--project-ready",
                        self.graph,
                        "--expected-head",
                        published["head"],
                    )["agent_ready"]
                )
            self.cli("--route-project", self.root, fail="schema_version")

    def test_rollback_checks_remote_inventory_and_history(self):
        from publication import encode
        from test_plan_graph import acme_plan

        self.start()
        key = "E01-T01"
        self.assign(key, "alice")
        claim_key = self.auth["sessions"]["alice"]["request"]
        frozen = self.head
        pointer = self.root / ".rwp.json"
        original = pointer.read_bytes()
        p = dict(
            json.loads(original), backend="legacy", reconciled=True, frozen_head=frozen
        )
        pointer.write_bytes(encode(p))
        git(self.root, "commit", "-qm", "premature rollback", "--", ".rwp.json")
        git(self.root, "push", "origin", "main")
        self.cli("--route-project", self.root, fail="active claims")
        pointer.write_bytes(original)
        git(self.root, "commit", "-qm", "resume", "--", ".rwp.json")
        git(self.root, "push", "origin", "main")
        self.auth["sessions"]["alice"]["live"] = False
        self.event(
            key,
            "chef",
            "release",
            {
                "session": "session-alice",
                "terminal": True,
                "watches_released": True,
                "branch": "work",
                "transfer": "none",
                "transfer_log": "run/checked",
            },
        )
        wave, _ = acme_plan(self.root / "restored")
        wave.write_text(wave.read_text().replace("E04", "E01"))
        self.cli("--prepare", wave)
        shutil.copytree(wave.parents[1], self.graph.parent, dirs_exist_ok=True)

        def route(fail=""):
            pointer.write_bytes(encode(p))
            git(self.root, "add", ".rwp.json", "plan/01-project.md", "plan/waves")
            git(self.root, "commit", "-qm", "review recovery")
            git(self.root, "push", "origin", "main")
            return self.cli("--route-project", self.root, fail=fail)

        route("unverified rollback")
        p["frozen_head"] = self.head
        route("recovery events")
        p["recovery_events"] = [claim_key]
        route("recovery events")
        p["recovery_events"] = [claim_key, self.request["key"]]
        self.assertEqual(route()["backend"], "legacy")
        shutil.rmtree(self.graph.parent / "waves")
        route("legacy inventory")

    def test_adaptor_release(self) -> None:
        import test_plan_graph
        from publication import encode
        from test_plan_graph import SCRIPT, acme_plan, run_script

        self.assertEqual(json.loads(run_script("--release").stdout)["version"], "6.0.0")
        self.assertEqual(
            run_script("--release", "--brigade-version", "5.0.0").returncode, 1
        )
        self.assertEqual(
            json.loads(
                (SCRIPT.parents[1] / "references/graph-v5.schema.json").read_text()
            )["properties"]["schema_version"]["const"],
            "5.0.0",
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for skill in ("rolling-wave-planning", "brigade-mode"):
                src = SCRIPT.parents[2] / skill
                target = root / skill
                target.mkdir()
                shutil.copy(src / "SKILL.md", target / "SKILL.md")
                if skill == "rolling-wave-planning":
                    shutil.copytree(src / "references", target / "references")
                    (target / "scripts").mkdir()
                    for file in (src / "scripts").glob("*.py"):
                        shutil.copy(file, target / "scripts" / file.name)
            installed = root / "rolling-wave-planning/scripts/plan_graph.py"
            with patch.object(test_plan_graph, "SCRIPT", installed):
                legacy, issues = acme_plan(root / "legacy")
                archive = root / "issues.json"
                records = [
                    {
                        **i,
                        "title": "ACME",
                        "body": "Français",
                        "comments": [],
                        "prs": [],
                    }
                    for i in json.loads(issues)
                ]
                records[0].update(
                    state="CLOSED",
                    stateReason="COMPLETED",
                    prs=[
                        {
                            "repository": "example/acme",
                            "number": 41,
                            "head": "a" * 40,
                            "merged": "b" * 40,
                            "url": "https://github.com/example/acme/pull/41",
                        }
                    ],
                    comments=[
                        {"author": "alice", "date": "2026-01-11", "body": "Delivered"}
                    ],
                )
                archive.write_bytes(
                    encode(
                        {
                            "complete": True,
                            "head": "c" * 40,
                            "repository": "example/acme",
                            "issues": records,
                        }
                    )
                )
                self.cli(
                    "--import-legacy",
                    legacy.parents[1],
                    "--output",
                    str(root / "candidate"),
                    "--issue-export",
                    str(archive),
                )
                path = self.bootstrap()
                original = root / "candidate/plan"
                shutil.copy(original / path.name, path)
                shutil.copy(original / "00-business-case.md", path.parent)
                git(self.root, "add", "plan/00-business-case.md")
                git(self.root, "commit", "-qm", "approved business case")
                git(self.root, "push", "origin", "main")
                g = json.loads(path.read_text())
                g["waves"][0]["active"] = True
                path.write_bytes(encode(g))
                self.cli("--prepare-project", path, "--wave", "W02")
                first = self.cli(
                    "--publish-project",
                    path,
                    "--expected-head",
                    "absent",
                    "--issue-export",
                    str(archive),
                )
                self.assertEqual(first["ready"], ["E04-T02", "E04-T03"])
                head = first["head"]
                for i in range(2):
                    g = json.loads(path.read_text())
                    if i == 0:
                        g["tasks"]["E04-T02"]["title"] = "Nouvelle langue"
                    else:
                        g["waves"][1].update(title="Révision", epics=["E04"])
                        g["epics"]["E04"]["exception"] = "Continuation after carry"
                        g["tasks"]["W02-DEMO"]["blocked_by"] = [
                            {"id": "E04-T01", "why": "landed scope"}
                        ]
                        added = []
                        for o in g["occurrences"]:
                            key = o["id"]
                            if key == "E04-T01":
                                o.update(
                                    state="done",
                                    title=g["tasks"][key]["title"],
                                    revision=head,
                                    snapshot=g["tasks"][key],
                                )
                            elif key.startswith("E04-"):
                                o.update(
                                    state="carried",
                                    title=g["tasks"][key]["title"],
                                    revision=head,
                                    snapshot=g["tasks"][key],
                                    destination="W03",
                                )
                                added.append(
                                    {"id": key, "wave": "W03", "state": "live"}
                                )
                        g["occurrences"].extend(added)
                    path.write_bytes(encode(g))
                    self.cli("--prepare-project", path, "--wave", "W02")
                    result = self.cli(
                        "--publish-project", path, "--expected-head", head
                    )
                    head = result["head"]
                    self.assertEqual(
                        result["ready"], first["ready"] if i == 0 else ["W02-DEMO"]
                    )
                old = json.loads(
                    git(self.root, "show", first["head"] + ":plan/publication.json")
                )
                new = json.loads(
                    git(self.root, "show", head + ":plan/publication.json")
                )
                self.assertEqual(old["bindings"], new["bindings"])
                self.assertEqual(new["owned"]["E04"]["parent"], "W03")
                fresh = root / "fresh"
                git(
                    self.root,
                    "clone",
                    "-q",
                    "-b",
                    "rwp/ACME",
                    str(self.root / "origin.git"),
                    str(fresh),
                )
                self.assertEqual(
                    self.cli(
                        "--project-next",
                        fresh / "plan/project.graph.json",
                        "--expected-head",
                        head,
                    )["ready"],
                    ["W02-DEMO"],
                )
                self.assertIn(
                    "Delivered", git(self.root, "show", head + ":.beads/issues.jsonl")
                )
                self.assertIn(
                    "b" * 40, git(self.root, "show", head + ":.beads/issues.jsonl")
                )
                pointer = self.root / ".rwp.json"
                p = json.loads(pointer.read_bytes())
                p.update(backend="legacy", reconciled=True, frozen_head=head)
                pointer.write_bytes(encode(p))
                self.cli("--prepare", legacy)
                shutil.copytree(root / "legacy/plan", path.parent, dirs_exist_ok=True)
                git(
                    self.root,
                    "add",
                    ".rwp.json",
                    "plan/01-project.md",
                    "plan/decisions.md",
                    "plan/qa.md",
                    "plan/waves",
                )
                git(self.root, "commit", "-qm", "reconciled rollback")
                git(self.root, "push", "origin", "main")
                self.assertEqual(
                    self.cli("--route-project", self.root)["backend"], "legacy"
                )
                self.cli(
                    "--publish-project", path, "--expected-head", head, fail="backend"
                )

    def test_lost_ack_and_unpublished_candidate(self) -> None:
        from argparse import Namespace

        from plan_ref import Repo
        from publication import run_project

        graph = self.bootstrap()
        args = Namespace(
            project_mode="publish-project",
            path=str(graph),
            dry_run=False,
            expected_head="absent",
            issue_export=None,
            timeout=30,
        )
        with (
            patch.object(Repo, "push", side_effect=ValueError("interrupted")),
            self.assertRaisesRegex(ValueError, "interrupted"),
        ):
            run_project(args)
        self.assertEqual(git(self.root, "ls-remote", "origin", "refs/heads/rwp/*"), "")
        original = Repo.git

        def lose_ack(repo: Repo, *argv: str, **kwargs: Any) -> bytes:
            result = original(repo, *argv, **kwargs)
            if argv[0] == "push":
                raise ValueError("lost acknowledgement")
            return result

        with patch.object(Repo, "git", lose_ack):
            result = run_project(args)
        self.assertEqual(result["head"], self.cli("--route-project", self.root)["head"])
        (self.root / "plan/00-business-case.md").write_text("New approved requirement")
        git(self.root, "add", "plan/00-business-case.md")
        git(self.root, "commit", "-qm", "business case")
        git(self.root, "push", "origin", "main")
        self.cli(
            "--project-ready",
            graph,
            "--expected-head",
            result["head"],
            fail="business case",
        )

    def test_offline_preview_does_not_claim(self) -> None:
        graph = self.bootstrap()
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, PATH=temp):
            result = self.cli("--preview-project", graph, "--output", temp)
            self.assertFalse(result["verified"])
            self.assertIn("Unverified", (Path(temp) / "plan/01-project.md").read_text())
        with patch("beads_cli.shutil.which", return_value=None):
            from beads_cli import workspace

            with (
                self.assertRaisesRegex(ValueError, "install br 0.7.6"),
                workspace("ACME"),
            ):
                self.fail()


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
        outcome = g["epics"]["E01"]["outcome"]
        g["epics"]["E01"]["outcome"] = "Support a third language"
        with self.assertRaisesRegex(ValueError, "E01:.*alice"):
            plan_beads_changes(g, prior, observed)
        g["epics"]["E01"]["outcome"] = outcome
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
