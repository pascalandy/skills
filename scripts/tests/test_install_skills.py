"""Installer behavior through its CLI with isolated repositories and homes."""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import pytest
from conftest import commit, instruction_masters, skill
from install_skills import replace

MAC = (
    ".pi/agent/skills",
    ".agents/skills",
    ".claude/skills",
    ".config/opencode/skills",
    ".config/agents/skills",
    ".gemini/config/skills",
)
LINUX = (
    ".pi/agent/skills",
    ".codex/skills",
    ".claude/skills",
    ".config/opencode/skills",
    ".gemini/config/skills",
)
COMMANDS = (".claude/commands", ".pi/agent/prompts", ".config/opencode/commands")
RETIRED = (".codex/prompts", ".config/agents/commands")


def command(repo: Path, name: str, body: str = "command") -> Path:
    path = repo / "commands" / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body + "\n", encoding="utf-8")
    return path


def run(
    repo: Path, home: Path, *args: str, script: str = "install_skills.py"
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["UV_CACHE_DIR"] = str(home.parent / "uv-cache")
    # Pin the host-dependent default; a later --profile in args wins.
    result = subprocess.run(
        [
            "uv",
            "run",
            str(repo / "scripts" / script),
            "--profile",
            "mac",
            *args,
        ],
        check=False,
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return result


OK = '{"ok":true}\n'


def report(result: subprocess.CompletedProcess[str]) -> list[dict]:
    """Skill and command changes; instruction files have their own CLI proofs."""
    return [
        {
            "kind": kind,
            "target": path[2:].rsplit("/", 1)[0],
            "name": path.rsplit("/", 1)[1],
        }
        for kind, path in json.loads(result.stdout).get("changes", [])
        if path[2:].rsplit("/", 1)[0] in {*MAC, *LINUX, *COMMANDS, *RETIRED}
    ]


def failed(*errors: str, **fields: object) -> str:
    answer = {"ok": False, "errors": list(errors), **fields}
    return json.dumps(answer, separators=(",", ":")) + "\n"


HARNESS_FILES = (
    ".claude/CLAUDE.md",
    ".codex/AGENTS.md",
    ".pi/agent/AGENTS.md",
    ".config/opencode/AGENTS.md",
    ".gemini/GEMINI.md",
)


@pytest.mark.parametrize("profile", ["mac", "linux"])
@pytest.mark.parametrize("override", ["default", "absolute", "relative"])
def test_instruction_files_preview_apply_update_and_converge(
    sandbox: tuple[Path, Path], profile: str, override: str
) -> None:
    repo, home = sandbox
    root = (
        repo.parent / "skills-private"
        if override == "default"
        else home / "other-projects/private"
    )
    masters = instruction_masters(root)
    selected = str(root)
    if override == "relative":
        (root / "nested").mkdir()
        selected = os.path.relpath(root, repo) + "/nested/.."
    args = (
        "--profile",
        profile,
        *(("--private-root", selected) if override != "default" else ()),
    )
    paths = [*(f"~/{path}" for path in HARNESS_FILES)]
    projects = str(repo.parent) if override == "default" else "~/other-projects"
    paths += [f"{projects}/AGENTS.md", f"{projects}/CLAUDE.md"]
    expected = [["add", path] for path in paths]

    preview = run(repo, home, *args, "--dry-run")
    assert preview.returncode == 0, preview.stderr
    assert json.loads(preview.stdout)["changes"][-len(expected) :] == expected
    assert not (home / ".claude").exists()
    assert not (root.parent / "AGENTS.md").exists()
    checked = run(repo, home, *args, "--check")
    assert (checked.returncode, checked.stdout) == (1, "")
    assert json.loads(checked.stderr)["changes"][-len(expected) :] == expected

    installed = run(repo, home, *args)
    assert (installed.returncode, installed.stdout, installed.stderr) == (
        0,
        preview.stdout,
        "",
    )
    for path in HARNESS_FILES:
        assert (home / path).read_bytes() == b"synthetic harness instructions\n"
    assert (
        root.parent / "AGENTS.md"
    ).read_bytes() == b"synthetic projects instructions\n"
    assert (root.parent / "CLAUDE.md").read_bytes() == b"@AGENTS.md\n"
    assert not (home / ".grok").exists()
    assert not (home / ".cache/agents-instructions").exists()
    for mode in ((), ("--check",)):
        result = run(repo, home, *args, *mode)
        assert (result.returncode, result.stdout, result.stderr) == (0, OK, "")

    (masters / "AGENTS-HARNAIS.md").write_bytes(b"changed harness\n")
    (masters / "AGENTS-PROJECTS.md").write_bytes(b"changed projects\n")
    updated = run(repo, home, *args)
    assert updated.returncode == 0, updated.stderr
    assert json.loads(updated.stdout)["changes"] == [
        ["update", path] for path in paths[:-1]
    ]
    assert all(
        (home / path).read_bytes() == b"changed harness\n" for path in HARNESS_FILES
    )
    assert (root.parent / "AGENTS.md").read_bytes() == b"changed projects\n"
    backups = list((home / ".cache/agents-instructions").iterdir())
    assert Counter(path.read_bytes() for path in backups) == {
        b"synthetic harness instructions\n": len(HARNESS_FILES),
        b"synthetic projects instructions\n": 1,
    }
    assert "changed harness" not in updated.stdout + updated.stderr
    assert run(repo, home, *args, "--check").stdout == OK


@pytest.mark.parametrize("link", ["updated-master", "dangling", "same-content"])
def test_instruction_symlinks_become_regular_files(
    sandbox: tuple[Path, Path], link: str
) -> None:
    repo, home = sandbox
    masters = instruction_masters(repo.parent / "skills-private")
    assert run(repo, home).returncode == 0
    destination = home / ".claude/CLAUDE.md"
    destination.unlink()
    destination.symlink_to(
        "../.config/opencode/AGENTS.md" if link != "dangling" else "missing.md"
    )
    if link == "updated-master":
        (masters / "AGENTS-HARNAIS.md").write_bytes(b"new harness\n")

    applied = run(repo, home)

    assert applied.returncode == 0, applied.stderr
    assert ["update", "~/.claude/CLAUDE.md"] in json.loads(applied.stdout)["changes"]
    assert not destination.is_symlink()
    assert destination.read_bytes() == (
        b"new harness\n"
        if link == "updated-master"
        else b"synthetic harness instructions\n"
    )
    backups = list((home / ".cache/agents-instructions").glob("*.bak"))
    if link == "dangling":
        assert len(backups) == 1 and backups[0].is_symlink()
        assert os.readlink(backups[0]) == "missing.md"
    elif link == "updated-master":
        assert len(backups) == len(HARNESS_FILES)
        assert all(
            path.read_bytes() == b"synthetic harness instructions\n" for path in backups
        )
    else:
        assert backups == []
    assert run(repo, home, "--check").stdout == OK


def test_instruction_directory_conflict_prevents_any_install(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    instruction_masters(repo.parent / "skills-private")
    conflict = home / ".codex/AGENTS.md"
    conflict.mkdir(parents=True)
    (conflict / "keep").write_bytes(b"keep me")
    for mode in ("--dry-run", "--check", ""):
        result = run(repo, home, *((mode,) if mode else ()))
        assert (result.returncode, result.stdout) == (1, "")
        assert str(conflict) in json.loads(result.stderr)["errors"][0]
        assert (conflict / "keep").read_bytes() == b"keep me"
        assert not (home / ".claude").exists()
        assert not (repo.parent / "AGENTS.md").exists()


@pytest.mark.parametrize("missing", ["AGENTS-HARNAIS.md", "AGENTS-PROJECTS.md"])
def test_missing_instruction_master_fails_before_writing(
    sandbox: tuple[Path, Path], missing: str
) -> None:
    repo, home = sandbox
    masters = instruction_masters(repo.parent / "skills-private")
    (masters / missing).unlink()
    for mode in ("--dry-run", "--check", ""):
        result = run(repo, home, *((mode,) if mode else ()))
        assert (result.returncode, result.stdout) == (1, "")
        assert f"instruction master {masters / missing} is missing" in result.stderr
        assert not home.exists()


def test_public_install_leaves_instruction_files_alone(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    destination = home / ".claude/CLAUDE.md"
    destination.parent.mkdir(parents=True)
    destination.write_bytes(b"personal instructions\n")
    result = run(repo, home)
    assert result.returncode == 0, result.stderr
    assert destination.read_bytes() == b"personal instructions\n"
    assert not (repo.parent / "AGENTS.md").exists()
    assert not (home / ".codex/AGENTS.md").exists()
    assert run(repo, home, "--check").stdout == OK


def test_instruction_backups_keep_five_per_destination(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    masters = instruction_masters(repo.parent / "skills-private")
    for version in range(8):
        for name in ("AGENTS-HARNAIS.md", "AGENTS-PROJECTS.md"):
            (masters / name).write_bytes(f"version {version}\n".encode())
        result = run(repo, home)
        assert result.returncode == 0, result.stderr
    backups = list((home / ".cache/agents-instructions").iterdir())
    destinations = len(HARNESS_FILES) + 1
    assert len(backups) == 5 * destinations
    assert Counter(path.read_bytes() for path in backups) == {
        f"version {version}\n".encode(): destinations for version in range(2, 7)
    }
    before = {path.name: path.stat().st_mtime_ns for path in backups}
    assert run(repo, home).stdout == OK
    assert {path.name: path.stat().st_mtime_ns for path in backups} == before


def test_failed_instruction_backup_preserves_destination_and_reports_prior_writes(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    instruction_masters(repo.parent / "skills-private")
    destination = home / ".codex/AGENTS.md"
    destination.parent.mkdir(parents=True)
    destination.write_bytes(b"old codex\n")
    cache = home / ".cache/agents-instructions"
    cache.parent.mkdir()
    cache.write_bytes(b"not a directory")

    failed_run = run(repo, home)

    assert (failed_run.returncode, failed_run.stdout) == (1, "")
    answer = json.loads(failed_run.stderr)
    assert f"could not back up {destination}" in answer["errors"][0]
    assert ["add", "~/.claude/CLAUDE.md"] in answer["changes"]
    assert ["update", "~/.codex/AGENTS.md"] not in answer["changes"]
    assert destination.read_bytes() == b"old codex\n"
    assert (
        home / ".claude/CLAUDE.md"
    ).read_bytes() == b"synthetic harness instructions\n"
    assert not (home / ".pi/agent/AGENTS.md").exists()
    cache.unlink()
    retried = run(repo, home)
    assert retried.returncode == 0, retried.stderr
    assert json.loads(retried.stdout)["changes"] == [
        ["update", "~/.codex/AGENTS.md"],
        ["add", "~/.pi/agent/AGENTS.md"],
        ["add", "~/.config/opencode/AGENTS.md"],
        ["add", "~/.gemini/GEMINI.md"],
        ["add", str(repo.parent / "AGENTS.md")],
        ["add", str(repo.parent / "CLAUDE.md")],
    ]
    assert destination.read_bytes() == b"synthetic harness instructions\n"
    assert [path.read_bytes() for path in cache.iterdir()] == [b"old codex\n"]
    assert run(repo, home, "--check").stdout == OK


@pytest.mark.parametrize(("signal_name", "code"), [("SIGINT", 130), ("SIGTERM", 143)])
def test_interrupted_instruction_backup_keeps_complete_backups_and_retry_converges(
    sandbox: tuple[Path, Path],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    signal_name: str,
    code: int,
) -> None:
    repo, home = sandbox
    instruction_masters(repo.parent / "skills-private")
    assert run(repo, home).returncode == 0
    destination = home / ".claude/CLAUDE.md"
    for version in range(5):
        destination.write_bytes(f"complete {version}\n".encode())
        result = run(repo, home)
        assert result.returncode == 0, result.stderr
    cache = home / ".cache/agents-instructions"
    before = {path.name: path.read_bytes() for path in cache.iterdir()}
    assert set(before.values()) == {
        f"complete {version}\n".encode() for version in range(5)
    }
    destination.write_bytes(b"complete 5\n")
    startup = tmp_path / "startup"
    startup.mkdir()
    (startup / "sitecustomize.py").write_text(
        "import os, shutil, signal\n"
        "from pathlib import Path\n"
        "original = shutil.copy2\n"
        "def interrupt(source, target, **kwargs):\n"
        f"    if Path(source) == Path({str(destination)!r}):\n"
        "        Path(target).write_bytes(b'partial')\n"
        f"        os.kill(os.getpid(), signal.{signal_name})\n"
        "    return original(source, target, **kwargs)\n"
        "shutil.copy2 = interrupt\n",
        encoding="utf-8",
    )
    with monkeypatch.context() as interrupted:
        interrupted.setenv("PYTHONPATH", str(startup))
        result = run(repo, home)

    assert (result.returncode, result.stdout) == (code, "")
    assert json.loads(result.stderr)["ok"] is False
    assert destination.read_bytes() == b"complete 5\n"
    assert {path.name: path.read_bytes() for path in cache.iterdir()} == before

    retried = run(repo, home)
    assert retried.returncode == 0, retried.stderr
    assert json.loads(retried.stdout)["changes"] == [["update", "~/.claude/CLAUDE.md"]]
    backups = list(cache.iterdir())
    assert len(backups) == 5
    assert {path.read_bytes() for path in backups} == {
        f"complete {version}\n".encode() for version in range(1, 6)
    }
    assert destination.read_bytes() == b"synthetic harness instructions\n"
    assert run(repo, home, "--check").stdout == OK


def test_failed_instruction_write_preserves_old_bytes_and_rerun_converges(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    masters = instruction_masters(repo.parent / "skills-private")
    assert run(repo, home).returncode == 0
    (masters / "AGENTS-HARNAIS.md").write_bytes(b"new harness\n")
    destination = home / ".codex/AGENTS.md"
    destination.parent.chmod(0o500)
    try:
        result = run(repo, home)
    finally:
        destination.parent.chmod(0o700)
    assert (result.returncode, result.stdout) == (1, "")
    answer = json.loads(result.stderr)
    assert f"could not update {destination}" in answer["errors"][0]
    assert answer["changes"] == [["update", "~/.claude/CLAUDE.md"]]
    assert destination.read_bytes() == b"synthetic harness instructions\n"
    assert (home / ".claude/CLAUDE.md").read_bytes() == b"new harness\n"
    assert len(list((home / ".cache/agents-instructions").iterdir())) == 2
    retried = run(repo, home)
    assert retried.returncode == 0, retried.stderr
    assert json.loads(retried.stdout)["changes"] == [
        ["update", f"~/{path}"] for path in HARNESS_FILES[1:]
    ]
    assert destination.read_bytes() == b"new harness\n"
    assert run(repo, home, "--check").stdout == OK


def test_preview_apply_check_and_repeat_agree(sandbox: tuple[Path, Path]) -> None:
    repo, home = sandbox
    skill(repo / "authoring/content", "alpha", "new")
    preview = run(repo, home, "--dry-run")
    assert preview.returncode == 0
    assert {a["kind"] for a in report(preview)} == {"add"}
    assert not home.exists()
    assert (repo / "skills/alpha/SKILL.md").read_text(
        encoding="utf-8"
    ) == "# alpha\n\nold\n"
    assert run(repo, home, "--check").returncode == 1
    applied = run(repo, home)
    assert applied.returncode == 0
    assert [(a["target"], a["name"], a["kind"]) for a in report(applied)] == [
        (a["target"], a["name"], a["kind"]) for a in report(preview)
    ]
    assert all(
        (home / target / "alpha/SKILL.md").read_text(encoding="utf-8")
        == "# alpha\n\nnew\n"
        for target in MAC
    )
    converged = run(repo, home, "--check")
    assert (converged.returncode, converged.stdout, converged.stderr) == (0, OK, "")


def test_install_avoids_unwritable_default_temporary_folder(
    sandbox: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo, home = sandbox
    startup = tmp_path / "startup"
    startup.mkdir()
    (startup / "sitecustomize.py").write_text(
        "import errno, sys, tempfile\n"
        "from pathlib import Path\n"
        f"tempfile.tempdir = {str(tmp_path / 'full-temp')!r}\n"
        "def reject(event, args):\n"
        "    if event in ('tempfile.mkdtemp', 'tempfile.mkstemp') "
        "and Path(args[0]).is_relative_to(tempfile.tempdir):\n"
        "        raise OSError(errno.EDQUOT, 'Disk quota exceeded', args[0])\n"
        "sys.addaudithook(reject)\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("PYTHONPATH", str(startup))
    skill(repo / "authoring/content", "alpha", "new")

    preview = run(repo, home, "--dry-run")
    applied = run(repo, home)

    assert preview.returncode == 0, preview.stderr
    assert (applied.returncode, applied.stdout, applied.stderr) == (
        0,
        preview.stdout,
        "",
    )
    assert all(
        (home / target / "alpha/SKILL.md").read_text(encoding="utf-8")
        == "# alpha\n\nnew\n"
        for target in MAC
    )
    checked = run(repo, home, "--check")
    assert (checked.returncode, checked.stdout, checked.stderr) == (0, OK, "")
    assert subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout == (
        " M authoring/content/alpha/SKILL.md\n M skills/alpha/SKILL.md\n"
        "?? docs/reference/skill-count.md\n"
    )


# Applies like the CLI, but pauses after staging its sources until `resume`
# exists, so a newer apply can start while this older one is in flight.
PAUSED_APPLY = """
import sys
import time
from pathlib import Path

scripts, staged, resume = sys.argv[1:]
sys.path.insert(0, scripts)
import install_skills

stage = install_skills.skill_sources


def paused(*args):
    sources = stage(*args)
    Path(staged).touch()
    while not Path(resume).exists():
        time.sleep(0.05)
    return sources


install_skills.skill_sources = paused
raise SystemExit(install_skills.main(["--profile", "mac"]))
"""


def test_overlapping_applies_leave_the_newest_tree_installed(
    sandbox: tuple[Path, Path], tmp_path: Path
) -> None:
    repo, home = sandbox
    driver, staged, resume = (
        tmp_path / name for name in ("apply.py", "staged", "resume")
    )
    driver.write_text(PAUSED_APPLY)
    older = subprocess.Popen(
        [sys.executable, str(driver), str(repo / "scripts"), str(staged), str(resume)],
        env={**os.environ, "HOME": str(home)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 30
        while not staged.exists():
            assert older.poll() is None, older.communicate()[1]
            assert time.monotonic() < deadline, "the older apply never staged"
            time.sleep(0.05)
        skill(repo / "authoring/content", "alpha", "new")
        with ThreadPoolExecutor(max_workers=1) as pool:
            newer = pool.submit(run, repo, home)
            # A newer apply that does not wait for the older one finishes here.
            with contextlib.suppress(TimeoutError):
                newer.result(timeout=2)
            resume.touch()
            _, errors = older.communicate(timeout=60)
            assert older.returncode == 0, errors
            assert newer.result(timeout=60).returncode == 0
    finally:
        resume.touch()
        older.kill()
    assert {
        (home / target / "alpha/SKILL.md").read_text(encoding="utf-8") for target in MAC
    } == {"# alpha\n\nnew\n"}


def test_every_private_package_installs_and_a_public_namesake_stops_the_install(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    missing = run(repo, home, "--private-root", str(repo / "absent"))
    assert missing.returncode == 1 and "private source" in missing.stderr
    assert not home.exists()
    tree = repo.parent / "skills-private/authoring"
    instruction_masters(tree.parent)
    private = skill(tree / "knowledge", "secret", "private")
    skill(private / "references", "example")
    applied = run(repo, home)
    assert applied.returncode == 0, applied.stderr
    assert {a["name"] for a in report(applied)} == {"alpha", "secret"}
    assert all((home / target / "secret/SKILL.md").exists() for target in MAC)
    assert not (repo / "skills/secret").exists()
    skill(repo / "authoring/content", "gamma")
    skill(tree / "content", "alpha", "private")
    skill(tree / "content", "gamma", "private")
    shadowed = run(repo, home)
    assert (shadowed.returncode, shadowed.stdout) == (1, "")
    assert shadowed.stderr == failed(
        *(
            f"skill '{name}' is public and private; remove authoring/content/{name} "
            f"to keep it private, or delete {tree / 'content' / name} to publish it, "
            "then rerun: just install-skills"
            for name in ("alpha", "gamma")
        )
    )
    assert not any((home / target / "gamma").exists() for target in MAC)
    shutil.rmtree(tree / "content" / "alpha")
    shutil.rmtree(repo / "authoring/content/gamma")
    resolved = run(repo, home)
    assert (resolved.returncode, resolved.stderr) == (0, "")
    assert {
        (home / target / name / "SKILL.md").read_text(encoding="utf-8")
        for target in MAC
        for name in ("alpha", "gamma")
    } == {"# alpha\n\nold\n", "# gamma\n\nprivate\n"}


def test_a_worktree_installs_the_main_checkouts_private_skills(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    skill(repo.parent / "skills-private/authoring/content", "secret", "private")
    instruction_masters(repo.parent / "skills-private")
    # In another folder, so only the main checkout's neighbour holds the clone
    worktree = repo.parent / "elsewhere/worktree"
    subprocess.run(
        ["git", "worktree", "add", "-q", str(worktree)], cwd=repo, check=True
    )

    applied = run(worktree, home)

    assert applied.returncode == 0, applied.stderr
    assert {a["name"] for a in report(applied)} == {"alpha", "secret"}
    assert all(
        (home / target / "secret/SKILL.md").read_text(encoding="utf-8")
        == "# secret\n\nprivate\n"
        for target in MAC
    )
    assert (
        repo.parent / "AGENTS.md"
    ).read_bytes() == b"synthetic projects instructions\n"
    assert (repo.parent / "CLAUDE.md").read_bytes() == b"@AGENTS.md\n"
    assert not (worktree.parent / "AGENTS.md").exists()
    assert not (worktree.parent / "CLAUDE.md").exists()


def test_private_skill_promotes_to_public_without_flags(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    private = skill(
        repo.parent / "skills-private/authoring/content", "secret", "private"
    )
    instruction_masters(repo.parent / "skills-private")
    assert run(repo, home).returncode == 0
    shutil.rmtree(private)
    skill(repo / "authoring/content", "secret", "public")
    promoted = run(repo, home)
    assert promoted.returncode == 0, promoted.stderr
    assert all(
        (home / target / "secret/SKILL.md").read_text(encoding="utf-8")
        == "# secret\n\npublic\n"
        for target in MAC
    )
    assert run(repo, home, "--check").returncode == 0


@pytest.mark.parametrize("worktree", [False, True], ids=["clone", "worktree"])
def test_private_skill_deleted_in_its_repository_leaves_every_target(
    sandbox: tuple[Path, Path], worktree: bool
) -> None:
    repo, home = sandbox
    private = repo.parent / "skills-private"
    instruction_masters(private)
    subprocess.run(["git", "init", "-q", str(private)], check=True)
    skill(private / "authoring/content", "retired")
    outer = skill(private / "authoring/content", "outer")
    # A nested reference with its own SKILL.md is part of outer, not a skill.
    skill(outer / "references", "nested")
    commit(private)
    if worktree:
        checkout = repo.parent / "private-worktree"
        subprocess.run(
            ["git", "worktree", "add", "-q", "--detach", str(checkout)],
            cwd=private,
            check=True,
        )
        private = checkout
    private_args = ("--private-root", str(private))
    assert run(repo, home, *private_args).returncode == 0
    nested = skill(home / ".claude/skills", "nested")
    subprocess.run(
        ["git", "rm", "-qr", "authoring/content/retired"], cwd=private, check=True
    )
    commit(private)

    preview = run(repo, home, *private_args, "--dry-run")
    result = run(repo, home, *private_args)

    assert result.returncode == 0, result.stderr
    assert result.stdout == preview.stdout
    assert [(a["kind"], a["target"], a["name"]) for a in report(result)] == [
        ("remove", target, "retired") for target in MAC
    ]
    assert not (private / "authoring/content/retired").exists()
    assert not any((home / target / "retired").exists() for target in MAC)
    assert all((home / target / "outer/SKILL.md").is_file() for target in MAC)
    assert (nested / "SKILL.md").is_file()
    assert run(repo, home, *private_args, "--check").returncode == 0


def test_a_private_tree_inside_a_repository_does_not_inherit_its_history(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    private = repo / "unversioned-private"
    instruction_masters(private)
    historical = skill(private / "authoring/content", "foreign")
    commit(repo)
    shutil.rmtree(historical)
    commit(repo)
    skill(private / "authoring/content", "secret")
    foreign = skill(home / ".claude/skills", "foreign")

    result = run(repo, home, "--private-root", str(private))

    assert result.returncode == 0, result.stderr
    assert {a["name"] for a in report(result)} == {"alpha", "secret"}
    assert (foreign / "SKILL.md").read_text(encoding="utf-8") == "# foreign\n\nold\n"


def test_archived_private_packages_never_install_and_archiving_one_retires_it(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    private = repo.parent / "skills-private"
    instruction_masters(private)
    subprocess.run(["git", "init", "-q", str(private)], check=True)
    skill(private / "authoring/content", "secret")
    skill(private / "skill_archived/jeffreys-skills", "jsm")
    commit(private)
    # Another tool installed the archived skill on its own
    foreign = skill(home / ".claude/skills", "jsm", "foreign")

    installed = run(repo, home)

    assert installed.returncode == 0, installed.stderr
    assert {a["name"] for a in report(installed)} == {"alpha", "secret"}
    subprocess.run(
        ["git", "mv", "authoring/content/secret", "skill_archived/secret"],
        cwd=private,
        check=True,
    )
    commit(private)

    archived = run(repo, home)

    assert archived.returncode == 0, archived.stderr
    assert [(a["kind"], a["target"], a["name"]) for a in report(archived)] == [
        ("remove", target, "secret") for target in MAC
    ]
    assert (foreign / "SKILL.md").read_text(encoding="utf-8") == "# jsm\n\nforeign\n"
    assert run(repo, home, "--check").returncode == 0


def test_a_private_root_without_packages_installs_no_private_skills(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    empty = repo.parent / "private"
    empty.mkdir()
    instruction_masters(empty)
    applied = run(repo, home, "--private-root", str(empty))
    assert applied.returncode == 0, applied.stderr
    assert {a["name"] for a in report(applied)} == {"alpha"}
    # A clone laid out before authoring/: its history added a package elsewhere
    private = repo.parent / "skills-private"
    instruction_masters(private)
    subprocess.run(["git", "init", "-q", str(private)], check=True)
    skill(private / "content", "legacy", "private")
    commit(private)
    installed = skill(home / ".claude/skills", "legacy")
    assert run(repo, home).returncode == 0

    result = run(repo, home)

    assert (result.returncode, result.stdout, result.stderr) == (0, OK, "")
    assert (installed / "SKILL.md").read_text(encoding="utf-8") == "# legacy\n\nold\n"


def test_removes_only_published_names_and_overwrites_edits(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    skill(repo / "authoring/content", "beta")
    skill(repo / "skills", "beta")
    commit(repo)
    assert run(repo, home).returncode == 0
    synced = skill(home / ".claude/skills/synced/cache", "docx")
    foreign = skill(home / ".claude/skills", "foreign")
    edited = home / ".claude/skills/alpha/SKILL.md"
    edited.write_text("edited\n", encoding="utf-8")
    subprocess.run(["git", "rm", "-qr", "authoring/content/beta"], cwd=repo, check=True)
    preview = report(run(repo, home, "--dry-run"))
    assert [(a["target"], a["kind"]) for a in preview if a["name"] == "beta"] == [
        (target, "remove") for target in MAC
    ]
    assert Counter(a["kind"] for a in preview) == {"update": 1, "remove": len(MAC)}
    assert run(repo, home).returncode == 0
    assert not any((home / target / "beta").exists() for target in MAC)
    assert edited.read_text(encoding="utf-8") == "# alpha\n\nold\n"
    assert (synced / "SKILL.md").exists() and (foreign / "SKILL.md").exists()


def test_uncommitted_public_skill_is_removed_after_its_source_goes(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    draft = skill(repo / "authoring/content", "draft")
    assert run(repo, home).returncode == 0
    shutil.rmtree(draft)
    assert run(repo, home).returncode == 0
    assert not any((home / target / "draft").exists() for target in MAC)


def test_a_skill_without_a_kind_installs_the_compiled_kind_unknown(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    source = repo / "authoring/content/alpha/SKILL.md"
    source.write_text('---\nname: "alpha"\n---\nnew\n', encoding="utf-8")
    assert run(repo, home).returncode == 0
    published = '---\nname: "alpha"\nkind: "unknown"\n---\nnew\n'
    assert (repo / "skills/alpha/SKILL.md").read_text(encoding="utf-8") == published
    assert all(
        (home / target / "alpha/SKILL.md").read_text(encoding="utf-8") == published
        for target in MAC
    )


def test_an_apply_deletes_folders_holding_only_caches_and_fails_on_other_leftovers(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    with (repo / ".gitignore").open("a") as ignore:
        ignore.write(".DS_Store\n.env\nnode_modules/\n.vscode/\n")
    skill(repo / "authoring", "solo")
    skill(repo / "skills", "solo")
    commit(repo)
    for path in (
        "authoring/retired/beta/__pycache__/beta.pyc",
        "authoring/content/gone/.DS_Store",
        "skills/retired/.DS_Store",
        "authoring/kept/.env",
        "authoring/solo/scripts/node_modules/dep.js",
    ):
        (repo / path).parent.mkdir(parents=True)
        (repo / path).write_text("ignored\n")
    (repo / "authoring/content/empty").mkdir()
    (repo / "authoring/linked/.vscode").mkdir(parents=True)
    (repo / "authoring/linked/.vscode/node_modules").symlink_to(home.parent)
    (repo / "authoring/fresh/draft").mkdir(parents=True)

    assert run(repo, home, "--dry-run").returncode == 0
    assert (repo / "authoring/retired").exists()
    applied = run(repo, home)
    assert (applied.returncode, applied.stdout) == (1, "")
    answer = json.loads(applied.stderr)
    assert answer["errors"] == [
        "installed, but authoring/kept holds only ignored files, such as "
        + "authoring/kept/.env; delete it once nothing in it is needed",
        "installed, but authoring/linked holds only ignored files, such as "
        + "authoring/linked/.vscode/node_modules; delete it once nothing in it is needed",
    ]
    assert ["add", "~/.claude/skills/solo"] in answer["changes"]
    assert {
        folder: (repo / folder).exists()
        for folder in (
            "authoring/retired",
            "authoring/content/gone",
            "skills/retired",
            "authoring/kept",
            "authoring/linked",
            "authoring/solo/scripts/node_modules",
            "authoring/content/empty",
            "authoring/fresh/draft",
        )
    } == {
        "authoring/retired": False,
        "authoring/content/gone": False,
        "skills/retired": False,
        "authoring/kept": True,
        "authoring/linked": True,
        "authoring/solo/scripts/node_modules": True,
        "authoring/content/empty": True,
        "authoring/fresh/draft": True,
    }


def test_an_apply_keeps_external_files_behind_a_category_symlink(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    retired = skill(repo / "authoring/retired", "gone")
    subprocess.run(["git", "add", "authoring"], cwd=repo, check=True)
    shutil.rmtree(retired.parent)
    with (repo / ".gitignore").open("a", encoding="utf-8") as ignore:
        ignore.write("/authoring/retired\n")
    cache = repo.parent / "external/personal/__pycache__/keep.pyc"
    cache.parent.mkdir(parents=True)
    cache.write_bytes(b"external cache")
    link = repo / "authoring/retired"
    link.symlink_to(cache.parents[2], target_is_directory=True)

    applied = run(repo, home)

    assert (applied.returncode, applied.stderr) == (0, "")
    assert link.is_symlink()
    assert cache.read_bytes() == b"external cache"
    assert all((home / target / "alpha/SKILL.md").is_file() for target in MAC)


def test_a_leftover_the_apply_cannot_delete_fails_once_the_install_ran(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    cache = repo / "authoring/retired/__pycache__"
    cache.mkdir(parents=True)
    (cache / "beta.pyc").write_text("ignored\n")
    locked = repo / "authoring/sealed/locked"
    locked.mkdir(parents=True)
    sealed_cache = locked.parent / "__pycache__/old.pyc"
    sealed_cache.parent.mkdir()
    sealed_cache.write_text("ignored\n")
    cache.chmod(0o500)
    locked.chmod(0o000)
    try:
        applied = run(repo, home)
    finally:
        cache.chmod(0o700)
        locked.chmod(0o700)
    assert (applied.returncode, applied.stdout) == (1, "")
    assert json.loads(applied.stderr)["errors"] == [
        "installed, but could not delete authoring/retired: Permission denied; "
        + "delete it by hand",
        "installed, but could not delete authoring/sealed: Permission denied; "
        + "delete it by hand",
    ]
    assert sealed_cache.is_file()
    assert all((home / target / "alpha/SKILL.md").is_file() for target in MAC)


def test_a_file_saved_after_the_prune_scan_survives(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    cache = repo / "authoring/retired/package/scripts/__pycache__"
    cache.mkdir(parents=True)
    (cache / "old.pyc").write_bytes(b"cache")
    saved = cache.parent / "new-work.txt"
    driver = repo / "scripts/save_during_prune.py"
    driver.write_text(
        """\
from pathlib import Path
import install_skills

rmtree = install_skills.shutil.rmtree
retired = install_skills.compile_skills.AUTHORING / "retired"

def save(path, *args, **kwargs):
    if Path(path).is_relative_to(retired):
        (retired / "package/scripts/new-work.txt").write_text(
            "work saved during cleanup\\n", encoding="utf-8"
        )
    return rmtree(path, *args, **kwargs)

install_skills.shutil.rmtree = save
raise SystemExit(install_skills.main())
""",
        encoding="utf-8",
    )

    applied = run(repo, home, script=driver.name)

    assert (applied.returncode, applied.stdout) == (1, "")
    assert saved.read_text(encoding="utf-8") == "work saved during cleanup\n"
    assert json.loads(applied.stderr)["errors"] == [
        "installed, but could not delete authoring/retired: Directory not empty; "
        + "delete it by hand"
    ]
    assert not cache.exists()
    assert all((home / target / "alpha/SKILL.md").is_file() for target in MAC)


def test_shallow_clone_is_refused(sandbox: tuple[Path, Path]) -> None:
    repo, home = sandbox
    shallow = repo.parent / "shallow"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", f"file://{repo}", str(shallow)],
        check=True,
    )
    refused = run(shallow, home, "--dry-run")
    assert refused.returncode == 1
    assert "git fetch --unshallow" in refused.stderr


def test_symlink_at_a_target_blocks_apply_and_fails_a_preview_too(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    elsewhere = skill(home / "elsewhere", "alpha")
    link = home / ".claude/skills/alpha"
    link.parent.mkdir(parents=True)
    link.symlink_to(elsewhere, target_is_directory=True)
    conflict = (
        "~/.claude/skills/alpha is a symlink or file; "
        "move it aside, then rerun: just install-skills"
    )

    blocked = run(repo, home)
    preview = run(repo, home, "--dry-run")

    assert (blocked.returncode, blocked.stdout) == (1, "")
    assert blocked.stderr == failed(conflict)
    assert not (home / ".agents").exists()
    assert (preview.returncode, preview.stdout) == (1, "")
    answer = json.loads(preview.stderr)
    assert answer["errors"] == [conflict]
    assert ["add", "~/.agents/skills/alpha"] in answer["changes"]


def test_linux_exclusion_and_inactive_mac_target(sandbox: tuple[Path, Path]) -> None:
    repo, home = sandbox
    skill(repo / "authoring/content", "apple-mail")
    preview = run(repo, home, "--profile", "linux", "--dry-run")
    assert preview.returncode == 0
    assert {a["name"] for a in report(preview)} == {"alpha"}
    assert run(repo, home, "--profile", "linux").returncode == 0
    assert not (home / ".agents").exists()
    assert not any((home / target / "apple-mail").exists() for target in LINUX)
    assert (home / ".codex/skills/alpha/SKILL.md").exists()


def test_target_parent_file_fails_before_any_copy(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    home.mkdir()
    (home / ".config").write_text("file", encoding="utf-8")
    result = run(repo, home, "--dry-run")
    assert result.returncode == 1
    assert "file ancestor" in result.stderr
    assert not (home / ".agents").exists()


def test_interrupted_swap_restores_previous_copy(tmp_path: Path) -> None:
    source = skill(tmp_path / "source", "alpha", "new")
    destination = skill(tmp_path / "home", "alpha", "old")
    original_rename = Path.rename

    def interrupt(path: Path, target: Path) -> Path:
        moved = original_rename(path, target)
        if path == destination:
            raise KeyboardInterrupt
        return moved

    with patch.object(Path, "rename", interrupt), pytest.raises(KeyboardInterrupt):
        replace(source, destination)
    assert (destination / "SKILL.md").read_text(encoding="utf-8") == "# alpha\n\nold\n"


def test_commands_install_and_only_published_ones_are_removed(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    text = '---\ndescription: "Review it"\n---\n\nshared command'
    source = command(repo, "review", text)
    commit(repo)
    foreign = home / ".claude/commands/foreign.md"
    foreign.parent.mkdir(parents=True)
    foreign.write_text("keep\n", encoding="utf-8")
    preview = report(run(repo, home, "--dry-run"))
    assert [
        (a["target"], a["name"], a["kind"]) for a in preview if a["name"] != "alpha"
    ] == [
        (".codex/skills", "review", "add"),
        (".gemini/config/skills", "review", "add"),
    ] + [(target, "review.md", "add") for target in COMMANDS]
    assert run(repo, home).returncode == 0
    assert all(
        (home / target / "review.md").read_text(encoding="utf-8") == text + "\n"
        for target in COMMANDS
    )
    assert all(
        (home / target / "review/SKILL.md").read_text(encoding="utf-8")
        == '---\nname: "review"\ndescription: "Review it"\n---\n\nshared command\n'
        for target in (".codex/skills", ".gemini/config/skills")
    )
    assert run(repo, home, "--check").returncode == 0
    (home / ".claude/commands/review.md").write_text("local edit\n", encoding="utf-8")
    source.unlink()
    assert run(repo, home).returncode == 0
    assert not any((home / target / "review.md").exists() for target in COMMANDS)
    assert not (home / ".codex/skills/review").exists()
    assert not (home / ".gemini/config/skills/review").exists()
    assert foreign.read_text(encoding="utf-8") == "keep\n"


def test_a_command_retired_from_authoring_commands_is_still_removed(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    old = repo / "authoring/commands/legacy.md"
    old.parent.mkdir(parents=True)
    old.write_text("legacy\n", encoding="utf-8")
    commit(repo)
    old.unlink()
    commit(repo)
    for target in COMMANDS:
        (home / target).mkdir(parents=True)
        (home / target / "legacy.md").write_text("legacy\n", encoding="utf-8")
    assert run(repo, home).returncode == 0
    assert not any((home / target / "legacy.md").exists() for target in COMMANDS)


def test_linux_codex_directory_holds_skills_beside_commands(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    command(repo, "review")
    commit(repo)
    assert run(repo, home, "--profile", "linux").returncode == 0
    assert sorted(path.name for path in (home / ".codex/skills").iterdir()) == [
        "alpha",
        "review",
    ]
    checked = run(repo, home, "--profile", "linux", "--check", "-v")
    assert (checked.returncode, checked.stdout) == (0, OK)
    assert "~/.codex/skills: 2 of 2 current\n" in checked.stderr


@pytest.mark.parametrize("profile", ["mac", "linux"])
def test_antigravity_directory_holds_skills_beside_commands_and_foreign_links(
    sandbox: tuple[Path, Path], profile: str
) -> None:
    repo, home = sandbox
    command(repo, "review")
    commit(repo)
    target = home / ".gemini/config/skills"
    target.mkdir(parents=True)
    (target / "omarchy").symlink_to(home / "elsewhere")
    assert run(repo, home, "--profile", profile).returncode == 0
    assert sorted(path.name for path in target.iterdir()) == [
        "alpha",
        "omarchy",
        "review",
    ]
    assert (target / "omarchy").is_symlink()
    checked = run(repo, home, "--profile", profile, "--check", "-v")
    assert (checked.returncode, checked.stdout) == (0, OK)
    assert "~/.gemini/config/skills: 2 of 2 current\n" in checked.stderr


def test_retired_command_targets_lose_only_published_commands(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    command(repo, "review")
    commit(repo)
    for target in RETIRED:
        (home / target).mkdir(parents=True)
        (home / target / "review.md").write_text("old\n", encoding="utf-8")
        (home / target / "mine.md").write_text("keep\n", encoding="utf-8")
    applied = run(repo, home, "--profile", "linux")
    assert applied.returncode == 0
    assert {("remove", target, "review.md") for target in RETIRED} <= {
        (a["kind"], a["target"], a["name"]) for a in report(applied)
    }
    for target in RETIRED:
        assert not (home / target / "review.md").exists()
        assert (home / target / "mine.md").read_text(encoding="utf-8") == "keep\n"
    assert run(repo, home, "--profile", "linux", "--check").returncode == 0


def test_retired_targets_reached_through_a_symlink_are_left_alone(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    command(repo, "review", "shared")
    commit(repo)
    # One links to a live target, the other to a checkout's command sources
    checkout = home / "checkout/commands"
    for directory in (home / ".claude/commands", checkout, home / ".codex"):
        directory.mkdir(parents=True)
    (checkout / "review.md").write_text("source\n", encoding="utf-8")
    (home / ".codex/prompts").symlink_to(home / ".claude/commands")
    (home / ".config/agents").mkdir(parents=True)
    (home / ".config/agents/commands").symlink_to(checkout)
    assert run(repo, home).returncode == 0
    assert run(repo, home).stdout == OK
    assert (home / ".claude/commands/review.md").read_text(encoding="utf-8") == (
        "shared\n"
    )
    assert (checkout / "review.md").read_text(encoding="utf-8") == "source\n"


def test_codex_skill_descriptions_follow_yaml_quoting(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    command(repo, "inner", '---\ndescription: Use "review"\n---\nbody')
    command(repo, "single", "---\ndescription: 'It''s here'\n---\nbody")
    command(repo, "escaped", '---\ndescription: "Say \\"hi\\""\n---\nbody')
    command(repo, "folded", "---\ndescription: >\n  long\n---\nbody")
    command(repo, "bare", "body")
    assert run(repo, home).returncode == 0
    headers = {
        name: (home / ".codex/skills" / name / "SKILL.md")
        .read_text(encoding="utf-8")
        .splitlines()[2]
        for name in ("inner", "single", "escaped", "folded", "bare")
    }
    assert headers == {
        "inner": 'description: "Use \\"review\\""',
        "single": 'description: "It\'s here"',
        "escaped": 'description: "Say \\"hi\\""',
        "folded": 'description: "folded"',
        "bare": 'description: "bare"',
    }


def test_a_command_named_like_a_skill_stops_before_writing(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    command(repo, "alpha")
    result = run(repo, home)
    assert (result.returncode, result.stdout) == (1, "")
    assert result.stderr == failed(
        "command 'alpha' has the same name as a skill; rename "
        "commands/alpha.md, then rerun: just install-skills"
    )
    assert not home.exists()


def test_a_codex_directory_linked_to_a_skill_target_stops_before_writing(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    (home / ".agents/skills").mkdir(parents=True)
    (home / ".codex").mkdir()
    (home / ".codex/skills").symlink_to(home / ".agents/skills")
    result = run(repo, home)
    assert (result.returncode, result.stdout) == (1, "")
    assert "~/.codex/skills is the same directory as ~/.agents/skills" in result.stderr
    assert list((home / ".agents/skills").iterdir()) == []


def test_apply_and_preview_answer_each_change_and_check_counts_each_target(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    skill(repo / "authoring/content", "beta")
    command(repo, "hello")
    commit(repo)
    changes = sorted(
        [["add", f"~/{target}/{name}"] for target in MAC for name in ("alpha", "beta")]
        + [["add", f"~/{target}/hello.md"] for target in COMMANDS]
        + [["add", "~/.codex/skills/hello"], ["add", "~/.gemini/config/skills/hello"]]
    )

    preview = run(repo, home, "-n")
    applied = run(repo, home)

    assert (preview.returncode, preview.stderr) == (0, "")
    assert (applied.returncode, applied.stderr) == (0, "")
    assert sorted(json.loads(preview.stdout)["changes"]) == changes
    assert applied.stdout == preview.stdout
    assert run(repo, home).stdout == OK
    shutil.rmtree(home / ".claude/skills/beta")

    checked = run(repo, home, "--check", "-v")

    assert (checked.returncode, checked.stdout) == (1, "")
    assert checked.stderr.endswith(
        failed(
            "1 installed entries differ from the checkout; run: just install-skills",
            changes=[["add", "~/.claude/skills/beta"]],
        )
    )
    assert "~/.claude/skills: 1 of 2 current\n" in checked.stderr
    assert "~/.claude/commands: 1 of 1 current\n" in checked.stderr


def test_an_apply_gives_up_with_75_when_another_holds_the_lock(
    sandbox: tuple[Path, Path],
) -> None:
    repo, home = sandbox
    lock = repo / ".git/install-skills.lock"
    with lock.open("w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        waited = run(repo, home, "--timeout", "1s")
        preview = run(repo, home, "--dry-run", "--timeout", "1s")

    assert (waited.returncode, waited.stdout) == (75, "")
    assert waited.stderr == failed(
        f"another run still holds {lock} after 1s",
        retry="just install-skills --profile mac --timeout 1s",
    )
    assert not home.exists()
    assert (preview.returncode, preview.stderr) == (0, ""), "a preview never waits"


def extra_source(repo: Path, name: str = "sample") -> Path:
    private = repo.parent / "skills-private"
    instruction_masters(private)
    (private / "extra-skills.toml").write_text(
        'directory = "../project/skills"\nrequired = ["sample"]\n', encoding="utf-8"
    )
    folder = repo.parent / "project/skills" / name
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: Example\n---\n# Example\n", encoding="utf-8"
    )
    return folder


@pytest.mark.parametrize(("profile", "targets"), [("mac", MAC), ("linux", LINUX)])
def test_extra_install_and_retirement(sandbox, profile, targets):
    repo, home = sandbox
    folder = extra_source(repo)
    old = extra_source(repo, "outdated")
    project = folder.parents[1]
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    skill(old / "references", "foreign")
    skill(project / "other", "unrelated")
    commit(project)
    args = ("--profile", profile, "--require-extra")
    preview = run(repo, home, *args, "--dry-run")
    assert preview.returncode == 0 and not home.exists()
    installed = run(repo, home, *args)
    assert installed.returncode == 0 and installed.stdout == preview.stdout
    assert run(repo, home, *args, "--check").stdout == OK
    for target in targets:
        assert (home / target / "sample/SKILL.md").read_bytes() == (
            folder / "SKILL.md"
        ).read_bytes()
        assert (home / target / "outdated/SKILL.md").is_file()
        skill(home / target, "foreign")
        skill(home / target, "unrelated")
    shutil.rmtree(old)
    commit(project)
    (folder / "note").write_text("new", encoding="utf-8")
    result = run(repo, home, *args)
    assert result.returncode == 0, result.stderr
    changes = json.loads(result.stdout)["changes"]
    assert [action for action, _ in changes] == ["update"] * len(targets) + [
        "remove"
    ] * len(targets)
    for target in targets:
        assert not (home / target / "outdated").exists()
        assert (home / target / "sample/note").read_text() == "new"
        for name in ("foreign", "unrelated"):
            assert (home / target / name / "SKILL.md").is_file()


@pytest.mark.parametrize(
    "case",
    [
        "public",
        "private",
        "command",
        "missing",
        "partial",
        "symlink",
        "invalid",
        "empty",
        "bad-config",
        "unconfigured",
    ],
)
def test_extra_errors_precede_writes(sandbox, case):
    repo, home = sandbox
    folder = extra_source(repo)
    private = repo.parent / "skills-private"
    config = private / "extra-skills.toml"
    if case == "public":
        extra_source(repo, "alpha")
    elif case == "private":
        skill(private / "authoring", "sample")
    elif case == "command":
        command(repo, "sample")
    elif case == "missing":
        shutil.rmtree(folder.parent)
    elif case == "partial":
        extra_source(repo, "other")
        shutil.rmtree(folder)
    elif case == "symlink":
        (folder / "link").symlink_to(repo)
    elif case == "invalid":
        (folder / "SKILL.md").write_text("bad")
    elif case == "empty":
        shutil.rmtree(folder)
    elif case == "bad-config":
        config.write_text("directory = []")
    else:
        config.unlink()
    for mode in ([], ["--dry-run"], ["--check"]):
        result = run(
            repo, home, *mode, *(["--require-extra"] if case == "unconfigured" else [])
        )
        assert result.returncode == 1 and result.stdout == "", result
        assert not json.loads(result.stderr.splitlines()[-1])["ok"]
        assert not home.exists()
