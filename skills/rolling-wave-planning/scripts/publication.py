"""One guarded writer for planning, assignments and execution events."""

import argparse
import os
import sys
from pathlib import Path

import plan_graph as legacy
from beads_cli import EXPORT, TRACKED, Workspace, workspace
from beads_projection import apply_beads_changes, execution_snapshot, plan_beads_changes
from events import (
    check_reports,
    close_discoveries,
    drop_work,
    links,
    reconcile_waves,
    record_event,
)
from execution import (
    append,
    assignment_status,
    claim,
    fix_state,
    holds_for,
    last,
    ledger,
    reconcile,
    registry,
    replay,
)
from legacy_import import (
    check_triage,
    historical,
    historical_verdict,
    import_legacy,
    qa_waiver,
)
from plan_ref import ABSENT, Repo, verify_pair
from project_graph import (
    Data,
    canonical,
    counted_epics,
    counters,
    current,
    dependencies,
    has_consumer,
    mandate_decisions,
    parse,
    require,
    sha,
    successor_map,
    valid,
    validate_project,
    wave_input,
)
from projections import BUSINESS, GRAPH, MANIFEST, render_project, write_views
from quality import epic_closable, reconcile_epics, reconcile_triage


def encode(data: Data) -> bytes:
    return (canonical(data) + "\n").encode()


def verify_initial_graph(repo: Repo, g: Data) -> None:
    """Bind the first Beads publication to the graph removed from the default branch."""
    require(
        repo.text("rev-parse", "--is-shallow-repository") == "false",
        "fetch full history to verify the approved graph",
    )
    removed = repo.text(
        "log",
        "--first-parent",
        "--no-renames",
        "-1",
        "--format=%H",
        repo.default,
        "--",
        GRAPH,
    )
    if removed:
        # The pointer and the graph cannot coexist. The last change removed it.
        approved = parse(repo.files(removed + "^1", GRAPH)[GRAPH])
        require(
            sha(encode(g)) == sha(encode(approved)),
            f"restore the approved graph from {removed}^1 before Beads activation",
        )


def prepare(g: Data, wid: str, prepare: bool) -> None:
    validate_project(g, preparing=wid)
    g["schema_version"] = legacy.release()
    w = next(w for w in g["waves"] if w["id"] == wid)
    if prepare:
        w["planned_with"] = legacy.release()
    w["validated_with"] = legacy.release()
    w["validation_sha256"] = wave_input(g, w)


def evolution(old: Data, g: Data, events: list[Data], base: str) -> None:
    require(
        old["project"]["slug"] == g["project"]["slug"]
        and old["project"]["repository"] == g["project"]["repository"],
        "immutable project identity",
    )
    require(old.get("migration") == g.get("migration"), "legacy archive changed")
    waves = {w["id"]: w for w in g["waves"]}
    for w in old["waves"]:
        require(
            w["id"] in waves
            and all(w[k] == waves[w["id"]][k] for k in ("created_with", "slug")),
            f"{w['id']}: immutable creation or slug",
        )
        if w["status"] in ("implemented", "dropped"):
            require(
                waves[w["id"]]["status"] == w["status"], f"{w['id']}: terminal Wave"
            )
        demo = w["id"] + "-DEMO"
        if "demo_scope" in w:
            require(
                waves[w["id"]].get("demo_scope") == w["demo_scope"],
                f"{demo}: frozen demo scope changed",
            )
        if last(events, demo, "claim"):
            require(
                g["tasks"][demo]["blocked_by"] == old["tasks"][demo]["blocked_by"],
                f"{demo}: frozen demo dependencies changed",
            )
    successors = successor_map(g)
    occurrences = current(g)
    for rejected, successor in successor_map(old).items():
        require(
            successors.get(rejected) == successor, f"{rejected}: changed QA history"
        )
    for key, task in old["tasks"].items():
        if key not in occurrences or occurrences[key]["state"] == "dropped":
            if task["kind"] == "qa":
                require(
                    not last(events, key, "verdict", "seed").get("verdict"),
                    f"{key}: cannot drop a recorded verdict",
                )
            continue
        for dep in dependencies(task):
            if old["tasks"][dep]["kind"] != "qa":
                continue
            outcome = last(events, dep, "seed", "verdict", "waive")
            if (
                dep in successors
                or outcome.get("verdict") == "rejected"
                or (
                    "replaces" in old["tasks"][dep]
                    and outcome.get("kind") != "waive"
                    and outcome.get("verdict") not in legacy.PASSING
                )
            ):
                replacement = dep
                while replacement in successors:
                    replacement = successors[replacement]
                require(
                    replacement in dependencies(g["tasks"][key]),
                    f"{key}: missing QA successor {replacement}",
                )
    for prefix, number in counters(old).items():
        require(counters(g).get(prefix, 0) >= number, f"{prefix}: regressed counter")
    require(
        set(old["project"]["retired"]) <= set(g["project"]["retired"]), "lost tombstone"
    )
    for item in g["occurrences"]:
        if item["state"] == "done" and item not in old["occurrences"]:
            k = item["id"]
            require(
                item["revision"] == base
                and item["snapshot"] == old["tasks"].get(k) == g["tasks"][k],
                f"{k}: completion snapshot must match the accepted brief and revision",
            )
    for o in old["occurrences"]:
        if o["state"] != "live":
            require(o in g["occurrences"], f"{o['id']}: changed historical occurrence")
        elif current(g)[o["id"]]["wave"] != o["wave"]:
            require(
                any(
                    new["id"] == o["id"]
                    and new["wave"] == o["wave"]
                    and new.get("snapshot") == old["tasks"][o["id"]]
                    for new in g["occurrences"]
                ),
                f"{o['id']}: missing carry snapshot",
            )


