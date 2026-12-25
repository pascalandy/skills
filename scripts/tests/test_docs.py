"""Behavioral tests for generated docs/INDEX.md and permanent documentation checks."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import check_docs
import docs_index
import pytest
from conftest import commit

ROOT = Path(__file__).resolve().parents[2]


def test_iter_lines_closes_fences_only_on_matching_delimiter(tmp_path: Path) -> None:
    page = tmp_path / "page.md"
    page.write_text(
        "````markdown\n```\ninside\n````\nafter\n~~~\n```\nstill inside\n~~~\n",
        encoding="utf-8",
    )

    assert [(number, fenced) for number, _, fenced in check_docs.iter_lines(page)] == [
        (2, True),
        (3, True),
        (5, False),
        (7, True),
        (8, True),
    ]


def test_docs_index_generates_page_type_sections_and_rejects_unclassified(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    docs = tmp_path / "docs"
    for relative, body in (
        ("AGENTS.md", "# Docs\n"),
        ("guide/README.md", "# English guide\n\nWalkthrough for chats.\n"),
        ("guide/01-start.md", "# Start\n\nChapter one.\n"),
        ("how-to/release.md", "# Publish a release\n\nRun locally.\n"),
        (
            "reference/checks.md",
            "# Checks\n\nRuleset | details with [link](../how-to/release.md).\n",
        ),
        ("explanation/why.md", "# Why JSON\n\nDesign tradeoffs.\n"),
        (
            "cookbooks/demo.yml",
            'schema_version: 1\nid: "demo"\ntitle: "Demo flow"\ngoal: "Run safely."\n',
        ),
        (
            "cookbooks/cookbook.schema.json",
            '{"title": "Cookbook schema", "description": "Validates cookbooks."}\n',
        ),
        ("references/remote-skills.md", "# Moved\n\nRead the new URL.\n"),
        ("ideas/references/old/README.md", "# Old archive\n\nKept for history.\n"),
        ("ideas/references/old/sources/raw.md", "# Raw\n"),
    ):
        target = docs / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")

    monkeypatch.setattr(docs_index, "DOCS", docs)
    assert docs_index.main(["--check"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert json.loads(err)["changes"] == [["add", "docs/INDEX.md"]]
    assert not (docs / "INDEX.md").exists()

    assert docs_index.main([]) == 0
    out, err = capsys.readouterr()
    assert err == ""
    assert json.loads(out) == {"ok": True, "changes": [["add", "docs/INDEX.md"]]}

    rendered = (docs / "INDEX.md").read_text(encoding="utf-8")
    assert "## Tutorials" in rendered
    assert "[English guide](guide/README.md)" in rendered
    assert "01-start.md" not in rendered
    assert "raw.md" not in rendered
    assert "[Publish a release](how-to/release.md)" in rendered
    assert "[Demo flow](cookbooks/demo.yml)" in rendered
    assert (
        "[Checks](reference/checks.md) | Ruleset \\| details with link. |" in rendered
    )
    assert "[Why JSON](explanation/why.md)" in rendered
    assert "[Old archive](ideas/references/old/README.md)" in rendered
    assert "## Moved pages" in rendered
    assert "[Moved](references/remote-skills.md)" in rendered

    assert docs_index.main(["--check"]) == 0
    out, _ = capsys.readouterr()
    assert json.loads(out) == {"ok": True}

    (docs / "stray.md").write_text("# Stray\n", encoding="utf-8")
    (docs / "references/stray.md").write_text("# Stray\n", encoding="utf-8")
    assert docs_index.main(["--check"]) == 1
    _, err = capsys.readouterr()
    error = json.loads(err)["errors"][0]
    assert "docs/stray.md" in error
    assert "docs/references/stray.md" in error


def test_links_and_anchors_catch_missing_files_and_missing_headings(
    tmp_path: Path,
) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/my page.md").write_text(
        "# My Page\n\n## Setup\n\n## Setup\n", encoding="utf-8"
    )
    (tmp_path / "README.md").write_text(
        "[ok](docs/my%20page.md#setup), [dup](docs/my%20page.md#setup-1), "
        "[bad-anchor](docs/my%20page.md#missing), [gone](docs/gone.md#part), "
        "[web](https://example.com), `[code](nope.md)`.\n",
        encoding="utf-8",
    )
    (tmp_path / "AGENTS.md").write_text(
        "[missing-local](#nope) and [self](#top).\n# Top\n", encoding="utf-8"
    )
    (tmp_path / "docs/archive/sources").mkdir(parents=True)
    (tmp_path / "docs/archive/sources/copied.md").write_text(
        "[origin](../../SKILL.md)\n", encoding="utf-8"
    )

    assert check_docs.check_links_and_anchors(tmp_path) == [
        "README.md:1: links to missing heading #missing in docs/my page.md; update the anchor",
        "README.md:1: links to docs/gone.md#part, which does not exist; fix or remove the link",
        "AGENTS.md:1: links to missing heading #nope in AGENTS.md; update the anchor",
    ]


def test_native_markdown_rejects_wikilinks_and_legacy_frontmatter(
    tmp_path: Path,
) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/legacy.md").write_text(
        "---\nschema_version: 3\ntags:\n  - area/ea\n---\n\n"
        "See [[other]] and `[[code-ok]]`.\n```text\n[[fenced-ok]]\n```\n",
        encoding="utf-8",
    )

    assert check_docs.check_native_markdown(tmp_path) == [
        "docs/legacy.md: carries legacy Wiki Map frontmatter; remove non-native metadata keys",
        "docs/legacy.md:7: uses wikilink [[other]]; replace with a relative Markdown link",
    ]


def test_reachability_reports_orphan_docs_and_cookbooks(tmp_path: Path) -> None:
    (tmp_path / "docs/how-to").mkdir(parents=True)
    (tmp_path / "docs/cookbooks").mkdir(parents=True)
    (tmp_path / "README.md").write_text("[Index](docs/INDEX.md)\n", encoding="utf-8")
    (tmp_path / "docs/INDEX.md").write_text(
        "[Reached](how-to/ok.md)\n", encoding="utf-8"
    )
    (tmp_path / "docs/AGENTS.md").write_text("# Docs rules\n", encoding="utf-8")
    (tmp_path / "docs/how-to/ok.md").write_text("# Ok\n", encoding="utf-8")
    (tmp_path / "docs/how-to/orphan.md").write_text("# Orphan\n", encoding="utf-8")
    (tmp_path / "docs/cookbooks/orphan.yml").write_text("id: x\n", encoding="utf-8")

    assert check_docs.check_reachability(tmp_path) == [
        "docs/cookbooks/orphan.yml: unreachable from README.md, AGENTS.md, docs/INDEX.md; link it or run just docs-index",
        "docs/how-to/orphan.md: unreachable from README.md, AGENTS.md, docs/INDEX.md; link it or run just docs-index",
    ]


def test_deleted_skill_mentions_skip_routes_and_plain_words(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path)], check=True)
    for page in (
        "skills/plan/SKILL.md",
        "skills/cass/SKILL.md",
        "skills/html-mode/playbooks/plan.md",
        "skills/andy-mode/playbooks/cass.md",
    ):
        (tmp_path / page).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / page).touch()
    commit(tmp_path)
    (tmp_path / "skills/plan/SKILL.md").unlink()
    commit(tmp_path)
    (tmp_path / "skills/cass/SKILL.md").unlink()
    (tmp_path / "README.md").write_text(
        "Run `plan` first.\n"
        "Run `html-mode ; plan`, then make a plan.\n"
        "The `andy-mode` routes `cass` and `qmd` need a computer.\n"
        "Run `plan` first, then use `html-mode`.\n"
        "```text\n"
        "plan\n"
        "```\n",
        encoding="utf-8",
    )
    (tmp_path / "docs/guide").mkdir(parents=True)
    (tmp_path / "docs/guide/01-start.md").write_text("Try `cass`.\n", encoding="utf-8")

    assert check_docs.check_deleted_skills(tmp_path) == [
        "README.md:1: names `plan`, a deleted skill; name what replaced it, or its route as `<mode> ; plan`",
        "README.md:4: names `plan`, a deleted skill; name what replaced it, or its route as `<mode> ; plan`",
        "README.md:6: names `plan`, a deleted skill; name what replaced it, or its route as `<mode> ; plan`",
        "docs/guide/01-start.md:1: names `cass`, a deleted skill; name what replaced it, or its route as `<mode> ; cass`",
    ]


def test_just_recipe_parser_matches_just_dump_and_flags_unknown_recipes(
    tmp_path: Path,
) -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith("JUST_")} | {
        "HOME": str(ROOT / ".no-home")
    }
    dumped = json.loads(
        subprocess.run(
            [
                "just",
                "--justfile",
                str(ROOT / "justfile"),
                "--dump",
                "--dump-format",
                "json",
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    expected = set(dumped["recipes"]) | set(dumped.get("aliases", {}))
    assert check_docs.justfile_recipes(ROOT) == expected

    (tmp_path / "justfile").write_text(
        "alias c := check\ncheck *args:\n    @echo ok\n", encoding="utf-8"
    )
    (tmp_path / "README.md").write_text(
        "Run `just check`, `just c`, `just merge`, and `just nonexistent`.\n"
        "```sh\njust missing-in-block --flag\n```\n",
        encoding="utf-8",
    )

    (tmp_path / "docs/cookbooks").mkdir(parents=True)
    (tmp_path / "docs/cookbooks/demo.yml").write_text(
        'command_template: "just bad-first-recipe"\n'
        "check: 'just bad-single-quoted'\n"
        'action: "just check && just bad-cookbook-recipe"\n',
        encoding="utf-8",
    )

    assert check_docs.check_just_recipes(tmp_path) == [
        "README.md:1: references unknown recipe `just nonexistent`; update the doc or add the recipe to justfile",
        "README.md:3: references unknown recipe `just missing-in-block`; update the doc or add the recipe to justfile",
        "docs/cookbooks/demo.yml:1: references unknown recipe `just bad-first-recipe`; update the cookbook or add the recipe to justfile",
        "docs/cookbooks/demo.yml:2: references unknown recipe `just bad-single-quoted`; update the cookbook or add the recipe to justfile",
        "docs/cookbooks/demo.yml:3: references unknown recipe `just bad-cookbook-recipe`; update the cookbook or add the recipe to justfile",
    ]


def test_cookbook_validator_catches_duplicate_keys_schema_errors_and_bad_refs(
    tmp_path: Path,
) -> None:
    cookbooks = tmp_path / "docs/cookbooks"
    cookbooks.mkdir(parents=True)
    schema_text = (ROOT / "docs/cookbooks/cookbook.schema.json").read_text(
        encoding="utf-8"
    )
    (cookbooks / "cookbook.schema.json").write_text(schema_text, encoding="utf-8")

    # Duplicate YAML key
    (cookbooks / "dup.yml").write_text(
        'schema_version: 1\nid: "dup"\nid: "dup2"\n', encoding="utf-8"
    )
    # Nested invalid cookbook must also be discovered
    (cookbooks / "nested").mkdir()
    (cookbooks / "nested/invalid.yml").write_text(
        'schema_version: 2\nid: "nested"\n', encoding="utf-8"
    )
    # Valid schema shape, broken semantic refs + cyclic deps + log inside docs/
    (cookbooks / "bad-refs.yml").write_text(
        """\
