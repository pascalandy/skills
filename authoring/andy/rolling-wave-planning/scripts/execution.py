"""Effective state from an accepted graph and append-only execution comments."""

import os
from pathlib import Path

import plan_graph as legacy
from beads_cli import Workspace
from beads_projection import execution_snapshot, update
from project_graph import (
    Data,
    canonical,
    current,
    dependencies,
    mandate_decisions,
    parse,
    require,
    sha,
    valid,
)

PREFIX = "RWP "


def ledger(rows: Data) -> list[Data]:
    result = []
    keys = set()
    for key, row in rows.items():
        for c in row.get("comments", []):
            if c["text"].startswith(PREFIX):
                entry = parse(c["text"][len(PREFIX) :])
                request = entry["request"]
                require(
                    request["key"] not in keys
                    and entry["on"] == key
                    and c["author"] == "coordinator",
                    f"{key}: conflicting event",
                )
                keys.add(request["key"])
                result.append(entry)
    result.sort(key=lambda x: x["seq"])
    require(
        [x["seq"] for x in result] == list(range(len(result))), "broken event sequence"
    )
    return result


def replay(events: list[Data], request: Data) -> Data | None:
    require(legacy.is_text(request.get("key")), "missing event key")
    for event in events:
        if event["request"]["key"] == request["key"]:
            require(
                canonical(event["request"]) == canonical(request),
                "conflicting event key",
            )
            return event["result"]
    return None


def append(
    br: Workspace, rows: Data, request: Data, result: Data, on: str | None = None
) -> Data:
    events = ledger(rows)
    require(replay(events, request) is None, "event already recorded")
    key = on or request["target"]
    record = {"seq": len(events), "on": key, "request": request, "result": result}
    text = PREFIX + canonical(record)
    reply = br.call("comments", "add", rows[key]["id"], "--message=" + text, key=key)
    require(reply["text"] == text, f"{key}: missing execution comment")
    return result


def last(events: list[Data], key: str, *kinds: str) -> Data:
    return next(
        (
            e["result"]
            for e in reversed(events)
            if e["request"]["target"] == key and e["result"]["kind"] in kinds
        ),
        {},
    )


def fix_state(events: list[Data], key: str) -> str | None:
    """Track delivery and T9 even when QA records the reopen on the finding."""
    state = None
    for event in events:
        result = event["result"]
        kind = result["kind"]
        direct = event["request"]["target"] == key
        if direct and kind in ("complete", "seed", "drop"):
            state = kind
        elif state in ("complete", "seed") and (
            (direct and kind == "reopen")
            or (kind == "recheck" and result.get("reopened") == key)
        ):
            state = "reopened"
    return state


def assignment_status(rows: Data, request: Data, answer: Data) -> Data:
    """A replay confirms historical delivery, but the owner can already have changed."""
    k = request["target"]
    row = rows[k]
    entry = next(
        item
        for item in reversed(ledger(rows))
        if item["request"]["target"] == k
        and item["result"]["kind"] in ("claim", "transfer", "release")
    )
    owner = entry["result"]
    active = row["status"] == "in_progress" and owner.get("assignee") == row.get(
        "assignee"
    )
    return {
        "current": active
        and entry["request"]["key"] == request["key"]
        and owner.get("session") == answer["session"],
        "assignee": row.get("assignee") if active else None,
        "session": owner.get("session") if active else None,
    }


def protected(path: Path, root: Path) -> bytes:
    require(
        path.is_absolute()
        and path == path.resolve()
        and not path.is_relative_to(root.resolve())
        and path.is_file(),
        "use an external protected registry",
    )
    st = path.stat()
    require(
        st.st_uid == os.getuid() and not st.st_mode & 0o077,
        "require owner-only registry and session log",
    )
    return path.read_bytes()


def registry(root: Path, project: str, log: Path | None = None) -> Data:
    path = Path(os.environ.get("RWP_REGISTRY", ""))
    record = parse(protected(path, root))
    require(
        record.get("project") == project and record.get("coordinator"),
        "wrong Coordinator registry",
    )
    record.pop("proof", None)
    if log is not None:
        require(str(log) == record["session_log"], "untrusted session log")
        proof = {}
        for line in protected(log, root).splitlines():
            row = parse(line)
            require(row["evidence"] not in proof, "ambiguous session evidence")
            proof[row["evidence"]] = row
        record["proof"] = proof
    return record


