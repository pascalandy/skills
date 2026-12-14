"""Only transport to br. Every database is private to one disposable candidate."""

import os
import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from project_graph import Data, parse, require

EXPORT = ".beads/issues.jsonl"
TRACKED = (EXPORT, ".beads/config.yaml", ".beads/metadata.json")
VERSION = "br 0.7.6"


class BrFailure(ValueError):
    """A write may have landed in the candidate. Never blindly retry it."""


class TextRefusal(BrFailure):
    """br refused a destructive description change."""


def run_br(
    root: Path,
    *args: str,
    body: str = "",
    actor: str = "coordinator",
    key: str = "",
    timeout: float = 30,
) -> Any:
    require(
        not any(k.startswith(("BR_", "BEADS_", "BD_")) for k in os.environ),
        "unset inherited Beads overrides",
    )
    exe = shutil.which("br")
    if not exe:
        raise ValueError(f"install {VERSION}")
    operation = args[0]
    write = operation not in ("--version", "list", "where", "show", "ready")
    marker = "uncertain write, reconcile candidate" if write else "read failed"
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(root),
        "LANG": "C.UTF-8",
        "NO_COLOR": "1",
    }
    flags = (
        []
        if operation == "--version"
        else ["--actor", actor, "--json", "--no-auto-flush", "--no-auto-import"]
    )
    try:
        result = subprocess.run(
            [exe, *args, *flags],
            check=False,
            cwd=root,
            input=body,
            capture_output=True,
            encoding="utf-8",
            shell=False,
            env=env,
            timeout=timeout,
        )
        if result.returncode:
            if (
                operation == "update"
                and "refusing to overwrite non-empty 'description'" in result.stdout
            ):
                raise TextRefusal(
                    f"br update {key}: exit {result.returncode}, approve exact description digests"
                )
            raise BrFailure(f"br {operation} {key}: exit {result.returncode}, {marker}")
        if operation == "--version":
            require(result.stdout.strip() == VERSION, f"install {VERSION}")
            return VERSION
        value = parse(result.stdout)
        require(isinstance(value, (dict, list)), "invalid response")
        if operation == "create":
            require(isinstance(value, dict) and value.get("id"), "missing created ID")
        return value
    except subprocess.TimeoutExpired as exc:
        raise BrFailure(f"br {operation} {key}: timeout, {marker}") from exc
    except BrFailure:
        raise
    except (ValueError, OSError) as exc:
        raise BrFailure(
            f"{VERSION} {operation} {key}: incompatible response, {marker}"
        ) from exc


class Workspace:
    def __init__(self, root: Path, prefix: str, timeout: float):
        self.root = root
        self.prefix = prefix
        self.timeout = timeout
        self.calls = 0

    def call(self, *args: str, **kwargs: Any) -> Any:
        self.calls += 1
        return run_br(self.root, *args, timeout=self.timeout, **kwargs)

    def check_where(self) -> None:
        result = self.call("where")
        for key, name in (
            ("path", ".beads"),
            ("database_path", ".beads/beads.db"),
            ("jsonl_path", EXPORT),
        ):
            path = self.root / name
            require(
                path == path.resolve() and Path(result[key]) == path,
                f"br where: unexpected {key}",
            )
        require(result["prefix"] == self.prefix, "br where: wrong prefix")

    def show(self, uid: str) -> Data:
        rows = self.call("show", uid, key=uid)
        require(
            isinstance(rows, list) and len(rows) == 1 and rows[0]["id"] == uid,
            f"br show {uid}: wrong identity",
        )
        return rows[0]

    def inventory(self) -> Data:
        page = self.call("list", "--all", "--limit", "0")
        require(
            isinstance(page, dict)
            and isinstance(page["issues"], list)
            and type(page["total"]) is int
            and page["has_more"] is False
            and page["offset"] == 0,
            "incomplete br list",
        )
        ids = [row["id"] for row in page["issues"]]
        require(
            len(set(ids)) == len(ids) == page["total"]
            and all(
                re.fullmatch(re.escape(self.prefix) + r"-[a-zA-Z0-9.-]+", uid)
                for uid in ids
            ),
            "incomplete or invalid br inventory",
        )
        if not ids:
            return {}
        rows = self.call("show", *ids)
        require(isinstance(rows, list) and len(rows) == len(ids), "incomplete br show")
        result = {r["id"]: r for r in rows}
        require(result.keys() == set(ids), "mismatched br show")
        for uid, row in result.items():
            require(
                row["status"]
                in ("open", "in_progress", "closed", "deferred", "blocked")
                and row["updated_at"]
                and row["title"]
                and row["issue_type"],
                f"{uid}: invalid status or shape",
            )
            parents = [
                d["id"]
                for d in row.get("dependencies", [])
                if d["dependency_type"] == "parent-child"
            ]
            require(
                parents == ([row["parent"]] if row.get("parent") else [])
                and set(parents) <= result.keys(),
                f"{uid}: dangling parent",
            )
            require(
                all(dep["id"] in result for dep in row.get("dependencies", [])),
                f"{uid}: dangling edge",
            )
        return result

    def flush(self) -> dict[str, bytes]:
        result = self.call("sync", "--flush-only")
        require(
            result["errors"] == [] and result["success_rate"] == 1,
            "incomplete br flush",
        )
        return {name: (self.root / name).read_bytes() for name in TRACKED}


@contextmanager
def workspace(
    slug: str, files: dict[str, bytes] | None = None, timeout: float = 30
) -> Iterator[Workspace]:
    prefix = slug.lower()
    require(re.fullmatch("[a-z][a-z0-9-]*", prefix), "invalid Beads prefix")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve() / "candidate"
        root.mkdir()
        subprocess.run(
            ["git", "init", "-q"],
            cwd=root,
            check=True,
            timeout=timeout,
            env={"PATH": os.environ["PATH"], "HOME": tmp},
        )
        br = Workspace(root, prefix, timeout)
        br.call("--version")
        if files is None:
            br.call("init", "--prefix", prefix)
        else:
            require(
                set(files) == set(TRACKED)
                and parse(files[".beads/metadata.json"])
                == {"database": "beads.db", "jsonl_export": "issues.jsonl"},
                "unexpected workspace metadata",
            )
            require(
                all(
                    not line.strip() or line.strip().startswith("#")
                    for line in files[".beads/config.yaml"].decode().splitlines()
                ),
                "unsupported Beads configuration",
            )
            (root / ".beads").mkdir()
            for name in TRACKED:
                (root / name).write_bytes(files[name])
        br.check_where()
        if files is not None:
            result = br.call("sync", "--import-only")
            require(
                not result["orphans_removed"] and not result["tombstone_skipped"],
                "lossy Beads import",
            )
            br.check_where()
        yield br
