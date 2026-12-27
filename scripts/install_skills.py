#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Install skills, commands, and private instruction masters into local agent directories.

The installer owns every name this repository ever published under skills/,
commands/, or the former authoring/commands/, as recorded in git history. It
removes an owned name once no source provides it and never touches entries it
did not publish.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterable
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

import compile_skills
import tomllib
from _cli import Parser, ScriptError, duration, exit_codes, run_script
from _common import (
    FRONTMATTER,
    exclusive,
    frontmatter_description,
    frontmatter_value,
    run,
    swap,
)
from sync_private import PACKAGES, PRIVATE

ROOT = Path(__file__).resolve().parent.parent
PROFILES = {
    "mac": (
        ".pi/agent/skills",
        ".agents/skills",
        ".claude/skills",
        ".config/opencode/skills",
        ".config/agents/skills",
        ".gemini/config/skills",
    ),
    "linux": (
        ".pi/agent/skills",
        ".codex/skills",
        ".claude/skills",
        ".config/opencode/skills",
        ".gemini/config/skills",
    ),
}
EXCLUSIONS = {"mac": frozenset(), "linux": frozenset({"apple-mail"})}
HOST_PROFILE = "mac" if sys.platform == "darwin" else "linux"
COMMAND_TARGETS = (".claude/commands", ".pi/agent/prompts", ".config/opencode/commands")
# Codex dropped custom prompts and Antigravity has none, so each gets every
# command as a skill. T3 links its Antigravity config to ~/.gemini/config/skills
CODEX_SKILLS = ".codex/skills"
GEMINI_SKILLS = ".gemini/config/skills"
COMMAND_SKILL_TARGETS = (CODEX_SKILLS, GEMINI_SKILLS)
# Codex and Amp stopped reading these; each run removes the commands put there
RETIRED_COMMAND_TARGETS = (".codex/prompts", ".config/agents/commands")
INSTRUCTION_MASTERS = Path("authoring/integrations/fleet/references")
HARNESS_INSTRUCTIONS = (
    ".claude/CLAUDE.md",
    ".codex/AGENTS.md",
    ".pi/agent/AGENTS.md",
    ".config/opencode/AGENTS.md",
    ".gemini/GEMINI.md",
)
RUNTIME_NAMES = frozenset(
    {
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        ".cache",
        ".turbo",
        "coverage",
        "dist",
        "build",
        ".coverage",
        ".DS_Store",
    }
)
RUNTIME_PREFIXES = (".coverage.", "._")
RUNTIME_SUFFIXES = (".pyc", ".pyo", ".tsbuildinfo", ".swp", ".swo", "~")
# What a tool or Finder regenerates. A move leaves these behind in the old
# folder, since git keeps a directory holding ignored files. Narrower than
# RUNTIME_NAMES, whose build/ and dist/ may hold work
DISPOSABLE = frozenset(
    {".DS_Store", "__pycache__", ".pytest_cache", ".ruff_cache", "node_modules"}
)
CHANGES = ("add", "update", "remove")
EXIT_CODES = exit_codes(
    {
        0: "installed, or nothing to change",
        1: "a conflict or a skill both public and private blocks the install, "
        "--check found pending changes, or a leftover folder needs you",
        75: "another install still held the lock after --timeout",
    }
)
EPILOG = """\
A run answers {"ok":true,"changes":[...]}, one [action, path] per change,
such as ["add","~/.claude/skills/andy-mode"], where the action is add,
update, or remove, and {"ok":true} when nothing changes. A dry run answers the
same and writes nothing; --check fails when an installed entry differs, with
the changes beside the error. A conflict, a symlink or wrong type at a skill
or command target path, or a skill both public and private blocks the install, and fails a dry
run too. An apply also deletes each authoring/ or skills/ folder a move left
holding only caches; one holding other ignored files, or one it cannot
delete, fails the run once the install is done. -v logs how many entries each target
holds current.

With a private root, fleet's AGENTS-HARNAIS.md and AGENTS-PROJECTS.md also
install five harness instruction files and AGENTS.md / CLAUDE.md beside that
root. Both masters must exist. Instruction symlinks become regular files;
directories conflict. Different content is backed up in
~/.cache/agents-instructions/, keeping five backups per destination.

profiles:
  mac: ~/.pi/agent/skills, ~/.agents/skills, ~/.claude/skills,
       ~/.config/opencode/skills, ~/.config/agents/skills,
       ~/.gemini/config/skills
  linux: ~/.pi/agent/skills, ~/.codex/skills, ~/.claude/skills,
       ~/.config/opencode/skills, ~/.gemini/config/skills (excludes apple-mail)
  commands on both: ~/.claude/commands, ~/.pi/agent/prompts,
        ~/.config/opencode/commands, and ~/.codex/skills and
        ~/.gemini/config/skills as one skill each
  retired, cleared of commands: ~/.codex/prompts, ~/.config/agents/commands

examples:
  just install-skills --dry-run
  just install-skills
  just install-skills --private-root ~/private-skills
  just install-skills --check"""
