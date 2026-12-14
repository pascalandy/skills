"""Compare owned Bead fields and typed edges using logical identities."""

from project_graph import Data, current, dependencies, require
from projections import fields


def external(g: Data, key: str) -> str:
    return f"rwp:{g['project']['slug']}:{key}"


def intent(g: Data, prior: Data) -> Data:
    result = {}

    def node(
        key: str,
        kind: str,
        parent: str | None,
        row: Data,
        edges: list[str] | None = None,
    ) -> None:
        require(key not in result, f"{key}: duplicate identity")
        result[key] = {
            "parent": parent,
            "title": row["title"],
            "description": fields(row) or row["title"],
            "label": "rwp-" + kind,
            "type": "epic"
            if kind in ("project", "wave", "epic")
            else "bug"
            if kind == "finding"
            else "task",
            "edges": {
                dep: (
                    "related"
                    if kind in ("decision", "finding", "discovery")
                    else "blocks"
                )
                for dep in sorted(edges or [])
            },
        }
        require(parent not in result[key]["edges"], f"{key}: conflicting parent edge")

    p = g["project"]
    node(
        "PROJECT",
        "project",
        None,
        {
            "title": p["title"],
            "objective": p["objective"],
            "constraints": p["constraints"],
        },
    )
    for w in g["waves"]:
        node(
            w["id"],
            "wave",
            "PROJECT",
            {"title": w["title"], "goal": w.get("goal", ""), "exit": w.get("exit", [])},
        )
    occ = current(g)
    for key, e in sorted(g["epics"].items()):
        parents = [
            o["wave"]
            for k, o in occ.items()
            if k.startswith(key + "-") and o["state"] == "live"
        ]
        parent = (
            parents[0]
            if parents
            else [w["id"] for w in g["waves"] if key in w["epics"]][-1]
        )
        node(key, "epic", parent, {k: v for k, v in e.items() if k != "next"})
    for key, t in sorted(g["tasks"].items()):
        node(
            key,
            t["kind"],
            key.split("-")[0],
            t,
            [] if occ[key]["state"] == "dropped" else dependencies(t),
        )
        for step in t.get("steps", []):
            node(step["id"], "subtask", key, step)
    for d in g["decisions"]:
        node(
            d["id"],
            "decision",
            "PROJECT",
            d,
            [i for i in d["targets"] if i != "PROJECT"],
        )
    for key, r in sorted(g["reports"].items()):
        node(
            key,
            r["kind"],
            r["epic"],
            {"title": key, "evidence": r["evidence"]},
            [r["origin"]]
            + ([r["fix"]] if r.get("fix") and r["fix"] != r["origin"] else []),
        )
    for k, row in prior.get("owned", {}).items():
        if row["label"] in ("rwp-finding", "rwp-discovery"):
            result.setdefault(k, row)
    return result


def execution_snapshot(g: Data, inventory: Data) -> Data:
    prefix = external(g, "")
    result = {}
    for uid, row in inventory.items():
        ref = row.get("external_ref") or ""
        if ref.startswith(prefix):
            k = ref[len(prefix) :]
            require(
                k not in result and uid == row["id"],
                f"{ref}: duplicate or mismatched identity",
            )
            result[k] = row
    return result


def plan_beads_changes(g: Data, prior: Data, inventory: Data) -> list[Data]:
    desired = intent(g, prior)
    actual = execution_snapshot(g, inventory)
    bindings = prior.get("bindings", {})
    owned = prior.get("owned", {})
    require(
        bindings.keys() == owned.keys()
        and {k: r["id"] for k, r in actual.items()} == bindings,
        "missing or conflicting published identity",
    )
    require(
        owned.keys() <= desired.keys(),
        f"missing disposition for {sorted(owned.keys() - desired.keys())}",
    )
    ops = []

    def op(action: str, key: str, field: str, before: object, after: object) -> None:
        ops.append(
            {
                "action": action,
                "key": key,
                "field": field,
                "before": before,
                "after": after,
                "reason": "approved " + field,
            }
        )

    ids = {uid: k for k, uid in bindings.items()}
    for key, target in desired.items():
        if key not in owned:
            op(
                "create",
                key,
                "record",
                None,
                {k: v for k, v in target.items() if k != "edges"},
            )
            continue
        old = owned[key]
        row = actual[key]
        reserved = sorted(
            label for label in row.get("labels", []) if label.startswith("rwp-")
        )
        require(
            reserved == [old["label"]]
            and row["issue_type"] == old["type"]
            and target["type"] == old["type"]
            and target["label"] == old["label"],
            f"{key}: managed label or type conflict",
        )
        for name in ("title", "description", "parent"):
            observed = row.get(name)
            if name == "parent" and observed:
                observed = ids.get(observed, observed)
            require(observed == old[name], f"{key}: managed {name} drift")
            if target[name] != observed:
                require(row["status"] != "closed", f"{key}: closed history")
                require(
                    name == "title" or not row.get("assignee"),
                    f"{key}: scope claimed by {row.get('assignee')}",
                )
                if name == "parent":
                    require(
                        old["label"] == "rwp-epic"
                        and not any(
                            r.get("assignee") and r["status"] != "closed"
                            for k, r in actual.items()
                            if k.startswith(key + "-")
                        ),
                        f"{key}: unsafe parent change",
                    )
                op("patch", key, name, observed, target[name])
    for key, target in desired.items():
        old = owned.get(key, {}).get("edges", {})
        observed = {}
        row = actual.get(key, {})
        for d in row.get("dependencies", []):
            if d["dependency_type"] != "parent-child":
                endpoint = ids.get(d["id"], d["id"])
                require(
                    endpoint not in observed,
                    f"{key}: multiple edge types for {endpoint}",
                )
                observed[endpoint] = d["dependency_type"]
        for dep, kind in old.items():
            require(observed.get(dep) == kind, f"{key}: owned edge drift {dep}")
        for dep in sorted(old.keys() | target["edges"].keys()):
            new = target["edges"].get(dep)
            require(
                dep in desired and (dep in old or dep not in observed),
                f"{key}: unmanaged edge conflict {dep}",
            )
            if new != old.get(dep):
                require(
                    not row.get("assignee") and row.get("status") != "closed",
                    f"{key}: cannot edit claimed or closed links",
                )
                if dep in old:
                    op("remove", key, dep, old[dep], None)
                if new:
                    op("add", key, dep, None, new)
    order = ["create", "patch", "remove", "add"]
    return sorted(ops, key=lambda op: order.index(op["action"]))
