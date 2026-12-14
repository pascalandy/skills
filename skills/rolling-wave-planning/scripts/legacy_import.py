"""Read a frozen legacy copy. Refuse ambiguous history before creating a candidate."""

import re
import tempfile
from pathlib import Path

import plan_graph as legacy
from project_graph import (
    Data,
    canonical,
    current,
    parse,
    require,
    sha,
    validate_project,
)

SHA = r"[a-f0-9]{40}"
BUSINESS = "00-business-case.md"
QA_OUTPUT = "Output after the QA issue is ready"


def historical(raw: bytes) -> Data:
    export = parse(raw)
    repo = export["repository"]
    require(
        re.fullmatch(r"[\w.-]+/[\w.-]+", repo)
        and re.fullmatch(SHA, export["head"])
        and export["complete"] is True
        and isinstance(export["issues"], list),
        "incomplete historical export",
    )
    issues = {}
    for row in export["issues"]:
        n = row["number"]
        require(
            type(n) is int
            and n > 0
            and n not in issues
            and row.get("repository", repo) == repo,
            f"ambiguous issue #{n}",
        )
        require(
            all(isinstance(row[k], str) for k in ("title", "body", "state")),
            f"#{n}: malformed text",
        )
        require(
            all(
                isinstance(row[k], list)
                for k in ("labels", "assignees", "comments", "prs")
            )
            and all(isinstance(x, str) for x in row["labels"] + row["assignees"]),
            f"#{n}: incomplete history",
        )
        if "stateReason" in row:
            reason = (row.pop("stateReason") or "").lower() or None
            require(
                row.get("state_reason", reason) == reason, f"#{n}: conflicting reasons"
            )
            row["state_reason"] = reason
        row["state"] = row["state"].lower()
        reason = row["state_reason"]
        require(
            row["state"] in ("open", "closed")
            and reason in (None, "completed", "not_planned", "duplicate"),
            f"#{n}: unsupported state",
        )
        if row["state"] == "open":
            require(
                not reason
                and not row["assignees"]
                and not any(t.startswith("1-wip-") for t in row["labels"]),
                f"#{n}: active claim or inconsistent reason",
            )
        for c in row["comments"]:
            require(
                all(legacy.is_text(c[k]) for k in ("author", "date", "body")),
                f"#{n}: incomplete comment",
            )
        for pr in row["prs"]:
            require(
                pr["repository"] == repo
                and type(pr["number"]) is int
                and pr["number"] > 0
                and re.fullmatch(SHA, pr["head"])
                and (pr["merged"] is None or re.fullmatch(SHA, pr["merged"]))
                and pr["url"] == f"https://github.com/{repo}/pull/{pr['number']}",
                f"#{n}: conflicting PR provenance",
            )
        kept = (
            "number",
            "title",
            "body",
            "state",
            "state_reason",
            "labels",
            "assignees",
            "comments",
            "prs",
        )
        issues[n] = {k: row[k] for k in kept}
        issues[n]["comments"] = [
            {k: c[k] for k in ("author", "body", "date")} for c in row["comments"]
        ]
        issues[n]["prs"] = [
            {k: pr[k] for k in ("repository", "number", "head", "merged", "url")}
            for pr in row["prs"]
        ]
    return {**export, "issues": issues}


def lines(text: str) -> Data:
    fields = {}
    for line in text.splitlines():
        if m := legacy.FIELD.match(line):
            require(m["name"] not in fields, f"ambiguous {m['name']}")
            fields[m["name"]] = line[m.end() :].strip()
    return fields


def section(text: str, heading: str) -> str:
    return text.partition("## " + heading + "\n")[2].split("\n## ")[0].strip()


