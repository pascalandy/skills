"""Verified execution events, delivery receipts and operator interventions."""

import re

import plan_graph as legacy
from beads_cli import Workspace
from beads_projection import create_node, execution_snapshot, update
from execution import (
    append,
    fix_state,
    holds_for,
    last,
    ledger,
    release,
    replay,
    verify_needs,
)
from plan_ref import Repo
from project_graph import Data, canonical, current, dependencies, require, sha


def links(g: Data, key: str, uid: str, head: str) -> str:
    root = f"https://github.com/{g['project']['repository']}/blob/{head}"
    return f"RWP {g['project']['slug']} {key}\nBead {uid}\n{root}/plan/project.graph.json\n{root}/.beads/issues.jsonl"


def revision(value: str) -> str:
    require(re.fullmatch("[0-9a-f]{40}", value), "expected a full commit SHA")
    return value


def delivery(repo: Repo, g: Data, p: Data) -> Data:
    pr = p["pr"]
    require(
        pr["repository"] == g["project"]["repository"]
        and type(pr["number"]) is int
        and pr["number"] > 0
        and pr["url"] == f"https://github.com/{pr['repository']}/pull/{pr['number']}"
        and revision(pr["head"]) == pr["reviewed"]
        and pr["merged"],
        "missing PR or reviewed head proof",
    )
    repo.git("merge-base", "--is-ancestor", revision(pr["merged"]), repo.default)
    return pr


def close(br: Workspace, rows: Data, k: str, reason: str) -> None:
    uid = rows[k]["id"]
    require(rows[k]["status"] != "closed", f"{k}: already closed")
    result = br.call("close", uid, "--reason", reason, key=k)
    require(
        [r["id"] for r in result] == [uid] and br.show(uid)["status"] == "closed",
        f"{k}: closure refused",
    )


def drop_work(br: Workspace, g: Data, rows: Data) -> None:
    for k, o in current(g).items():
        if o["state"] != "dropped" or rows[k]["status"] == "closed":
            continue
        require(not rows[k].get("assignee"), f"{k}: stop assignment before drop")
        event = {"target": k, "key": "drop-" + k, "kind": "drop", "reason": o["reason"]}
        append(br, rows, event, {"kind": "drop", "reason": o["reason"]})
        for step in g["tasks"][k].get("steps", []):
            if rows[step["id"]]["status"] != "closed":
                close(br, rows, step["id"], event["key"])
        close(br, rows, k, event["key"])
        rows.update(execution_snapshot(g, br.inventory()))


def report(br: Workspace, g: Data, m: Data, rows: Data, req: Data) -> Data:
    origin = req["target"]
    payload = req["payload"]
    wave = current(g)[origin]["wave"]
    epic = payload.get("epic", origin.split("-")[0])
    require(
        epic in g["epics"]
        and epic in next(w["epics"] for w in g["waves"] if w["id"] == wave),
        "report requires target Epic",
    )
    kind = "finding" if req["kind"] == "qa-finding" else "discovery"
    prefix = epic + ("-F" if kind == "finding" else "-X")
    number = g["epics"][epic]["next"][kind]
    while f"{prefix}{number:02}" in rows:
        number += 1
    key = f"{prefix}{number:02}"
    require(payload["summary"] and payload["summary"].strip(), "missing report summary")
    node = {
        "title": key,
        "description": "- Evidence: " + req["evidence"],
        "parent": epic,
        "edges": {origin: "related"},
        "type": "bug" if kind == "finding" else "task",
        "label": "rwp-" + kind,
    }
    uid = create_node(br, g, key, node, m["bindings"])
    br.call("dep", "add", uid, rows[origin]["id"], "--type", "related")
    m["bindings"][key] = uid
    m["owned"][key] = node
    rows[key] = br.show(uid)
    return append(
        br,
        rows,
        req,
        {
            "id": key,
            "kind": kind,
            "origin": origin,
            "wave": wave,
            "epic": epic,
            "evidence": req["evidence"],
        },
        on=key,
    )


