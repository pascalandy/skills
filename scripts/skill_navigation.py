#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Join public skill and playbook descriptions with navigation annotations."""

from __future__ import annotations

import argparse
import json
import logging
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from urllib.parse import quote

import tomllib
from _cli import Parser, ScriptError, exit_codes, run_script
from _common import frontmatter_description, frontmatter_value
from remote_skills import description_problems, problems

EXIT_CODES = exit_codes(
    {0: "navigation is current or generated", 1: "invalid input or stale navigation"}
)
ROOT = Path(__file__).resolve().parents[1]
DOCS = Path("docs/skill-navigation")
INPUT = DOCS / "annotations.toml"
DOMAINS = {
    "sdlc": "SDLC orchestration",
    "agents": "Agents and environment",
    "knowledge": "Knowledge and creation",
    "operations": "Business and operations",
    "catalog": "Catalog and audit",
}
FACETS = (
    "framing",
    "planning",
    "architecture",
    "implementation",
    "coordination",
    "verification",
    "review",
    "qa",
    "delivery",
)


@dataclass
class Entry:
    skill: str
    procedure: str
    domains: list[str]
    facets: list[str]
    defines: list[str]
    uses: list[str]
    aliases: list[str]
    source: str
    description: str


def published() -> dict[str, Path]:
    """Match remote_skills.route_bullets, retaining each entry file for links."""
    files: dict[str, Path] = {}
    for path in sorted((ROOT / "skills").glob("*/SKILL.md")):
        name = path.parent.name
        files[name] = path
        books = path.parent / "playbooks"
        if not books.is_dir():
            continue
        for item in sorted(books.iterdir()):
            if item.name.startswith("."):
                continue
            route = item.name.removesuffix(".md")
            key = f"{name}/{route}"
            if key in files:
                raise ScriptError(
                    f"Ambiguous route {key} in {books}. Keep one entry and run just compile-skills"
                )
            files[key] = item / f"{route}.md" if item.is_dir() else item
    if not files:
        raise ScriptError("No compiled skills found. Run just compile-skills")
    return files


def invalid(key: str, reason: str) -> ScriptError:
    return ScriptError(
        f"{INPUT} [{key}] {reason}. Fix the annotation and run just skill-navigation"
    )


def normalized(term: str) -> str:
    return " ".join(term.casefold().split())


def terms(key: str, field: str, values: Any) -> list[str]:
    if not isinstance(values, list) or any(
        not isinstance(value, str)
        or not value
        or value.strip() != value
        or not value.isprintable()
        or not any(c.isalnum() for c in value)
        for value in values
    ):
        raise invalid(key, f"invalid {field}, expected a list of nonblank terms")
    if len({normalized(value) for value in values}) != len(values):
        raise invalid(key, f"duplicate {field}")
    return values


def source_link(key: str, source: Any) -> str:
    if not isinstance(source, str):
        raise invalid(key, "expected a source path")
    filename, marker, anchor = source.partition("#")
    path = ROOT / filename
    if (
        not filename.startswith(("skills/", "authoring/", "docs/"))
        or ".." in Path(filename).parts
        or not path.resolve().is_relative_to(ROOT)
        or not path.is_file()
    ):
        raise invalid(key, f"unknown source {source}")
    if marker:
        headings = re.findall(
            r"^#{1,6}\s+(.+)$", path.read_text(encoding="utf-8"), re.MULTILINE
        )
        if not anchor or anchor not in {
            re.sub(r"[^\w -]", "", h.lower().strip()).replace(" ", "-")
            for h in headings
        }:
            raise invalid(key, f"unknown heading in {source}")
    return source


GLOSSARIES = (
    "docs/ontology",
    "authoring/andy/qa-loop/docs/glossary",
    "authoring/andy/schema-designer/docs/glossary",
    "docs/marketing",
)
REGISTER = Path("docs/ontology/decisions.md")


def semantic_error(source: str, reason: str) -> ScriptError:
    return ScriptError(
        f"{source}: {reason}. Check the source, definition and relation, then run just skill-navigation"
    )


def sections(path: Path):
    """Yield entries with their section's bounded context, never a whole-file match."""
    context = ""
    for block in re.split(r"(?m)(?=^## |^- )", path.read_text(encoding="utf-8")):
        title, _, body = block.partition("\n")
        if title.startswith("## "):
            match = re.search(r"\(([a-z0-9-]+:)\)$", title)
            if not match:
                raise semantic_error(str(path), f"missing context in {title}")
            context = match[1]
        elif title.startswith("- "):
            yield context, title[2:], body


