"""Compare owned Bead fields and typed edges using logical identities."""

import plan_graph as legacy
from beads_cli import BrFailure, TextRefusal, Workspace
from project_graph import Data, current, dependencies, require, sha
from projections import fields


def external(g: Data, key: str) -> str:
    return f"rwp:{g['project']['slug']}:{key}"


def live_parents(occ: Data, epic: str) -> set[str]:
    return {
        o["wave"]
        for k, o in occ.items()
        if k.startswith(epic + "-") and o["state"] == "live"
    }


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
        memberships = [w for w in g["waves"] if key in w["epics"]]
        history = {o["wave"] for k, o in occ.items() if k.startswith(key + "-")}
        live = live_parents(occ, key)
        actual = [w["id"] for w in memberships if w["id"] in history]
        planned = [
            w["id"]
            for w in memberships
            if w["status"] != "dropped" and not legacy.PARKED.fullmatch(w["id"])
        ]
        parent = (
            next(iter(live))
            if live
            else (actual or planned or [memberships[-1]["id"]])[-1]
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

    occ = current(g)
    ready_waves = {
        w["id"]
        for w in g["waves"]
        if w["status"] == "ready" and not legacy.PARKED.fullmatch(w["id"])
    }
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
        fields_to_check = ("title", "description", "parent")
        if row["status"] == "closed" and any(
            target[f] != old[f] for f in fields_to_check
        ):
            require(
                old["label"] == "rwp-epic"
                and target["parent"] in ready_waves
                and live_parents(occ, key) == {target["parent"]}
                and any(
                    k.startswith(key + "-")
                    and o["state"] == "live"
                    and actual.get(k, {}).get("status") != "closed"
                    for k, o in occ.items()
                ),
                f"{key}: closed history",
            )
            op("reopen", key, "status", "closed", "deferred")
        for name in fields_to_check:
            observed = row.get(name)
            if name == "parent" and observed:
                observed = ids.get(observed, observed)
            require(observed == old[name], f"{key}: managed {name} drift")
            if target[name] != observed:
                require(
                    name == "title" or not row.get("assignee"),
                    f"{key}: scope claimed by {row.get('assignee')}",
                )
                if name == "parent":
                    require(old["label"] == "rwp-epic", f"{key}: unsafe parent change")
                if old["label"] == "rwp-epic" and name != "title":
                    for child, item in actual.items():
                        if child.startswith(key + "-") and item["status"] != "closed":
                            require(
                                not item.get("assignee"),
                                f"{key}: unsafe {name} change, scope claimed by {item.get('assignee')} on {child}",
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
    order = ["reopen", "create", "patch", "remove", "add"]
    return sorted(ops, key=lambda op: order.index(op["action"]))


def create_node(br: Workspace, g: Data, key: str, node: Data, bindings: Data) -> str:
    parent = ["--parent", bindings[node["parent"]]] if node["parent"] else []
    ref = external(g, key)
    try:
        created = br.call(
            "create",
            "--status",
            "deferred",
            "--external-ref",
            ref,
            "--type",
            node["type"],
            "--title=" + node["title"],
            "--description-file",
            "-",
            "--labels",
            node["label"],
            *parent,
            body=node["description"],
            key=key,
        )
    except BrFailure:
        created = execution_snapshot(g, br.inventory()).get(key)
        if not created:
            raise
    require(created["external_ref"] == ref, f"{key}: create returned conflicting key")
    return created["id"]


def update(
    br: Workspace, uid: str, *args: str, body: str = "", actor: str = "coordinator"
) -> None:
    timestamp = br.show(uid)["updated_at"]
    result = br.call(
        "update",
        uid,
        "--if-unchanged",
        timestamp,
        *args,
        body=body,
        actor=actor,
        key=uid,
    )
    require(
        isinstance(result, list) and len(result) == 1 and result[0]["id"] == uid,
        f"{uid}: uncertain update",
    )


def description(br: Workspace, uid: str, g: Data, op: Data) -> None:
    before = br.show(uid)
    require(
        before["description"] == op["before"] and not before.get("assignee"),
        f"{uid}: stale brief",
    )
    args = ["--description-file", "-"]
    try:
        update(br, uid, *args, body=op["after"])
    except TextRefusal:
        if br.show(uid) != before or not any(
            d["status"] == "accepted"
            and d["targets"] == [op["key"]]
            and d.get("field") == "description"
            and d.get("before_sha256") == sha(op["before"].encode())
            and d.get("after_sha256") == sha(op["after"].encode())
            for d in g["decisions"]
        ):
            raise
        update(br, uid, *args, "--force", body=op["after"])
    after = br.show(uid)
    for field in (
        "status",
        "assignee",
        "comments",
        "dependencies",
        "labels",
        "notes",
        "parent",
    ):
        require(
            before.get(field) == after.get(field),
            f"{uid}: {field} changed during rewrite",
        )


def apply_beads_changes(
    br: Workspace,
    g: Data,
    prior: Data,
    inventory: Data,
    *,
    release: tuple[str, ...] = (),
) -> Data:
    ops = plan_beads_changes(g, prior, inventory)
    bindings = dict(prior.get("bindings", {}))
    for op in ops:
        action, key, name, value = (op[x] for x in ("action", "key", "field", "after"))
        if action == "reopen":
            br.call("reopen", bindings[key], key=key)
            update(br, bindings[key], "--status", "deferred")
        elif action == "create":
            bindings[key] = create_node(br, g, key, value, bindings)
        elif action == "patch":
            if name == "description":
                description(br, bindings[key], g, op)
            elif name == "parent":
                update(br, bindings[key], "--parent", bindings[value])
            else:
                update(br, bindings[key], "--title=" + value)
        else:
            br.call(
                "dep",
                action,
                bindings[key],
                bindings[name],
                "--type",
                value or op["before"],
                key=key,
            )
    for key in release:
        update(br, bindings[key], "--status", "open")
    result = {"bindings": bindings, "owned": intent(g, prior)}
    require(not plan_beads_changes(g, result, br.inventory()), "incomplete candidate")
    return result
