#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "jsonschema==4.23.0",
#   "pyyaml==6.0.2",
# ]
# ///
"""Verify documentation links, anchors, reachability, native Markdown, just recipes, and YAML cookbooks."""

from __future__ import annotations

import argparse
import json
import logging
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from _cli import Parser, ScriptError, exit_codes, run_script
from _common import FRONTMATTER, run_git

ROOT = Path(__file__).resolve().parent.parent

EPILOG = """\
Checks repository documentation against page type and Docs-as-Code invariants:
  1. Relative Markdown links and #heading anchors across README.md, AGENTS.md,
     CHANGELOG.md, and docs/ (excluding archived sources/ trees).
  2. No Obsidian wikilinks ([[...]]) or legacy Wiki Map frontmatter keys.
  3. Every doc under docs/ (excluding docs/AGENTS.md and sources/) and every
     cookbook file under docs/cookbooks/ is reachable via real Markdown links
     from README.md, AGENTS.md, or docs/INDEX.md.
  4. No deleted skill names appear in README.md, guides, or .agents/.
  5. Every backticked or shell `just <recipe>` command in manual repo docs
     names an existing justfile recipe or alias.
  6. docs/cookbooks/cookbook.schema.json passes Draft 2020-12 metaschema
     validation, every YAML cookbook parses without duplicate keys and passes
     the schema, all IDs are unique, all state/prerequisite/step references
     resolve, step dependencies are acyclic, and evidence logs stay outside docs/.

examples:
  just check-docs
  just check-docs --verbose"""

EXIT_CODES = exit_codes(
    {0: "every documentation check passed", 1: "a documentation invariant failed"}
)

FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
CODE_SPAN = re.compile(r"`([^`\n]+)`")
INLINE_LINK = re.compile(r"\]\(<?([^)\s>]*)")
REFERENCE_LINK = re.compile(r"^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)")
NOT_RELATIVE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|[/~])", re.IGNORECASE)
WIKILINK = re.compile(r"\[\[[^\]\n]+\]\]")
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*$")
ROUTE_WORD = re.compile(r"\b(?:routes?|playbooks?)\b", re.IGNORECASE)
JUST_RECIPE_HEADER = re.compile(r"^([a-z][a-z0-9-]*)\b[^:=\n]*:(?!=)", re.MULTILINE)
JUST_ALIAS = re.compile(r"^alias\s+([a-z][a-z0-9-]*)\s*:=", re.MULTILINE)
JUST_CMD = re.compile(r"(?:^|[\s$`\"'(;&|])just\s+([a-z][a-z0-9-]*)")

SKILL_GUIDES = ("README.md", "docs/guide", "docs/guide-fr-ca", ".agents")
ENTRY_POINTS = ("README.md", "AGENTS.md", "docs/INDEX.md")
LEGACY_FRONTMATTER_RE = re.compile(
    r"(?m)^(?:schema_version:|-\s*(?:area/ea|kind/wiki|kind/doc|kind/guide)\b)"
)
GENERATED_DOC_PREFIXES = (
    "docs/references/remote-skills",
    "docs/references/skill-count.md",
    "docs/skill-navigation/",
    "docs/ontology/",
    "docs/marketing/",
    "docs/ideas/",
)
# Local-only recipes optionally imported from ~/.config/skills/local.just
LOCAL_JUST_RECIPES = frozenset({"merge"})

log = logging.getLogger("check-docs")


def iter_lines(path: Path) -> Iterator[tuple[int, str, bool]]:
    """Yield (line_number, line, in_fenced_code_block); fence delimiters are skipped."""
    fence = ""
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = FENCE.match(line)
        if match and not fence:
            fence = match.group(1)
            continue
        if (
            match
            and match.group(1)[0] == fence[0]
            and len(match.group(1)) >= len(fence)
            and not match.group(2).strip()
        ):
            fence = ""
            continue
        yield number, line, bool(fence)


def markdown_files(root: Path, *places: str) -> list[Path]:
    found: list[Path] = []
    for place in places:
        path = root / place
        if path.is_file():
            found.append(path)
        elif path.is_dir():
            found.extend(sorted(path.rglob("*.md")))
    return found


def repo_doc_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for top in ("README.md", "AGENTS.md", "CHANGELOG.md"):
        path = root / top
        if path.is_file():
            files.append(path)
    docs = root / "docs"
    if docs.is_dir():
        for path in sorted(docs.rglob("*.md")):
            if "sources" not in path.relative_to(docs).parts:
                files.append(path)
    return files