def glossary() -> tuple[set[str], set[frozenset[str]]]:
    names: set[str] = set()
    actors: set[str] = set()
    values: set[str] = set()
    relations: set[frozenset[str]] = set()
    actor_links: set[frozenset[str]] = set()
    for directory in GLOSSARIES:
        folder = ROOT / directory
        local: set[str] = set()
        for file, label in (("01-taxonomy.md", "Def"), ("03-actors.md", "Role")):
            for context, title, body in sections(folder / file):
                term = normalized(context + title.partition(": ")[0])
                if term in names:
                    raise semantic_error(directory, f"duplicate meaning {term}")
                if not context or not re.search(
                    rf"^  - {label}: \S.*\w", body, re.MULTILINE
                ):
                    raise semantic_error(directory, f"missing {label} for {term}")
                names.add(term)
                if label == "Role":
                    actors.add(term)
                    for ref in re.findall(r"\*\*([^*]+)\*\*", body):
                        target = context + normalized(ref)
                        matches = [
                            n for n in local if n.endswith(":" + normalized(ref))
                        ]
                        if target not in local and len(matches) == 1:
                            target = matches[0]
                        if target not in local:
                            raise semantic_error(
                                directory, f"orphan actor relation {term} / {ref}"
                            )
                        actor_links.add(frozenset((term, target)))
                    continue
                local.add(term)
                if term == "core:delivery mode":
                    for name in re.findall(
                        r"^    - (full send|full stop): \S.+", body, re.MULTILINE
                    ):
                        values.add(context + name)

        for context, title, _ in sections(folder / "02-ontology.md"):
            ends: set[str] = set()
            for name in re.findall(r"\*\*([^*]+)\*\*", title):
                label = normalized(name)
                target = context + label
                if target not in local:
                    # Onigiri adopts the wave Epic. Grooming has its own meaning.
                    if target == "kitchen:epic":
                        target = "plan:epic"
                    else:
                        matches = [t for t in local if t.endswith(":" + label)]
                        if len(matches) != 1:
                            raise semantic_error(
                                directory, f"orphan or ambiguous relation {target}"
                            )
                        target = matches[0]
                if target not in local:
                    raise semantic_error(directory, f"unknown endpoint {target}")
                ends.add(target)
            if len(ends) < 2:
                raise semantic_error(
                    directory, f"relation needs distinct terms in {title}"
                )
            relations.add(frozenset(ends))
    linked = set().union(*relations)
    missing = names - linked - actors
    if missing:
        raise semantic_error("02-ontology", f"no relation for {sorted(missing)}")
    return names | values, relations | actor_links


def check_decisions(relations: set[frozenset[str]]) -> None:
    expected: set[str] = set()
    unsupported: set[str] = set()
    gaps = []
    sources: dict[Path, str] = {}
    for number, line in enumerate(
        (ROOT / REGISTER).read_text(encoding="utf-8").splitlines(), 1
    ):
        if not line.startswith("|") or line.startswith(("| Term |", "| --- |")):
            continue
        row = re.fullmatch(r"\| `([^`]+)` \| `([^`]+)` \| ([^|]+) \| (.+) \|", line)
        if not row or not row[3].strip():
            raise semantic_error(f"{REGISTER}:{number}", "invalid decision")
        pair = {normalized(row[1]), normalized(row[2])}
        expected.update(pair)
        previous = len(gaps)
        if len(pair) != 2 or not any(pair <= ends for ends in relations):
            gaps.append(f"{number}: missing relation {row[1]} / {row[2]}")
        paths = set()
        for ref in row[4].split(" · "):
            link = re.fullmatch(r"\[([^]]+)\]\(\.\./\.\./(skills/[^)]+\.md)\)", ref)
            if not link or not normalized(link[1]):
                raise semantic_error(
                    f"{REGISTER}:{number}", "expected a procedure and excerpt"
                )
            source = ROOT / source_link(str(REGISTER), link[2])
            if source not in sources:
                body = re.sub(
                    r"\A---\n.*?\n---\n",
                    "",
                    source.read_text(encoding="utf-8"),
                    count=1,
                    flags=re.DOTALL,
                )
                sources[source] = normalized(body)
            if normalized(link[1]) not in sources[source]:
                gaps.append(f"{number}: missing passage {link[1]} in {link[2]}")
            paths.add(source.resolve())
        if len(paths) < 2:
            gaps.append(f"{number}: cite two distinct sources")
        if len(gaps) > previous:
            unsupported.update(pair)
    score = f"{len(expected - unsupported)}/{len(expected)} registered senses"
    if not expected or gaps:
        raise semantic_error(
            str(REGISTER),
            score + " — " + (", ".join(gaps) or "empty decision register"),
        )
    logging.getLogger(__name__).info("Verified %s", score)