def seed(br: Workspace, g: Data, path: Path | None) -> None:
    migration = g.get("migration", {})
    require(
        not migration.get("preview_only"),
        "offline migration, supply complete historical export",
    )
    if not migration.get("issues"):
        return
    require(
        path and sha(path.read_bytes()) == migration["export_sha256"],
        "historical export digest mismatch",
    )
    assert path is not None
    export = historical(path.read_bytes())
    require(
        export["repository"] == g["project"]["repository"]
        and export["head"] == migration["head"],
        "historical provenance mismatch",
    )
    check_triage(g, export["issues"])
    refs = migration["issues"]
    occurrences = current(g)
    order = [k for batch in validate_project(g) for k in batch]
    for k in sorted(
        refs, key=lambda key: order.index(key) if key in order else len(order)
    ):
        n = refs[k]
        issue = export["issues"][n]
        rows = execution_snapshot(g, br.inventory())
        uid = rows[k]["id"]
        verdict = historical_verdict(g, k, issue)
        if verdict and g["tasks"].get(k, {}).get("kind") == "qa":
            require(
                occurrences[k]["state"] != "dropped",
                f"{k}: cannot drop a recorded verdict",
            )
        dropped = issue["state_reason"] in ("duplicate", "not_planned")
        kind = "drop" if dropped else "seed"
        if (
            issue["state"] == "closed"
            and g["tasks"].get(k, {}).get("kind") == "qa"
            and not verdict
            and qa_waiver(g, k)
        ):
            kind = "waive"
        require(
            kind != "drop" or occurrences.get(k, {}).get("state") != "done",
            f"{k}: non-delivery closure, mark the migration copy dropped with a reason",
        )
        event = {
            "key": f"legacy-{n}",
            "target": k,
            "kind": "seed",
            "source": export["repository"],
            "issue": issue,
        }
        append(
            br,
            rows,
            event,
            {"kind": kind, "verdict": verdict, "number": n},
        )
        for label in issue["labels"]:
            require(not label.startswith("rwp-"), f"#{n}: reserved label")
            br.call("update", uid, "--add-label", label)
        gated_rejection = verdict == "rejected" and has_consumer(g, k)
        if (
            issue["state"] == "closed"
            and not gated_rejection
            and (k in g["tasks"] or k in g["reports"])
        ):
            for s in g["tasks"].get(k, {}).get("steps", []):
                br.call("close", rows[s["id"]]["id"], "--reason", event["key"])
            br.call("close", uid, "--reason", event["key"])