def check_wave(file: Path, text: str, wid: str, epics: Data, briefs: Data) -> None:
    """Reject prose outside the fields and sections consumed by convert."""
    entries = {b["line"]: b for b in (*epics.values(), *briefs.values())}
    section_name = ""
    field = ""
    entry = None
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        if number == 1 and line == "---":
            section_name = "front"
            continue
        if fenced:
            fenced = line.strip() != "```"
            continue
        if section_name == "front":
            if line == "---":
                section_name = ""
                continue
            mapped = line.partition(":")[0] in {
                "id",
                "project",
                "status",
                "active",
                "label",
                "executor",
                "skill_version",
                "validation_sha256",
                *legacy.HISTORY,
            }
        elif number in entries:
            entry = entries[number]
            field = ""
            continue
        elif line.startswith("#"):
            entry = None
            section_name = line
            mapped = line.startswith(f"# {wid}: ") or line in {
                "## Goal",
                "## Exit criteria",
                "## Epics",
                "## Demo",
                "## Discoveries",
                "## Changes since original plan",
                "## Learnings",
            }
        elif entry is None:
            mapped = section_name in ("## Goal", "## Exit criteria") or (
                section_name == "## Discoveries"
                and re.match(r"^- (E\d+-(?:T|QA)\d+|W\d+-DEMO), issue #\d+\b", line)
            )
        elif line.strip() == "```json" and "blocks" in entry:
            fenced = True
            continue
        elif match := legacy.FIELD.match(line):
            field = match["name"]
            if "continued" in entry:
                allowed = {"Traces", "Problem", "Outcome", "Executor", "Full check"}
            else:
                kind = "qa" if entry["qa"] else "demo" if entry["wave"] else "task"
                allowed = {
                    "Kind",
                    "Ready review",
                    "Traps",
                    "Traces",
                    *legacy.REQUIRED_LINES[kind],
                }
                if entry["state"] == "dropped":
                    allowed.add("Reason")
                if kind == "qa":
                    allowed.update(
                        (
                            "Context",
                            "Final epic QA",
                            QA_OUTPUT,
                            "Evidence handoff",
                            "Record owner",
                        )
                    )
                else:
                    allowed.update(("Contract", "Out of scope"))
                    if kind == "task":
                        allowed.update(("Steps", "Fixes finding"))
                        if entry["executor"] == "human":
                            allowed.add("Human")
            mapped = field in allowed
        else:
            mapped = field in {"Steps", "Acceptance", "QA scenarios"} and re.match(
                r"^\s+- \[[ xX]\] .+", line
            )
        require(mapped, f"{file}:{number}: unmapped {line}")


def qa_waiver(g: Data, key: str) -> bool:
    return any(
        key in d["targets"]
        and d["status"] == "accepted"
        and d.get("pm_approved") is True
        and re.fullmatch("PM approved waiver", d["consequences"], re.IGNORECASE)
        for d in g["decisions"]
    )


def check_triage(g: Data, issues: dict[int, Data]) -> None:
    mapped = {number: key for key, number in g["migration"]["issues"].items()}
    for number, issue in issues.items():
        if issue["state"] != "open":
            continue
        key = mapped.get(number, "")
        report = g["reports"].get(key, {}).get("kind")
        for label in legacy.TRIAGE_LABELS.intersection(issue["labels"]):
            require(
                (label == "qa-finding" and report == "finding")
                or (label == "discovery" and report == "discovery")
                or (
                    label == "needs-replan"
                    and (key in g["epics"] or report == "finding")
                ),
                f"#{number}: resolve or map {label} triage before migration",
            )


def historical_verdict(g: Data, key: str, issue: Data) -> str | None:
    if g["tasks"].get(key, {}).get("kind") != "qa":
        return None
    labels = set(issue["labels"]) & legacy.VERDICT_LABELS
    if issue["state"] == "open":
        require(labels <= {"qa:rejected"}, f"{key}: invalid open QA verdict")
    else:
        require(
            (len(labels) == 1 and issue["state_reason"] in (None, "completed"))
            or (not labels and qa_waiver(g, key))
            or (
                not labels
                and issue["state_reason"] in ("not_planned", "duplicate")
                and current(g)[key]["state"] == "dropped"
            ),
            f"{key}: missing or conflicting verdict or scoped PM waiver",
        )
    return next((label[3:] for label in labels), None)