schema_version: 1
id: "bad-refs"
title: "Broken refs"
goal: "Trigger semantic checks."
evidence_log:
  location_template: "docs/logs/run.jsonl"
  per_item_tracking: false
  fields: ["step_id"]
approval_policy:
  compare_observed_vs_desired: true
  present_numbered_roadmap: true
  bind_numbers_to_step_ids: true
  respect_partial_mandate_on_resume: true
  verify_uncertain_before_retry: true
  no_duplicate_effects: true
states:
  - id: "start"
    description: "Start"
    terminal: false
  - id: "done"
    description: "Done"
    terminal: true
prerequisites:
  - id: "p1"
    kind: "mandatory"
    check: "true"
    on_fail: "stop"
steps:
  - id: "s1"
    title: "Step 1"
    from_state: "start"
    to_state: "ghost"
    requires_prerequisites: ["missing-p"]
    depends_on: ["s2"]
    approval_required: false
    idempotent: true
    command_template: "echo 1"
    expected_outcome: "1"
    verify_before_retry: "check"
    on_failure: "stop"
  - id: "s2"
    title: "Step 2"
    from_state: "start"
    to_state: "done"
    depends_on: ["s1"]
    approval_required: false
    idempotent: true
    command_template: "echo 2"
    expected_outcome: "2"
    verify_before_retry: "check"
    on_failure: "stop"