def portable(inventory: Data) -> Data:
    """Compare execution fields, including foreign edges and non-adaptor comments."""
    fields = (
        "title",
        "description",
        "status",
        "assignee",
        "notes",
        "external_ref",
        "issue_type",
        "parent",
        "close_reason",
    )
    return {
        uid: {
            **{k: r.get(k) for k in fields},
            "edges": sorted(
                (d["id"], d["dependency_type"]) for d in r.get("dependencies", [])
            ),
            "labels": sorted(r.get("labels", [])),
            "comments": sorted(
                (c["author"], c["text"], c["created_at"]) for c in r.get("comments", [])
            ),
        }
        for uid, r in inventory.items()
    }


def snapshot(g: Data, rows: Data, digest: str) -> Data:
    events = ledger(rows)
    return {
        "revision": digest,
        "items": {
            k: {
                "bead": r["id"],
                "status": r["status"],
                "assignee": r.get("assignee"),
                "events": [e["result"] for e in events if e["on"] == k],
            }
            for k, r in rows.items()
        },
    }


def wave_review_due(g: Data, rows: Data, work: set[str], holds: Data) -> bool:
    """Review once all remaining work waits on QA or stopped work."""
    held = {
        k
        for k, t in g["tasks"].items()
        if rows[k]["status"] != "closed"
        and (
            t["kind"] == "qa"
            or set(holds.get(k, [])) & {"stop", "needs-replan", "needs"}
        )
    }
    while True:
        before = len(held)
        for key in work - held:
            waiting = {
                d
                for d in dependencies(g["tasks"][key])
                if rows[d]["status"] != "closed"
            }
            if waiting and waiting <= held and not rows[key].get("assignee"):
                held.add(key)
        if len(held) == before:
            return work <= held


def ready_waves_valid(g: Data) -> bool:
    return all(valid(g, w) for w in g["waves"] if w["status"] == "ready")


def inventory(g: Data, rows: Data, status: Data, *, preview: bool = False) -> Data:
    if preview:
        return {"agent_ready": False, "ready": [], "due": [], "complete": False}
    occ = current(g)
    waves = []
    for w in g["waves"]:
        unresolved = [
            {"id": k, "executor": "human"}
            for k, t in g["tasks"].items()
            if occ[k]["wave"] == w["id"]
            and t["executor"] == "human"
            and rows[k]["status"] != "closed"
        ]
        unresolved.extend(
            {"id": k, "executor": "tbd"}
            for k in w["epics"]
            if g["epics"][k]["executor"] == "tbd"
        )
        if w["executor"] == "tbd":
            unresolved.append({"id": w["id"], "executor": "tbd"})
        waves.append(
            {
                "wave": w["id"],
                "status": w["status"],
                "active": w["active"],
                "epic_count": len(w["epics"]),
                "unresolved": unresolved,
                "validation": "current"
                if valid(g, w)
                else "revalidate"
                if w["status"] == "ready"
                else w["status"],
                "agent_ready": w["active"] and ready_waves_valid(g) and not unresolved,
                **{k: w[k] for k in legacy.HISTORY},
            }
        )
    active = next((w for w in waves if w["active"]), {})
    taken = [
        {"id": k, "assignee": r["assignee"]}
        for k, r in rows.items()
        if r.get("assignee") and r["status"] != "closed"
    ]
    epics = counted_epics(g)
    due = []
    waits = list(active.get("unresolved", []))
    triage = [
        k
        for k, r in rows.items()
        if set(r.get("labels", [])) & {"rwp-finding", "rwp-discovery"}
        and r["status"] != "closed"
        and (
            "needs-replan" in r.get("labels", [])
            or (k not in g["reports"] and "qa-recheck" not in r.get("labels", []))
        )
    ]
    waits.extend(
        {"id": k, "why": "PM decision"}
        for k in sorted(epics)
        if "needs-replan" in rows[k].get("labels", [])
    )
    if triage:
        due.append({"procedure": "C", "items": sorted(triage)})
    pending = [
        w
        for w in waves
        if w["status"] in ("draft", "ready") and not legacy.PARKED.fullmatch(w["wave"])
    ]
    if not active and pending:
        due.append({"procedure": "plan"})
    if active:
        work = {
            k
            for k, t in g["tasks"].items()
            if occ[k]["wave"] == active["wave"]
            and t["kind"] != "qa"
            and rows[k]["status"] != "closed"
        }
        if active["validation"] == "current" and wave_review_due(
            g, rows, work, status.get("holds", {})
        ):
            due.append({"procedure": "B"})
        elif not active["agent_ready"]:
            if not waits:
                due.append({"procedure": "sync"})
        elif status["ready"]:
            due.append({"procedure": "hand-off"})
        elif not taken and not waits:
            for k in sorted(work):
                reasons = list(status.get("holds", {}).get(k, []))
                reasons.extend(
                    f"waits for {d}"
                    for d in dependencies(g["tasks"][k])
                    if rows[d]["status"] != "closed"
                )
                waits.append(
                    {"id": k, "why": ", ".join(reasons) or "check Beads blockers"}
                )
    due.sort(
        key=lambda item: ["sync", "C", "B", "plan", "hand-off"].index(item["procedure"])
    )
    return {
        **status,
        "version": legacy.release(),
        "waves": waves,
        "active": active.get("wave"),
        "agent_ready": active.get("agent_ready", False),
        "epic_count": len(epics),
        "upcoming_epic_count": len(counted_epics(g, upcoming=True)),
        "taken": taken,
        "due": due,
        "waits": waits,
        "complete": bool(waves)
        and not pending
        and not taken
        and not triage
        and all(
            rows[k]["status"] == "closed" for k in epics.union(g["tasks"], g["reports"])
        ),
    }