log = logging.getLogger("install-skills")


@dataclass(frozen=True)
class Source:
    path: Path
    kind: str
    digest: str


@dataclass(frozen=True)
class Group:
    """Targets that hold the same sources and own the same names. `retired` is
    the source a removal reports; command targets hold files, the rest
    directories."""

    targets: tuple[str, ...]
    sources: dict[str, Source]
    owned: set[str]
    retired: str = "public"

    @property
    def files(self) -> bool:
        return self.retired == "command"


@dataclass(frozen=True)
class Action:
    target: str
    name: str
    kind: str
    source: str | None = None
    detail: str | None = None


def is_runtime(name: str) -> bool:
    return (
        name in RUNTIME_NAMES
        or name.startswith(RUNTIME_PREFIXES)
        or name.endswith(RUNTIME_SUFFIXES)
    )


def digest_files(entries: Iterable[tuple[Path, Path]]) -> str:
    hasher = hashlib.sha256()
    for relative, path in sorted(entries, key=lambda entry: entry[0].as_posix()):
        if any(is_runtime(part) for part in relative.parts):
            continue
        label = relative.as_posix()
        if path.is_symlink():
            header, content = f"link:{label}", os.readlink(path).encode()
        else:
            executable = bool(path.stat().st_mode & stat.S_IXUSR)
            header, content = f"file:{label}:{executable:d}", path.read_bytes()
        hasher.update(f"{header}:{len(content)}\0".encode())
        hasher.update(content)
    return hasher.hexdigest()


def digest(skill: Path) -> str:
    entries: list[tuple[Path, Path]] = []
    for directory, subdirs, files in os.walk(skill):
        base = Path(directory)
        links = [name for name in subdirs if (base / name).is_symlink()]
        subdirs[:] = [
            name for name in subdirs if name not in links and not is_runtime(name)
        ]
        for name in [*files, *links]:
            if not is_runtime(name):
                path = base / name
                entries.append((path.relative_to(skill), path))
    return digest_files(entries)


def digest_command(path: Path) -> str:
    return digest_files(((Path(path.name), path),))


def replace(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=".install-skills-", dir=destination.parent
    ) as temporary:
        fresh = Path(temporary) / "fresh"
        shutil.copytree(
            source,
            fresh,
            ignore=lambda _, names: {name for name in names if is_runtime(name)},
        )
        swap(fresh, destination, Path(temporary) / "previous")


def replace_command(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix=".install-command-", dir=destination.parent, delete=False
    ) as stream:
        temporary = Path(stream.name)
    try:
        shutil.copy2(source, temporary)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)


def private_root(root: Path | None) -> Path | None:
    """Reuse the main checkout's optional private clone, or validate an override."""
    if root is None:
        if not PRIVATE.exists():
            return None
        root = PRIVATE
    if not root.is_dir() or root.is_symlink():
        raise ScriptError(
            f"private source {root} is missing or invalid; fix --private-root"
        )
    return root.resolve()


