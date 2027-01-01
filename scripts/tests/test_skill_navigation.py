"""Exercise navigation with a compiled mode and both published route layouts."""

import json
import shutil
from pathlib import Path

import pytest
import skill_navigation as nav

BASE = 'demo-mode = {domains=["sdlc"], facets=["planning"], defines=["Wave"], aliases=["préparer"]}'
ROUTE = '"demo-mode/write" = {domains=["knowledge", "sdlc"], facets=["delivery"], uses=["Wave"]}'


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for directory in nav.GLOSSARIES:
        shutil.copytree(nav.ROOT / directory, tmp_path / directory)
    (tmp_path / nav.REGISTER).write_text(
        "| `plan:Wave` | `plan:Epic` | Group work | [Next step](../../skills/demo-mode/SKILL.md) · [Next step](../../skills/demo-mode/playbooks/write.md) |\n"
    )
    monkeypatch.setattr(nav, "ROOT", tmp_path)
    (tmp_path / nav.DOCS).mkdir(parents=True)
    (tmp_path / nav.INPUT).write_text(f"[entries]\n{BASE}\n{ROUTE}\n")
    for name in (
        "SKILL.md",
        "playbooks/write.md",
        "playbooks/plan/plan.md",
        "playbooks/.hidden",
    ):
        path = tmp_path / "skills/demo-mode" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            '---\ndescription: "First sentence. More detail."\n---\n# Next step\n'
        )
    return tmp_path


def run(capsys: pytest.CaptureFixture[str], *args: str, code: int = 0) -> dict:
    assert nav.main(list(args)) == code
    out, err = capsys.readouterr()
    assert not (out if code else err)
    result = json.loads(err if code else out)
    assert result["ok"] == (code == 0)
    return result


def test_build_and_check(root: Path, capsys: pytest.CaptureFixture[str]):
    page = root / nav.DOCS / "README.md"
    catalog = root / nav.DOCS / "catalog.json"
    changes = run(capsys, "-n")["changes"]
    assert run(capsys, "--check", code=1)["changes"] == changes
    assert not page.exists() and not catalog.exists()
    assert run(capsys)["changes"] == changes
    assert run(capsys, "--check") == run(capsys) == {"ok": True}
    payload = json.loads(catalog.read_text())
    assert payload["schema"] == 1
    base, plan, write = payload["entries"]
    assert base["procedure"] == ""
    assert "demo mode" in base["aliases"]
    assert plan == {
        "skill": "skills:demo-mode",
        "procedure": "plan",
        "domains": ["sdlc"],
        "facets": ["planning"],
        "defines": [],
        "uses": [],
        "aliases": [],
        "source": "skills/demo-mode/playbooks/plan/plan.md",
        "description": "First sentence. More detail.",
    }
    assert write["uses"] == ["Wave"] and write["facets"] == ["delivery"]
    assert (
        page.read_text().count(
            "[`demo-mode/write`](../../skills/demo-mode/playbooks/write.md)"
        )
        == 2
    )
    assert "préparer" in page.read_text()
    assert "Routes in `demo-mode`" in page.read_text()
    assert "[`plan`](../../skills/demo-mode/playbooks/plan/plan.md)" in page.read_text()
    page.write_text("stale")
    assert run(capsys, "--check", code=1)["changes"] == [
        ["update", "docs/skill-navigation/README.md"]
    ]
    assert page.read_text() == "stale"
    run(capsys)
    (root / plan["source"]).write_text('---\ndescription: "New."\n---\n')
    assert run(capsys, "--check", code=1)["changes"] == [
        ["update", "docs/skill-navigation/catalog.json"]
    ]


@pytest.mark.parametrize(
    ("rows", "error"),
    [
        ("", "missing skills"),
        (BASE + "\n" + BASE, "entries"),
        (BASE + '\n"demo-mode/write" = {defines=["wave"]}', "already defined"),
        (BASE + '\n"demo-mode/write" = {uses=["Lost"]}', "no definition"),
        (
            BASE.replace("Wave", "Decision log")
            + '\n"demo-mode/write" = {defines=["decision  LOG"]}',
            "already defined",
        ),
        (BASE + '\n"other/write" = {}', "unknown assignments"),
        (BASE + '\n"demo-mode/gone" = {}', "unknown assignments"),
        (BASE.replace('"sdlc"', '"sdlc","sdlc"'), "duplicate domains"),
        (BASE.replace("sdlc", "unknown"), "unknown domains"),
        (BASE.replace("sdlc", "knowledge"), "invalid SDLC facets"),
        (BASE.replace("planning", "unknown"), "invalid SDLC facets"),
        (BASE.replace('["préparer"]', '"word"'), "invalid aliases"),
        (BASE.replace('"préparer"', '"   "'), "invalid aliases"),
        (BASE.replace('"préparer"', '"test","Test"'), "duplicate aliases"),
        (BASE.replace('"préparer"', "7"), "invalid aliases"),
        (BASE.replace("defines", "define"), "known fields"),
        (BASE + '\n"demo-mode/write" = {source="skills/gone.md"}', "unknown source"),
        (
            BASE + '\n"demo-mode/write" = {source="skills/demo-mode/SKILL.md#gone"}',
            "unknown heading",
        ),
    ],
)
def test_refuses_bad_assignments(
    root: Path, capsys: pytest.CaptureFixture[str], rows: str, error: str
):
    (root / nav.INPUT).write_text(f"[entries]\n{rows}\n")
    assert error in run(capsys, code=1)["errors"][0]
    assert not (root / nav.DOCS / "README.md").exists()


