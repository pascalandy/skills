#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Generate docs/INDEX.md from docs/ grouped by page type."""

from __future__ import annotations

import argparse
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _cli import Parser, ScriptError, exit_codes, run_script
from _common import FRONTMATTER, frontmatter_value

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
INDEX = DOCS / "INDEX.md"

EPILOG = """\
A run answers {"ok":true,"changes":[...]}, one [action, path] when docs/INDEX.md
changes, and {"ok":true} when it is current. A dry run answers the same without
writing; --check exits 1 when docs/INDEX.md differs.

Every Markdown file under docs/ (excluding docs/INDEX.md, docs/AGENTS.md, and
archived sources/ trees) must belong to a recognized section.

examples:
  just docs-index
  just docs-index --dry-run
  just docs-index --check"""

EXIT_CODES = exit_codes(
    {
        0: "docs/INDEX.md matches docs/, or now does",
        1: "an unclassified doc was found, or --check found docs/INDEX.md stale",
    }
)

SECTIONS = (
    ("tutorials", "Tutorials"),
    ("how-to", "How-to guides"),
    ("cookbooks", "Operational cookbooks"),
    ("reference", "Reference"),
    ("explanation", "Explanation"),
    ("archives", "Historical archives"),
    ("moved", "Moved pages"),
)

# Directories under docs/ that map directly to a section
DIR_SECTION = {
    "guide-fr-ca": "tutorials",
    "guide": "tutorials",
    "how-to": "how-to",
    "cookbooks": "cookbooks",
    "reference": "reference",
    "skill-navigation": "reference",
    "ontology": "reference",
    "marketing": "reference",
    "explanation": "explanation",
    "ideas": "archives",
}

# Pages left at a published URL to give the new one. Any other page in
# docs/references/ is unclassified
MOVED = {"references/remote-skills.md", "references/remote-skills-general.md"}

SKIP_DIRS = {"assets", "sources"}
HEADING = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
YAML_FIELD = re.compile(r'^(title|goal):\s*"?([^"\n]+)"?\s*$', re.MULTILINE)
JSON_TITLE = re.compile(r'"title":\s*"([^"]+)"')
JSON_DESC = re.compile(r'"description":\s*"([^"]+)"')
SENTENCE = re.compile(r"(?<=[.!?])\s+")
MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")

log = logging.getLogger("docs-index")


@dataclass(frozen=True)
class Entry:
    section: str
    relative: str
    title: str
    summary: str


def strip_frontmatter(text: str) -> str:
    match = FRONTMATTER.match(text)
    return text[match.end() :] if match else text


def first_paragraph(body: str) -> str:
    """First non-heading, non-comment, non-table paragraph, collapsed to one sentence."""
    lines: list[str] = []
    in_fence = False
    for raw in body.splitlines():
        line = raw.strip()
        if line.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not line:
            if lines:
                break
            continue
        if line.startswith(("#", "<!--", "|", ">", "![", "- ", "* ")):
            if lines:
                break
            continue
        lines.append(line)
    paragraph = MD_LINK.sub(r"\1", " ".join(lines))
    if not paragraph:
        return ""
    return SENTENCE.split(paragraph, maxsplit=1)[0]


