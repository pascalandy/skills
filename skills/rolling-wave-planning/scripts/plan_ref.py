"""Acquire remote snapshots and publish one fast-forward without using the caller's index."""

import os
import re
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import plan_graph as legacy
from beads_cli import TRACKED, workspace
from beads_projection import execution_snapshot
from execution import ledger
from project_graph import Data, current, parse, require, sha, validate_project
from projections import BUSINESS, GRAPH, MANIFEST

ABSENT = "absent"
POINTER = ".rwp.json"


class Repo:
    def __init__(self, root: Path, timeout: float):
        self.root = root.resolve()
        self.timeout = timeout
        self.default = ""
        self.ref = ""
        self.head = ""
        self.pointer: Data = {}

    def git(self, *args: str, body: bytes = b"", cwd: Path | None = None) -> bytes:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=cwd or self.root,
                env=env,
                input=body,
                timeout=self.timeout,
                capture_output=True,
                check=True,
            )
        except (subprocess.SubprocessError, OSError) as exc:
            raise ValueError(
                f"git {args[0]} failed, inspect origin and reconcile before retry"
            ) from exc
        return result.stdout

    def text(self, *args: str, **kwargs) -> str:
        return self.git(*args, **kwargs).decode().strip()

    def refs(self) -> Data:
        lines = self.text(
            "ls-remote", "origin", "HEAD", "refs/heads/rwp/*"
        ).splitlines()
        return {name: commit for commit, name in (line.split() for line in lines)}

    def files(self, rev: str, *paths: str) -> dict[str, bytes]:
        entries = self.git("ls-tree", "-r", "-z", rev, "--", *paths).split(b"\0")
        files = {}
        for item in entries:
            if not item:
                continue
            meta, path = item.decode().split("\t", 1)
            mode, kind, oid = meta.split()
            require(
                kind == "blob" and mode in ("100644", "100755"),
                f"{path}: unsafe Git mode",
            )
            files[path] = self.git("cat-file", "blob", oid)
        return files

    def fetch(self) -> str:
        require(
            Path(self.text("rev-parse", "--show-toplevel")).resolve() == self.root,
            "use the project Git root",
        )
        refs = self.refs()
        self.default = refs["HEAD"]
        self.git(
            "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "origin", "HEAD"
        )
        markers = self.files(self.default, POINTER, GRAPH, MANIFEST, *TRACKED)
        if POINTER not in markers:
            if GRAPH in markers:
                require(
                    len(refs) == 1
                    and set(markers) == {GRAPH}
                    and not self.files(self.default, "plan/01-project.md", "plan/waves")
                    and not any(
                        (self.root / name).exists() for name in (MANIFEST, POINTER)
                    ),
                    "mixed backend: graph planning requires a single plan",
                )
                graph = parse(markers[GRAPH])
                validate_project(graph)
                require(
                    "backend" not in graph, "mixed backend: missing reviewed .rwp.json"
                )
                require(
                    sha(self.files(self.default, BUSINESS)[BUSINESS])
                    == graph["project"]["source_sha256"],
                    "changed business case",
                )
                self.head = self.default
                return "graph"
            require(
                len(refs) == 1
                and not markers
                and not any(
                    (self.root / name).exists() for name in (GRAPH, MANIFEST, POINTER)
                ),
                "mixed backend: missing reviewed .rwp.json",
            )
            return "legacy"
        self.pointer = parse(markers[POINTER])
        p = self.pointer
        require(
            re.fullmatch("[A-Z][A-Z0-9-]*", p["project"])
            and p["plan_ref"] == "refs/heads/rwp/" + p["project"],
            "invalid plan pointer",
        )
        self.ref = p["plan_ref"]
        self.head = refs.get(self.ref, ABSENT)
        require(not set(refs) - {"HEAD", self.ref}, "ambiguous plan refs")
        if self.head != ABSENT:
            self.git(
                "fetch",
                "--quiet",
                "--no-tags",
                "--no-write-fetch-head",
                "origin",
                self.ref,
            )
            require(
                self.text("rev-parse", "--verify", self.head) == self.head,
                "plan revision disappeared",
            )
        if p["backend"] == "legacy":
            require(
                self.head != ABSENT
                and self.head == p["frozen_head"]
                and p["reconciled"] is True
                and set(markers) == {POINTER},
                "unverified rollback",
            )
            self.verify_rollback()
            self.verify_remote()
            return "legacy"
        require(
            p["backend"] == "beads"
            and p.get("workflow", "standalone") in ("standalone", "nachos")
            and legacy.RELEASE.fullmatch(p["minimum_reader"])
            and tuple(map(int, p["minimum_reader"].split(".")))
            <= tuple(map(int, legacy.release().split(".")))
            and set(markers) == {POINTER},
            "invalid backend or reader",
        )
        return "beads"

    def verify_rollback(self) -> None:
        files = self.files(self.head, "plan", ".beads")
        archived, manifest = verify_pair(files)
        slug = self.pointer["project"]
        require(archived["project"]["slug"] == slug, "wrong rollback project")
        with workspace(slug, {k: files[k] for k in TRACKED}, self.timeout) as br:
            rows = execution_snapshot(archived, br.inventory())
        require(
            {k: row["id"] for k, row in rows.items()} == manifest["bindings"],
            "rollback binding drift",
        )
        require(
            all(row["status"] != "in_progress" for row in rows.values()),
            "finish or release active claims before rollback",
        )
        events = [
            e["request"] for e in ledger(rows) if e["request"].get("kind") != "seed"
        ]
        require(
            self.pointer.get("recovery_events", []) == [e["key"] for e in events],
            "review recovery events in ledger order before rollback",
        )
        restored = self.files(self.default, "plan/01-project.md", "plan/waves")
        require(
            "plan/01-project.md" in restored,
            "restore and reconcile legacy inputs first",
        )
        # Check the reviewed default branch even when the caller is pinned to another tree.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, data in restored.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            try:
                report = legacy.hitl(root / "plan/waves")
            except legacy.ScriptError as exc:
                raise ValueError(f"invalid legacy inventory: {exc}") from exc
            require(
                all(w["validation"] != "incompatible" for w in report["waves"]),
                "incompatible legacy inventory",
            )
            states = {}
            for wave in legacy.wave_files(root / "plan/waves"):
                briefs, _ = legacy.briefs_in(wave.read_text(encoding="utf-8"))
                for key, brief in briefs.items():
                    if not legacy.is_carried(brief):
                        states[key] = brief["state"]
            frozen = current(archived)
            for key in sorted({e["target"] for e in events} & archived["tasks"].keys()):
                # Later legacy work may finish a released task. Never lose a frozen outcome.
                expected = "dropped" if frozen[key]["state"] == "dropped" else "done"
                require(
                    key in states
                    and (rows[key]["status"] != "closed" or states[key] == expected),
                    f"{key}: reconcile legacy inventory with frozen execution",
                )

    def verify_remote(self) -> None:
        refs = self.refs()
        require(
            refs.get(self.ref, ABSENT) == self.head and refs["HEAD"] == self.default,
            "stale base, fetch and repeat review",
        )

    def push(self, commit: str, ref: str, *, create: bool = False) -> None:
        self.verify_remote()
        flags = [f"--force-with-lease={ref}:"] if create else []
        try:
            self.git("push", "--quiet", *flags, "origin", f"{commit}:{ref}")
        except ValueError:
            # A lost acknowledgement is not proof of a failed push.
            if self.text("ls-remote", "origin", ref).split()[:1] != [commit]:
                raise
        require(
            self.text("ls-remote", "origin", ref).split()[:1] == [commit],
            "delivery uncertain, reconcile accepted head",
        )

    @contextmanager
    def candidate(self, base: str) -> Iterator[Path]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "plan"
            self.git(
                "worktree",
                "add",
                "--quiet",
                "--detach",
                "--no-checkout",
                str(root),
                base,
            )
            try:
                self.git("read-tree", base, cwd=root)
                yield root
            finally:
                self.git("worktree", "remove", "--force", str(root))

    def commit(
        self, root: Path, base: str, files: dict[str, bytes], previous: dict[str, bytes]
    ) -> str:
        for name in sorted(files.keys() | previous.keys()):
            require(
                name.startswith("plan/") or name in TRACKED,
                f"{name}: outside publication",
            )
            if previous.get(name) == files.get(name):
                continue
            if name not in files:
                self.git("update-index", "--force-remove", "--", name, cwd=root)
            else:
                oid = self.text(
                    "hash-object", "-w", "--stdin", body=files[name], cwd=root
                )
                self.git(
                    "update-index",
                    "--add",
                    "--cacheinfo",
                    f"100644,{oid},{name}",
                    cwd=root,
                )
        tree = self.text("write-tree", cwd=root)
        result = self.text(
            "commit-tree",
            tree,
            "-p",
            base,
            "-m",
            f"Publish {self.pointer['project']} plan",
            cwd=root,
        )
        require(
            self.files(result, "plan", ".beads") == files, "publication tree mismatch"
        )
        return result


def verify_pair(files: dict[str, bytes]) -> tuple[Data, Data]:
    require(
        MANIFEST in files and GRAPH in files, "no accepted publication, hold dispatch"
    )
    m = parse(files[MANIFEST])
    g = parse(files[GRAPH])
    require(
        m["graph_sha256"] == sha(files[GRAPH])
        and m["source_sha256"] == sha(files[BUSINESS]) == g["project"]["source_sha256"],
        "graph or business case drift",
    )
    expected = {**m["generated"], **m["export"]}
    require(
        set(m["export"]) == set(TRACKED)
        and files.keys() == set(expected) | {BUSINESS, GRAPH, MANIFEST},
        "unknown or missing published file",
    )
    for name, digest in expected.items():
        require(sha(files[name]) == digest, f"{name}: published digest mismatch")
    return g, m
