"""Structural planning rules. No Beads, Git, publication or execution side effects."""

import hashlib
import json
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any

import plan_graph as legacy

Data = dict[str, Any]
SCHEMA = legacy.SKILL / "references/project-graph.schema.json"


def require(ok: object, message: str) -> None:
    if not ok:
        raise ValueError(message)


def canonical(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse(data: str | bytes) -> Any:
    result = json.loads(data, object_pairs_hook=legacy.unique_object)
    canonical(result).encode()
    return result


def check_shape(data: Any) -> None:
    """Interpret the closed subset used by project-graph.schema.json."""
    schema = parse(SCHEMA.read_bytes())
    types = {
        "object": dict,
        "array": list,
        "boolean": bool,
        "integer": int,
        "string": str,
        "null": type(None),
    }

    def check(value: Any, spec: Data, path: str) -> None:
        if "$ref" in spec:
            return check(value, schema["$defs"][spec["$ref"].split("/")[-1]], path)
        if "oneOf" in spec:
            choices = {item["$ref"].split("/")[-1]: item for item in spec["oneOf"]}
            require(
                isinstance(value, dict) and value.get("kind") in choices,
                f"{path}: unknown kind",
            )
            return check(value, choices[value["kind"]], path)
        if "const" in spec:
            require(value == spec["const"], f"{path}: expected {spec['const']}")
        if "enum" in spec:
            require(value in spec["enum"], f"{path}: expected one of {spec['enum']}")
        if "type" in spec:
            names = spec["type"]
            require(
                type(value)
                in [types[t] for t in ([names] if isinstance(names, str) else names)],
                f"{path}: expected {names}",
            )
        if isinstance(value, str) and "pattern" in spec:
            require(
                re.search(spec["pattern"], value)
                and "\x00" not in value
                and "\r" not in value
                and not (value.endswith("\n") and spec["pattern"].endswith("$")),
                f"{path}: invalid text",
            )
        if type(value) is int:
            require(value >= spec.get("minimum", 0), f"{path}: invalid counter")
        if isinstance(value, list):
            require(len(value) >= spec.get("minItems", 0), f"{path}: missing items")
            for i, item in enumerate(value):
                check(item, spec["items"], f"{path}[{i}]")
        if isinstance(value, dict):
            for name in spec.get("required", []):
                require(name in value, f"{path}: missing {name}")
            for name, item in value.items():
                rule = spec.get("properties", {}).get(
                    name, spec["additionalProperties"]
                )
                require(rule, f"{path}: unknown field {name}")
                check(item, rule, f"{path}.{name}")

    check(data, schema, "graph")


def dependencies(brief: Data) -> list[str]:
    return brief.get("verifies", [b["id"] for b in brief.get("blocked_by", [])])


def counted_epics(g: Data, *, upcoming: bool = False) -> set[str]:
    return {
        e
        for w in g["waves"]
        if not legacy.PARKED.fullmatch(w["id"])
        and w["status"] != "dropped"
        and (not upcoming or w["status"] in ("ready", "draft"))
        for e in w["epics"]
    }


def current(g: Data) -> Data:
    return {o["id"]: o for o in g["occurrences"] if o["state"] != "carried"}


def by_id(rows: list[Data]) -> Data:
    result = {}
    for row in rows:
        require(row["id"] not in result, f"duplicate {row['id']}")
        result[row["id"]] = row
    return result


def decision_scope(
    g: Data, keys: set[str], wave: Data | None = None
) -> tuple[set[str], list[Data]]:
    """Collect work and its prerequisites, then select decisions in plan order."""
    ids = set(keys)
    todo = list(ids)
    while todo:
        for key in dependencies(g["tasks"][todo.pop()]):
            if key not in ids:
                ids.add(key)
                todo.append(key)
    targets = ids | {"PROJECT"} | {k.split("-")[0] for k in ids}
    targets.update(o["wave"] for k, o in current(g).items() if k in ids)
    targets.update(step["id"] for k in ids for step in g["tasks"][k].get("steps", []))
    if wave is not None:
        # Even a Wave with no current work can list Epics and have Decisions.
        targets.add(wave["id"])
        targets.update(wave["epics"])
    return ids, [d for d in g["decisions"] if targets.intersection(d["targets"])]


def mandate_decisions(g: Data, keys: set[str]) -> Data:
    """Accepted decisions governing the work, its steps and prerequisites."""
    _, decisions = decision_scope(g, keys)
    # The Wave review itself records approval after QA. Scope changes are separate.
    checkpoints = {
        (w.get("checkpoint"), w["id"])
        for w in g["waves"]
        if w["status"] == "implemented"
    }
    return {
        d["id"]: d
        for d in decisions
        if d["status"] == "accepted"
        and (len(d["targets"]) != 1 or (d["id"], d["targets"][0]) not in checkpoints)
    }


def wave_input(g: Data, w: Data) -> str:
    occ = [o for o in g["occurrences"] if o["wave"] == w["id"]]
    ids, decisions = decision_scope(
        g, {o["id"] for o in occ if o["state"] != "carried"}, w
    )
    project = {
        k: v
        for k, v in g["project"].items()
        if k not in ("next", "retired", "source_head")
    }
    inputs = [
        legacy.release(),
        project,
        {
            k: v
            for k, v in w.items()
            if k not in ("validated_with", "validation_sha256")
        },
        occ,
        {i: g["tasks"][i] for i in ids},
        {
            e: {k: v for k, v in g["epics"][e].items() if k != "next"}
            for e in w["epics"]
        },
        decisions,
        {k: v for k, v in g["reports"].items() if v["wave"] == w["id"]},
    ]
    return sha(canonical(inputs).encode())


def valid(g: Data, w: Data) -> bool:
    return (
        w["status"] == "ready"
        and w["validated_with"] == legacy.release()
        and w.get("validation_sha256") == wave_input(g, w)
    )


def counters(g: Data) -> Data:
    counts = {
        prefix: g["project"]["next"][key]
        for prefix, key in (("W", "wave"), ("E", "epic"), ("D", "decision"))
    }
    for e, row in g["epics"].items():
        for prefix, key in (
            ("T", "task"),
            ("QA", "qa"),
            ("F", "finding"),
            ("X", "discovery"),
        ):
            counts[f"{e}-{prefix}"] = row["next"][key]
    for k, t in g["tasks"].items():
        if t["kind"] == "task":
            counts[k + "-S"] = t["next_step"]
    return counts


def has_consumer(g: Data, qa: str) -> bool:
    return any(
        o["state"] != "dropped" and qa in dependencies(g["tasks"][k])
        for k, o in current(g).items()
    )


def successor_map(g: Data) -> Data:
    out = {}
    for k, t in g["tasks"].items():
        if "replaces" not in t:
            continue
        prev = t["replaces"]
        require(
            prev in g["tasks"]
            and prev.startswith(k.split("-")[0] + "-QA")
            and int(prev.split("QA")[1]) < int(k.split("QA")[1])
            and prev not in out,
            f"{k}: invalid QA successor",
        )
        require(
            not has_consumer(g, prev),
            f"{prev}: rewrite all consumers to {k}",
        )
        out[prev] = k
    return out


def validate_project(
    g: Data, *, preparing: str | None = None, published: bool = False
) -> list[list[str]]:
    # Earlier compatible graphs must still satisfy every current structural rule.
    version = g.get("schema_version") if isinstance(g, dict) else None
    installed = legacy.release()
    if (
        isinstance(version, str)
        and legacy.RELEASE.fullmatch(version)
        and version != installed
    ):
        old = tuple(map(int, version.split(".")))
        new = tuple(map(int, installed.split(".")))
        require(old[0] == new[0] and old < new, f"unsupported schema_version {version}")
        check_shape({**g, "schema_version": installed})
    else:
        check_shape(g)
    p = g["project"]
    policy = p["policy"]
    waves = by_id(g["waves"])
    decisions = by_id(g["decisions"])
    epics = g["epics"]
    tasks = g["tasks"]
    positions = {k: i for i, k in enumerate(waves)}
    queue = [
        k
        for k, w in waves.items()
        if w["status"] in ("ready", "draft") and not legacy.PARKED.fullmatch(k)
    ]
    active = [k for k, w in waves.items() if w["active"]]
    require(
        not active or (active == queue[:1] and waves[active[0]]["status"] == "ready"),
        f"invalid active waves {active}, queue {queue}",
    )
    if preparing:
        require(
            preparing in waves and waves[preparing]["status"] == "ready",
            f"{preparing}: expected ready wave",
        )
    membership = defaultdict(list)
    for key, w in waves.items():
        legacy.history(w)
        require(
            len(w["epics"]) == len(set(w["epics"])) and set(w["epics"]) <= epics.keys(),
            f"{key}: duplicate or unknown Epic",
        )
        for e in w["epics"]:
            membership[e].append(key)
        if w["status"] == "ready":
            require(
                w.get("goal") and w.get("exit") and w["epics"],
                f"{key}: incomplete goal, exit or membership",
            )
        if w["status"] == "implemented":
            require(
                w.get("checkpoint") in decisions
                and decisions[w["checkpoint"]]["status"] == "accepted"
                and decisions[w["checkpoint"]].get("pm_approved") is True
                and key in decisions[w["checkpoint"]]["targets"],
                f"{key}: missing checkpoint",
            )
    for e in epics:
        require(
            re.fullmatch(r"E\d{2,}", e) and e in membership,
            f"{e}: missing Epic membership",
        )
    chains = defaultdict(list)
    for o in g["occurrences"]:
        key, w = o["id"], o["wave"]
        require(key in tasks and w in waves, f"{key}: unknown occurrence {w}")
        if tasks[key]["kind"] == "demo":
            require(
                key == w + "-DEMO" and o["state"] != "carried",
                f"{key}: cannot carry demo",
            )
        else:
            require(
                key.split("-")[0] in waves[w]["epics"], f"{key}: outside Epic in {w}"
            )
        chain = chains[key]
        if chain:
            prev = chain[-1]
            require(
                prev["state"] == "carried"
                and prev["destination"] == w
                and positions[prev["wave"]] < positions[w],
                f"{key}: invalid carry or repeated occurrence",
            )
        if o["state"] == "live":
            require(
                set(o) == {"id", "state", "wave"},
                f"{key}: live occurrence cannot override its brief",
            )
        if o["state"] in ("carried", "done"):
            require(
                o.get("snapshot")
                and o.get("title") == o["snapshot"]["title"]
                and o.get("revision"),
                f"{key}: incomplete historical occurrence",
            )
        if o["state"] == "carried":
            require(
                all(o.get(f) for f in ("title", "snapshot", "destination", "revision")),
                f"{key}: incomplete historical snapshot",
            )
        if o["state"] == "dropped":
            require(o.get("reason"), f"{key}: missing drop reason")
        chain.append(o)
    occ = current(g)
    require(occ.keys() == tasks.keys(), "missing live occurrence or carry destination")
    blockers = {}
    all_ids = {"PROJECT", *waves, *epics, *tasks, *decisions, *g["reports"]}
    owners = defaultdict(set)
    for key, t in tasks.items():
        kind = t["kind"]
        pattern = {
            "task": r"E\d{2,}-T\d{2,}",
            "qa": r"E\d{2,}-QA\d+",
            "demo": r"W\d+[A-Z]?-DEMO",
        }[kind]
        require(re.fullmatch(pattern, key), f"{key}: invalid {kind} identity")
        w = occ[key]["wave"]
        e = key.split("-")[0]
        if kind != "demo" and occ[key]["state"] == "live":
            owners[e].add(w)
            require(len(owners[e]) == 1, f"{e}: multiple live parents")
        if t["executor"] == "human":
            require(
                kind == "task"
                and t.get("human")
                and epics[e]["executor"] == "human"
                and waves[w]["executor"] == "human",
                f"{key}: human executor needs designated owner",
            )
        if kind == "qa":
            require(
                t["executor"] == "agent"
                and len(t["scenarios"]) <= min(8, policy["max_scenarios"]),
                f"{key}: QA scope",
            )
        else:
            require(
                not legacy.touches_problem(t["touches"])
                and all(
                    not Path(x).is_absolute() and ".." not in Path(x).parts
                    for x in t["touches"]
                ),
                f"{key}: invalid touches",
            )
            require(
                len(t["acceptance"]) <= policy["max_checks"], f"{key}: acceptance limit"
            )
        last = 0
        for step in t.get("steps", []):
            match = re.fullmatch(re.escape(key) + r"-S([1-9]\d*)", step["id"])
            require(match and int(match[1]) > last, f"{key}: unordered step")
            last = int(match[1])
            all_ids.add(step["id"])
        deps = dependencies(t)
        require(len(set(deps)) == len(deps), f"{key}: duplicate prerequisite")
        for dep in deps:
            require(
                dep in tasks and tasks[dep]["kind"] != "demo",
                f"{key}: invalid prerequisite {dep}",
            )
            if kind != "task":
                require(tasks[dep]["kind"] == "task", f"{key}: cannot depend on QA")
            if kind == "qa":
                require(dep.startswith(e + "-"), f"{key}: verifies outside Epic")
            if t["executor"] == "human" and occ[dep]["wave"] == w:
                require(
                    tasks[dep]["executor"] == "human", f"{key}: human waits on agent"
                )
        blockers[key] = deps
    successors = successor_map(g)
    for k, t in tasks.items():
        if "fixes" in t:
            require(
                t["fixes"] in g["reports"]
                and t["fixes"].startswith(k.split("-")[0] + "-"),
                f"{k}: missing report",
            )
    for k, r in g["reports"].items():
        prefix = "F" if r["kind"] == "finding" else "X"
        require(
            r["epic"] in epics
            and re.fullmatch(r["epic"] + "-" + prefix + r"\d{2,}", k)
            and r["wave"] in waves
            and r["origin"] in tasks
            and r["decision"] in decisions,
            f"{k}: invalid report",
        )
        if "fix" in r:
            require(tasks.get(r["fix"], {}).get("fixes") == k, f"{k}: missing fix link")
    for k, d in decisions.items():
        require(set(d["targets"]) <= all_ids, f"{k}: dangling targets")
        if "supersedes" in d:
            require(
                d["supersedes"] in decisions and int(d["supersedes"][1:]) < int(k[1:]),
                f"{k}: invalid predecessor",
            )
    require(not set(p["retired"]).intersection(all_ids), "retired identity reused")
    counts = counters(g)
    for k in all_ids.union(p["retired"]) - {"PROJECT"}:
        if k.endswith("-DEMO") or legacy.PARKED.fullmatch(k):
            continue
        match = re.fullmatch(r"(.+?[A-Z])(\d+)[A-Z]?", k) or re.fullmatch(
            r"([A-Z])(\d+)[A-Z]?", k
        )
        require(
            match and 0 < int(match[2]) < counts.get(match[1], 0),
            f"{k}: invalid next counter",
        )
    loop = legacy.cycle_in(blockers)
    require(not loop, f"dependency cycle {loop}")
    ancestors = {}
    batches = []
    remaining = set(tasks)
    while remaining:
        batch = sorted(k for k in remaining if not remaining.intersection(blockers[k]))
        for k in batch:
            ancestors[k] = set(blockers[k]).union(*(ancestors[i] for i in blockers[k]))
            for i in blockers[k]:
                require(
                    positions[occ[i]["wave"]] <= positions[occ[k]["wave"]],
                    f"{k}: later prerequisite {i}",
                )
        batches.append(batch)
        remaining.difference_update(batch)
    for key, w in waves.items():
        local = [
            i for i, o in occ.items() if o["wave"] == key and o["state"] != "dropped"
        ]
        # Older publications with stranded work must remain readable for repair.
        if w["status"] == "dropped" and not published:
            for k in local:
                require(
                    occ[k]["state"] != "live",
                    f"{key}: resolve live item {k} before dropping the Wave",
                )
        ordinary = {i for i in local if tasks[i]["kind"] == "task"}
        if w["status"] != "ready":
            continue
        demo = key + "-DEMO"
        require(
            demo in local and set(w.get("demo_scope", ordinary)) <= ancestors[demo],
            f"{demo}: incomplete implementation coverage",
        )
        require(len(local) <= min(policy["max_wave"], 40), f"{key}: wave limit")
        for a, b in combinations(local, 2):
            if a not in ancestors[b] and b not in ancestors[a]:
                require(
                    not any(
                        legacy.overlap(x, y)
                        for x in tasks[a].get("touches", [])
                        for y in tasks[b].get("touches", [])
                    ),
                    f"{a} and {b}: overlapping parallel writes",
                )
        for e in w["epics"]:
            members = {k for k in ordinary if k.startswith(e + "-")}
            qa = [tasks[k] for k in local if k.startswith(e + "-QA")]
            if key == preparing:
                require(
                    3 <= len(members) <= min(policy["max_tasks"], 8)
                    or epics[e].get("exception"),
                    f"{e}: task limit needs exception",
                )
                coverage_waves = {key} | {
                    wid
                    for wid in membership[e]
                    if positions[wid] > positions[key]
                    and waves[wid]["status"] in ("draft", "ready")
                    and not legacy.PARKED.fullmatch(wid)
                }
                require(
                    any(
                        tasks[k]["final"] and members <= set(tasks[k]["verifies"])
                        for k, o in occ.items()
                        if k.startswith(e + "-QA")
                        and k not in successors
                        and o["state"] != "dropped"
                        and o["wave"] in coverage_waves
                    )
                    or (not qa and epics[e].get("exception")),
                    f"{e}: missing final QA coverage",
                )
    return batches