def describe_markdown(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    body = strip_frontmatter(text)
    heading = HEADING.search(body)
    title = heading.group(1).strip() if heading else path.stem
    description = frontmatter_value(text, "description") or first_paragraph(body)
    return title.replace("|", r"\|"), description.replace("|", r"\|")


def describe_cookbook(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        title_m = JSON_TITLE.search(text)
        desc_m = JSON_DESC.search(text)
        title = title_m.group(1) if title_m else path.name
        desc = desc_m.group(1) if desc_m else "JSON Schema"
        return title.replace("|", r"\|"), desc.replace("|", r"\|")
    fields = dict(YAML_FIELD.findall(text))
    title = fields.get("title", path.stem)
    summary = fields.get("goal", "")
    return title.replace("|", r"\|"), summary.replace("|", r"\|")


def should_index(path: Path, docs_root: Path) -> bool:
    rel = path.relative_to(docs_root)
    if rel == Path("INDEX.md") or path.name == "AGENTS.md":
        return False
    if any(part in SKIP_DIRS for part in rel.parts):
        return False
    if rel.parts[0] == "cookbooks":
        return path.suffix in (".yml", ".yaml") or path.name.endswith(".schema.json")
    if path.suffix != ".md":
        return False
    # In a folder with a README.md, the README is the folder's index entry
    return path.name == "README.md" or not (path.parent / "README.md").is_file()


def collect(docs_root: Path) -> list[Entry]:
    if not docs_root.is_dir():
        raise ScriptError(f"{docs_root} does not exist; create docs/ first")
    entries: list[Entry] = []
    unclassified: list[str] = []
    for path in sorted(docs_root.rglob("*")):
        if not path.is_file() or not should_index(path, docs_root):
            continue
        rel = path.relative_to(docs_root)
        top = rel.parts[0] if len(rel.parts) > 1 else ""
        section = "moved" if rel.as_posix() in MOVED else DIR_SECTION.get(top)
        if section is None:
            unclassified.append(f"docs/{rel.as_posix()}")
            continue
        log.info("index docs/%s", rel.as_posix())
        if section == "cookbooks":
            title, summary = describe_cookbook(path)
        else:
            title, summary = describe_markdown(path)
        entries.append(Entry(section, rel.as_posix(), title, summary))
    if unclassified:
        allowed = ", ".join(sorted(DIR_SECTION))
        raise ScriptError(
            f"unclassified docs: {', '.join(unclassified)}; "
            f"place each under one of docs/{{{allowed}}}/ and rerun: just docs-index"
        )
    return entries


def render(docs_root: Path) -> str:
    entries = collect(docs_root)
    by_section: dict[str, list[Entry]] = {key: [] for key, _ in SECTIONS}
    for entry in entries:
        by_section[entry.section].append(entry)

    lines = [
        "# Documentation index",
        "",
        "<!-- Generated from docs/ by `just docs-index`; do not edit -->",
        "",
        (
            "Entry point for repository documentation, organized by page type. "
            "See [`AGENTS.md`](../AGENTS.md) for session rules and [`README.md`](../README.md) for the public overview."
        ),
        "",
    ]
    for key, heading in SECTIONS:
        rows = by_section[key]
        if not rows:
            continue
        lines.extend(
            [
                f"## {heading}",
                "",
                "| Document | Summary |",
                "|---|---|",
            ]
        )
        for entry in sorted(rows, key=lambda item: item.relative):
            lines.append(f"| [{entry.title}]({entry.relative}) | {entry.summary} |")
        lines.append("")
    return "\n".join(lines)


def work(args: argparse.Namespace) -> dict[str, Any]:
    target = DOCS / "INDEX.md"
    expected = render(DOCS)
    current = target.read_text(encoding="utf-8") if target.is_file() else None
    changes = (
        []
        if current == expected
        else [["add" if current is None else "update", "docs/INDEX.md"]]
    )
    if args.check and changes:
        raise ScriptError(
            "docs/INDEX.md differs from docs/; run: just docs-index",
            report={"changes": changes},
        )
    if changes and not args.dry_run:
        target.write_text(expected, encoding="utf-8")
    return {"changes": changes} if changes else {}


def main(argv: list[str] | None = None) -> int:
    parser = Parser(
        prog="just docs-index",
        description="Generate docs/INDEX.md from docs/ grouped by page type",
        epilog=EPILOG,
        exit_codes=EXIT_CODES,
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="report pending changes without writing docs/INDEX.md",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if docs/INDEX.md differs from docs/, listing changes",
    )
    return run_script(parser, work, argv)


if __name__ == "__main__":
    raise SystemExit(main())