def gfm_slugs(path: Path) -> set[str]:
    """Compute GitHub Flavored Markdown heading anchors for `path`."""
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    for _, line, fenced in iter_lines(path):
        if fenced:
            continue
        match = HEADING.match(line)
        if not match:
            continue
        raw = re.sub(r"`([^`]*)`", r"\1", match.group(1))
        raw = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw)
        base = re.sub(r" ", "-", re.sub(r"[^\w -]", "", raw.lower().strip()))
        seen = counts.get(base, 0)
        counts[base] = seen + 1
        slugs.add(base if seen == 0 else f"{base}-{seen}")
    return slugs


def relative_links(root: Path) -> Iterator[tuple[Path, int, str]]:
    """Yield (file, line_number, target) for every relative Markdown link outside code."""
    for path in repo_doc_files(root):
        for number, line, fenced in iter_lines(path):
            if fenced:
                continue
            targets = INLINE_LINK.findall(CODE_SPAN.sub("", line))
            targets += REFERENCE_LINK.findall(line)
            for target in targets:
                if target and not NOT_RELATIVE.match(target):
                    yield path, number, target


def check_links_and_anchors(root: Path) -> list[str]:
    errors: list[str] = []
    slug_cache: dict[Path, set[str]] = {}
    repo_root = root.resolve()
    for path, number, target in relative_links(root):
        file_part, has_hash, fragment = target.partition("#")
        dest = (
            (path.parent / unquote(file_part)).resolve()
            if file_part
            else path.resolve()
        )
        rel = path.relative_to(root).as_posix()
        if not dest.exists():
            errors.append(
                f"{rel}:{number}: links to {target}, which does not exist; fix or remove the link"
            )
            continue
        if has_hash and dest.is_file() and dest.suffix == ".md":
            if dest not in slug_cache:
                slug_cache[dest] = gfm_slugs(dest)
            anchor = unquote(fragment)
            if anchor not in slug_cache[dest]:
                shown = (
                    dest.relative_to(repo_root).as_posix()
                    if dest.is_relative_to(repo_root)
                    else str(dest)
                )
                errors.append(
                    f"{rel}:{number}: links to missing heading #{anchor} in {shown}; update the anchor"
                )
    return errors


def check_native_markdown(root: Path) -> list[str]:
    errors: list[str] = []
    for path in repo_doc_files(root):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        header = FRONTMATTER.match(text)
        if header and LEGACY_FRONTMATTER_RE.search(header.group(1)):
            errors.append(
                f"{rel}: carries legacy Wiki Map frontmatter; remove non-native metadata keys"
            )
        for number, line, fenced in iter_lines(path):
            if fenced:
                continue
            cleaned = CODE_SPAN.sub("", line)
            for match in WIKILINK.finditer(cleaned):
                errors.append(
                    f"{rel}:{number}: uses wikilink {match.group(0)}; replace with a relative Markdown link"
                )
    return errors


def check_reachability(root: Path) -> list[str]:
    docs = root / "docs"
    if not docs.is_dir():
        return []
    repo_root = root.resolve()
    targets: set[str] = set()
    for path in docs.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(docs)
        if "sources" in rel.parts or "assets" in rel.parts or path.name == "AGENTS.md":
            continue
        if path.suffix == ".md" or (
            rel.parts[0] == "cookbooks"
            and (path.suffix in (".yml", ".yaml") or path.name.endswith(".schema.json"))
        ):
            targets.add(f"docs/{rel.as_posix()}")

    visited: set[str] = set()
    queue = [entry for entry in ENTRY_POINTS if (root / entry).is_file()]
    while queue:
        current = queue.pop()
        if current in visited:
            continue
        visited.add(current)
        path = root / current
        if path.suffix != ".md":
            continue
        for _, line, fenced in iter_lines(path):
            if fenced:
                continue
            links = INLINE_LINK.findall(CODE_SPAN.sub("", line))
            links += REFERENCE_LINK.findall(line)
            for target in links:
                if not target or NOT_RELATIVE.match(target) or target.startswith("#"):
                    continue
                file_part = unquote(target.split("#", 1)[0])
                if not file_part:
                    continue
                dest = (path.parent / file_part).resolve()
                if dest.is_file() and dest.is_relative_to(repo_root):
                    rel = dest.relative_to(repo_root).as_posix()
                    if rel not in visited:
                        queue.append(rel)

    return [
        f"{orphan}: unreachable from {', '.join(ENTRY_POINTS)}; link it or run just docs-index"
        for orphan in sorted(targets - visited)
    ]


def deleted_skills(root: Path) -> set[str]:
    if not (root / ".git").exists():
        return set()
    shallow = run_git("rev-parse", "--is-shallow-repository", cwd=root)
    if shallow.returncode:
        raise ScriptError(
            f"git rev-parse failed: {shallow.stderr.strip()}; check the git repository"
        )
    if shallow.stdout.strip() != "false":
        raise ScriptError(
            "a shallow clone hides deleted skills; run: git fetch --unshallow"
        )
    history = run_git(
        "log",
        "--no-renames",
        "--name-only",
        "--format=",
        "--",
        "skills/*/SKILL.md",
        cwd=root,
    )
    if history.returncode:
        raise ScriptError(
            f"git log failed: {history.stderr.strip()}; check the git history"
        )
    held = {
        Path(line).parts[1]
        for line in history.stdout.splitlines()
        if line.count("/") == 2
    }
    return {
        name for name in held if not (root / "skills" / name / "SKILL.md").is_file()
    }


