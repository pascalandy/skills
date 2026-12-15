#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check permanent skill IDs and double-quoted frontmatter strings."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from _cli import Parser, ScriptError, exit_codes, run_script
from _common import FRONTMATTER, frontmatter_value, run_git

ROOT = Path(__file__).resolve().parent.parent
AUTHORING = ROOT / "authoring"

EPILOG = """\
rule:
  Each skill needs one unique id, a double-quoted string from 100000 to 999999.
  Quote frontmatter string values and string list items with double quotes.
  Booleans, null, numbers, and inline mappings stay bare. This is a style
  check, not a full YAML parser.

examples:
  just check-frontmatter
  just check-frontmatter --verbose"""

EXIT_CODES = exit_codes(
    {0: "every SKILL.md follows the rule", 1: "a style error was found"}
)

KEY_VALUE_RE = re.compile(r"^\s*(?P<key>[A-Za-z0-9_-]+):\s*(?P<value>.*)$")
LIST_ITEM_RE = re.compile(r"^\s*-\s+(?P<value>.*)$")
BOOLEAN_OR_NULL = {"true", "false", "null", "~"}
NUMBER_RE = re.compile(r"^[+-]?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$")

log = logging.getLogger("check-frontmatter")


def is_bare_scalar(value: str) -> bool:
    return value.lower() in BOOLEAN_OR_NULL or NUMBER_RE.match(value) is not None


def is_quoted(value: str) -> bool:
    return len(value) >= 2 and value.startswith('"') and value.endswith('"')


def inline_list_items(value: str) -> list[str]:
    """Split an inline list at commas outside double-quoted strings."""
    content = value[1:-1]
    items: list[str] = []
    start = 0
    quoted = False
    escaped = False
    for index, char in enumerate(content):
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif char == "," and not quoted:
            items.append(content[start:index].strip())
            start = index + 1
    items.append(content[start:].strip())
    return items


def value_problem(value: str) -> str | None:
    """Return why a frontmatter value breaks the quoting rule, or None when it follows it."""
    value = value.strip()
    if not value or value.startswith("{"):
        return None
    if value.startswith("[") and value.endswith("]"):
        if any(
            item and not (is_quoted(item) or is_bare_scalar(item))
            for item in inline_list_items(value)
        ):
            return "inline list string items must be double-quoted"
        return None
    if value.startswith((">", "|")):
        return "uses a block scalar; use a double-quoted string instead"
    if value.startswith("'"):
        return "uses single quotes; use double quotes"
    if is_quoted(value) or is_bare_scalar(value):
        return None
    return "string value must be double-quoted"


def check_file(path: Path, owners: dict[str, Path]) -> list[str]:
    """Return one `path:line: problem` message per frontmatter style error."""
    label = path.relative_to(ROOT)
    header = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    if not header:
        return [f"{label}: frontmatter must open and close with a --- line"]

    errors: list[str] = []
    fields = re.findall(r"""^(?:id|"id"|'id')[ \t]*:.*$""", header[1], re.MULTILINE)
    if len(fields) != 1 or not re.fullmatch(r'id: "[1-9][0-9]{5}"', fields[0]):
        errors.append(f'{label}: expected exactly one id: "NNNNNN" (100000–999999)')
    else:
        number = fields[0].split('"')[1]
        owner = owners.setdefault(number, label)
        if owner != label:
            errors.append(f"{label}: id {number} already belongs to {owner}")
    for line_number, line in enumerate(header[1].splitlines(), start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if match := KEY_VALUE_RE.match(line):
            context = match["key"]
        elif match := LIST_ITEM_RE.match(line):
            context = "list item"
        else:
            continue
        if problem := value_problem(match["value"]):
            errors.append(f"{label}:{line_number}: {context} {problem}")
    return errors


def changed_ids(owners: dict[str, Path]) -> list[str]:
    """Compare edited files with the branch base, including uncommitted edits."""
    if not (ROOT / ".git").exists():
        return []
    base = run_git("merge-base", "HEAD", "origin/main", cwd=ROOT)
    ref = base.stdout.strip() if base.returncode == 0 else "HEAD"
    diff = run_git(
        "diff",
        "--diff-filter=M",
        "--name-only",
        "-z",
        ref,
        "--",
        "authoring/**/SKILL.md",
        cwd=ROOT,
    )
    if diff.returncode:
        raise ScriptError(diff.stderr.strip())
    modified = set(diff.stdout.split("\0"))
    errors = []
    for number, path in owners.items():
        if path.as_posix() not in modified:
            continue
        source = run_git("show", f"{ref}:{path.as_posix()}", cwd=ROOT)
        if source.returncode:
            raise ScriptError(source.stderr.strip())
        old = frontmatter_value(source.stdout, "id")
        if old and old != number:
            errors.append(f"{path}: keep the existing id {old}")
    return errors


def check() -> dict[str, Any]:
    """Check every SKILL.md under authoring/."""
    paths = sorted(AUTHORING.glob("**/SKILL.md"))
    if not paths:
        raise ScriptError("no SKILL.md files found under authoring/")
    errors: list[str] = []
    owners: dict[str, Path] = {}
    for path in paths:
        log.info("check %s", path.relative_to(ROOT))
        errors.extend(check_file(path, owners))
    errors.extend(changed_ids(owners))
    if errors:
        raise ScriptError(*errors)
    return {}


def main(argv: list[str] | None = None) -> int:
    parser = Parser(
        prog="just check-frontmatter",
        description="Check SKILL.md identifiers and quoting under authoring/",
        epilog=EPILOG,
        exit_codes=EXIT_CODES,
    )
    return run_script(parser, lambda args: check(), argv)


if __name__ == "__main__":
    raise SystemExit(main())