def holds_for(g: Data, rows: Data) -> Data:
    events = ledger(rows)
    occ = current(g)
    holds = {}
    writers = sorted(
        (k, task["touches"])
        for k, task in g["tasks"].items()
        if task.get("touches")
        and rows[k]["status"] == "in_progress"
        and rows[k].get("assignee")
    )
    for w in g["waves"]:
        wid = w["id"]
        local = [k for k, o in occ.items() if o["wave"] == wid]
        shared = []
        if not w["active"]:
            shared.append("inactive")
        if not valid(g, w):
            shared.append("validation")
        if w["executor"] == "tbd" or any(
            g["epics"][e]["executor"] == "tbd" for e in w["epics"]
        ):
            shared.append("tbd")
        if any(
            g["tasks"][k]["executor"] == "human"
            and rows[k]["status"] != "closed"
            and occ[k]["state"] != "dropped"
            for k in local
        ):
            shared.append("human")
        for k in local:
            row = rows[k]
            t = g["tasks"][k]
            if row["status"] == "closed":
                continue
            reasons = list(shared)
            if "needs-replan" in rows.get(k.split("-")[0], {}).get("labels", []):
                reasons.append("needs-replan")
            if t["executor"] == "human":
                reasons.append("designated person")
            if occ[k]["state"] == "dropped":
                reasons.append("dropped")
            if row.get("assignee") or row["status"] == "in_progress":
                reasons.append("taken")
            else:
                for owner, paths in writers:
                    if any(
                        legacy.overlap(path, other)
                        for path in t.get("touches", [])
                        for other in paths
                    ):
                        reasons.append("overlap " + owner)
            if set(row.get("labels", [])).intersection(legacy.STOP_LABELS) or any(
                s.startswith(legacy.WIP_PREFIX) for s in row.get("labels", [])
            ):
                reasons.append("stop")
            if last(events, k, "hold", "resume").get("kind") == "hold":
                reasons.append("operator")
            if last(events, k, "needs", "claim").get("kind") == "needs":
                reasons.append("needs")
            if last(events, k, "verdict", "seed", "waive").get("verdict") == "rejected":
                reasons.append("rejected")
            if (
                last(events, k.split("-")[0], "needs-replan", "permission").get("kind")
                == "needs-replan"
            ):
                reasons.append("needs-replan")
            for dep in dependencies(t):
                outcome = last(
                    events, dep, "verdict", "waive", "complete", "seed", "drop"
                )
                if (
                    occ[dep]["state"] == "dropped"
                    or outcome.get("kind") == "drop"
                    or (
                        rows[dep]["status"] == "closed"
                        and g["tasks"][dep]["kind"] == "qa"
                        and outcome.get("kind") != "waive"
                        and outcome.get("verdict") not in legacy.PASSING
                    )
                    or outcome.get("verdict") == "rejected"
                ):
                    reasons.append("outcome " + dep)
                if rows[dep]["status"] == "closed" and not outcome:
                    reasons.append("proof " + dep)
            if reasons:
                holds[k] = reasons
    return holds


def eligible_tasks(g: Data, rows: Data, inventory: Data, holds: Data) -> list[str]:
    return sorted(
        k
        for k in g["tasks"]
        if k not in holds
        and rows[k]["status"] == "open"
        and not rows[k].get("assignee")
        and all(
            inventory[d["id"]]["status"] == "closed"
            for d in rows[k].get("dependencies", [])
            if d["dependency_type"] == "blocks"
        )
    )


def reconcile(
    br: Workspace,
    g: Data,
    manifest: Data,
    *,
    write: bool = True,
    passing: str = "",
) -> Data:
    inv = br.inventory()
    rows = execution_snapshot(g, inv)
    holds = holds_for(g, rows)
    if passing and "needs" in holds.get(passing, []):
        holds[passing].remove("needs")
        if not holds[passing]:
            del holds[passing]
    for k in g["tasks"]:
        row = rows[k]
        if row["status"] in ("open", "deferred"):
            want = "deferred" if k in holds else "open"
            if row["status"] != want:
                require(write, f"{k}: stale hold")
                update(br, row["id"], "--status", want)
                row["status"] = want
    ready = eligible_tasks(g, rows, inv, holds)
    ids = {v["id"]: k for k, v in rows.items()}
    raw = br.call("ready")
    require(
        isinstance(raw, list) and all(r["id"] in inv for r in raw), "invalid br ready"
    )
    observed = sorted(ids[r["id"]] for r in raw if r["id"] in ids)
    require(
        ready == observed, f"frontier mismatch: expected {ready}, observed {observed}"
    )
    if write:
        manifest["holds"] = holds
    else:
        require(manifest["holds"] == holds, "hold manifest drift")
    return {"ready": ready, "holds": holds}


