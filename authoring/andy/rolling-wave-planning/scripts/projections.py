"""Pure projections plus drift checks shared by preview and candidate publication."""

import re
from pathlib import Path
from typing import Any

from project_graph import (
    Data,
    canonical,
    dependencies,
    require,
    sha,
    valid,
    validate_project,
)

BUSINESS = "plan/00-business-case.md"
GRAPH = "plan/project.graph.json"
MANIFEST = "plan/publication.json"


def prose(value: Any) -> str:
    if isinstance(value, list):
        return "".join("\n  - " + prose(item) for item in value) or "[]"
    if isinstance(value, dict):
        return canonical(value)
    return value if isinstance(value, str) else canonical(value)


def fields(row: Data, *exclude: str) -> str:
    return "\n".join(
        f"- {k.replace('_', ' ').capitalize()}: {prose(row[k])}"
        for k in sorted(row)
        if k not in {"title", "id", "legacy", *exclude}
    )


def markdown(lines: list[str]) -> bytes:
    return ("\n\n".join(lines).rstrip("\n") + "\n").encode()


def render_wave(
    g: Data, w: Data, batches: list[list[str]], snapshot: Data | None
) -> tuple[bytes, bytes]:
    wid = w["id"]
    occ = [o for o in g["occurrences"] if o["wave"] == wid]
    ids = [o["id"] for o in occ if o["state"] != "carried"]
    decisions = [
        d["id"]
        for d in g["decisions"]
        if set(d["targets"]).intersection([wid, *ids, *w["epics"]])
    ]
    header = (
        "Unverified offline preview"
        if snapshot is None
        else "Execution export " + snapshot["revision"]
    )
    lines = [
        f"# {wid}: {w['title']}",
        header,
        fields(w, "epics"),
        "Decisions "
        + ", ".join(f"[{d}](../decisions.md#{d.lower()})" for d in decisions),
    ]
    for e in [*w["epics"], wid]:
        group = [o for o in occ if o["id"].startswith(e + "-")]
        if e != wid:
            epic = g["epics"][e]
            lines.extend([f"### {e}: {epic['title']}", fields(epic)])
        elif group:
            lines.append("## Demo")
        for o in group:
            key = o["id"]
            brief = o.get("snapshot", g["tasks"][key])
            lines.extend(
                [f"#### {key}: {brief['title']}", fields(o, "snapshot"), fields(brief)]
            )
            if snapshot and key in ids:
                lines.append(fields(snapshot["items"][key]))
    nodes = []
    edges = []
    gates = {}
    epics = {
        e: {
            "executor": g["epics"][e]["executor"],
            "title": g["epics"][e]["title"],
            "full_check": g["epics"][e]["full"],
            "tasks": [],
            "qa": [],
            "final_qa": [],
        }
        for e in w["epics"]
    }
    for o in occ:
        k = o["id"]
        t = o.get("snapshot", g["tasks"][k])
        qa = t["kind"] == "qa"
        state = o["state"]
        if state == "carried":
            state = "carried→" + o["destination"]
        elif state == "live":
            state = "todo"
            if snapshot:
                item = snapshot["items"][k]
                if item["status"] == "closed" and any(
                    event["kind"] in ("complete", "demo", "verdict", "seed", "waive")
                    for event in item["events"]
                ):
                    state = "done"
        node = {
            "id": k,
            "kind": "qa" if qa else "task",
            "state": state,
            "needs": t["needs"],
        }
        if qa:
            node["verifies"] = t["verifies"]
        else:
            node.update(
                {
                    name: t[name]
                    for name in ("executor", "verify", "touches", "blocked_by")
                }
            )
        nodes.append(node)
        if t["kind"] != "demo":
            entry = epics[k.split("-")[0]]
            entry["qa" if qa else "tasks"].append(k)
            if t.get("final"):
                entry["final_qa"].append(k)
        for dep in dependencies(t):
            reason = (
                "verifies"
                if qa
                else next(edge["why"] for edge in t["blocked_by"] if edge["id"] == dep)
            )
            edges.append({"from": dep, "to": k, "why": reason})
            if "-QA" in dep:
                gates.setdefault(dep, []).append(k)
    index = {
        "schema_version": g["schema_version"],
        **({"backend": "beads"} if snapshot else {}),
        "wave": wid,
        "wave_file": wid + "-" + w["slug"] + ".md",
        "status": w["status"],
        "executor": w["executor"],
        **({"active": w["active"]} if w["status"] == "ready" else {}),
        **{
            name: w[name] for name in ("created_with", "planned_with", "validated_with")
        },
        "validation": "current"
        if snapshot and valid(g, w)
        else "revalidate"
        if w["status"] == "ready"
        else "draft"
        if w["status"] == "draft"
        else "historical",
        "epic_count": len(epics),
        "epics": epics,
        "issues": {},
        "unread": {},
        "tbd": [i for i, row in {wid: w, **epics}.items() if row["executor"] == "tbd"],
        "nodes": nodes,
        "edges": edges,
        "gates": gates,
        "batches": [
            row for batch in batches if (row := [k for k in batch if k in ids])
        ],
    }
    return markdown(lines), (canonical(index) + "\n").encode()