def test_override_and_ownership(root: Path, capsys: pytest.CaptureFixture[str]):
    source = "skills/demo-mode/SKILL.md#next-step"
    (root / nav.INPUT).write_text(
        f'[entries]\n{BASE}\n"demo-mode/write" = {{source="{source}", domains=["knowledge"]}}\n'
    )
    write = nav.catalog()[-1]
    assert write.source == source and write.facets == []
    (root / "skills/demo-mode/playbooks/plan.md").touch()
    assert "Ambiguous route demo-mode/plan" in run(capsys, code=1)["errors"][0]


def test_same_route_different_modes(root: Path):
    other = root / "skills/other-mode"
    (other / "playbooks").mkdir(parents=True)
    for path in (other / "SKILL.md", other / "playbooks/write.md"):
        path.write_text('---\ndescription: "Another mode."\n---\n')
    with (root / nav.INPUT).open("a") as annotations:
        annotations.write('other-mode = {domains=["agents"]}\n')
    assert [r.skill for r in nav.catalog() if r.procedure == "write"] == [
        "skills:demo-mode",
        "skills:other-mode",
    ]


def test_corrupt_input_preserves_outputs(
    root: Path, capsys: pytest.CaptureFixture[str]
):
    run(capsys)
    page = root / nav.DOCS / "README.md"
    before = page.read_bytes()
    for path in (root / "skills/demo-mode/playbooks/write.md", root / nav.INPUT):
        path.write_bytes(b"\xff")
        assert str(path.name) in run(capsys, code=1)["errors"][0]
        assert page.read_bytes() == before


def test_matches_published_routes():
    import re

    import remote_skills

    expected = []
    for tiers in remote_skills.bullets_by_kind().values():
        for bullets in tiers.values():
            for bullet in bullets:
                name, *routes = re.findall(r"^ *- `([^`]+)`:", bullet, re.MULTILINE)
                expected.append(name)
                expected.extend(f"{name}/{route}" for route in routes)
    assert sorted(nav.published()) == sorted(expected)


def test_empty_owner_is_not_a_definition(
    root: Path, capsys: pytest.CaptureFixture[str]
):
    path = root / nav.INPUT
    path.write_text(path.read_text().replace("Wave", "SondeOntologieXYZ"))
    assert (
        "glossary definition for SondeOntologieXYZ" in run(capsys, code=1)["errors"][0]
    )


@pytest.mark.parametrize(
    ("filename", "before", "after", "error"),
    [
        ("01-taxonomy.md", "- Wave\n  - Def:", "- Wave\n  - Note:", "missing Def"),
        (
            "01-taxonomy.md",
            "- Wave\n",
            "- Wave\n  - Def: another sense\n- Wave\n",
            "duplicate meaning",
        ),
        (
            "02-ontology.md",
            "**Wave** contains at least one **Epic**",
            "**Wave** contains at least one **Task**",
            "missing relation",
        ),
        (
            "02-ontology.md",
            "**Wave** contains at least one **Epic**",
            "**Wave** contains at least one **Ghost**",
            "orphan",
        ),
        ("decisions.md", "Next step", "First sentence", "missing passage"),
        ("decisions.md", "playbooks/write.md", "SKILL.md", "distinct sources"),
    ],
)
def test_glossary_drift(
    root: Path, capsys: pytest.CaptureFixture[str], filename, before, after, error
):
    run(capsys)
    catalog = root / nav.DOCS / "catalog.json"
    original = catalog.read_bytes()
    path = root / "docs/ontology" / filename
    text = path.read_text()
    assert before in text
    path.write_text(text.replace(before, after))
    assert error in run(capsys, "--check", code=1)["errors"][0]
    assert original == catalog.read_bytes()


def test_homonyms_need_context(root: Path, capsys: pytest.CaptureFixture[str]):
    path = root / nav.INPUT
    original = path.read_text()
    path.write_text(original.replace("Wave", "Epic"))
    assert "ambiguous" in run(capsys, code=1)["errors"][0]
    path.write_text(original.replace("Wave", "plan:Epic"))
    run(capsys)