def read_brief(key: str, b: Data, raw: str, p: Data) -> Data:
    block, errors = legacy.graph_of(key, b)
    require(not errors, f"{key}: {errors}")
    block.pop("id")
    f = lines(raw.split("```json")[0])
    title = raw.splitlines()[0].partition(": ")[2].partition(" →")[0]
    t = {
        **block,
        "title": title,
        "legacy": raw,
        "review": f["Ready review"],
        "executor": "agent" if b["qa"] else b["executor"],
    }
    if t["executor"] == "human":
        t["human"] = f["Human"]
    if "Traps" in f:
        t["traps"] = f["Traps"]
    checklist = re.findall(r"^\s+- \[[ xX]\] (.+)$", raw, re.MULTILINE)
    if b["qa"]:
        return {
            **t,
            "kind": "qa",
            "procedure": f["Procedure"],
            "context": f["Context"],
            "traces": f["Traces"],
            "scenarios": checklist,
            "final": bool(f.get("Final epic QA")),
            "environment": p["qa_environment"],
            **({"output": f[QA_OUTPUT]} if QA_OUTPUT in f else {}),
            "evidence": f["Evidence handoff"],
            "record_owner": f["Record owner"],
        }
    t.update(
        today=f["Today"],
        after=f["After"],
        verify=f["Verify"],
        acceptance=[x for x in checklist if not x.startswith(key + "-S")],
    )
    if b["wave"]:
        return {
            **t,
            "kind": "demo",
            "procedure": f["Procedure"],
            "audience": "PM",
            "journey": f["After"],
        }
    steps = [
        {"id": k, "title": v}
        for k, v in re.findall(
            r"^\s+- \[[ xX]\] (" + key + r"-S\d+): (.+)$", raw, re.MULTILINE
        )
    ]
    return {
        **t,
        "kind": "task",
        "traces": f["Traces"],
        "contract": f["Contract"],
        "exclusions": f["Out of scope"],
        "steps": steps,
        "next_step": 1 + max([int(x["id"].split("-S")[1]) for x in steps], default=0),
    }


def tree(root: Path) -> dict[str, bytes]:
    require(
        root.is_dir() and not root.is_symlink(), f"{root}: expected real plan directory"
    )
    files = {}
    for path in root.rglob("*"):
        require(not path.is_symlink(), f"{path}: unsafe symlink")
        if path.is_file():
            files[path.relative_to(root).as_posix()] = path.read_bytes()
    return files