def check_deleted_skills(root: Path) -> list[str]:
    deleted = deleted_skills(root)
    if not deleted:
        return []
    routes = {
        playbooks.parent.name: {
            entry.name.removesuffix(".md")
            for entry in playbooks.iterdir()
            if not entry.name.startswith(".")
        }
        for playbooks in (root / "skills").glob("*/playbooks")
    }
    errors: list[str] = []
    for path in markdown_files(root, *SKILL_GUIDES):
        rel = path.relative_to(root).as_posix()
        for number, line, fenced in iter_lines(path):
            if fenced:
                names = {line.strip()}
            else:
                spans = {span.strip() for span in CODE_SPAN.findall(line)}
                names = set(spans)
                if ROUTE_WORD.search(CODE_SPAN.sub("", line)):
                    names -= {route for span in spans for route in routes.get(span, ())}
            for name in sorted(names & deleted):
                errors.append(
                    f"{rel}:{number}: names `{name}`, a deleted skill; "
                    f"name what replaced it, or its route as `<mode> ; {name}`"
                )
    return errors


def justfile_recipes(root: Path) -> set[str]:
    justfile = root / "justfile"
    if not justfile.is_file():
        return set()
    text = justfile.read_text(encoding="utf-8")
    return set(JUST_RECIPE_HEADER.findall(text)) | set(JUST_ALIAS.findall(text))


def cookbook_files(root: Path) -> list[Path]:
    cookbooks_dir = root / "docs" / "cookbooks"
    if not cookbooks_dir.is_dir():
        return []
    return sorted(
        path
        for path in cookbooks_dir.rglob("*")
        if path.is_file() and path.suffix in (".yml", ".yaml")
    )


def check_just_recipes(root: Path) -> list[str]:
    known = justfile_recipes(root) | LOCAL_JUST_RECIPES
    if not known:
        return []
    errors: list[str] = []
    for path in repo_doc_files(root):
        rel = path.relative_to(root).as_posix()
        if rel.startswith(GENERATED_DOC_PREFIXES):
            continue
        for number, line, fenced in iter_lines(path):
            candidates: list[str] = []
            if fenced:
                candidates.extend(JUST_CMD.findall(line))
            else:
                for span in CODE_SPAN.findall(line):
                    if span.startswith("just "):
                        token = span.split()[1] if len(span.split()) > 1 else ""
                        if re.fullmatch(r"[a-z][a-z0-9-]*", token):
                            candidates.append(token)
            for recipe in candidates:
                if recipe not in known:
                    errors.append(
                        f"{rel}:{number}: references unknown recipe `just {recipe}`; "
                        "update the doc or add the recipe to justfile"
                    )
    for yml_path in cookbook_files(root):
        rel = yml_path.relative_to(root).as_posix()
        for number, line in enumerate(
            yml_path.read_text(encoding="utf-8").splitlines(), 1
        ):
            for recipe in JUST_CMD.findall(line):
                if recipe not in known:
                    errors.append(
                        f"{rel}:{number}: references unknown recipe `just {recipe}`; "
                        "update the cookbook or add the recipe to justfile"
                    )
    return errors


def load_yaml_unique(text: str, label: str) -> Any:
    import yaml

    class UniqueKeyLoader(yaml.SafeLoader):
        pass

    def construct_mapping(
        loader: yaml.SafeLoader, node: yaml.MappingNode
    ) -> dict[Any, Any]:
        mapping: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node)
            if key in mapping:
                raise ValueError(f"{label}: duplicate YAML key {key!r}")
            mapping[key] = loader.construct_object(value_node)
        return mapping

    UniqueKeyLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping
    )
    return yaml.load(text, Loader=UniqueKeyLoader)


def has_cycle(edges: dict[str, list[str]]) -> list[str]:
    visiting: set[str] = set()
    visited: set[str] = set()
    cycles: list[str] = []

    def dfs(node: str) -> None:
        visiting.add(node)
        for nxt in edges.get(node, ()):
            if nxt in visiting:
                cycles.append(f"{node} -> {nxt}")
            elif nxt not in visited and nxt in edges:
                dfs(nxt)
        visiting.remove(node)
        visited.add(node)

    for node in edges:
        if node not in visited:
            dfs(node)
    return cycles


