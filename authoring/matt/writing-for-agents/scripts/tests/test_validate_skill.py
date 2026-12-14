from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))

import validate_skill as validator

THIS_SKILL = SCRIPTS.parent
BP_LINE_RE = re.compile(
    r"^- (?P<box>\[ \] )?\*\*(?P<id>BP_\d{2}) (?P<title>[^*]+)\*\*", re.MULTILINE
)


def skill(
    tmp_path: Path,
    body: str = "Steps.\n",
    name: str = "processing-pdfs",
    folder: str = "processing-pdfs",
    description: str = '"Use when filling PDF forms."',
    files: dict[str, str] | None = None,
) -> Path:
    root = tmp_path / folder
    root.mkdir()
    (root / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n\n{body}",
        encoding="utf-8",
    )
    for relative, text in (files or {}).items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(text, encoding="utf-8")
    return root


def errors(code: int, out: str, err: str) -> list[str]:
    """The errors of the one-line answer, after checking it agrees with `code`."""
    if code == 0:
        assert out == '{"ok":true}\n'
        return []
    assert out == ""
    answer = json.loads(err.splitlines()[-1])
    assert answer["ok"] is False
    return answer["errors"]


def run(capsys: pytest.CaptureFixture[str], *args: str | Path) -> tuple[int, list[str]]:
    code = validator.main([str(arg) for arg in args])
    captured = capsys.readouterr()
    return code, errors(code, captured.out, captured.err)


def test_this_skill_is_clean(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(capsys, THIS_SKILL) == (0, [])


def test_exclude_skips_findings_in_copied_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "See [ads](vendor/ads.md) and [mine](mine.md).\n",
        files={"vendor/ads.md": "[gone](../gone.md)\n", "mine.md": "[gone](gone.md)\n"},
    )

    code, lines = run(capsys, root)

    assert (code, len(lines)) == (1, 2)
    assert run(capsys, "--exclude", root / "vendor", root) == (
        1,
        [
            f"{root}/mine.md:1: error: BP_12 Links resolve: link to missing file 'gone.md'"
        ],
    )


def test_clean_skill_answers_ok(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "See [forms](references/forms.md) and [the docs](https://example.com).\n",
        files={"references/forms.md": "Back to [the skill](../SKILL.md).\n"},
    )
    assert run(capsys, root) == (0, [])


def test_eval_fixture_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "pdf-helper"
    root.mkdir()
    shutil.copy(THIS_SKILL / "evals/fixtures/messy-skill.md", root / "SKILL.md")
    s = f"{root}/SKILL.md"
    assert run(capsys, root) == (
        1,
        [
            f"{s}:2: error: BP_13 Name: name 'PDF_Helper' does not match the folder name 'pdf-helper'",
            f"{s}:2: error: BP_13 Name: name 'PDF_Helper' may only use lowercase letters, digits, and hyphens",
            f"{s}:10: warning: BP_07 No dated text: dated text 'After August 2025'; keep the current method and move the old one to 'Old patterns'",
            f"{s}:10: warning: BP_07 No dated text: dated text 'before August 2025'; keep the current method and move the old one to 'Old patterns'",
            f"{s}:18: error: BP_12 Links resolve: path 'scripts\\extract.py' uses backslashes",
            f"{s}:20: error: BP_12 Links resolve: link to missing file 'advanced.md'",
        ],
    )