def convert(root: Path, files: dict[str, bytes], export: bytes | None) -> Data:
    for path in ("01-project.md", "decisions.md", "qa.md", BUSINESS):
        require(path in files, f"{path}: missing Markdown source")
    src = {k: v.decode("utf-8") for k, v in files.items() if k != BUSINESS}
    data = historical(export) if export else {}
    summary = src["01-project.md"]
    key = summary.splitlines()[0].removeprefix("# ").split(":")[0]
    f = lines(section(summary, "Summary"))
    nxt = legacy.NEXT_IDS.search(summary)
    if not nxt:
        raise ValueError("01-project.md: missing Next IDs")
    next_ids = {l: int(n) for l, n in re.findall(r"([ED])(\d+)", nxt["ids"])}
    p = {
        "slug": key,
        "repository": data.get("repository", "unbound/" + key),
        "title": summary.splitlines()[0][2:],
        "objective": f["Objective"],
        "stakeholders": f["Stakeholders"],
        "acceptance": f["Success criteria"],
        "constraints": f["Constraints"],
        "exclusions": f["Out of scope"],
        "questions": section(summary, "Open questions").splitlines(),
        "qa_environment": f["QA machine"],
        "qa": src["qa.md"],
        "source_sha256": sha(files[BUSINESS]),
        "limits": section(summary, "Limits"),
        "policy": {
            "max_tasks": 8,
            "max_wave": 40,
            "max_checks": 5,
            "max_scenarios": 8,
            "record_pr": True,
        },
        "next": {"epic": next_ids["E"], "decision": next_ids["D"], "wave": 1},
        "retired": [],
    }
    migration = {
        "source": src,
        "indexes": {},
        "issues": {},
        "states": {},
        "preview_only": False,
    }
    if data and export:
        migration.update(head=data["head"], export_sha256=sha(export))
    g = {
        "project": p,
        "schema_version": legacy.release(),
        "waves": [],
        "decisions": [],
        "epics": {},
        "tasks": {},
        "reports": {},
        "occurrences": [],
        "migration": migration,
    }
    for entry in re.split(r"(?m)(?=^## D\d+:)", src["decisions.md"]):
        if not entry.strip() or entry.strip() == "# Decisions":
            continue
        d = lines(entry)
        name, title = entry.splitlines()[0].removeprefix("## ").split(": ", 1)
        targets = re.findall(
            r"\b(?:E\d+(?:-(?:T|QA|F|X)\d+)?|W\d+[A-Z]?|PROJECT)\b", d["Affects"]
        )
        g["decisions"].append(
            {
                "id": name,
                "title": title,
                "context": d["Trigger"],
                "date": d["Date"],
                "consequences": d["Decision"],
                "rationale": d["Why"],
                "targets": targets,
                "alternatives": [],
                "status": "accepted",
                "legacy": entry,
                **(
                    {"pm_approved": True}
                    if re.fullmatch("PM approved waiver", d["Decision"], re.IGNORECASE)
                    else {}
                ),
            }
        )
    queue = re.findall(r"(?m)^\|\s*\[?(W\d+[A-Z]?)\b", summary)
    require(
        queue and len(queue) == len(list((root / "waves").glob("*.md"))),
        "wave table: missing Markdown source",
    )
    statuses = {}
    active = set()
    pending = []
    for wid in queue:
        matches = list((root / "waves").glob(wid + "-*.md"))
        require(len(matches) == 1, f"{wid}: missing or ambiguous Markdown")
        file = matches[0]
        text = src["waves/" + file.name]
        front = legacy.front_matter(text)
        require(
            front["id"] == wid and front.get("project", key) == key,
            f"{file}: inconsistent identity",
        )
        statuses[wid] = front["status"]
        if legacy.is_active(front):
            active.add(wid)
        require(
            front.get("active", "false")
            in (("true", "false") if front["status"] == "ready" else ("false",)),
            f"{file}: invalid active flag",
        )
        if "validation_sha256" in front:
            require(
                front["validation_sha256"] == legacy.wave_digest(text),
                f"{file}: stale legacy receipt",
            )
        idx = file.with_suffix(".graph.json")
        old = legacy.read_graph(idx) if idx.exists() else None
        migration["indexes"][wid] = (
            old.get("schema_version", 1) if old is not None else None
        )
        if old is not None:
            require(old.get("wave", wid) == wid, f"{idx}: wrong wave")
        if not legacy.PARKED.fullmatch(wid):
            p["next"]["wave"] = max(
                p["next"]["wave"], int(wid[1:].rstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ")) + 1
            )
        epics = legacy.epics_in(text)
        briefs, malformed = legacy.briefs_in(text)
        require(not malformed, f"{file}: malformed headings {malformed}")
        check_wave(file, text, wid, epics, briefs)
        status = legacy.LEGACY.get(front["status"], front["status"])
        row = {
            "id": wid,
            "title": text.split("# " + wid + ": ", 1)[1].splitlines()[0],
            "slug": file.stem.split("-", 1)[1],
            "status": status,
            "active": False,
            "executor": front.get("executor", "tbd"),
            "epics": list(epics),
            **legacy.history(front),
        }
        if goal := section(text, "Goal"):
            row["goal"] = goal
        if criteria := section(text, "Exit criteria"):
            row["exit"] = criteria.splitlines()
        if status == "implemented":
            proofs = [
                d["id"]
                for d in g["decisions"]
                if wid in d["targets"]
                and "review" in d["context"].lower()
                and "pm approved" in d["legacy"].lower()
            ]
            require(len(proofs) == 1, f"{wid}: missing checkpoint proof")
            row["checkpoint"] = proofs[0]
            for d in g["decisions"]:
                if d["id"] == proofs[0]:
                    d["pm_approved"] = True
        g["waves"].append(row)
        for k, b in {**epics, **briefs}.items():
            start = b["line"]
            raw = re.split(r"(?m)^#", "\n".join(text.splitlines()[start:]), maxsplit=1)[
                0
            ]
            raw = text.splitlines()[start - 1] + "\n" + raw
            require(
                not b.get("duplicate") and not b.get("unread"),
                f"{file}:{start}: ambiguous {k}",
            )
            if b.get("issue"):
                require(
                    migration["issues"].setdefault(k, b["issue"]) == b["issue"],
                    f"{k}: conflicting issues",
                )
            if k in epics:
                previous = g["epics"].get(k)
                if b["continued"]:
                    require(previous, f"{file}:{start}: missing original Epic {k}")
                    if b.get("executor") == "human":
                        previous["executor"] = "human"
                else:
                    e = lines(raw)
                    g["epics"][k] = {
                        "title": b["title"],
                        "executor": "human"
                        if previous and previous["executor"] == "human"
                        else b["executor"],
                        "full": b["full_check"],
                        "traces": e["Traces"],
                        "problem": e["Problem"],
                        "outcome": e["Outcome"],
                        "next": previous["next"]
                        if previous
                        else {"task": 1, "qa": 1, "finding": 1, "discovery": 1},
                    }
                continue
            if b.get("executor") == "human":
                require(lines(raw).get("Human"), f"{file}:{start}: missing Human owner")
            if b.get("after"):
                raise ValueError(
                    f"{file}:{b['after']}: unmapped {text.splitlines()[b['after'] - 1]}"
                )
            t = read_brief(k, b, raw, p)
            state = b["state"]
            o = {"id": k, "wave": wid, "state": "live"}
            if state == "done" or state.startswith("carried"):
                o.update(
                    state="done",
                    title=t["title"],
                    snapshot=t,
                    revision=data.get("head", sha(files["waves/" + file.name])),
                )
            if state.startswith("carried"):
                o.update(state="carried", destination=state.split("→")[1])
            elif state == "dropped":
                o.update(state="dropped", reason=lines(raw)["Reason"])
            else:
                migration["states"][k] = state
            g["occurrences"].append(o)
            g["tasks"][k] = t
            if t["kind"] != "demo":
                nums = g["epics"][k.split("-")[0]]["next"]
                nums[t["kind"]] = max(
                    nums[t["kind"]], int(re.findall(r"\d+$", k)[0]) + 1
                )
            if b.get("fix") and not state.startswith("carried"):
                pending.append(
                    (
                        wid,
                        k,
                        "finding",
                        int(re.findall(r"Fixes finding: #(\d+)", raw)[0]),
                    )
                )
        for origin, n in re.findall(
            r"(E\d+-(?:T|QA)\d+|W\d+-DEMO), issue #(\d+)", section(text, "Discoveries")
        ):
            pending.append((wid, origin, "discovery", int(n)))
    # Check the original queue before discarding activation in the migration copy.
    errors = legacy.table_errors(root / "waves", statuses, active)
    require(not errors, "\n".join(errors))
    refs = migration["issues"]
    for wid, k, kind, n in pending:
        epic = k.split("-")[0]
        require(epic in g["epics"] and k in g["tasks"], f"#{n}: ambiguous target Epic")
        seq = g["epics"][epic]["next"]
        rid = f"{epic}-{'F' if kind == 'finding' else 'X'}{seq[kind]:02}"
        seq[kind] += 1
        refs[rid] = n
        ds = [
            d["id"]
            for d in g["decisions"]
            if str(n) in legacy.ISSUE_NUMBER.findall(d["legacy"])
        ]
        require(len(ds) == 1, f"#{n}: require one triage decision")
        report = {
            "origin": k,
            "epic": epic,
            "wave": wid,
            "kind": kind,
            "evidence": f"#{n}",
            "decision": ds[0],
            "repository": p["repository"],
            "issue": n,
        }
        if kind == "finding":
            report["fix"] = k
            g["tasks"][k]["fixes"] = rid
        g["reports"][rid] = report
    require(len(set(refs.values())) == len(refs), "ambiguous issue links")
    migration["preview_only"] = bool(
        (refs or "done" in migration["states"].values()) and not data
    )
    if data and export:
        check_triage(g, data["issues"])
        for k, n in refs.items():
            require(n in data["issues"], f"{k}: unresolved #{n}")
            issue = data["issues"][n]
            verdict = historical_verdict(g, k, issue)
            if issue["state"] == "closed":
                if (
                    g["tasks"].get(k, {}).get("kind") == "qa"
                    and not verdict
                    and qa_waiver(g, k)
                ):
                    continue
                if issue["state_reason"] in ("not_planned", "duplicate"):
                    require(
                        migration["states"].get(k) != "done",
                        f"{k}: non-delivery closure, mark the migration copy dropped with a reason",
                    )
                    require(
                        any(
                            o["id"] == k and o["state"] == "dropped"
                            for o in g["occurrences"]
                        )
                        or any(
                            (
                                k in d["targets"]
                                or d["id"] == g["reports"].get(k, {}).get("decision")
                            )
                            and d["status"] == "accepted"
                            and re.search(
                                "waiv|drop|replac", d["legacy"], re.IGNORECASE
                            )
                            for d in g["decisions"]
                        ),
                        f"{k}: missing disposition",
                    )
                elif k in g["tasks"]:
                    require(
                        any(pr["merged"] for pr in issue["prs"])
                        or (issue["comments"] and g["tasks"][k]["kind"] != "task")
                        or (
                            g["tasks"][k]["executor"] == "human"
                            and any(
                                c["author"] == g["tasks"][k]["human"]
                                for c in issue["comments"]
                            )
                        ),
                        f"{k}: missing completion proof",
                    )
            elif migration["states"].get(k) == "done":
                require("qa:rejected" in issue["labels"], f"{k}: open delivery")
        require(
            all(k in refs for k, v in migration["states"].items() if v == "done"),
            "missing delivery history",
        )
    validate_project(g)
    return g


def import_legacy(
    root: Path, dest: Path, issue_export: Path | None = None, *, dry_run: bool = False
) -> Data:
    require(
        not dest.is_symlink()
        and not dest.resolve().is_relative_to(root.resolve())
        and (not dest.exists() or (dest.is_dir() and not any(dest.iterdir()))),
        "use a separate empty destination",
    )
    files = tree(root)
    try:
        g = convert(root, files, issue_export.read_bytes() if issue_export else None)
    finally:
        require(tree(root) == files, "legacy source changed during import")
    result = {
        "migration": {k: v for k, v in g["migration"].items() if k != "source"},
        "changes": [
            ["write", str(dest / "plan" / name)]
            for name in ("project.graph.json", BUSINESS)
        ],
    }
    if not dry_run:
        dest.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest) as temp:
            path = Path(temp) / "plan"
            path.mkdir()
            (path / BUSINESS).write_bytes(files[BUSINESS])
            (path / "project.graph.json").write_text(
                canonical(g) + "\n", encoding="utf-8"
            )
            path.rename(dest / "plan")
    return result