recovery:
  - id: "r1"
    trigger: "err"
    max_attempts: 1
    action: "retry"
    resume_at_step: "no-such-step"
    stop_if_repeated: "stop"
""",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            "uv",
            "run",
            "--quiet",
            "--with",
            "jsonschema==4.23.0",
            "--with",
            "pyyaml==6.0.2",
            "python",
            "-c",
            (
                "import json, sys; from pathlib import Path; "
                "sys.path.insert(0, sys.argv[1]); import check_docs; "
                "print(json.dumps(check_docs.check_cookbooks(Path(sys.argv[2]))))"
            ),
            str(ROOT / "scripts"),
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    errors = json.loads(result.stdout)
    joined = "\n".join(errors)
    assert "duplicate YAML key 'id'" in joined
    assert "docs/cookbooks/nested/invalid.yml:" in joined
    assert "evidence_log.location_template must live outside docs/" in joined
    assert "unknown to_state 'ghost'" in joined
    assert "unknown prerequisite 'missing-p'" in joined
    assert "cyclic step dependency" in joined
    assert "resume_at_step references unknown step 'no-such-step'" in joined


def test_repository_docs_pass_all_invariants() -> None:
    assert check_docs.check_links_and_anchors(ROOT) == []
    assert check_docs.check_native_markdown(ROOT) == []
    assert check_docs.check_reachability(ROOT) == []
    assert check_docs.check_deleted_skills(ROOT) == []
    assert check_docs.check_just_recipes(ROOT) == []
