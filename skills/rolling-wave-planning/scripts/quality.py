"""QA verdicts, independent proof and the Epic closure gate."""

import plan_graph as legacy
from beads_cli import Workspace
from beads_projection import execution_snapshot, update
from events import close, delivery, revision
from execution import fix_state, last, ledger
from plan_ref import Repo
from project_graph import (
    Data,
    canonical,
    counted_epics,
    current,
    has_consumer,
    require,
    sha,
    successor_map,
)


def scope(g: Data, epic: str, events: list[Data]) -> str:
    """Bind proof to the Epic's definition and deliveries. Findings gate closure separately."""
    tasks = {k: t for k, t in g["tasks"].items() if k.startswith(epic + "-")}
    inputs = [
        {k: v for k, v in g["epics"][epic].items() if k != "next"},
        tasks,
        [
            e
            for e in events
            if e["request"]["target"].startswith(epic + "-T")
            and e["result"]["kind"] in ("complete", "seed", "drop", "reopen")
        ],
    ]
    return sha(canonical(inputs).encode())


def ancestor(repo: Repo, older: str, newer: str) -> bool:
    try:
        repo.git("merge-base", "--is-ancestor", revision(older), revision(newer))
    except ValueError:
        return False
    return True


def covers_delivery(
    repo: Repo,
    epic: str,
    events: list[Data],
    tested: str,
    targets: list[str] | None = None,
) -> bool:
    """Keep proof across unrelated default-branch changes, including record PRs."""
    if not tested or not ancestor(repo, tested, repo.default):
        return False
    merged = set()
    for event in events:
        request, result = event["request"], event["result"]
        if not request["target"].startswith(epic + "-T"):
            continue
        if targets is not None and request["target"] not in targets:
            continue
        if result["kind"] == "seed":
            merged.update(p["merged"] for p in request["issue"]["prs"] if p["merged"])
        elif result["kind"] == "complete" and "pr" in result:
            merged.add(result["pr"]["merged"])
    return all(ancestor(repo, commit, tested) for commit in merged)


def decision(g: Data, key: str, p: Data) -> None:
    require(
        p["pm_approved"] is True
        and any(
            d["id"] == p["decision"]
            and d["status"] == "accepted"
            and d.get("pm_approved") is True
            and key in d["targets"]
            for d in g["decisions"]
        ),
        f"{key}: missing scoped PM decision",
    )


def independent(events: list[Data], epic: str, actor: str) -> bool:
    return not any(
        e["request"]["target"].startswith(epic + "-T")
        and actor in (e["result"].get("actor"), e["result"].get("assignee"))
        for e in events
    )


def rejection_count(events: list[Data], epic: str, kind: str) -> int:
    count = 0
    for e in reversed(events):
        result = e["result"]
        if e["request"]["target"].split("-")[0] != epic:
            continue
        if result["kind"] == "permission" and (kind == "candidate-qa") == bool(
            result.get("retry")
        ):
            break
        seeded = (
            kind == "verdict"
            and result["kind"] == "seed"
            and result.get("verdict") in legacy.VERDICTS
        )
        if (result["kind"] == kind or seeded) and result.get(
            "verdict"
        ) != "infrastructure":
            if result["verdict"] != "rejected":
                break
            count += 1
    return count


def verdict_key(result: Data) -> str:
    if result.get("kind") == "seed" and result.get("verdict") in legacy.VERDICTS:
        return f"legacy-{result['number']}"
    return result.get("key", "") if result.get("kind") == "verdict" else ""


def epic_closable(g: Data, rows: Data, epic: str, repo: Repo) -> list[str]:
    events = ledger(rows)
    missing = []
    final = False
    occ = current(g)
    replaced = successor_map(g)
    fingerprint = scope(g, epic, events)
    for key, t in g["tasks"].items():
        if not key.startswith(epic + "-"):
            continue
        result = last(
            events, key, "complete", "seed", "verdict", "waive", "drop", "reopen"
        )
        if occ[key]["state"] == "dropped" and result.get("kind") == "drop":
            continue
        if t["kind"] == "task":
            if rows[key]["status"] != "closed" or result.get("kind") not in (
                "complete",
                "seed",
            ):
                missing.append(key + " delivery")
            continue
        proof_key = verdict_key(result)
        if g["project"]["policy"]["record_pr"] and proof_key:
            record = last(events, key, "record-pr")
            tested = result.get("revision") or record.get("revision")
            if (
                record.get("verdict_key") != proof_key
                or not tested
                or not ancestor(repo, tested, record["pr"]["merged"])
                or not ancestor(repo, record["pr"]["merged"], repo.default)
            ):
                missing.append(key + " record PR")
        if key in replaced:
            if result.get("verdict") != "rejected":
                missing.append(key + " rejection")
            continue
        waived = result.get("kind") == "waive"
        if not waived and result.get("verdict") not in legacy.PASSING:
            missing.append(key + " verdict")
            continue
        if t["final"]:
            final = (
                final
                or waived
                or (
                    result.get("scope") == fingerprint
                    and covers_delivery(repo, epic, events, result.get("revision", ""))
                    and independent(events, epic, result["actor"])
                )
            )
    if not final:
        missing.append("independent final QA")
    for k, row in rows.items():
        if k.startswith(epic + "-F") and row["status"] != "closed":
            missing.append(k + " finding")
    full = last(events, epic, "full")
    if (
        full.get("scope") != fingerprint
        or not covers_delivery(repo, epic, events, full.get("revision", ""))
        or full.get("command") != g["epics"][epic]["full"]
        or full.get("exit") != 0
    ):
        missing.append("Full check")
    if "needs-replan" in rows[epic].get("labels", []):
        missing.append("PM decision")
    return missing