def check_local(root: Path, previous: dict[str, bytes]) -> None:
    for name, data in previous.items():
        path = root / name
        if name not in (GRAPH, BUSINESS) and (path.exists() or path.is_symlink()):
            require(
                path.resolve() == path and path.read_bytes() == data,
                f"{name}: dirty projection",
            )
    for path in (root / "plan").rglob("*"):
        require(
            not path.is_symlink()
            and (path.is_dir() or path.relative_to(root).as_posix() in previous),
            f"{path}: unknown projection",
        )
    if (root / MANIFEST).exists():
        require(
            all((root / name).is_file() for name in previous),
            "missing local projection",
        )


def review_file(repo: Repo) -> Path:
    registry(repo.root, repo.pointer["project"])
    path = Path(os.environ["RWP_REGISTRY"])
    return path.with_name(path.name + ".review")


def review_state(repo: Repo) -> Data:
    from execution import protected

    path = review_file(repo)
    return parse(protected(path, repo.root)) if path.exists() else {}


def save_review(repo: Repo, entry: Data) -> None:
    import tempfile

    path = review_file(repo)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(encode(entry))
    os.replace(f.name, path)


def nachos_gate(
    repo: Repo, mode: str, graph: Data, dry: bool, *, reserve: bool = False
) -> Data | None:
    """A pending plan owns the sole writer until both reviews and exact tree acceptance."""
    state = review_state(repo)
    auth = registry(repo.root, repo.pointer["project"])
    if state:
        require(
            state["coordinator"] == auth["coordinator"],
            "another Coordinator owns the plan",
        )
    if mode == "stage-project":
        if reserve or state.get("reserving"):
            require(
                not state.get("pending")
                and not state.get("accepted")
                and not state.get("recovery_base"),
                "cannot reserve an existing review",
            )
            if repo.head == ABSENT:
                require(not state.get("baseline"), "reserved ref disappeared")
                if not dry:
                    save_review(
                        repo,
                        {"coordinator": auth["coordinator"], "reserving": repo.default},
                    )
                    repo.push(repo.default, repo.ref, create=True)
                baseline = repo.default
            else:
                baseline = state.get("reserving") or state.get("baseline")
                require(baseline == repo.head, "stale Nachos reservation")
                repo.verify_remote()
            state = {"coordinator": auth["coordinator"], "baseline": baseline}
            if not dry:
                save_review(repo, state)
            if reserve:
                return {
                    "head": baseline,
                    "changes": [["reserve", repo.ref]],
                    "agent_ready": False,
                }
        if state.get("pending"):
            abandon = auth.get("abandon_review", {})
            require(
                repo.head == state["base"] == abandon.get("base")
                and abandon.get("candidate") == state["pending"]
                and abandon.get("merged") is False,
                "pending Plan review",
            )
            repo.verify_remote()
            if not dry:
                save_review(
                    repo,
                    {
                        k: v
                        for k, v in state.items()
                        if k
                        in (
                            "coordinator",
                            "baseline",
                            "accepted",
                            "graph",
                            "recovery_base",
                        )
                    },
                )
            return {
                "head": repo.head,
                "changes": [["abandon", state["pending"]]],
                "agent_ready": False,
            }
        if state.get("accepted"):
            repo.git("merge-base", "--is-ancestor", state["accepted"], repo.head)
            current_graph, _ = verify_pair(repo.files(repo.head, "plan", ".beads"))
            require(
                sha(encode(current_graph)) == state["graph"], "unapproved Nachos plan"
            )
        require(
            state.get("baseline") == repo.head
            or state.get("accepted")
            or state.get("recovery_base") == repo.head,
            "unreserved Nachos baseline",
        )
        return None
    if mode == "publish-project":
        require(state.get("pending"), "stage a Nachos plan before publication")
        proof = auth["plan_review"]
        require(
            proof["reviews"] == [1, 2]
            and all(
                proof[k] is True for k in ("signoff", "checks", "judgment", "merged")
            )
            and proof["candidate"] == state["pending"]
            and proof["head"] == repo.head
            and repo.text("rev-parse", repo.head + "^1") == state["base"]
            and repo.text("rev-parse", repo.head + "^{tree}") == state["tree"]
            and sha(encode(graph)) == state["candidate_graph"],
            "changed base, review gates or candidate tree",
        )
        return {
            "coordinator": auth["coordinator"],
            "accepted": repo.head,
            "graph": state["candidate_graph"],
        }
    require(
        not state.get("pending")
        and state.get("accepted")
        and state["graph"] == sha(encode(graph)),
        "unapproved Nachos plan",
    )
    repo.git("merge-base", "--is-ancestor", state["accepted"], repo.head)
    return None