def test_name_format_and_reserved_words(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(tmp_path, name="claude--tools-", folder="claude--tools-")
    s = f"{root}/SKILL.md"
    assert run(capsys, root) == (
        1,
        [
            f"{s}:2: error: BP_13 Name: name 'claude--tools-' contains the reserved word 'claude'",
            f"{s}:2: error: BP_13 Name: name 'claude--tools-' starts or ends with a hyphen or contains '--'",
        ],
    )


def test_name_longer_than_64_characters(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    name = "a" * 65
    root = skill(tmp_path, name=name, folder=name)
    assert run(capsys, root) == (
        1,
        [
            f"{root}/SKILL.md:2: error: BP_13 Name: name '{name}' is longer than 64 characters",
        ],
    )


def test_description_limits(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    long = skill(tmp_path, folder="long", name="long", description="x" * 1025)
    tag = skill(
        tmp_path, folder="tag", name="tag", description='"Use as `tag ; <route>`."'
    )
    missing = skill(tmp_path, folder="missing", name="missing", description='""')
    comment = skill(
        tmp_path, folder="comment", name="comment", description="# Add a trigger"
    )
    assert run(capsys, long, tag, missing, comment) == (
        1,
        [
            f"{long}/SKILL.md:3: error: BP_14 Description is a trigger: description has 1025 characters; the limit is 1024",
            f"{tag}/SKILL.md:3: error: BP_14 Description is a trigger: description contains the XML tag '<route>'",
            f"{missing}/SKILL.md:3: error: BP_14 Description is a trigger: description is missing",
            f"{comment}/SKILL.md:3: error: BP_14 Description is a trigger: description is missing",
        ],
    )


def test_block_scalar_description_is_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(tmp_path, description=">\n  Use when filling\n  PDF forms.")
    assert run(capsys, root) == (0, [])


def test_missing_frontmatter(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "bare"
    root.mkdir()
    (root / "SKILL.md").write_text("# Bare\n", encoding="utf-8")
    assert run(capsys, root) == (
        1,
        [
            f"{root}/SKILL.md:1: error: BP_13 Name: name is missing",
            f"{root}/SKILL.md:1: error: BP_14 Description is a trigger: description is missing",
        ],
    )


@pytest.mark.parametrize("lines", [500, 501])
def test_skill_md_line_limit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], lines: int
) -> None:
    root = skill(tmp_path, "line\n" * (lines - 5))
    expected = (
        (0, [])
        if lines == 500
        else (
            1,
            [
                f"{root}/SKILL.md:501: error: BP_15 SKILL.md under 500 lines: file has 501 lines; the limit is 500",
            ],
        )
    )
    assert run(capsys, root) == expected


def test_code_and_outside_links_are_skipped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    body = (
        "Write `[x](missing.md)` and `before 2025`.\n"
        "See [shared](../other-skill/SKILL.md) and [top](#steps).\n"
        "```\n[x](missing.md) before 2025 C:\\Users\\me\\notes.txt\n```\n"
    )
    assert run(capsys, skill(tmp_path, body)) == (0, [])


def test_backslash_link(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = skill(tmp_path, "See [forms](references\\forms.md).\n")
    assert run(capsys, root) == (
        1,
        [
            f"{root}/SKILL.md:6: error: BP_12 Links resolve: link 'references\\forms.md' uses backslashes",
        ],
    )


def test_warnings_fail(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = skill(
        tmp_path,
        "Read [a](references/a.md).\n",
        files={
            "references/a.md": "# A\n\nSee [b](b.md).\n\n## Old patterns\n\n### v1\n\nBefore 2025-08, use v1.\n",
            "references/b.md": "# B\n",
        },
    )
    assert run(capsys, root) == (
        1,
        [
            f"{root}/references/a.md:3: warning: BP_01 Progressive disclosure: links to reference file 'b.md'; link it from SKILL.md instead",
        ],
    )


def test_inline_link_labels_are_not_destinations(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "Read [`playbooks/other.md`](https://example.org) and `playbooks/a.md`.",
        files={
            "playbooks/a.md": "[`references/a/gone.md`](../references/a/gone.md)",
        },
    )
    code, findings = run(capsys, root)
    assert code == 1
    assert len(findings) == 1
    assert "link to missing file '../references/a/gone.md'" in findings[0]


def test_route_follows_a_guide_named_like_the_entry(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "Read `playbooks/a.md`.",
        files={
            "playbooks/a.md": "[guide](../references/a/SKILL.md)",
            "references/a/SKILL.md": "[broken](missing.md)",
        },
    )
    code, findings = run(capsys, root)
    assert code == 1
    assert len(findings) == 1
    assert "references/a/SKILL.md:1: error: BP_12" in findings[0]


def test_footnote_text_is_not_a_destination(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(tmp_path, "See note[^1].\n\n[^1]: Some text.\n")
    assert run(capsys, root) == (0, [])


@pytest.mark.parametrize("entry", ["[a](playbooks/a.md)", "`playbooks/a.md`"])
def test_flat_route_checks_its_own_references(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], entry: str
) -> None:
    root = skill(
        tmp_path,
        f"Read {entry} and [shared](references/shared.md).\n",
        files={
            "playbooks/a.md": (
                "[guide](../references/a/guide.md#start) and `references/a/detail.md`\n"
                "[shared](../references/shared.md) and `../references/a/missing.md`\n"
                "`references/<route>/example.md` and `other/references/test.md`\n"
                "```\n`references/a/example.md`\n```\n"
            ),
            "references/shared.md": "# Shared",
            "references/a/guide.md": "[detail](detail.md)",
            "references/a/detail.md": "[guide](guide.md) and [gone](gone.md)",
        },
    )
    code, findings = run(capsys, root)
    assert code == 1
    assert len(findings) == 2
    assert "playbooks/a.md:2: error: BP_12" in findings[0]
    assert "references/a/detail.md:1: error: BP_12" in findings[1]


def test_another_route_cannot_adopt_an_orphan(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "Read `playbooks/a.md` or [b](playbooks/b.md).",
        files={
            "playbooks/a.md": "`references/b/private.md`",
            "playbooks/b.md": "# B",
            "references/b/private.md": "# Private",
        },
    )
    code, findings = run(capsys, root)
    assert code == 1
    assert len(findings) == 2
    assert "playbooks/a.md:1: warning: BP_01" in findings[0]
    assert "references/b/private.md:1: warning: BP_01" in findings[1]


def test_flat_route_follows_shared_and_local_paths_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "Read `playbooks/a.md` and `playbooks/missing.md`.",
        files={
            "playbooks/a.md": "`references/shared.md` and `references/a/start.md`",
            "references/shared.md": "[gone](shared-missing.md)",
            "references/a/start.md": (
                "`steps/run.md` and `references/GLOSSARY.md` in another skill\n"
                "[^note]: Example text\n"
                '^[citation]({"attribution":{}})\n'
            ),
            "references/a/steps/run.md": "`../start.md` and `./gone.md`",
            "references/a/tests/fixtures/input.md": "[example](gone.md)",
        },
    )
    code, findings = run(capsys, root)
    assert code == 1
    assert len(findings) == 3
    assert all("error: BP_12" in finding for finding in findings)
    assert "playbooks/missing.md" in findings[0]
    assert "./gone.md" in findings[1]
    assert "shared-missing.md" in findings[2]


def test_unused_shared_guide_warns_only_for_flat_routes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "Read [a](playbooks/a.md).",
        files={"playbooks/a.md": "# A", "references/unused.md": "# Unused"},
    )
    code, findings = run(capsys, root)
    assert code == 1
    assert len(findings) == 1
    assert "references/unused.md:1: warning: BP_01" in findings[0]


def test_nested_inline_entry_checks_explicit_local_sop(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "Read `playbooks/a/a.md`.",
        files={"playbooks/a/a.md": "Read `sop/missing.md`."},
    )
    code, findings = run(capsys, root)
    assert code == 1
    assert len(findings) == 1
    assert "playbooks/a/a.md:1: error: BP_12" in findings[0]


def test_inline_paths_in_ordinary_examples_are_not_links(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(tmp_path, "Example: `references/example.md` and `docs/other.md`.")
    assert run(capsys, root) == (0, [])


@pytest.mark.parametrize(
    ("source", "target", "destination", "level"),
    [
        (
            "playbooks/alpha/alpha.md",
            "sop/check.md",
            "playbooks/alpha/sop/check.md",
            None,
        ),
        (
            "playbooks/alpha/alpha.md",
            "./sop/../sop/check.md#steps",
            "playbooks/alpha/sop/check.md",
            None,
        ),
        (
            "playbooks/alpha/alpha.md",
            "sop%2Fcheck.md?raw=1#steps",
            "playbooks/alpha/sop/check.md",
            None,
        ),
        (
            "playbooks/alpha/alpha.md",
            "../beta/check.md",
            "playbooks/beta/check.md",
            "warning",
        ),
        (
            "playbooks/alpha/alpha.md",
            "../alpha-extra/check.md",
            "playbooks/alpha-extra/check.md",
            "warning",
        ),
        (
            "playbooks/alpha/alpha.md",
            "../../references/check.md",
            "references/check.md",
            "warning",
        ),
        (
            "playbooks/alpha/intro.md",
            "sop/check.md",
            "playbooks/alpha/sop/check.md",
            "warning",
        ),
        (
            "references/alpha/alpha.md",
            "check.md",
            "references/alpha/check.md",
            "warning",
        ),
        (
            "playbooks/alpha/nested/alpha.md",
            "check.md",
            "playbooks/alpha/nested/check.md",
            "warning",
        ),
        ("playbooks/alpha/alpha.md", "sop/missing.md", None, "error"),
        ("playbooks/alpha/alpha.md", "../beta/missing.md", None, "error"),
    ],
)
def test_folder_route_link_scope(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    source: str,
    target: str,
    destination: str | None,
    level: str | None,
) -> None:
    files = {source: f"Read [check]({target}).\n"}
    if destination is not None:
        files[destination] = "# Check\n"
    root = skill(tmp_path, f"Read [entry]({source}).\n", files=files)

    expected = []
    if level == "error":
        expected = [
            f"{root}/{source}:1: error: BP_12 Links resolve: link to missing file '{target}'"
        ]
    elif level == "warning":
        expected = [
            f"{root}/{source}:1: warning: BP_01 Progressive disclosure: links to reference file '{target}'; link it from SKILL.md instead"
        ]
    assert run(capsys, root) == (int(level is not None), expected)


@pytest.mark.parametrize("inside", [True, False])
def test_folder_route_link_uses_resolved_destination(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], inside: bool
) -> None:
    source = "playbooks/alpha/alpha.md"
    root = skill(
        tmp_path,
        f"Read [entry]({source}).\n",
        files={
            source: "Read [check](sop/link.md).\n",
            "playbooks/alpha/check.md": "# Local\n",
            "references/check.md": "# Shared\n",
        },
    )
    link = root / "playbooks/alpha/sop/link.md"
    link.parent.mkdir()
    link.symlink_to(
        root / ("playbooks/alpha/check.md" if inside else "references/check.md")
    )
    expected = (
        []
        if inside
        else [
            f"{root}/{source}:1: warning: BP_01 Progressive disclosure: links to reference file 'sop/link.md'; link it from SKILL.md instead"
        ]
    )
    assert run(capsys, root) == (int(not inside), expected)


def test_errors_only_leaves_warnings_to_verbose(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "See [a](references/a.md) and [gone](gone.md).\n",
        files={"references/a.md": "See [b](b.md).\n", "references/b.md": "# B\n"},
    )
    warning = f"{root}/references/a.md:1: warning: BP_01 Progressive disclosure: links to reference file 'b.md'; link it from SKILL.md instead"
    error = (
        f"{root}/SKILL.md:6: error: BP_12 Links resolve: link to missing file 'gone.md'"
    )

    assert run(capsys, root) == (1, [error, warning])
    assert run(capsys, "--errors-only", root) == (1, [error])
    (root / "SKILL.md").write_text(
        "---\nname: processing-pdfs\ndescription: Use when filling PDF forms.\n---\n\n"
        "See [a](references/a.md).\n",
        encoding="utf-8",
    )
    assert run(capsys, "--errors-only", root) == (0, [])
    assert validator.main(["--errors-only", "-v", str(root)]) == 0
    assert capsys.readouterr().err == f"{warning}\n"


def test_cross_links_to_direct_references_are_allowed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "Read [a](references/a.md) and [b][guide].\n\n[guide]: references/b.md#start\n",
        files={
            "references/a.md": "See [b](./b.md#end).\n",
            "references/b.md": "See [a](a.md).\n",
        },
    )
    assert run(capsys, root) == (0, [])


def test_cross_links_do_not_hide_errors_in_direct_references(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(
        tmp_path,
        "Read [a](a.md) and [b](b.md).\n",
        files={"a.md": "Read [b](b.md).\n", "b.md": "See [gone](gone.md).\n"},
    )
    assert run(capsys, root) == (
        1,
        [f"{root}/b.md:1: error: BP_12 Links resolve: link to missing file 'gone.md'"],
    )


def test_reference_length_alone_does_not_require_contents(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = skill(tmp_path, "Read [log](log.md).\n", files={"log.md": "entry\n" * 101})
    assert run(capsys, root) == (0, [])


def test_folder_without_skill_md_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert validator.main([str(tmp_path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert json.loads(captured.err) == {
        "ok": False,
        "errors": [f"{tmp_path} has no SKILL.md; pass a skill folder"],
        "help": "validate_skill.py --help",
    }


def test_validator_ids_match_the_skill_list() -> None:
    text = (THIS_SKILL / "references/checklist.md").read_text(encoding="utf-8")
    active_text, _, voided_text = text.partition("\n### Voided\n")
    active = {m["id"]: m["title"] for m in BP_LINE_RE.finditer(active_text)}
    voided = [m["id"] for m in BP_LINE_RE.finditer(voided_text)]
    all_ids = [m["id"] for m in BP_LINE_RE.finditer(text)]
    assert sorted(all_ids) == [f"BP_{n:02d}" for n in range(1, len(all_ids) + 1)]
    assert all(m["box"] for m in BP_LINE_RE.finditer(active_text)), (
        "an active BP is not a checkbox"
    )
    assert not set(validator.BP_TITLES) & set(voided), "the validator cites a voided BP"
    assert {bp: active.get(bp) for bp in validator.BP_TITLES} == validator.BP_TITLES


def test_link_forms(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    body = (
        "See [v2](references/guide(v2).md) and [spaced](<references/my guide.md>).\n"
        "See [gone](<references/gone file.md>) and [the ref][ref].\n"
        "\n"
        "[ref]: references/missing.md\n"
    )
    root = skill(
        tmp_path,
        body,
        files={
            "references/guide(v2).md": "# V2\n",
            "references/my guide.md": "# Mine\n",
        },
    )
    s = f"{root}/SKILL.md"
    assert run(capsys, root) == (
        1,
        [
            f"{s}:7: error: BP_12 Links resolve: link to missing file 'references/gone file.md'",
            f"{s}:9: error: BP_12 Links resolve: link to missing file 'references/missing.md'",
        ],
    )


def test_yaml_comments_are_ignored(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "commented"
    root.mkdir()
    (root / "SKILL.md").write_text(
        '---\n# owned by the docs team\nname: "commented" # stable name\n'
        "description: Use when filling PDF forms # trigger\n---\n\nSteps.\n",
        encoding="utf-8",
    )
    assert run(capsys, root) == (0, [])


def test_command_exits_with_the_error_status(tmp_path: Path) -> None:
    root = skill(tmp_path, name="Bad_Name", folder="bad-name")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "validate_skill.py"), str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    answer = {
        "ok": False,
        "errors": [
            f"{root}/SKILL.md:2: error: BP_13 Name: name 'Bad_Name' does not match the folder name 'bad-name'",
            f"{root}/SKILL.md:2: error: BP_13 Name: name 'Bad_Name' may only use lowercase letters, digits, and hyphens",
        ],
    }
    assert (result.returncode, result.stdout, result.stderr) == (
        1,
        "",
        json.dumps(answer, separators=(",", ":")) + "\n",
    )


@pytest.mark.parametrize(
    ("description", "form_warning", "actor_warning"),
    [
        ("Use only when explicitly invoked as `widget`.", False, False),
        (
            "Use only when explicitly invoked as `widget`. Never run automatically.",
            False,
            False,
        ),
        ("USE  only WHEN explicitly  INVOKED as `widget`.", False, False),
        (
            "Use only when explicitly invoked as `widget`. Help the user learn Python.",
            False,
            False,
        ),
        ("Use only when explicitly invoked as widget.", True, False),
        ("Use only when explicitly invoked as `widget` by the user.", False, True),
        ("Use only when invoking `widget`.", True, False),
        ("Use only when mentioning `widget`.", True, False),
        *[
            (
                f'Use only when a request contains "Help{punctuation} Please" or the user mentions `widget`.',
                True,
                True,
            )
            for punctuation in ("!", "?", ".")
        ],
        (
            "Use only when a request contains 'Help! Please' or the user mentions `widget`.",
            True,
            True,
        ),
        (
            "Use only when a request contains 'Don't! Please' or the user mentions `widget`.",
            True,
            True,
        ),
        (
            "Use only when a request contains “Help! Please” or the user mentions `widget`.",
            True,
            True,
        ),
        (
            "Use only when a request contains ‘Don’t? Please’ or the user mentions `widget`.",
            True,
            True,
        ),
        (
            "Use only when `diagnose`'s repro fails. Help the user invoke other agents' checks.",
            False,
            False,
        ),
        (
            "Use for `diagnose`'s repro checks. Never run automatically. Reads other agents' notes.",
            True,
            False,
        ),
        (
            r"Use only when debugging the \` character. Help the user invoke \`widget\`.",
            False,
            False,
        ),
        (
            "Use only when debugging the `` character. Help the user invoke `widget`.",
            False,
            False,
        ),
        (
            'Use only when checking 12" boards. Help the user invoke "sample" tests.',
            False,
            False,
        ),
        (
            'Use only when a request contains "Help! Please". Help the user invoke a failing test.',
            False,
            False,
        ),
        *[
            (
                (
                    f"Use only when a request contains message{separator}{quote}Help! Please{quote} "
                    "or the user mentions `widget`."
                ),
                True,
                True,
            )
            for separator in ("=", "= ", ":", ": ", "—", "–", "/")
            for quote in ('"', "'")
        ],
        *[
            (
                f"Use only when explicitly invoked as `ship it{punctuation} now`.",
                False,
                False,
            )
            for punctuation in ("!", "?", ".")
        ],
        *[
            (f"Use only when the user {verb} `widget`.", True, True)
            for verb in (
                "invoke",
                "invokes",
                "invoked",
                "mention",
                "mentions",
                "mentioned",
            )
        ],
        ("USE  ONLY when the  USER MENTIONS `widget`.", True, True),
        ("Use when the user explicitly requests widget.", True, True),
        ("Use when explicitly requests `widget`.", True, False),
        ("USE when the USER explicitly  REQUESTS widget.", True, True),
        ("Only on explicit invocation of `widget`.", True, False),
        ("ONLY  ON explicit INVOCATION of `widget`.", True, False),
        ("Explicit invocation only.", True, False),
        ("EXPLICIT  invocation ONLY.", True, False),
        ("Never run automatically.", True, False),
        ("Do not run automatically.", True, False),
        ("NEVER  RUN automatically.", True, False),
        ("DO  NOT run AUTOMATICALLY.", True, False),
        ("Use for widget tasks. Never run automatically.", True, False),
        ("Use for widget tasks. Do not run automatically.", True, False),
        (
            "Use when the user explicitly requests Tavily. Never run automatically.",
            True,
            True,
        ),
        (
            "Use for widget tasks. Never run automatically. Help the user learn Python.",
            True,
            False,
        ),
        (
            (
                "Use only when a request contains the word marketing, or invokes corey-mode, "
                "to run Corey Haines' marketing playbooks."
            ),
            True,
            False,
        ),
        ("Use when the user asks to fill a PDF form.", False, False),
        (
            "Use only when debugging tests. Help the user invoke a failing test.",
            False,
            False,
        ),
        (
            "Use only when debugging tests.  Help the user mentions a test.",
            False,
            False,
        ),
        ("Use only when debugging tests! Help the user invoke a test.", False, False),
        ("Use only when debugging tests? Help the user invoke a test.", False, False),
        (
            "Use for widget tasks. Explain why tests never run automatically.",
            False,
            False,
        ),
        (
            "Use for widget tasks. Explain why tests do not run automatically.",
            False,
            False,
        ),
        ("Use when the user explicitly requests.", False, False),
    ],
)
def test_invoke_by_a_word(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    description: str,
    form_warning: bool,
    actor_warning: bool,
) -> None:
    root = skill(tmp_path, description=json.dumps(description, ensure_ascii=False))
    actor_message = "names an actor, 'the user'; a delegated prompt would be refused"
    form = (
        "start with 'Use only when explicitly invoked as `word`', the word in backticks"
    )
    expected = sorted(
        f"{root}/SKILL.md:3: warning: BP_21 Invoke by a word: {message}"
        for message, wanted in ((form, form_warning), (actor_message, actor_warning))
        if wanted
    )
    assert run(capsys, root) == (int(bool(expected)), expected)
    assert run(capsys, "--errors-only", root) == (0, [])
    assert validator.main(["--errors-only", "-v", str(root)]) == 0
    captured = capsys.readouterr()
    assert captured.out == '{"ok":true}\n'
    assert captured.err == "".join(f"{line}\n" for line in expected)