def check_meanings(entries: dict[str, Entry]) -> None:
    try:
        names, relations = glossary()
        owners: dict[str, str] = {}
        for key, entry in entries.items():
            for concept in entry.defines:
                label = normalized(concept)
                matches = [n for n in names if n == label or n.endswith(":" + label)]
                if len(matches) != 1:
                    raise semantic_error(
                        key, f"missing or ambiguous glossary definition for {concept}"
                    )
                previous = owners.setdefault(matches[0], key)
                if previous != key:
                    raise semantic_error(
                        key, f"{concept} already defined by {previous}"
                    )
        check_decisions(relations)
    except (OSError, UnicodeError) as error:
        raise semantic_error("glossary", str(error)) from error


def catalog() -> list[Entry]:
    try:
        data = tomllib.loads((ROOT / INPUT).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise invalid("entries", str(error)) from error
    annotations = data.get("entries")
    if set(data) != {"entries"} or not isinstance(annotations, dict):
        raise invalid("entries", "expected an [entries] table")
    files = published()
    unknown = sorted(annotations.keys() - files.keys())
    missing = sorted(key for key in files if "/" not in key and key not in annotations)
    if unknown or missing:
        raise invalid(
            "entries", f"unknown assignments {unknown}, missing skills {missing}"
        )

    entries: dict[str, Entry] = {}
    for key, path in files.items():
        name, _, route = key.partition("/")
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise ScriptError(
                f"Cannot read {path}. Run just compile-skills. {error}"
            ) from error
        description = frontmatter_description(text)
        errors = (
            description_problems(description)
            if route
            else problems(
                name,
                description,
                frontmatter_value(text, "role"),
                (path.parent / "playbooks").is_dir(),
            )
        )
        if errors:
            raise ScriptError(
                f"{path} {', '.join(errors)}. Fix authoring/ and run just compile-skills"
            )
        row = annotations.get(key, {})
        if not isinstance(row, dict) or row.keys() - {
            "domains",
            "facets",
            "defines",
            "uses",
            "aliases",
            "source",
        }:
            raise invalid(key, "expected an assignment with known fields")
        parent = entries.get(name)
        domains = terms(
            key, "domains", row.get("domains", parent.domains if parent else [])
        )
        if not domains or set(domains) - DOMAINS.keys():
            raise invalid(key, f"missing or unknown domains {domains}")
        inherited = parent.facets if parent and "sdlc" in domains else []
        facets = terms(key, "facets", row.get("facets", inherited))
        if facets and ("sdlc" not in domains or set(facets) - set(FACETS)):
            raise invalid(key, f"invalid SDLC facets {facets}")
        aliases = terms(key, "aliases", row.get("aliases", []))
        if not route and name.endswith("-mode"):
            spoken = name.replace("-", " ")
            if spoken not in {alias.casefold() for alias in aliases}:
                aliases = [spoken, *aliases]
        entries[key] = Entry(
            f"skills:{name}",
            route,
            domains,
            facets,
            terms(key, "defines", row.get("defines", [])),
            terms(key, "uses", row.get("uses", [])),
            aliases,
            source_link(key, row.get("source", path.relative_to(ROOT).as_posix())),
            description,
        )
    owners: dict[str, str] = {}
    for key, entry in entries.items():
        for concept in entry.defines:
            owner = owners.setdefault(normalized(concept), key)
            if owner != key:
                raise invalid(
                    key,
                    f"{concept} already defined by {owner}. Qualify distinct meanings",
                )
    for key, entry in entries.items():
        for concept in entry.uses:
            if normalized(concept) not in owners:
                raise invalid(key, f"no definition for {concept}")
    check_meanings(entries)
    return list(entries.values())


def table(rows: list[Entry]) -> list[str]:
    lines = [
        "| Skill or route | Aliases | Defines | Uses |",
        "| --- | --- | --- | --- |",
    ]
    routes: dict[str, list[str]] = {}
    for row in rows:
        name = row.skill.removeprefix("skills:")
        target = "../../" + quote(row.source, safe="/#")
        if row.procedure and not (row.aliases or row.defines or row.uses):
            routes.setdefault(name, []).append(f"[`{row.procedure}`]({target})")
            continue
        label = f"{name}/{row.procedure}" if row.procedure else name
        link = f"[`{label}`]({target})"
        cells = [
            ", ".join(values).replace("|", r"\|") or "—"
            for values in (row.aliases, row.defines, row.uses)
        ]
        lines.append("| " + " | ".join([link, *cells]) + " |")
    lines = [*lines, ""] if len(lines) > 2 else []
    for name, links in routes.items():
        lines.extend([f"**Routes in `{name}`**", "", " · ".join(links), ""])
    return lines


def readme(entries: list[Entry]) -> str:
    lines = [
        "# Find a skill by intent",
        "",
        "<!-- Generated by just skill-navigation. Edit annotations.toml to change assignments. -->",
        "",
        (
            "Choose a domain or search for an alias. Follow a skill to its source. "
            "For `mode/route`, name the mode and the route, as in `andy-mode ; docs`. "
            "Search aliases help you find a method. The linked instructions decide when to run it."
        ),
        "",
        (
            "A skill can appear under several intents. **Defines** points to the owner of a term. "
            "**Uses** shows where the term comes up. Definitions stay in the linked sources."
        ),
        "",
        (
            "[Ready, QA, brief or orchestration?](decisions.md) · "
            "[Decisions and sources](../ontology/decisions.md) · [Full descriptions](catalog.json) · [Edit assignments](annotations.toml)"
        ),
        "",
    ]
    for domain, title in DOMAINS.items():
        if any(domain in row.domains for row in entries):
            lines.append(f"- [{title}](#{title.lower().replace(' ', '-')})")
    for domain, title in DOMAINS.items():
        rows = [row for row in entries if domain in row.domains]
        if not rows:
            continue
        if lines[-1]:
            lines.append("")
        lines.extend([f"## {title}", ""])
        if domain != "sdlc":
            lines.extend(table(rows))
            continue
        groups = {facet: [r for r in rows if facet in r.facets] for facet in FACETS}
        groups["general"] = [r for r in rows if not r.facets]
        headings = {f: "QA" if f == "qa" else f.title() for f in groups if groups[f]}
        lines.append(" · ".join(f"[{label}](#{f})" for f, label in headings.items()))
        lines.append("")
        for facet, heading in headings.items():
            lines.extend([f"### {heading}", "", *table(groups[facet])])
    return "\n".join(lines)


def work(args: argparse.Namespace) -> dict[str, Any]:
    entries = catalog()
    logging.getLogger(__name__).info("Indexed %d skills and routes", len(entries))
    payload = {"schema": 1, "entries": [asdict(row) for row in entries]}
    outputs = {
        DOCS / "README.md": readme(entries),
        DOCS / "catalog.json": json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
    }
    changes = []
    for relative, content in outputs.items():
        path = ROOT / relative
        if path.is_file() and path.read_bytes() == content.encode():
            continue
        changes.append(["update" if path.exists() else "add", relative.as_posix()])
    if args.check and changes:
        raise ScriptError(
            "Stale navigation. Run just skill-navigation", report={"changes": changes}
        )
    if changes and not args.dry_run:
        # Finish writing both files before replacing either published copy.
        with TemporaryDirectory(dir=ROOT / DOCS) as temporary:
            for _, filename in changes:
                (Path(temporary) / Path(filename).name).write_bytes(
                    outputs[Path(filename)].encode()
                )
            for _, filename in changes:
                (Path(temporary) / Path(filename).name).replace(ROOT / filename)
    return {"changes": changes} if changes else {}


def main(argv: list[str] | None = None) -> int:
    parser = Parser(
        prog="just skill-navigation",
        description="Build docs/skill-navigation/README.md and catalog.json from skills/ and annotations.toml.",
        epilog="examples:\n  just skill-navigation\n  just skill-navigation --dry-run\n  just skill-navigation --check",
        exit_codes=EXIT_CODES,
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="list pending changes without writing",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="report stale outputs and exit 1 without writing",
    )
    return run_script(parser, work, argv, debug="SKILL_NAVIGATION_DEBUG")


if __name__ == "__main__":
    raise SystemExit(main())