def check_reports(g: Data, old: Data | None, rows: Data) -> None:
    events = ledger(rows)
    previous = old["reports"] if old else {}
    require(previous.keys() <= g["reports"].keys(), "lost report disposition")
    for k, r in g["reports"].items():
        if k in previous and rows[k]["status"] == "closed":
            require(previous[k] == r, f"{k}: closed report history")
        source = next((e["result"] for e in events if e["result"].get("id") == k), None)
        migrated = k in g.get("migration", {}).get("issues", {})
        if migrated:
            source = previous.get(k, r)
        require(
            source
            and all(
                source[x] == r[x]
                for x in ("kind", "origin", "wave", "epic", "evidence")
            ),
            f"{k}: changed or missing report evidence",
        )
        require(
            any(
                d["id"] == r["decision"]
                and d["status"] == "accepted"
                and (
                    k in d["targets"]
                    or (
                        migrated
                        and re.search(
                            re.escape(r["evidence"]) + r"(?!\d)", d.get("legacy", "")
                        )
                    )
                )
                for d in g["decisions"]
            ),
            f"{k}: missing accepted triage decision",
        )


def close_discoveries(br: Workspace, g: Data, rows: Data) -> None:
    for k, r in g["reports"].items():
        if r["kind"] == "discovery" and rows[k]["status"] != "closed":
            close(br, rows, k, r["decision"])


def verify_event(auth: Data, req: Data, repo: Repo) -> None:
    proof = auth["proofs"].get(req["key"])
    require(
        req["actor"]
        and req["evidence"]
        and isinstance(req["payload"], dict)
        and proof
        and proof["head"] == repo.head
        and proof["sha256"] == sha(canonical(req).encode()),
        "missing authenticated event or stale proof",
    )


def record_event(
    br: Workspace, g: Data, m: Data, req: Data, auth: Data, repo: Repo
) -> Data:
    inventory = br.inventory()
    rows = execution_snapshot(g, inventory)
    events = ledger(rows)
    if prior := replay(events, req):
        return prior
    verify_event(auth, req, repo)
    k, kind, actor, p = (req[x] for x in ("target", "kind", "actor", "payload"))
    row = rows[k]
    t = g["tasks"].get(k, {})
    owner = last(events, k, "claim", "transfer")
    assigned = (
        row.get("assignee") == actor
        and owner.get("assignee") == actor
        and row["status"] == "in_progress"
    )
    result = {"kind": kind, "actor": actor, "evidence": req["evidence"]}
    human = t.get("executor") == "human"
    require(
        "needs" not in req or (human and kind in ("step", "complete") and t["needs"]),
        "unexpected needs evidence",
    )
    if kind in ("step", "complete"):
        require(
            t.get("kind") == "task"
            and (
                (assigned and not human)
                or (
                    human
                    and actor == t.get("human")
                    and any(
                        w["active"] and w["id"] == current(g)[k]["wave"]
                        for w in g["waves"]
                    )
                )
            ),
            "claim or designated person required",
        )
        if human:
            require(
                row["status"] != "closed"
                and not set(holds_for(g, rows).get(k, []))
                - {"human", "designated person"}
                and all(rows[dep]["status"] == "closed" for dep in dependencies(t))
                and all(
                    inventory[edge["id"]]["status"] == "closed"
                    for edge in row.get("dependencies", [])
                    if edge["dependency_type"] == "blocks"
                ),
                f"{k}: check Wave validation, holds and prerequisite outcomes",
            )
            if t["needs"]:
                require(
                    verify_needs(t["needs"], events, req, actor, repo.head, auth),
                    f"{k}: failed needs check",
                )
    if kind in ("discovery", "qa-finding"):
        require(
            assigned or (kind == "discovery" and actor == auth["coordinator"]),
            f"{k}: unauthorized reporter",
        )
        require(kind != "qa-finding" or t.get("kind") == "qa", "finding requires QA")
        return report(br, g, m, rows, req)
    if kind in (
        "hold",
        "resume",
        "release",
        "transfer",
        "reopen",
        "resolve-impediment",
    ):
        require(
            actor == auth["coordinator"] and k in g["tasks"], "Coordinator required"
        )
        if kind in ("transfer", "release") and row["status"] == "in_progress":
            require(
                isinstance(p.get("transfer_log"), str) and p["transfer_log"].strip(),
                "missing checked transfer log",
            )
            outgoing = auth["sessions"].get(owner["assignee"], {})
            require(
                outgoing.get("live") is False
                and outgoing["id"] == owner["session"]
                and outgoing["target"] == k,
                "verify outgoing session has ended",
            )
        if kind == "resolve-impediment":
            require(
                row["status"] in ("open", "deferred")
                and not row.get("assignee")
                and "0-impediment" in row.get("labels", [])
                and p["reason"].strip()
                and any(
                    e["request"]["target"] == k
                    and e["request"]["kind"] == "seed"
                    and "0-impediment" in e["request"]["issue"]["labels"]
                    for e in events
                ),
                f"{k}: no unresolved imported impediment",
            )
            update(br, row["id"], "--remove-label", "0-impediment")
        elif kind == "release":
            release(br, row, p, owner)
            result.update(branch=p["branch"], previous=owner)
        elif kind == "transfer":
            successor = p["successor"]
            session = auth["sessions"][successor]
            require(
                row["status"] == "in_progress"
                and p["terminal"] is True
                and p["watches_released"] is True
                and p["acknowledged"] is True
                and p["session"] == owner["session"]
                and row["assignee"] == owner["assignee"]
                and session["live"] is True
                and session["target"] == k
                and legacy.is_text(session.get("id"))
                and session["id"] != owner["session"]
                and p["revision"],
                "incomplete transfer",
            )
            update(br, row["id"], "--assignee", successor)
            result.update(assignee=successor, session=session["id"])
        elif kind == "reopen":
            require(
                t.get("fixes")
                and row["status"] == "closed"
                and current(g)[k]["state"] != "dropped"
                and fix_state(events, k) in ("complete", "seed")
                and any(
                    w["id"] == current(g)[k]["wave"] and w["active"] for w in g["waves"]
                ),
                "T9 requires active fix",
            )
            br.call("reopen", row["id"])
            update(br, row["id"], "--assignee=")
        else:
            require(
                not row.get("assignee") and row["status"] != "closed" and p["reason"],
                f"{k}: stop current assignment first",
            )
    elif kind == "step":
        pending = [s["id"] for s in t["steps"] if rows[s["id"]]["status"] != "closed"]
        require(pending and pending[0] == p["step"], "steps must close in order")
        result.update(step=p["step"], commit=revision(p["commit"]))
        close(br, rows, p["step"], p["commit"])
    elif kind == "demo":
        require(
            assigned and t.get("kind") == "demo" and p["record"] and p["index"],
            "claimed demo and record required",
        )
        require(
            p.get("files") or p.get("no_visible_change"),
            "provide demo files or a no-visible-change reason",
        )
        result.update(
            scope=last(events, k, "claim")["scope"],
            record=p["record"],
            pr=delivery(repo, g, p),
        )
        close(br, rows, k, req["key"])
    elif kind == "complete":
        require(
            all(rows[s["id"]]["status"] == "closed" for s in t["steps"]),
            "unfinished steps",
        )
        if t["executor"] == "human" or t.get("no_pr"):
            require(p["outcome"] and p["accepted"] is True, "missing accepted outcome")
            result["outcome"] = p["outcome"]
        else:
            result["pr"] = delivery(repo, g, p)
        close(br, rows, k, req["key"])
    else:
        from quality import quality_event

        result = quality_event(br, repo, g, rows, req, auth, assigned)
    return append(br, rows, req, result)


