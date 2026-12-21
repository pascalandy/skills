from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "gallery.py"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def make_run(tmp_path: Path, evidence: list[str]) -> Path:
    run_folder = tmp_path / "2026-12-06-1a2b3c4-r1"
    (run_folder / "shots").mkdir(parents=True)
    (run_folder / "flows").mkdir()
    (run_folder / "shots" / "export-01.png").write_bytes(b"png")
    (run_folder / "flows" / "export.mp4").write_bytes(b"mp4")
    record = {
        "run": run_folder.name,
        "commit": "1a2b3c4",
        "machine": "mini",
        "verdict": "ACCEPTED",
        "scenarios": [
            {
                "id": "export",
                "surface": "gui",
                "expected": "a <csv> file",
                "observed": "saved",
                "result": "pass",
                "evidence": evidence,
            }
        ],
        "findings": [],
        "untested": ["print"],
    }
    (run_folder / "qa.json").write_text(json.dumps(record))
    return run_folder


def test_the_gallery_shows_each_evidence_file_and_escapes_text(tmp_path: Path) -> None:
    run_folder = make_run(tmp_path, ["shots/export-01.png", "flows/export.mp4"])
    result = run(str(run_folder))
    target = run_folder / "index.html"
    assert (result.returncode, result.stderr) == (0, "")
    assert json.loads(result.stdout) == {
        "ok": True,
        "changes": [["write", str(target)]],
    }
    page = target.read_text()
    assert '<img src="shots/export-01.png"' in page
    assert '<video src="flows/export.mp4" controls' in page
    assert "a &lt;csv&gt; file" in page


def test_target_and_driver_are_visible_and_escaped(tmp_path: Path) -> None:
    folder = make_run(tmp_path, [])
    path = folder / "qa.json"
    record = json.loads(path.read_text())
    record.update(target="guest <one>", drivers="web & video")
    path.write_text(json.dumps(record))
    assert run(str(folder)).returncode == 0
    page = (folder / "index.html").read_text()
    assert "target: guest &lt;one&gt;" in page
    assert "drivers: web &amp; video" in page


def test_a_path_with_a_space_or_a_hash_is_quoted_in_links(tmp_path: Path) -> None:
    run_folder = make_run(tmp_path, ["shots/export-01.png"])
    (run_folder / "shots" / "S1 #1.png").write_bytes(b"png")
    record = json.loads((run_folder / "qa.json").read_text())
    record["scenarios"][0]["evidence"] = ["shots/S1 #1.png"]
    (run_folder / "qa.json").write_text(json.dumps(record))
    assert run(str(run_folder)).returncode == 0
    page = (run_folder / "index.html").read_text()
    assert '<img src="shots/S1%20%231.png"' in page
    assert "<figcaption>shots/S1 #1.png</figcaption>" in page


def test_a_dry_run_writes_nothing(tmp_path: Path) -> None:
    run_folder = make_run(tmp_path, ["shots/export-01.png"])
    result = run("--dry-run", str(run_folder))
    assert result.returncode == 0
    assert not (run_folder / "index.html").exists()


def test_missing_or_outside_evidence_fails_and_writes_nothing(tmp_path: Path) -> None:
    run_folder = make_run(tmp_path, ["shots/missing.png", "../qa.json"])
    result = run(str(run_folder))
    assert (result.returncode, result.stdout) == (1, "")
    assert json.loads(result.stderr.splitlines()[-1])["errors"] == [
        f"scenario export: evidence shots/missing.png is missing from {run_folder}",
        "scenario export: evidence ../qa.json must be a path inside the run folder",
    ]
    assert not (run_folder / "index.html").exists()


def test_a_run_folder_without_qa_json_fails(tmp_path: Path) -> None:
    result = run(str(tmp_path))
    assert result.returncode == 1
    assert (
        "write qa.json first" in json.loads(result.stderr.splitlines()[-1])["errors"][0]
    )


def test_a_usage_error_answers_with_the_help_command() -> None:
    result = run("--typo")
    assert (result.returncode, result.stdout) == (2, "")
    assert json.loads(result.stderr.splitlines()[-1])["help"] == "gallery.py --help"