def quality_event(
    br: Workspace,
    repo: Repo,
    g: Data,
    rows: Data,
    req: Data,
    auth: Data,
    assigned: bool,
) -> Data:
    k, kind, actor, p = (req[x] for x in ("target", "kind", "actor", "payload"))
    epic = k.split("-")[0]
    require(epic in g["epics"], "unknown Epic")
    events = ledger(rows)
    result = {
        "kind": kind,
        "actor": actor,
        "evidence": req["evidence"],
        "key": req["key"],
        "scope": scope(g, epic, events),
    }
    if kind in ("permission", "waive"):
        require(actor == auth["coordinator"], "Coordinator required")
        decision(g, k, p)
        if kind == "waive":
            require(
                k.startswith((epic + "-QA", epic + "-F")),
                "only QA or findings may be waived",
            )
            require(
                not last(events, k, "verdict", "seed").get("verdict"),
                f"{k}: cannot waive a recorded verdict",
            )
            if rows[k]["status"] != "closed":
                close(br, rows, k, p["decision"])
        else:
            require(k == epic, "permission targets an Epic")
    elif kind in ("verdict", "candidate-qa"):
        require(
            g["tasks"][k]["kind"] == "qa" and independent(events, epic, actor),
            "independent QA required",
        )
        outcome = p["verdict"]
        result.update(verdict=outcome, revision=revision(p["revision"]))
        if kind == "candidate-qa":
            require(
                outcome in legacy.VERDICTS | {"infrastructure"}
                and g["tasks"][k]["final"],
                "invalid candidate attempt",
            )
            previous = last(events, k, "candidate-qa")
            permitted = any(
                event["request"]["target"] == epic
                and event["result"]["kind"] == "permission"
                and event["result"].get("retry") == previous.get("key", "")
                for event in events
            )
            require(
                not previous.get("paused") or permitted,
                "candidate paused for PM decision",
            )
            result["paused"] = bool(
                p.get("scope_change")
                or (outcome == "rejected" and rejection_count(events, epic, kind) >= 1)
            )
            return result
        require(
            assigned
            and outcome in legacy.VERDICTS
            and covers_delivery(
                repo,
                epic,
                events,
                result["revision"],
                None if g["tasks"][k]["final"] else g["tasks"][k]["verifies"],
            ),
            f"{k}: stale verdict or missing claim",
        )
        found = p["findings"]
        require(
            isinstance(found, list)
            and all(
                f.startswith(epic + "-F")
                and f in rows
                and last_report(events, f).get("origin") == k
                for f in found
            )
            and (outcome != "rejected" or found),
            "rejection needs a linked finding",
        )
        result["findings"] = found
        update(
            br,
            rows[k]["id"],
            "--add-label",
            "qa:" + outcome,
            "--assignee=",
            "--status",
            "deferred",
        )
        if outcome == "rejected" and rejection_count(events, epic, kind) >= 1:
            result["needs_replan"] = True
            update(br, rows[epic]["id"], "--add-label", "needs-replan")
        if outcome != "rejected" or not has_consumer(g, k):
            close(br, rows, k, req["key"])
    elif kind == "full":
        require(
            k == epic
            and p["command"] == g["epics"][epic]["full"]
            and covers_delivery(repo, epic, events, p["revision"])
            and type(p["exit"]) is int,
            "Full command or revision mismatch",
        )
        result.update(revision=p["revision"], command=p["command"], exit=p["exit"])
    elif kind == "record-pr":
        verdict = last(events, k, "verdict", "seed", "waive")
        require(
            g["tasks"].get(k, {}).get("kind") == "qa"
            and p["verdict_key"]
            and verdict_key(verdict) == p["verdict_key"]
            and p["matches_evidence"] is True,
            "wrong QA record",
        )
        pr = delivery(repo, g, p)
        tested = verdict.get("revision") or p.get("revision")
        require(
            tested and ancestor(repo, tested, pr["merged"]),
            "record predates verdict",
        )
        result.update(pr=pr, verdict_key=p["verdict_key"], revision=tested)
    elif kind == "recheck":
        require(
            k.startswith(epic + "-F")
            and independent(events, epic, actor)
            and type(p["passed"]) is bool,
            "invalid reproduction",
        )
        require(
            k in g["reports"]
            and "needs-replan" not in rows[k].get("labels", [])
            and rows[k]["status"] != "closed",
            f"{k}: require current triage",
        )
        fix = g["reports"][k].get("fix")
        require(
            covers_delivery(repo, epic, events, p["revision"], [fix] if fix else None),
            "invalid reproduction revision",
        )
        require(
            not fix
            or (
                rows[fix]["status"] == "closed"
                and current(g)[fix]["state"] != "dropped"
                and fix_state(events, fix) in ("complete", "seed")
            ),
            "unfinished fix",
        )
        if p["passed"]:
            close(br, rows, k, req["key"])
        elif fix and any(
            w["active"] and w["id"] == current(g)[fix]["wave"] for w in g["waves"]
        ):
            br.call("reopen", rows[fix]["id"])
            update(br, rows[fix]["id"], "--assignee=")
            result["reopened"] = fix
        else:
            update(br, rows[k]["id"], "--add-label", "needs-replan")
            result["triage"] = True
    else:
        raise ValueError(f"unsupported event {kind}")
    if kind == "permission":
        result["retry"] = p.get("retry")
        if not result["retry"] and "needs-replan" in rows[epic].get("labels", []):
            update(br, rows[epic]["id"], "--remove-label", "needs-replan")
    return result