def run_project(args: argparse.Namespace) -> Data:
    if "RWP_REGISTRY" in os.environ and args.project_mode in (
        "stage-project",
        "publish-project",
        "claim-project",
        "record-event",
    ):
        import fcntl

        with Path(os.environ["RWP_REGISTRY"]).open("rb") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise legacy.TemporaryError(
                    "Coordinator busy, retry after publication"
                ) from exc
            return run_locked(args)
    return run_locked(args)


def run_locked(args: argparse.Namespace) -> Data:
    mode = args.project_mode
    path = Path(args.path).absolute()
    if (
        mode in ("route-project", "project-ready", "project-hitl", "project-next")
        and args.dry_run
    ):
        raise legacy.UsageError("--dry-run applies only to writers")
    if mode == "import-legacy":
        if not args.output:
            raise legacy.UsageError("give --output for legacy import")
        return import_legacy(path, args.output, args.issue_export, dry_run=args.dry_run)
    if mode == "route-project":
        repo = Repo(path, args.timeout)
        backend = repo.fetch()
        if backend == "beads":
            require(repo.head != ABSENT, "plan ref absent, hold dispatch")
            graph, manifest = verify_pair(repo.files(repo.head, "plan", ".beads"))
            validate_project(graph, published=True)
            require(
                graph["project"]["slug"] == repo.pointer["project"],
                "wrong published project",
            )
            require(
                sha(repo.files(repo.default, BUSINESS)[BUSINESS])
                == manifest["source_sha256"],
                "changed business case",
            )
            if repo.pointer.get("workflow") == "nachos":
                nachos_gate(repo, mode, graph, True)
        return {
            "backend": backend,
            **({"agent_ready": False} if backend == "graph" else {}),
            "ref": repo.ref,
            "head": repo.head,
            "default": repo.default,
        }
    require(
        path.name == "project.graph.json"
        and path.parent.name == "plan"
        and path.resolve() == path,
        "expected real plan/project.graph.json",
    )
    root = path.parents[1]
    g = parse(path.read_bytes())
    reading = mode in ("project-ready", "project-next", "project-hitl")
    validate_project(g, published=reading)
    if mode in ("prepare-project", "revalidate-project"):
        if not args.wave:
            raise legacy.UsageError("select --wave ID")
        require(
            sha((root / BUSINESS).read_bytes()) == g["project"]["source_sha256"],
            "business case changed",
        )
        prepare(g, args.wave, mode == "prepare-project")
        if encode(g) == path.read_bytes():
            return {}
        if not args.dry_run:
            legacy.replace_text(path, encode(g).decode())
        return {"changes": [["write", str(path)]]}
    if mode == "preview-project":
        if not args.output:
            raise legacy.UsageError("give a separate --output directory")
        dest = args.output.resolve()
        require(
            not args.output.is_symlink()
            and (not dest.exists() or not any(dest.iterdir()))
            and dest != root,
            "preview needs a separate empty destination",
        )
        return {
            "changes": write_views(dest, render_project(g), {}, dry_run=args.dry_run),
            "verified": False,
        }
    if not args.expected_head:
        raise legacy.UsageError("give --expected-head SHA or absent for bootstrap")
    repo = Repo(root, args.timeout)
    require(
        repo.fetch() == "beads" and repo.pointer["project"] == g["project"]["slug"],
        "backend mismatch",
    )
    dirty = repo.git("diff", "--name-only", "-z", "HEAD").decode().split("\0")
    require(
        not set(dirty) - {"", GRAPH, BUSINESS},
        "dirty projection or writer, restore unrelated changes",
    )
    planning = mode in ("publish-project", "stage-project")
    nachos = repo.pointer.get("workflow") == "nachos"
    require(mode != "stage-project" or nachos, "staging requires Nachos")
    if planning and repo.head == ABSENT:
        verify_initial_graph(repo, g)
    accepted = None
    if nachos:
        require(
            repo.head == args.expected_head
            or (mode == "stage-project" and args.expected_head == ABSENT)
            or mode in ("claim-project", "record-event"),
            "stale Nachos head",
        )
        accepted = nachos_gate(
            repo, mode, g, args.dry_run, reserve=args.expected_head == ABSENT
        )
        if accepted and mode == "stage-project":
            return accepted
    request: Data = {}
    auth: Data = {}
    if not planning and not reading:
        auth = registry(root, repo.pointer["project"], args.session_log)
        request = parse(
            legacy.read_stdin(
                sys.stdin, flag="--" + mode, target=path, timeout=args.timeout
            )
        )
    require(
        repo.head == args.expected_head or bool(request),
        "stale base, fetch and retry",
    )
    bootstrap = repo.head == ABSENT
    base = repo.default if bootstrap else repo.head
    previous = repo.files(base, "plan", ".beads")
    source = repo.files(repo.default, BUSINESS)[BUSINESS]
    recovering = bool(accepted and previous.get(BUSINESS) != source)
    require(
        (root / BUSINESS).resolve() == root / BUSINESS
        and (root / BUSINESS).read_bytes()
        in ([source, previous[BUSINESS]] if recovering else [source]),
        "use reviewed default-branch business case bytes",
    )
    require(
        recovering or sha(source) == g["project"]["source_sha256"],
        "review changed business case and revalidate",
    )
    old = None
    prior: Data = {}
    files = None
    if not bootstrap and MANIFEST in previous:
        old, prior = verify_pair(previous)
        validate_project(old, published=True)
        # A lost reply leaves a clean checkout at the request's previous revision.
        pinned = (
            request
            and repo.head != args.expected_head
            and repo.text("rev-parse", "HEAD") == args.expected_head
        )
        check_local(root, repo.files("HEAD", "plan", ".beads") if pinned else previous)
        require(
            prior["receipts"]
            == {w["id"]: w.get("validation_sha256") for w in old["waves"]},
            "receipt manifest drift",
        )
        files = {k: previous[k] for k in TRACKED}
        if not planning:
            require(
                old == g and source == previous[BUSINESS],
                "unpublished graph or changed business case",
            )
    else:
        require(
            planning and not any(name.startswith(".beads/") for name in previous),
            "no accepted publication",
        )
        require(
            bootstrap or (nachos and repo.head == review_state(repo).get("baseline")),
            "unexpected bootstrap base",
        )
        if not bootstrap:
            # Nachos reserves the branch before staging the actual candidate.
            verify_initial_graph(repo, g)
        for name, data in previous.items():
            require(
                name == BUSINESS
                or g.get("migration", {})
                .get("source", {})
                .get(name.removeprefix("plan/"))
                == data.decode(),
                f"{name}: unreviewed legacy input",
            )
    with workspace(g["project"]["slug"], files, args.timeout) as br:
        inv = br.inventory()
        rows = execution_snapshot(g, inv)
        if old:
            require(not plan_beads_changes(old, prior, inv), "published bindings drift")
            publisher = prior.get("reader_release", old["schema_version"])
            require(publisher == old["schema_version"], "reader release drift")
            if publisher == legacy.release() and ready_waves_valid(old):
                status = reconcile(br, old, prior, write=False)
            else:
                # An older receipt may omit a decision. Rebuild holds only on republication.
                require(
                    planning or reading,
                    "revalidate and publish with this reader before execution",
                )
                status = {"ready": [], "holds": holds_for(old, rows)}
            if accepted:
                require(old == g, "unreviewed inputs")
                repo.verify_remote()
                if recovering:
                    # The verified merge is a base for a correction, never an execution grant.
                    if not args.dry_run:
                        save_review(
                            repo,
                            {
                                "coordinator": accepted["coordinator"],
                                "recovery_base": base,
                            },
                        )
                    return {
                        "head": base,
                        "recovery_base": base,
                        "changes": [["recover", base]],
                        "ready": [],
                        "agent_ready": False,
                    }
                if not args.dry_run:
                    save_review(repo, accepted)
                return {
                    "head": base,
                    "changes": [["accept", base]],
                    **inventory(g, rows, status, preview=args.dry_run),
                }
            if reading:
                closure = {
                    e: epic_closable(g, rows, e, repo) for e in sorted(counted_epics(g))
                }
                summary = inventory(g, rows, status)
                if any(closure.values()):
                    summary["complete"] = False
                repo.verify_remote()
                return {"head": base, "closure": closure, **summary}
            if request and (answer := replay(ledger(rows), request)):
                repo.verify_remote()
                if answer.get("bead"):
                    answer = {
                        **answer,
                        "pr_body": links(
                            g, request["target"], answer["bead"], answer["head"]
                        ),
                    }
                response = {"head": base, "result": answer}
                if answer.get("kind") == "claim":
                    response["assignment"] = assignment_status(rows, request, answer)
                return response
        require(repo.head == args.expected_head, "stale request")
        if planning:
            g["schema_version"] = legacy.release()
            check_reports(g, old, rows)
            history = ledger(rows)
            if old:
                evolution(old, g, history, base)
                for k in sorted(old["tasks"].keys() & g["tasks"].keys()):
                    row = rows[k]
                    if row.get("assignee") and row["status"] != "closed":
                        require(
                            mandate_decisions(old, {k}) == mandate_decisions(g, {k}),
                            f"{k}: decision changes scope claimed by {row['assignee']}, release first",
                        )
            for o in g["occurrences"]:
                if o["state"] == "done":
                    require(
                        rows.get(o["id"], {}).get("status") == "closed"
                        # T9 reopens delivery without changing the accepted snapshot.
                        or (
                            old is not None
                            and o in old["occurrences"]
                            and g["tasks"][o["id"]].get("fixes")
                            and any(
                                w["active"] and w["id"] == o["wave"] for w in g["waves"]
                            )
                            and fix_state(history, o["id"]) == "reopened"
                        )
                        # Q4 keeps a rejected QA gate open until its successor passes.
                        or (
                            g["tasks"][o["id"]]["kind"] == "qa"
                            and rows.get(o["id"], {}).get("status") == "deferred"
                            and last(history, o["id"], "seed", "verdict", "waive").get(
                                "verdict"
                            )
                            == "rejected"
                        )
                        or (
                            not old
                            and o["id"] in g.get("migration", {}).get("issues", {})
                        ),
                        f"{o['id']}: unverified historical delivery",
                    )
                if o["state"] == "carried" and old and o not in old["occurrences"]:
                    require(
                        o["revision"] == base and not rows[o["id"]].get("assignee"),
                        f"{o['id']}: carry must snapshot the unclaimed accepted revision",
                    )
            for w in g["waves"]:
                if w["status"] == "ready":
                    validate_project(g, preparing=w["id"])
            require(
                ready_waves_valid(g),
                "stale validation, prepare or revalidate each ready wave",
            )
        m = apply_beads_changes(br, g, prior, inv)
        if not old:
            seed(br, g, args.issue_export)
        answer = {}
        if planning:
            planned = execution_snapshot(g, br.inventory())
            drop_work(br, g, planned)
            close_discoveries(br, g, planned)
            if old:
                reconcile_triage(br, g, old, planned)
        if mode == "record-event":
            answer = record_event(br, g, m, request, auth, repo)
        if mode == "claim-project":
            if not args.session_log:
                raise legacy.UsageError(
                    "give --session-log from the protected run registry"
                )
            answer = claim(br, g, m, request, base, auth)
            if answer.get("bead"):
                answer = {
                    **answer,
                    "pr_body": links(g, request["target"], answer["bead"], base),
                }
        closure = reconcile_epics(br, g, repo)
        reconcile_waves(br, g)
        status = reconcile(br, g, m)
        outputs = br.flush()
        published = br.inventory()
        rows = execution_snapshot(g, published)
        with workspace(g["project"]["slug"], outputs, args.timeout) as fresh:
            copy = fresh.inventory()
            require(not plan_beads_changes(g, m, copy), "fresh import drift")
            require(
                portable(published) == portable(copy), "fresh import lost Bead data"
            )
            restored = execution_snapshot(g, copy)
            require(
                ledger(rows) == ledger(restored)
                and snapshot(g, rows, "") == snapshot(g, restored, ""),
                "execution import drift",
            )
            require(
                status == reconcile(fresh, g, m, write=False),
                "frontier changed on import",
            )
        views = render_project(g, snapshot(g, rows, sha(outputs[EXPORT])))
        m.update(
            reader_release=legacy.release(),
            previous=repo.head,
            source_head=repo.default
            if source != previous.get(BUSINESS) or not prior
            else prior["source_head"],
            source_sha256=sha(source),
            graph_sha256=sha(encode(g)),
            receipts={w["id"]: w.get("validation_sha256") for w in g["waves"]},
            generated={k: sha(v) for k, v in views.items()},
            export={k: sha(v) for k, v in outputs.items()},
        )
        result = {
            "head": repo.head,
            "result": answer,
            "closure": closure,
            **inventory(
                g, rows, status, preview=args.dry_run or mode == "stage-project"
            ),
        }
        publish = {
            **views,
            **outputs,
            BUSINESS: source,
            GRAPH: encode(g),
            MANIFEST: encode(m),
        }
        if (
            prior
            and all(v == previous.get(k) for k, v in publish.items() if k != MANIFEST)
            and not (
                mode == "stage-project" and review_state(repo).get("recovery_base")
            )
        ):
            repo.verify_remote()
            return result
        result["changes"] = [
            ["stage" if mode == "stage-project" else "publish", repo.ref]
        ]
        result["operations"] = plan_beads_changes(g, prior, inv)
        if args.dry_run:
            result["pending_checks"] = ["remote fast-forward and exact readback"]
            return result

        with repo.candidate(base) as candidate:
            commit = repo.commit(candidate, base, publish, previous)
            if mode == "stage-project":
                ref = "refs/heads/plan-review/" + commit
                state = {
                    **review_state(repo),
                    "base": base,
                    "pending": commit,
                    "candidate_graph": sha(encode(g)),
                    "tree": repo.text("rev-parse", commit + "^{tree}"),
                    "coordinator": registry(root, repo.pointer["project"])[
                        "coordinator"
                    ],
                }
                repo.push(commit, ref, create=True)
                save_review(repo, state)
                return {
                    "candidate": commit,
                    "base": base,
                    "target": repo.ref,
                    "changes": [["stage", ref]],
                    "agent_ready": False,
                }
            repo.push(commit, repo.ref, create=bootstrap)
            result["head"] = commit
        return result