def check_cookbooks(root: Path) -> list[str]:
    cookbooks_dir = root / "docs" / "cookbooks"
    if not cookbooks_dir.is_dir():
        return []
    schema_path = cookbooks_dir / "cookbook.schema.json"
    yml_files = cookbook_files(root)
    if not yml_files and not schema_path.is_file():
        return []
    if not schema_path.is_file():
        return [
            "docs/cookbooks/cookbook.schema.json is missing; add the cookbook JSON Schema"
        ]

    import yaml
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError

    errors: list[str] = []
    try:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
    except (OSError, ValueError, SchemaError) as exc:
        return [f"docs/cookbooks/cookbook.schema.json: invalid schema: {exc}"]

    validator = Draft202012Validator(schema)
    for yml_path in yml_files:
        rel = yml_path.relative_to(root).as_posix()
        try:
            data = load_yaml_unique(yml_path.read_text(encoding="utf-8"), rel)
        except (OSError, ValueError, yaml.YAMLError) as exc:
            errors.append(f"{rel}: YAML parse failed: {exc}")
            continue
        schema_errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
        if schema_errors:
            for err in schema_errors:
                where = ".".join(str(part) for part in err.path) or "<root>"
                errors.append(f"{rel}:{where}: {err.message}")
            continue

        # Semantic checks: unique IDs, valid internal refs, acyclic deps, log outside docs/
        state_ids = _unique_ids(rel, "states", data["states"], errors)
        prereq_ids = _unique_ids(rel, "prerequisites", data["prerequisites"], errors)
        step_ids = _unique_ids(rel, "steps", data["steps"], errors)
        _unique_ids(rel, "recovery", data["recovery"], errors)

        if not any(state["terminal"] for state in data["states"]):
            errors.append(f"{rel}: states must declare at least one terminal state")

        log_loc = data["evidence_log"]["location_template"]
        if log_loc.startswith("docs/") or "/docs/" in log_loc:
            errors.append(
                f"{rel}: evidence_log.location_template must live outside docs/"
            )

        deps: dict[str, list[str]] = {}
        for step in data["steps"]:
            sid = step["id"]
            if step["from_state"] not in state_ids:
                errors.append(
                    f"{rel}: step {sid} references unknown from_state {step['from_state']!r}"
                )
            if step["to_state"] not in state_ids:
                errors.append(
                    f"{rel}: step {sid} references unknown to_state {step['to_state']!r}"
                )
            for pid in step.get("requires_prerequisites", ()):
                if pid not in prereq_ids:
                    errors.append(
                        f"{rel}: step {sid} references unknown prerequisite {pid!r}"
                    )
            step_deps = list(step.get("depends_on", ()))
            deps[sid] = step_deps
            for dep in step_deps:
                if dep not in step_ids:
                    errors.append(f"{rel}: step {sid} depends_on unknown step {dep!r}")
            resume = step.get("resume_step")
            if resume and resume not in step_ids:
                errors.append(
                    f"{rel}: step {sid} resume_step references unknown step {resume!r}"
                )
        for cycle in has_cycle(deps):
            errors.append(f"{rel}: cyclic step dependency ({cycle})")

        for rec in data["recovery"]:
            if rec["resume_at_step"] not in step_ids:
                errors.append(
                    f"{rel}: recovery {rec['id']} resume_at_step references unknown step {rec['resume_at_step']!r}"
                )
    return errors


def _unique_ids(
    label: str, section: str, records: list[dict[str, Any]], errors: list[str]
) -> set[str]:
    seen: set[str] = set()
    for record in records:
        rid = record["id"]
        if rid in seen:
            errors.append(f"{label}: duplicate {section} id {rid!r}")
        seen.add(rid)
    return seen


def run_checks(root: Path) -> list[str]:
    errors: list[str] = []
    for name, fn in (
        ("links-and-anchors", check_links_and_anchors),
        ("native-markdown", check_native_markdown),
        ("reachability", check_reachability),
        ("deleted-skills", check_deleted_skills),
        ("just-recipes", check_just_recipes),
        ("cookbooks", check_cookbooks),
    ):
        found = fn(root)
        log.info("%s: %d issue(s)", name, len(found))
        errors.extend(found)
    return errors


def work(_args: argparse.Namespace) -> dict[str, Any]:
    errors = run_checks(ROOT)
    if errors:
        raise ScriptError(*errors)
    return {}


def main(argv: list[str] | None = None) -> int:
    parser = Parser(
        prog="just check-docs",
        description="Verify links, heading anchors, reachability, native Markdown, just recipes, and YAML cookbooks",
        epilog=EPILOG,
        exit_codes=EXIT_CODES,
    )
    return run_script(parser, work, argv, debug="CHECK_DOCS_DEBUG")


if __name__ == "__main__":
    raise SystemExit(main())
