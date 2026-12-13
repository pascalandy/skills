"""The record-only review must cover the entire PR, including earlier commits."""

import json
import subprocess
from pathlib import Path


def test_record_review_rejects_a_hidden_code_change(tmp_path: Path) -> None:
    sop = Path(__file__).resolve().parents[2] / "playbooks/nachos/sop/cook-run.md"
    section = sop.read_text(encoding="utf-8").split("### Record review\n", 1)[1]
    check = section.split("```bash\n", 1)[1].split("\n```", 1)[0]
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.invalid")
    git("config", "commit.gpgsign", "false")
    git("commit", "--allow-empty", "-qm", "trunk")
    trunk = git("rev-parse", "HEAD")
    origin = tmp_path / "origin.git"
    git("init", "--bare", "-q", "-b", "main", str(origin))
    git("remote", "add", "origin", str(origin))
    git("push", "-q", "origin", "main")
    git("fetch", "-q", "origin")
    git("remote", "set-head", "origin", "-a")
    git("switch", "-q", "-c", "record")

    relay = tmp_path / "relay.json"
    relay.write_text('{"verdict":"REJECTED"}\n', encoding="utf-8")
    blob = git("hash-object", "--no-filters", str(relay))
    metadata = tmp_path / "pr.json"
    url = "https://example.invalid/pull/1"

    def commit_copy() -> None:
        (repo / "run.json").write_bytes(relay.read_bytes())
        git("add", "run.json")
        git("commit", "-qm", "copy record")

    def check_copy(base: str) -> int:
        head = git("rev-parse", "HEAD")
        pr = {
            "url": url,
            "headRefOid": head,
            "baseRefName": "main",
            "closingIssuesReferences": [],
        }
        metadata.write_text(json.dumps(pr), encoding="utf-8")
        return subprocess.run(
            [
                "bash",
                "-c",
                check,
                "record-review",
                base,
                head,
                "main",
                url,
                str(metadata),
                "run.json",
                str(relay),
                blob,
            ],
            cwd=repo,
            check=False,
        ).returncode

    commit_copy()
    assert check_copy(trunk) == 0
    git("switch", "-q", "-c", "mixed", trunk)
    (repo / "app.py").write_text("enabled = True\n", encoding="utf-8")
    git("add", "app.py")
    git("commit", "-qm", "change behavior")
    intermediate = git("rev-parse", "HEAD")
    commit_copy()
    assert check_copy(intermediate) != 0

    git("replace", "HEAD", "record")
    assert check_copy(trunk) != 0
