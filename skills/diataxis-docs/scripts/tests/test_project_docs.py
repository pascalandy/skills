"""Exercise the installed interface in disposable projects."""

import json
import subprocess
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

SCRIPT = Path(__file__).resolve().parents[1] / "project_docs.py"
REF = SCRIPT.parents[1] / "references"
CASES = json.loads((REF / "north-star.cases.json").read_text(encoding="utf-8"))
SCHEMA = REF / "qa.schema.json"
BUSINESS = "docs/north-star/1-business-case.md"


def run(root: Path, *args: str, code: int = 0) -> dict:
    result = subprocess.run(
        ["uv", "run", str(SCRIPT), *args, str(root)],
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert result.returncode == code, result
    if code:
        assert not result.stdout and "Traceback" not in result.stderr
        answer = json.loads(result.stderr.splitlines()[-1])
        assert answer["errors"]
    else:
        assert len(result.stdout.splitlines()) == 1
        answer = json.loads(result.stdout)
    assert answer["ok"] is (code == 0)
    return answer


def put(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def snapshot(root: Path) -> dict:
    return {
        p: (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
        for p in root.rglob("*")
    }


@pytest.fixture
def project(tmp_path: Path) -> Path:
    put(tmp_path / "docs/INDEX.md", "# Project")
    put(tmp_path / "docs/qa/INDEX.md", "# Tests")
    put(tmp_path / "docs/qa/qa.schema.json", SCHEMA.read_text(encoding="utf-8"))
    return tmp_path


@pytest.mark.parametrize("case", CASES["cases"], ids=lambda case: case["name"])
def test_contract(project: Path, case: dict) -> None:
    for name, text in (CASES["base"] | case["set"]).items():
        if text is not None:
            put(project / "docs/north-star" / name, text)
    result = run(project, code=int(bool(case["problems"])))
    assert result["problems"] == case["problems"]
    assert result["approved"] is case["approved"]


@pytest.mark.parametrize("language,heading", [("en", "Problem"), ("fr", "Problème")])
def test_init_and_check_do_not_overwrite(
    tmp_path: Path, language: str, heading: str
) -> None:
    args = ("--init", "--language", language)
    preview = run(tmp_path, *args, "-vn")
    assert snapshot(tmp_path) == {}
    assert run(tmp_path, *args) == preview
    assert f"## {heading}\n" in (tmp_path / BUSINESS).read_text(encoding="utf-8")
    docs = tmp_path / "docs"
    assert {path.name for path in docs.iterdir()} == {
        "INDEX.md",
        "north-star",
        "qa",
        "how-to",
        "reference",
        "tutorial",
    }
    put(docs / "INDEX.md", "custom")
    put(docs / "north-star/2-vision.md", CASES["base"]["2-vision.md"])
    before = snapshot(tmp_path)
    assert run(tmp_path, "--init")["changes"] == []
    result = run(tmp_path)
    assert not result["approved"] and result["problems"] == []
    assert result["statuses"]["2-vision.md"] == "approved"
    assert snapshot(tmp_path) == before


def test_multiple_subjects_share_project_pages(tmp_path: Path) -> None:
    run(tmp_path, "--init", "--subject=billing", "--subject", "search")
    docs = tmp_path / "docs"
    assert not (docs / "reference").exists()
    for name in ("billing", "search"):
        assert (docs / name / "reference").is_dir()
        assert not (docs / name / "north-star").exists()
        assert f"({name}/INDEX.md)" in (docs / "INDEX.md").read_text(encoding="utf-8")
    assert run(tmp_path)["problems"] == []


def test_bad_options_and_symlink(tmp_path: Path) -> None:
    for args in (
        ("--ini",),
        ("--language=en",),
        ("--init", "--subject=qa", "--subject=../away"),
    ):
        assert run(tmp_path, *args, code=2)["help"].endswith(" --help")
    (tmp_path / "docs").symlink_to(tmp_path, target_is_directory=True)
    result = run(tmp_path, "--init", code=1)
    assert "symlink" in result["errors"][0] and result["changes"] == []


def test_retired_locations_are_read_only(project: Path) -> None:
    retired = [
        "docs/explanation",
        "docs/search/explanation",
        "docs/ideas",
        "docs/archive",
        "docs/search/legacy/explanation",
        "docs/search/legacy/ideas",
        "docs/search/legacy/archive",
        "plan",
    ]
    for name in retired:
        put(project / name / "keep.md", "unique")
    put(project / "docs/plan/waves/W01.json", "Brigade owns this")
    put(project / "docs/glossary/README.md", "the glossary has its own checker")
    put(project / "other/archive/keep.md", "outside docs")
    (project / "docs/other").symlink_to(project / "other", target_is_directory=True)
    (project / "docs/search/ideas").symlink_to(
        project / "other", target_is_directory=True
    )
    before = snapshot(project)
    result = run(project, code=1)
    assert sorted(
        line.split(":")[0]
        for line in result["errors"]
        if ": retired directory." in line
    ) == sorted(retired)
    assert len(result["errors"]) == len(retired) + 3
    assert snapshot(project) == before


@pytest.fixture
def complete(project: Path) -> Path:
    for name, text in CASES["base"].items():
        put(project / "docs/north-star" / name, text)
    return project


@pytest.mark.parametrize(
    "name",
    [
        "docs",
        "docs/INDEX.md",
        "docs/north-star",
        BUSINESS,
        "docs/north-star/decisions",
        "docs/north-star/decisions/D001-csv-export.md",
        "docs/qa",
        "docs/qa/INDEX.md",
        "docs/qa/qa.schema.json",
    ],
)
def test_check_refuses_symlinks(complete: Path, name: str) -> None:
    example = next(
        case
        for case in CASES["cases"]
        if case["name"] == "complete, with a decision and its index"
    )
    for file, text in example["set"].items():
        put(complete / "docs/north-star" / file, text)
    path = complete / name
    target = path.rename(complete / "elsewhere")
    path.symlink_to(target, target_is_directory=target.is_dir())
    if name == "docs":
        (target / "archive").mkdir()
    if name.endswith("qa.schema.json"):
        put(target, "{}")
    result = run(complete, code=1)
    assert result["approved"] is (name.startswith("docs/qa") or name == "docs/INDEX.md")
    assert len(result["errors"]) == 1
    assert result["errors"][0].startswith(f"{name}: symlink")


def test_decision_exclusions_precede_symlink_check(complete: Path) -> None:
    folder = complete / "docs/north-star/decisions"
    folder.mkdir()
    for name in ("INDEX.md", ".hidden"):
        (folder / name).symlink_to(complete / BUSINESS)
    (folder / ".cache/archive").mkdir(parents=True)
    assert run(complete)["approved"]


def test_qa_ignores_dot_entries(complete: Path) -> None:
    put(complete / "docs/qa/.DS_Store", "metadata")
    put(complete / "docs/qa/area/.hidden/archive/test.yml", "invalid")
    assert run(complete)["approved"]


def test_decisions_must_be_a_directory(complete: Path) -> None:
    put(complete / "docs/north-star/decisions", "file")
    result = run(complete, code=1)
    assert result["problems"] == [["not-directory", "decisions", ""]]
    assert not result["approved"]


@pytest.mark.parametrize("separator", ["\r", "\x85", "\u2028"])
def test_only_lf_starts_a_heading(complete: Path, separator: str) -> None:
    page = "2-vision.md"
    text = CASES["base"][page].replace(
        "## Destination", f"text{separator}## Destination"
    )
    put(complete / "docs/north-star" / page, text)
    assert run(complete, code=1)["problems"] == [
        ["missing-section", page, "destination"]
    ]


@pytest.mark.parametrize("content", ["", "  \n\t", "example"])
def test_fence_needs_nonblank_content(complete: Path, content: str) -> None:
    page = "2-vision.md"
    text = CASES["base"][page].replace(
        "The report starts itself.", f"~~~text\n{content}\n~~~"
    )
    put(complete / "docs/north-star" / page, text)
    expected = [] if content.strip() else [["empty-section", page, "destination"]]
    assert run(complete, code=int(bool(expected)))["problems"] == expected


def test_published_example_and_schema(complete: Path) -> None:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    example = (
        (REF / "test-procedures.md")
        .read_text(encoding="utf-8")
        .split("```yaml\n")[1]
        .split("```")[0]
    )
    first = yaml.safe_load(example)["tests"][0]
    assert first["id"] == "search-match"
    assert first["expected"] == [
        "The list shows one result, Tea.",
        "The browser address ends with /search?q=Tea.",
    ]
    put(complete / "docs/qa/catalog/search.yml", example)
    assert run(complete)["approved"]


TEST = {"id": "find", "steps": ["Search for tea."], "expected": ["Tea appears."]}
PROCEDURE = {"goal": "Search", "environment": "Local", "tests": [TEST]}


@pytest.mark.parametrize(
    "patch",
    [
        {"result": "pass"},
        {"tests": [TEST | {"evidence": "link"}]},
        {"tests": [TEST | {"approval": True}]},
        {"tests": []},
        {"tests": [TEST] * 13},
        {"tests": [TEST | {"steps": []}]},
        {"tests": [TEST | {"expected": "Tea appears."}]},
        {"tests": [TEST | {"expected": []}]},
        {"tests": [TEST | {"expected": ["Tea appears.", " "]}]},
        {"goal": " "},
        {"tests": [TEST | {"id": "Bad_ID"}]},
    ],
)
def test_closed_schema(patch: dict) -> None:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert not Draft202012Validator(schema).is_valid(PROCEDURE | patch)


def test_links_and_cycles(complete: Path) -> None:
    tests = [
        TEST | {"after": ["clear", "missing"], "requirement": "R-01"},
        TEST | {"id": "clear", "after": ["find"], "requirement": "R-0"},
    ]
    put(complete / "docs/qa/search.yml", yaml.safe_dump(PROCEDURE | {"tests": tests}))
    put(complete / "docs/qa/shop/find.yml", yaml.safe_dump(PROCEDURE))
    answer = run(complete, code=1)
    assert answer["approved"]  # The north-star verdict stays independent.
    errors = "\n".join(answer["errors"])
    for message in (
        "unknown predecessor missing",
        "cycle:",
        "unknown requirement R-0.",
        "duplicate test find",
    ):
        assert message in errors
    assert "unknown requirement R-01" not in errors


def test_requirement_bullets_with_punctuation(complete: Path) -> None:
    business = CASES["base"]["1-business-case.md"].replace(
        "- **R-01**", "- **R-01.** Export.\n- FR-25: Filter.\n- `EXP.3`."
    )
    put(complete / BUSINESS, business)
    tests = [
        TEST | {"id": f"check-{i}", "requirement": requirement}
        for i, requirement in enumerate(("R-01", "FR-25", "EXP.3"))
    ]
    put(complete / "docs/qa/search.yml", yaml.safe_dump(PROCEDURE | {"tests": tests}))
    assert run(complete)["approved"]


def test_plain_word_is_not_a_requirement_id(complete: Path) -> None:
    put(
        complete / BUSINESS,
        CASES["base"]["1-business-case.md"].replace("**R-01** ", ""),
    )
    test = TEST | {"requirement": "Export"}
    put(complete / "docs/qa/search.yml", yaml.safe_dump(PROCEDURE | {"tests": [test]}))
    error = run(complete, code=1)["errors"][0]
    assert "unknown requirement Export" in error
    assert "1-business-case.md" in error and "- **R-01**" in error


@pytest.mark.parametrize(
    "item", ["2 files", "1.1 files", "**2** files", "RÉ-01 Export", "R-1\u0660 Export"]
)
def test_non_ids_do_not_create_duplicates(complete: Path, item: str) -> None:
    business = CASES["base"]["1-business-case.md"].replace(
        "- **R-01**", f"  - {item}\n  - {item}\n- **R-01**"
    )
    put(complete / BUSINESS, business)
    assert run(complete)["approved"]


@pytest.mark.parametrize(
    ("bullet", "requirement"),
    [
        ("-\u00a0**R-01**\u00a0:", "R-01"),
        ("-\u202f**R-01**\u202f:", "R-01"),
        ("- **R-01 :**", "R-01"),
        ("- **R-01\u00a0:**", "R-01"),
        ("- **R-01\u202f:**", "R-01"),
        ("- **1.1**", "1.1"),
        ("- `1.1` :", "1.1"),
    ],
)
def test_requirement_id_forms(complete: Path, bullet: str, requirement: str) -> None:
    business = CASES["base"]["1-business-case.md"].replace("- **R-01**", bullet)
    put(complete / BUSINESS, business)
    test = TEST | {"requirement": requirement}
    put(complete / "docs/qa/search.yml", yaml.safe_dump(PROCEDURE | {"tests": [test]}))
    assert run(complete)["approved"]


@pytest.mark.parametrize(
    "bullet",
    [
        "- **R-01**",
        "- **R-01**\u00a0:",
        "- **R-01**\u202f:",
        "- **R-01 :**",
        "- **R-01\u00a0:**",
        "- **R-01\u202f:**",
    ],
)
def test_duplicate_requirement_id(complete: Path, bullet: str) -> None:
    business = CASES["base"]["1-business-case.md"].replace(
        "- **R-01**", f"- R-01: Filter.\n{bullet}"
    )
    put(complete / BUSINESS, business)
    result = run(complete, code=1)
    assert result["approved"]
    assert result["errors"][0].startswith(f"{BUSINESS}: duplicate requirement R-01.")


def test_requirement_links_ignore_examples_and_other_sections(complete: Path) -> None:
    business = CASES["base"]["1-business-case.md"].replace(
        "## Requirements",
        "- **R-02** Elsewhere.\n## Exigences\n<!--\n- **R-02** Hidden.\n-->\n~~~\n- **R-02** Sample.\n~~~",
    )
    put(complete / BUSINESS, business)
    put(
        complete / "docs/qa/search.yml",
        yaml.safe_dump(PROCEDURE | {"tests": [TEST | {"requirement": "R-02"}]}),
    )
    assert "unknown requirement R-02" in run(complete, code=1)["errors"][0]


def test_malformed_procedures_and_schema_drift(complete: Path) -> None:
    qa = complete / "docs/qa"
    put(qa / "qa.schema.json", "{}")
    put(qa / "duplicate.yml", "goal: a\ngoal: b\n")
    put(qa / "extra.yml", yaml.safe_dump(PROCEDURE | {"result": "pass"}))
    put(qa / "broken.yml", "[")
    (qa / "bytes.yml").write_bytes(b"\xff")
    put(qa / "screenshot.png", "evidence")
    result = run(complete, code=1)
    errors = "\n".join(result["errors"])
    for message in (
        "schema differs",
        "duplicate key",
        "result",
        "broken.yml",
        "expected UTF-8",
        "screenshot.png",
    ):
        assert message in errors


def test_many_qa_errors_keep_a_bounded_summary(complete: Path) -> None:
    for number in range(220):
        put(complete / f"docs/qa/old/run-{number:03}.md", "record")
    put(complete / "docs/ideas/note.md", "keep")
    before = snapshot(complete)
    answer = run(complete, code=1)
    assert answer["approved"]
    assert len(answer["errors"]) == 8
    assert "run-000.md" in answer["errors"][0]
    assert "214 more" in answer["errors"][-1]
    assert "--verbose" in answer["errors"][-1]
    assert "docs/ideas: retired directory" in answer["errors"][-2]
    result = subprocess.run(
        ["uv", "run", str(SCRIPT), "--verbose", str(complete)],
        capture_output=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert result.returncode == 1 and not result.stdout
    assert "run-219.md" in result.stderr
    assert json.loads(result.stderr.splitlines()[-1]) == answer
    assert snapshot(complete) == before


def test_conflict_late_in_setup_refuses_before_writing(tmp_path: Path) -> None:
    put(tmp_path / "docs/reference", "existing file blocks a directory")
    before = snapshot(tmp_path)
    for args in (("--init", "--dry-run"), ("--init",)):
        result = run(tmp_path, *args, code=1)
        assert "docs/reference" in result["errors"][0]
        assert result["changes"] == []
        assert snapshot(tmp_path) == before


def test_valid_french_requirement_and_same_file_cycle(complete: Path) -> None:
    business = CASES["base"]["1-business-case.md"].replace(
        "## Requirements", "## Exigences"
    )
    put(complete / BUSINESS, business)
    path = complete / "docs/qa/find.yml"
    test = TEST | {"requirement": "R-01"}
    put(path, yaml.safe_dump(PROCEDURE | {"tests": [test]}))
    assert run(complete)["approved"]
    put(path, yaml.safe_dump(PROCEDURE | {"tests": [test, test | {"after": ["find"]}]}))
    errors = "\n".join(run(complete, code=1)["errors"])
    assert "duplicate test find" in errors
    assert "cycle: find -> find" in errors


def test_more_than_twelve_files_need_areas(complete: Path) -> None:
    folder = complete / "docs/qa"
    for index in range(13):
        put(
            folder / f"goal-{index}.yml",
            yaml.safe_dump(PROCEDURE | {"tests": [TEST | {"id": f"test-{index}"}]}),
        )
    assert "group more than 12" in run(complete, code=1)["errors"][0]
    (folder / "area").mkdir()
    for path in folder.glob("*.yml"):
        path.rename(folder / "area" / path.name)
    assert run(complete)["approved"]