def verify_needs(
    checks: list[Data],
    events: list[Data],
    request: Data,
    actor: str,
    head: str,
    auth: Data,
) -> bool:
    k = request["target"]
    session = auth["sessions"].get(actor, {})
    require(
        session.get("live") is True
        and legacy.is_text(session.get("id"))
        and session["target"] == k
        and session["request"] == request["key"],
        "untrusted needs session",
    )
    used = {n["evidence"] for e in events for n in e["request"].get("needs", [])}
    require(
        isinstance(request.get("needs"), list) and len(checks) == len(request["needs"]),
        f"{k}: missing needs evidence",
    )
    for need, proof in zip(checks, request["needs"], strict=True):
        token = proof["evidence"]
        actual = auth.get("proof", {}).get(token)
        require(
            legacy.is_text(token)
            and type(proof["exit"]) is int
            and isinstance(actual, dict)
            and type(actual.get("exit")) is int
            and {x: proof[x] for x in need} == need
            and token not in used
            and actual
            == {
                "evidence": token,
                "session": session["id"],
                "executor": actor,
                "request": request["key"],
                "target": k,
                "head": head,
                "check": need["check"],
                "exit": proof["exit"],
            },
            f"{k}: untrusted needs proof",
        )
        used.add(token)
    return all(p["exit"] == 0 for p in request["needs"])


def qa_scope(g: Data, epic: str, events: list[Data], key: str = "") -> str:
    """Bind proof to the Epic's definition and deliveries. Findings gate closure separately."""
    tasks = {k: t for k, t in g["tasks"].items() if k.startswith(epic + "-")}
    if key in tasks and tasks[key]["kind"] == "qa" and not tasks[key]["final"]:
        tasks = {k: tasks[k] for k in [key, *tasks[key]["verifies"]]}
    inputs = [
        {k: v for k, v in g["epics"][epic].items() if k != "next"},
        tasks,
        mandate_decisions(g, set(tasks)),
        [
            e
            for e in events
            if e["request"]["target"] in tasks
            and e["request"]["target"].startswith(epic + "-T")
            and e["result"]["kind"] in ("complete", "seed", "drop", "reopen")
        ],
    ]
    return sha(canonical(inputs).encode())


def claim(
    br: Workspace, g: Data, m: Data, request: Data, head: str, auth: Data
) -> Data:
    rows = execution_snapshot(g, br.inventory())
    events = ledger(rows)
    if prior := replay(events, request):
        return prior
    k, actor = request["target"], request["executor"]
    session = auth["sessions"][actor]
    require(request["head"] == head, "untrusted claim")
    require(
        k in g["tasks"]
        and not rows[k].get("assignee")
        and rows[k]["status"] in ("open", "deferred"),
        f"{k}: unavailable",
    )
    passed = verify_needs(g["tasks"][k]["needs"], events, request, actor, head, auth)
    status = reconcile(br, g, m, passing=k)
    require(k in status["ready"], f"{k}: held or blocked")
    if not passed:
        result = append(br, rows, request, {"kind": "needs", "held": True})
        reconcile(br, g, m)
        return result
    uid = rows[k]["id"]
    update(br, uid, "--claim", actor=actor)
    row = br.show(uid)
    require(
        row.get("assignee") == actor and row["status"] == "in_progress",
        f"{k}: claim failed readback",
    )
    result: Data = {}
    if g["tasks"][k]["kind"] == "qa":
        result["scope"] = qa_scope(g, k.split("-")[0], events, k)
    if k.endswith("-DEMO"):
        previous = last(events, k, "claim")
        result["scope"] = (
            previous["scope"] if previous else demo_scope(g, k.split("-")[0])
        )
    return append(
        br,
        rows,
        request,
        {
            "kind": "claim",
            **result,
            "assignee": actor,
            "session": session["id"],
            "bead": uid,
            "head": head,
        },
    )


def release(br: Workspace, row: Data, proof: Data, owner: Data) -> None:
    require(
        row["status"] == "in_progress"
        and proof["session"] == owner["session"]
        and proof["terminal"] is True
        and proof["watches_released"] is True
        and proof["transfer"] == "none"
        and proof["branch"]
        and row["assignee"] == owner["assignee"],
        "unproven end of assignment",
    )
    labels = [
        arg
        for lab in row.get("labels", [])
        if lab.startswith(legacy.WIP_PREFIX)
        for arg in ("--remove-label", lab)
    ]
    update(br, row["id"], "--assignee=", "--status", "open", *labels)


def demo_scope(g: Data, wid: str) -> list[str]:
    return sorted(
        k
        for k, o in current(g).items()
        if o["wave"] == wid
        and o["state"] != "dropped"
        and g["tasks"][k]["kind"] == "task"
    )
