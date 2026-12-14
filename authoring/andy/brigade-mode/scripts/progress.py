"""Compute Head Chef's displayed progress from local plan and evidence snapshots."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def _read(path: Path, kind: type = dict) -> Any:
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
        if not isinstance(data, kind):
            raise TypeError(f"expected a JSON {kind.__name__}")
        return data
    except (OSError, ValueError, TypeError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def _issues(path: Path) -> dict[int, dict[str, Any]]:
    issues = {}
    for row in _read(path, list):
        number = row["number"]
        if type(number) is not int or number < 1 or number in issues:
            raise ValueError(f"{path}: invalid or duplicate issue number {number}")
        if row["state"] not in ("OPEN", "CLOSED") or not isinstance(
            row["labels"], list
        ):
            raise ValueError(f"{path}: invalid state or labels on #{number}")
        labels = {label["name"] for label in row["labels"]}
        issues[number] = {
            "labels": labels,
            "state": row.get("stateReason") if row["state"] == "CLOSED" else "OPEN",
        }
    return issues


def _history(
    graphs: dict[str, Any], wave: str, epic: str, reasons: list[str]
) -> list[dict[str, Any]]:
    history = []
    while wave:
        graph = graphs.get(wave)
        if not graph or epic not in graph["epics"] or graph in history:
            reasons.append(f"missing or circular continuation at {wave}")
            break
        history.append(graph)
        wave = graph["epics"][epic].get("continued_from")
    return history


def _assess(
    key: str,
    history: list[dict[str, Any]],
    issues: dict[int, Any],
    head: str,
    proof: dict[str, Any],
    reasons: list[str],
) -> str:
    epic = key.split(":")[1]
    nodes, numbers, finals = {}, {}, set()
    receiving_wave: dict[str, str] = {}
    scope: list[Any] = [key]
    for graph in history:
        entry = graph["epics"][epic]
        if graph["status"] not in ("ready", "implemented") or graph[
            "validation"
        ] not in ("current", "historical"):
            reasons.append(f"{graph['wave']} plan needs verification")
        scope.append([graph["wave"], entry])
        tasks, qa = entry["tasks"], entry["qa"]
        if not all(isinstance(ids, list) for ids in (tasks, qa, entry["final_qa"])):
            raise ValueError(f"{key}: invalid task or QA index")
        if not set(entry["final_qa"]).issubset(qa):
            raise ValueError(f"{key}: final_qa outside qa")
        finals.update(entry["final_qa"])
        local = [n for n in graph["nodes"] if n["id"].startswith(epic + "-")]
        indexed = set(tasks + qa)
        if (
            {n["id"] for n in local} != indexed
            or len(local) != len(indexed)
            or len(tasks + qa) != len(indexed)
        ):
            reasons.append(f"{graph['wave']} inconsistent node index")
        for name in [epic, *tasks, *qa]:
            number = graph["issues"].get(name)
            if number is not None and (
                type(number) is not int
                or number <= 0
                or numbers.setdefault(name, number) != number
            ):
                reasons.append(f"{name} conflicting issue mapping")
        for node in local:
            name = node["id"]
            kind = "qa" if name in qa else "task"
            if node["kind"] != kind or not re.fullmatch(
                epic + ("-QA" if kind == "qa" else "-T") + "[0-9]+", name
            ):
                reasons.append(f"{name} inconsistent node kind")
            if node["state"].startswith("carried→"):
                if receiving_wave.get(name) != node["state"].split("→")[1]:
                    reasons.append(f"{name} unresolved carry")
            elif name in nodes:
                reasons.append(f"{name} repeated across waves")
            else:
                nodes[name] = node
            receiving_wave[name] = graph["wave"]
        scope.append(local)
    if len(set(numbers.values())) != len(numbers):
        reasons.append("duplicate issue mapping")
    if not any(node["kind"] == "task" for node in nodes.values()):
        reasons.append("missing tasks")
    if not finals:
        reasons.append("missing final QA")
    verdicts = {}
    waivers = proof.get("waivers", {})
    published = proof.get("qa", [])
    if not isinstance(published, list):
        raise TypeError(f"{key}: expected a list of published QA IDs")
    for name in [epic, *nodes]:
        number = numbers.get(name)
        issue = issues.get(number) if number else None
        if not issue:
            reasons.append(
                f"{name} missing issue" + (f" #{number}" if number else " mapping")
            )
            continue
        labels, state = issue["labels"], issue["state"]
        if labels & {"needs-replan", "0-impediment"}:
            reasons.append(f"{name} needs replan or is impeded")
        if name == epic:
            continue
        node = nodes[name]
        if node["state"] == "dropped":
            if state != "NOT_PLANNED":
                reasons.append(f"{name} drop unconfirmed")
            if node["kind"] == "qa":
                verdicts[name] = "waived"
                if not _waived(waivers, name):
                    reasons.append(f"{name} missing PM waiver")
            continue
        if node["state"] not in ("todo", "done") or state != "COMPLETED":
            reasons.append(f"{name} #{number} not completed")
        if node["kind"] == "qa":
            votes = [label[3:] for label in labels if label.startswith("qa:")]
            verdicts[name] = votes[0] if len(votes) == 1 else None
            if name not in published or verdicts[name] not in (
                "accepted",
                "accepted-with-findings",
                "rejected",
            ):
                reasons.append(f"{name} missing published QA verdict or evidence")
    scope.extend([numbers, verdicts])
    digest = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()
    _check_evidence(proof, digest, head, verdicts, finals, issues, reasons)
    return digest


def _check_evidence(
    proof: dict[str, Any],
    digest: str,
    head: str,
    verdicts: dict[str, Any],
    finals: set[str],
    issues: dict[int, Any],
    reasons: list[str],
) -> None:
    if not proof:
        reasons.append("missing evidence")
        return
    if proof.get("scope") != digest:
        reasons.append("stale scope or QA verdict")
    if not re.fullmatch("[0-9a-f]{40}", head) or proof.get("sha") != head:
        reasons.append("missing or changed candidate SHA")
    for field, expected in (
        ("full", "passed"),
        ("signoff", "passed"),
        ("integration", "verified"),
    ):
        if proof.get(field) != expected:
            reasons.append(f"{field} not {expected}")
    if proof.get("record") not in ("merged-matching", "not-required"):
        reasons.append("QA record PR not verified")
    for name, verdict in verdicts.items():
        if verdict != "rejected":
            continue
        # Each rejection requires a later QA ID, so a chain cannot cycle.
        successor = proof.get("rechecks", {}).get(name)
        if successor is None:
            linked = proof.get("rejected_findings", {}).get(name)
            if (
                isinstance(linked, list)
                and linked
                and all(
                    type(n) is int
                    and n in proof.get("findings", [])
                    and issues.get(n, {}).get("state") == "NOT_PLANNED"
                    and _waived(proof.get("waivers", {}), f"#{n}")
                    for n in linked
                )
            ):
                continue
        if (
            successor not in verdicts
            or int(successor.split("-QA")[1]) <= int(name.split("-QA")[1])
            or (name in finals and successor not in finals)
        ):
            reasons.append(f"{name} rejected without a valid re-QA")
    findings = proof.get("findings")
    if not isinstance(findings, list) or (
        not findings
        and {"accepted-with-findings", "rejected"}.intersection(verdicts.values())
    ):
        reasons.append("missing finding inventory")
    else:
        for number in findings:
            finding = issues.get(number)
            if (
                type(number) is not int
                or not finding
                or "qa-finding" not in finding["labels"]
                or finding["labels"] & {"needs-replan", "qa-recheck"}
                or not (
                    finding["state"] == "COMPLETED"
                    or (
                        finding["state"] == "NOT_PLANNED"
                        and _waived(proof.get("waivers", {}), f"#{number}")
                    )
                )
            ):
                reasons.append(f"finding #{number} missing, open or unverified")


def _waived(waivers: dict[str, Any], name: str) -> bool:
    decision = waivers.get(name)
    return isinstance(decision, str) and bool(decision.strip())


def progress(
    registry: dict[str, Any], manifest_path: Path, observed: str
) -> dict[str, Any]:
    """Return the desired title, per-Epic scopes and blockers without writing state."""
    manifest = _read(manifest_path)
    root = manifest_path.parent
    blocked, scopes = {}, {}
    try:
        parent = registry.get("initialThreadId", registry["parentThreadId"])
        if not isinstance(parent, str) or len(parent) < 4:
            raise ValueError("invalid parentThreadId")
        chefs = [
            s
            for s in registry["slots"]
            if s["slot"] == "head-chef" and "replacedBy" not in s
        ]
        if len(chefs) != 1 or not chefs[0].get("displayedWaves"):
            raise ValueError("expected one current head-chef with displayedWaves")
        for repo, wave in chefs[0]["displayedWaves"].items():
            if not repo or not re.fullmatch("W[0-9]+[A-Z]?", wave):
                raise ValueError("invalid displayedWaves entry")
            source = manifest["repos"][repo]
            graphs = {}
            if not isinstance(source["graphs"], list):
                raise TypeError(f"{repo}: expected a list of graphs")
            for path in source["graphs"]:
                graph = _read(root / path)
                if (
                    graph["schema_version"] != "5.0.0"
                    or not isinstance(graph["epics"], dict)
                    or type(graph["epic_count"]) is not int
                    or graph["epic_count"] != len(graph["epics"])
                ):
                    raise ValueError(
                        f"{path}: expected schema 5.0.0 and matching epic_count"
                    )
                if graphs.setdefault(graph["wave"], graph) != graph:
                    raise ValueError(f"{repo}: conflicting graphs for {graph['wave']}")
            if wave not in graphs:
                raise ValueError(f"{repo}: missing displayed wave {wave}")
            graph = graphs[wave]
            issues = _issues(root / source["issues"])
            if graph["status"] == "dropped":
                continue
            for epic in graph["epics"]:
                key = f"{repo}:{epic}"
                if not re.fullmatch("E[0-9]+", epic) or ":" in repo:
                    raise ValueError(f"invalid repo:epic {key}")
                reasons = []
                history = _history(graphs, wave, epic, reasons)
                numbers = {g["issues"][epic] for g in history if epic in g["issues"]}
                if len(numbers) == 1 and issues.get(next(iter(numbers)), {}).get(
                    "state"
                ) in ("NOT_PLANNED", "DUPLICATE"):
                    continue
                scopes[key] = _assess(
                    key,
                    history,
                    issues,
                    manifest.get("heads", {}).get(key, ""),
                    manifest.get("evidence", {}).get(key, {}),
                    reasons,
                )
                if reasons:
                    blocked[key] = reasons
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError(
            f"{manifest_path}: missing or invalid progress input ({exc})"
        ) from exc
    total = len(scopes)
    done = total - len(blocked)
    title = f"Head Chef {parent[-4:]} {done}/{total} epics"
    # With T3 groups disabled the Chef also owns the status suffix.
    suffix = re.fullmatch(
        r"Head Chef \S+ \d+/\d+ epics (?:🟢|⏳|❓|⛳|⏹️?) .+", observed
    )
    if suffix:
        title += observed[observed.index(" epics ") + len(" epics") :]
    return {
        "title": title,
        "done": done,
        "total": total,
        "rename": title != observed,
        "blocked": blocked,
        "scopes": scopes,
    }