def render_project(g: Data, snapshot: Data | None = None) -> dict[str, bytes]:
    batches = validate_project(g)
    p = g["project"]
    header = (
        "Unverified offline preview"
        if snapshot is None
        else "Execution export " + snapshot["revision"]
    )
    project = [
        f"# {p['title']}",
        header,
        "[Business case](00-business-case.md)",
        fields(p, "qa"),
        "## Waves",
    ]
    decisions = ["# Decisions", header]
    for d in g["decisions"]:
        decisions.extend(
            [
                f'<a id="{d["id"].lower()}"></a>',
                f"## {d['id']}: {d['title']}",
                fields(d),
            ]
        )
    files = {}
    for w in g["waves"]:
        name = f"waves/{w['id']}-{w['slug']}"
        project.append(f"- [{w['id']}]({name}.md) {w['title']} ({w['status']})")
        md, index = render_wave(g, w, batches, snapshot)
        files["plan/" + name + ".md"] = md
        files["plan/" + name + ".graph.json"] = index
    files["plan/01-project.md"] = markdown(project)
    files["plan/decisions.md"] = markdown(decisions)
    files["plan/qa.md"] = markdown(["# QA", header, p["qa"]])
    return files


def verify_views(root: Path, prior: Data) -> None:
    for name, digest in prior.items():
        require(
            re.fullmatch(
                r"plan/(?:01-project\.md|qa\.md|decisions\.md|waves/W[0-9]+[A-Z]?-[a-z0-9-]+\.(?:md|graph\.json))",
                name,
            ),
            f"{name}: invalid publication path",
        )
        path = root / name
        require(
            path.resolve() == path
            and path.is_file()
            and sha(path.read_bytes()) == digest,
            f"{name}: projection drift",
        )
    folder = root / "plan"
    require(not folder.is_symlink(), "unsafe plan path")
    known = {GRAPH, BUSINESS, MANIFEST, "plan/waves", *prior}
    for path in folder.rglob("*"):
        require(
            not path.is_symlink() and path.relative_to(root).as_posix() in known,
            f"{path}: unknown projection or symlink",
        )


def write_views(
    root: Path, files: dict[str, bytes], prior: Data, *, dry_run: bool = False
) -> list:
    root = root.resolve()
    verify_views(root, prior)
    require(
        len({name.casefold() for name in files}) == len(files),
        "projection path collision",
    )
    changes = []
    for name in sorted(prior.keys() | files.keys()):
        path = root / name
        if name not in files:
            changes.append(["remove", name])
            if not dry_run:
                path.unlink()
        elif prior.get(name) != sha(files[name]):
            changes.append(["write", name])
            if not dry_run:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(files[name])
    return changes