def private_packages(root: Path | None) -> dict[str, Path]:
    """Map every package under the private root's authoring/; the default root
    is optional, and a root without authoring/ holds none."""
    root = private_root(root)
    if root is None:
        return {}
    tree = root / PACKAGES
    packages: dict[str, Path] = {}
    for entry in sorted(tree.rglob("SKILL.md")):
        package = entry.parent
        # A nested reference with its own SKILL.md belongs to the outer package.
        if any(
            (parent / "SKILL.md").is_file()
            for parent in package.parents
            if parent != tree and tree in parent.parents
        ):
            continue
        name = package.name
        if name in packages:
            raise ScriptError(
                f"duplicate private skill {name!r}: {packages[name]} and {package}"
            )
        if package.is_symlink() or any(
            path.is_symlink() for path in package.rglob("*")
        ):
            raise ScriptError(
                f"private skill {name!r} contains a symlink; replace it with files"
            )
        packages[name] = package
    return packages


def instruction_sources(stage: Path, root: Path | None, home: Path) -> dict[Path, Path]:
    """Snapshot local masters once; never fetch or print their contents."""
    root = private_root(root)
    if root is None:
        return {}
    stage.mkdir(parents=True)
    masters = {}
    for name in ("AGENTS-HARNAIS.md", "AGENTS-PROJECTS.md"):
        source = root / INSTRUCTION_MASTERS / name
        if not source.is_file():
            raise ScriptError(
                f"instruction master {source} is missing or not a file; "
                "restore it in --private-root, then rerun: just install-skills"
            )
        masters[name] = stage / name
        shutil.copyfile(source, masters[name])
    wrapper = stage / "CLAUDE.md"
    wrapper.write_bytes(b"@AGENTS.md\n")
    return {
        **{home / path: masters["AGENTS-HARNAIS.md"] for path in HARNESS_INSTRUCTIONS},
        root.parent / "AGENTS.md": masters["AGENTS-PROJECTS.md"],
        root.parent / "CLAUDE.md": wrapper,
    }


def action_path(home: Path, action: Action) -> str:
    path = home / action.target / action.name
    return f"~/{path.relative_to(home)}" if path.is_relative_to(home) else str(path)


def plan_instructions(home: Path, sources: dict[Path, Path]) -> list[Action]:
    actions = []
    for destination, source in sources.items():
        # Harness parents follow the existing home boundary checks. Projects
        # may live outside HOME when --private-root selects another folder.
        if destination.is_relative_to(home):
            target_groups(home, (str(destination.parent.relative_to(home)),))
        else:
            target_groups(destination.parent, (".",))
        if destination.is_symlink():
            kind = "update"
        elif destination.exists() and not destination.is_file():
            kind = "conflict"
        elif not destination.exists():
            kind = "add"
        else:
            kind = (
                "current"
                if destination.read_bytes() == source.read_bytes()
                else "update"
            )
        actions.append(
            Action(
                str(destination.parent),
                destination.name,
                kind,
                "instruction",
                f"{destination} is not a regular file" if kind == "conflict" else None,
            )
        )
    return actions


def backup_instruction(home: Path, destination: Path) -> None:
    """Preserve old bytes, or the link itself when it has no file contents."""
    cache = home / ".cache/agents-instructions"
    cache.mkdir(parents=True, exist_ok=True)
    key = f"{destination.name}-{hashlib.sha256(os.fsencode(destination)).hexdigest()}-"
    backup = cache / f"{key}{time.time_ns():020d}-{uuid4().hex}.bak"
    with tempfile.TemporaryDirectory(
        prefix=".instruction-backup-", dir=cache
    ) as temporary:
        fresh = Path(temporary) / "fresh"
        shutil.copy2(destination, fresh, follow_symlinks=destination.is_file())
        fresh.replace(backup)
    for previous in sorted(cache.glob(f"{key}*.bak"), reverse=True)[5:]:
        previous.unlink()


def replace_instruction(home: Path, source: Path, destination: Path) -> None:
    if (destination.exists() or destination.is_symlink()) and (
        not destination.is_file() or destination.read_bytes() != source.read_bytes()
    ):
        try:
            backup_instruction(home, destination)
        except OSError as error:
            raise ScriptError(
                f"could not back up {destination} in {home / '.cache/agents-instructions'}: "
                f"{error.strerror or error}; fix the backup directory, then rerun: just install-skills"
            ) from error
    replace_command(source, destination)