def reconcile_waves(br: Workspace, g: Data) -> None:
    rows = execution_snapshot(g, br.inventory())
    events = ledger(rows)
    occ = current(g)
    for w in g["waves"]:
        wid = w["id"]
        demo = wid + "-DEMO"
        if "demo_scope" in w:
            require(
                last(events, demo, "claim").get("scope") == w["demo_scope"],
                f"{demo}: unverified claim scope",
            )
        if w["status"] == "implemented":
            require(
                demo in rows
                and rows[demo]["status"] == "closed"
                and last(events, demo, "demo", "seed"),
                f"{wid}: missing demo delivery",
            )
            for k, o in occ.items():
                if o["wave"] != wid or rows[k]["status"] == "closed":
                    continue
                # Q4 keeps a rejected gate open while its successor is pending.
                require(
                    g["tasks"][k]["kind"] == "qa"
                    and last(events, k, "verdict", "seed").get("verdict") == "rejected",
                    f"{wid}: finish or carry {k}",
                )
        children = [r for r in rows.values() if r.get("parent") == rows[wid]["id"]]
        terminal = w["status"] in ("implemented", "dropped") and all(
            r["status"] == "closed" for r in children
        )
        if terminal and rows[wid]["status"] != "closed":
            close(br, rows, wid, "review " + w.get("checkpoint", wid))
        elif not terminal and rows[wid]["status"] == "closed":
            br.call("reopen", rows[wid]["id"])
            update(br, rows[wid]["id"], "--status", "deferred")