def last_report(events: list[Data], key: str) -> Data:
    return next((e["result"] for e in events if e["result"].get("id") == key), {})


def reconcile_epics(br: Workspace, g: Data, repo: Repo) -> Data:
    rows = execution_snapshot(g, br.inventory())
    events = ledger(rows)
    successors = successor_map(g)
    for old, new in reversed(list(successors.items())):
        rejected = last(events, old, "verdict", "seed")
        require(rejected.get("verdict") == "rejected", f"{old}: missing rejection")
        for finding in rejected.get("findings", []):
            fix = g["reports"].get(finding, {}).get("fix")
            verified = g["tasks"][new]["verifies"]
            # F7 may have assigned a later fix after this successor was recorded.
            historical = last(events, new, "verdict", "seed").get("verdict")
            require(
                (fix and fix in verified)
                or (
                    historical
                    and any(g["tasks"][t].get("fixes") == finding for t in verified)
                )
                or last(events, finding, "waive"),
                f"{new}: missing fix or waiver for {finding}",
            )
        final = new
        while final in successors:
            final = successors[final]
        verdict = last(events, final, "verdict", "waive", "seed")
        if rows[old]["status"] != "closed" and (
            verdict.get("kind") == "waive" or verdict.get("verdict") in legacy.PASSING
        ):
            close(br, rows, old, "successor " + final)
            rows[old]["status"] = "closed"
    reasons = {}
    dropped = set(g["epics"]) - {
        e for w in g["waves"] if w["status"] != "dropped" for e in w["epics"]
    }
    for epic in sorted(dropped):
        uid = rows[epic]["id"]
        if rows[epic]["status"] != "closed" and all(
            r["status"] == "closed" for r in rows.values() if r.get("parent") == uid
        ):
            close(br, rows, epic, "Wave dropped")
    for epic in sorted(counted_epics(g)):
        reasons[epic] = epic_closable(g, rows, epic, repo)
        closed = rows[epic]["status"] == "closed"
        if reasons[epic] and closed:
            br.call("reopen", rows[epic]["id"])
            update(br, rows[epic]["id"], "--status", "deferred")
        elif not reasons[epic] and not closed:
            children = [
                r
                for r in rows.values()
                if r.get("parent") == rows[epic]["id"] and r["status"] != "closed"
            ]
            if not children:
                close(br, rows, epic, "E2 verified " + repo.default)
            else:
                reasons[epic].append("open children")
    return reasons


def reconcile_triage(br: Workspace, g: Data, old: Data, rows: Data) -> None:
    for k, r in g["reports"].items():
        if (
            "needs-replan" not in rows[k].get("labels", [])
            or rows[k]["status"] == "closed"
        ):
            continue
        previous = old["reports"].get(k)
        if previous == r:
            continue
        fix = r.get("fix")
        require(
            r["kind"] == "finding"
            and fix
            and fix not in old["tasks"]
            and rows[fix]["status"] != "closed"
            and r["decision"] != (previous or {}).get("decision"),
            f"{k}: F7 requires new fix and triage decision",
        )
        update(br, rows[k]["id"], "--remove-label", "needs-replan")