def extra_directory(
    root: Path | None, required: bool = False
) -> tuple[Path, list[str]] | None:
    private = private_root(root)
    config = (private or PRIVATE) / "extra-skills.toml"
    if not config.is_symlink() and not config.exists() and not required:
        return None
    if config.is_symlink() or not config.is_file():
        raise ScriptError(
            f"missing or invalid {config}; restore the extra skills configuration"
        )
    try:
        data = tomllib.loads(config.read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        raise ScriptError(f"fix {config}: {error}") from error
    directory = data.get("directory")
    names = data.get("required", [])
    if (
        data.keys() - {"directory", "required"}
        or not isinstance(directory, str)
        or not directory.strip()
        or not isinstance(names, list)
        or not all(isinstance(name, str) and name for name in names)
    ):
        raise ScriptError(
            f"fix {config}: expected directory and an optional list of required names"
        )
    tree = config.parent / directory
    if tree.is_symlink() or tree.parent.is_symlink() or not tree.is_dir():
        raise ScriptError(
            f"missing or invalid extra skills directory {tree}; check {config}"
        )
    return tree.resolve(), names


def extra_packages(tree: Path, required: list[str]) -> dict[str, Path]:
    packages: dict[str, Path] = {}
    for package in sorted(tree.iterdir()):
        name = package.name
        if package.is_symlink():
            raise ScriptError(f"replace the symlink {package} with a skill directory")
        if not package.is_dir() or is_runtime(name):
            continue
        entry = package / "SKILL.md"
        if (
            not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
            or not entry.is_file()
            or any(
                path.is_symlink() or not (path.is_dir() or path.is_file())
                for path in package.rglob("*")
            )
        ):
            raise ScriptError(
                f"invalid extra skill {package}; use a skill folder with regular files"
            )
        try:
            text = entry.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise ScriptError(f"restore a readable UTF-8 file at {entry}") from error
        if (
            frontmatter_value(text, "name") != name
            or not frontmatter_description(text).strip()
        ):
            raise ScriptError(f"fix the name or description in {entry}")
        packages[name] = package
    missing = sorted(set(required) - packages.keys())
    if not packages or missing:
        raise ScriptError(
            f"restore missing skills in {tree}: {', '.join(missing) or 'no packages found'}"
        )
    return packages


def skill_sources(
    stage: Path,
    private_root: Path | None,
    profile: str,
    extra: tuple[Path, list[str]] | None = None,
) -> dict[str, Source]:
    """Stage public packages under `stage`, add every private package, and drop
    the profile's exclusions. A name that is both public and private stops the
    install, since only the user knows which copy to keep."""
    sources: dict[str, Source] = {}
    public: dict[str, Path] = {}
    for name, entries in compile_skills.collect().items():
        package = stage / name
        for source, relative in entries:
            destination = package / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            compile_skills.publish(source, relative, destination)
            public[name] = Path(
                *source.parts[: len(source.parts) - len(relative.parts)]
            )
        sources[name] = Source(package, "public", digest(package))
    both: list[str] = []
    for name, package in private_packages(private_root).items():
        if name in sources:
            both.append(
                f"skill {name!r} is public and private; remove "
                f"{public[name].relative_to(ROOT)} to keep it private, or delete "
                f"{package} to publish it, then rerun: just install-skills"
            )
        sources[name] = Source(package, "private", digest(package))
    if both:
        raise ScriptError(*both)
    if extra:
        for name, package in extra_packages(*extra).items():
            if name in sources:
                raise ScriptError(
                    f"duplicate {sources[name].kind} and extra skill {name!r}; rename {package}"
                )
            sources[name] = Source(package, "extra", digest(package))
    if not sources:
        raise ScriptError("no public skills found; run just compile-skills")
    return {
        name: source
        for name, source in sources.items()
        if name not in EXCLUSIONS[profile]
    }


def command_sources() -> dict[str, Source]:
    sources: dict[str, Source] = {}
    for relative in compile_skills.git_files("commands"):
        if len(relative.parts) != 2 or relative.suffix != ".md":
            continue
        path = ROOT / relative
        if not path.exists():
            continue
        if path.is_symlink() or not path.is_file():
            raise ScriptError(f"command source {relative} must be a regular file")
        sources[path.name] = Source(path, "command", digest_command(path))
    return sources


def command_skills(stage: Path, commands: dict[str, Source]) -> dict[str, Source]:
    """Stage each command under `stage` as a skill for Codex and Antigravity:
    its name, its description, then its body unchanged."""
    sources: dict[str, Source] = {}
    for filename, command in commands.items():
        name = Path(filename).stem
        text = command.path.read_text(encoding="utf-8")
        header = FRONTMATTER.match(text)
        description = frontmatter_description(text)
        body = text[header.end() :] if header else text
        package = stage / name
        package.mkdir(parents=True)
        (package / "SKILL.md").write_text(
            f"---\nname: {json.dumps(name, ensure_ascii=False)}\n"
            f"description: {json.dumps(description or name, ensure_ascii=False)}\n"
            f"---\n\n{body.lstrip()}",
            encoding="utf-8",
        )
        sources[name] = Source(package, "command-skill", digest(package))
    return sources


def published(directory: str) -> list[Path]:
    """List every path git history ever added under `directory`, relative to it."""
    if compile_skills.git("rev-parse", "--is-shallow-repository").strip() == b"true":
        raise ScriptError(
            "shallow clone hides retired skills; run git fetch --unshallow and rerun"
        )
    listed = compile_skills.git(
        "log",
        "--no-renames",
        "--diff-filter=A",
        "--name-only",
        "--format=",
        "-z",
        "--",
        directory,
    )
    paths = (os.fsdecode(path).strip() for path in listed.split(b"\0"))
    return [Path(path).relative_to(directory) for path in paths if path]


def owned_skills() -> set[str]:
    """Names ever committed under skills/, plus uncommitted ones compiled there."""
    return {path.parts[0] for path in published("skills") if len(path.parts) > 1} | {
        path.parts[1]
        for path in compile_skills.git_files("skills")
        if len(path.parts) > 2
    }


def owned_private(root: Path | None) -> set[str]:
    """Package names the private repository's history ever added under authoring/, so
    deleting one there, or moving it to skill_archived/, removes its installed
    copies. A name only ever added elsewhere, such as a skill_archived/ package
    another tool installs, stays untouched. A private tree without its own .git
    entry, even one inside another repository, owns nothing."""
    root = root or PRIVATE
    if root.is_symlink() or not (root / ".git").exists():
        return set()

    return owned_packages(root, PACKAGES)


def owned_packages(root: Path, directory: str, *, flat: bool = False) -> set[str]:
    def git(*args: str) -> bytes:
        result = run(
            ["git", "-C", str(root), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if result.returncode:
            raise ScriptError(
                f"git failed in {root}: {os.fsdecode(result.stderr).strip()}"
            )
        return result.stdout

    if git("rev-parse", "--is-shallow-repository").strip() == b"true":
        raise ScriptError(
            f"shallow clone at {root} hides retired skills; run git fetch --unshallow there and rerun"
        )
    listed = git(
        "log",
        "--no-renames",
        "--diff-filter=A",
        "--name-only",
        "--format=",
        "-z",
        "--",
        f":(literal){directory}",
    )
    added = {
        Path(os.fsdecode(path)).relative_to(directory)
        for path in listed.split(b"\0")
        if path.strip()
    }
    entries = {path for path in added if path.name == "SKILL.md"}
    if flat:
        return {
            entry.parent.name
            for entry in entries
            if len(entry.parts) == 2
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", entry.parent.name)
            and not is_runtime(entry.parent.name)
        }
    # A nested reference with its own SKILL.md belongs to the outer package.
    return {
        entry.parent.name
        for entry in entries
        if entry.parent != Path(".")
        and not any(
            parent / "SKILL.md" in entries
            for parent in entry.parent.parents
            if parent != Path(".")
        )
    }


def target_groups(home: Path, targets: Iterable[str]) -> dict[Path, list[str]]:
    groups: dict[Path, list[str]] = {}
    for target in targets:
        directory = home / target
        for ancestor in (directory, *directory.parents):
            if ancestor == home.parent:
                break
            if ancestor.is_symlink() and not ancestor.exists():
                raise ScriptError(
                    f"~/{target} has a broken symlink ancestor: {ancestor}"
                )
            if ancestor.exists() and not ancestor.is_dir():
                raise ScriptError(f"~/{target} has a file ancestor: {ancestor}")
        if not directory.resolve().is_relative_to(home.resolve()):
            raise ScriptError(
                f"~/{target} resolves outside the selected home; fix it and rerun"
            )
        groups.setdefault(directory.resolve(), []).append(target)
    return groups


def layout(
    home: Path,
    profile: str,
    skills: dict[str, Source],
    codex: dict[str, Source],
    commands: dict[str, Source],
    owned: set[str],
    owned_commands: set[str],
) -> list[Group]:
    """Group the profile's targets by what they hold. A command-skill target in
    the profile holds the skills beside the commands; Codex on mac holds only
    the commands. A retired target reached through a symlink is left alone,
    since it may be a live target or a command source."""
    owned_codex = {Path(name).stem for name in owned_commands}

    def holder(target: str) -> Group:
        if target in PROFILES[profile]:
            return Group((target,), {**skills, **codex}, owned | owned_codex)
        return Group((target,), codex, owned_codex, retired="command-skill")

    active = [
        Group(
            tuple(t for t in PROFILES[profile] if t not in COMMAND_SKILL_TARGETS),
            skills,
            owned,
        ),
        *(holder(target) for target in COMMAND_SKILL_TARGETS),
        Group(COMMAND_TARGETS, commands, owned_commands, retired="command"),
    ]

    def where(target: str) -> Path:
        return (home / target).resolve()

    skill_dirs = {where(target): target for target in active[0].targets}
    for target in COMMAND_SKILL_TARGETS:
        if where(target) in skill_dirs:
            raise ScriptError(
                f"~/{target} is the same directory as "
                f"~/{skill_dirs[where(target)]}; make it a directory of its own, "
                "then rerun: just install-skills"
            )
    real = home.resolve()
    retired = tuple(t for t in RETIRED_COMMAND_TARGETS if where(t) == real / t)
    return [*active, Group(retired, {}, owned_commands, retired="command")]


def plan(home: Path, group: Group) -> list[Action]:
    """Install every source and remove owned names without one."""
    files, retired, sources = group.files, group.retired, group.sources
    measure = digest_command if files else digest
    actions: list[Action] = []
    for aliases in target_groups(home, group.targets).values():
        target = aliases[0]
        for name in sorted(sources.keys() | group.owned):
            source = sources.get(name)
            path = home / target / name
            if path.is_symlink() or (path.exists() and path.is_dir() == files):
                actions.append(
                    Action(
                        target,
                        name,
                        "conflict",
                        source.kind if source else retired,
                        f"~/{target}/{name} is a symlink or "
                        + ("directory" if files else "file"),
                    )
                )
                continue
            current = measure(path) if path.exists() else None
            if source is None:
                if current is not None:
                    actions.append(Action(target, name, "remove", retired))
                continue
            kind = (
                "add"
                if current is None
                else "current"
                if current == source.digest
                else "update"
            )
            actions.append(Action(target, name, kind, source.kind))
    return actions


def execute(
    home: Path,
    sources: dict[str, Source],
    commands: dict[str, Source],
    actions: list[Action],
    instructions: dict[Path, Path],
) -> None:
    written: list[list[str]] = []
    for action in actions:
        destination = home / action.target / action.name
        try:
            if action.kind in ("add", "update"):
                if action.source == "instruction":
                    replace_instruction(home, instructions[destination], destination)
                elif action.source == "command":
                    replace_command(commands[action.name].path, destination)
                else:
                    replace(sources[action.name].path, destination)
            elif action.kind == "remove":
                if action.source == "command":
                    destination.unlink()
                else:
                    shutil.rmtree(destination)
            else:
                continue
        except (OSError, ScriptError) as error:
            message = (
                list(error.args)
                if isinstance(error, ScriptError)
                else [
                    (
                        f"could not {action.kind} {destination}: {error.strerror or error}; "
                        "fix the destination, then rerun: just install-skills"
                    )
                ]
            )
            raise ScriptError(
                *message, report={"changes": written} if written else None
            ) from error
        written.append([action.kind, action_path(home, action)])


def git_common_dir() -> Path:
    """Repository state shared by worktrees, outside the source and agent folders."""
    common = os.fsdecode(compile_skills.git("rev-parse", "--git-common-dir"))
    return ROOT / common.strip()


def install_lock() -> Path:
    """One lock per repository, shared by its worktrees and outside the home,
    so a run that fails validation still writes nothing there."""
    return git_common_dir() / "install-skills.lock"


def prune(folder: Path) -> str | None:
    """Delete a folder holding DISPOSABLE entries and nothing else but empty
    folders, or return what to do about the first other entry, a symlink included. A folder
    without a DISPOSABLE entry stays, since git deletes the folders a pull
    empties and only one made since lacks a cache. Delete the entries without
    following symlinks, then each folder deepest first. A file saved outside
    them meanwhile survives and blocks its folder's rmdir. A folder it cannot
    scan raises before anything is deleted."""
    disposable: list[Path] = []
    folders: list[Path] = []
    errors: list[OSError] = []
    for directory, names, files in os.walk(folder, onerror=errors.append):
        here = Path(directory)
        folders.append(here)
        entries = (*names, *files)
        disposable += [here / name for name in entries if name in DISPOSABLE]
        # os.walk lists a directory symlink but never enters it
        kept = [
            name
            for name in entries
            if (here / name).is_symlink() or (name in files and name not in DISPOSABLE)
        ]
        names[:] = [name for name in names if name not in DISPOSABLE]
        if kept:
            return (
                f"{folder.relative_to(ROOT)} holds only ignored files, such as "
                f"{(here / kept[0]).relative_to(ROOT)}; delete it once nothing in "
                "it is needed"
            )
    if errors:
        raise errors[0]
    if not disposable:
        return None
    for path in disposable:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
    for here in reversed(folders):
        here.rmdir()
    log.info("prune %s", folder.relative_to(ROOT))
    return None


def prune_leftovers() -> list[str]:
    """Prune each skills/ folder, and each authoring/ category or package
    folder, that holds no file git lists; return what to do about each folder
    it had to keep or could not delete."""
    compiled = {path.parts[1] for path in compile_skills.git_files("skills")}
    candidates = [
        folder
        for folder in sorted(compile_skills.OUTPUT.iterdir())
        if folder.name not in compiled
    ]
    listed = {path.parts[1:3] for path in compile_skills.git_files("authoring")}
    categories = {parts[0] for parts in listed}
    for folder in sorted(compile_skills.AUTHORING.iterdir()):
        if folder.is_symlink():
            continue
        if folder.name not in categories:
            candidates.append(folder)
        elif not (folder / "SKILL.md").is_file():
            candidates += [
                package
                for package in sorted(folder.iterdir())
                if (folder.name, package.name) not in listed
            ]
    problems: list[str] = []
    for folder in candidates:
        if folder.is_symlink() or not folder.is_dir():
            continue
        try:
            if problem := prune(folder):
                problems.append(problem)
        except OSError as error:
            problems.append(
                f"could not delete {folder.relative_to(ROOT)}: "
                f"{error.strerror or error}; delete it by hand"
            )
    return problems


def install(args: argparse.Namespace) -> dict[str, Any]:
    home = Path.home()
    preview = args.dry_run or args.check
    # An apply waits for any other one before it reads the working tree, so
    # the last to finish installs the newest version. Previews and checks
    # write nothing and do not wait.
    with (
        nullcontext() if preview else exclusive(install_lock(), args.timeout),
        tempfile.TemporaryDirectory(
            prefix=".install-skills-source-", dir=git_common_dir()
        ) as temporary,
    ):
        stage = Path(temporary)
        instructions = instruction_sources(
            stage / "instructions", args.private_root, home
        )
        extra = extra_directory(args.private_root, args.require_extra)
        sources = skill_sources(
            stage / "skills", args.private_root, args.profile, extra
        )
        owned = owned_skills() | owned_private(args.private_root)
        if extra:
            tree, _ = extra
            if (tree.parent / ".git").exists():
                owned |= owned_packages(tree.parent, tree.name, flat=True)
        commands = command_sources()
        codex = command_skills(stage / "commands", commands)
        clashes = sorted(sources.keys() & codex.keys())
        if clashes:
            raise ScriptError(
                *(
                    f"command {name!r} has the same name as a skill; rename "
                    f"commands/{name}.md, then rerun: just install-skills"
                    for name in clashes
                )
            )
        groups = layout(
            home,
            args.profile,
            sources,
            codex,
            commands,
            owned,
            {
                path.name
                for directory in ("commands", "authoring/commands")
                for path in published(directory)
                if len(path.parts) == 1 and path.suffix == ".md"
            },
        )
        actions = [action for group in groups for action in plan(home, group)]
        actions += plan_instructions(home, instructions)
        # Keep old skills available until every replacement has been written.
        actions.sort(key=lambda action: action.kind == "remove")
        expected = {
            target: len(group.sources) for group in groups for target in group.targets
        }
        for target, count in expected.items():
            current = sum(
                action.target == target and action.kind == "current"
                for action in actions
            )
            log.info("~/%s: %d of %d current", target, current, count)
        changes = [
            [action.kind, action_path(home, action)]
            for action in actions
            if action.kind in CHANGES
        ]
        conflicts = [
            f"{action.detail}; move it aside, then rerun: just install-skills"
            for action in actions
            if action.kind == "conflict"
        ]
        output = {"changes": changes} if changes else {}
        pending = [action for action in actions if action.kind != "current"]
        if args.check and pending:
            raise ScriptError(
                *conflicts,
                f"{len(pending)} installed entries differ from the checkout; "
                "run: just install-skills",
                report={"changes": changes},
            )
        if conflicts:
            # A preview fails as the install would, and still lists the changes
            raise ScriptError(*conflicts, report=output if preview else None)
        if preview:
            return output
        compile_skills.compile_tree()
        execute(home, {**sources, **codex}, commands, actions, instructions)
        try:
            leftovers = prune_leftovers()
        except (OSError, ScriptError) as error:
            leftovers = [
                f"could not prune leftover skill folders: {error}; "
                + "see why with just install-skills --debug"
            ]
        if leftovers:
            raise ScriptError(
                *(f"installed, but {problem}" for problem in leftovers), report=output
            )
        return output


def main(argv: list[str] | None = None) -> int:
    parser = Parser(
        prog="just install-skills",
        description=__doc__,
        epilog=EPILOG,
        exit_codes=EXIT_CODES,
    )
    parser.add_argument(
        "--profile",
        choices=PROFILES,
        default=HOST_PROFILE,
        help="local target set; defaults to mac on macOS and linux elsewhere",
    )
    parser.add_argument(
        "--private-root",
        type=Path,
        help="private repository root whose authoring/ packages and fleet instruction masters install; both masters are required when present (default: skills-private/ beside the main checkout, when present)",
    )
    parser.add_argument(
        "--require-extra",
        action="store_true",
        help="require extra-skills.toml in the private root (when present it always applies)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="answer the changes an install would make, without writing; a conflict fails it as it would fail the install",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="dry run that exits 1 when an installed entry differs, listing the changes beside the error",
    )
    parser.add_argument(
        "--timeout",
        type=duration,
        default="5m",
        help="how long an install waits for another one to finish (default: 5m)",
    )
    return run_script(parser, install, argv, debug="INSTALL_SKILLS_DEBUG")


if __name__ == "__main__":
    raise SystemExit(main())
