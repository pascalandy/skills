"""Behavior tests for image_creator.py; no network and no plan usage."""

from __future__ import annotations

import base64
import io
import json
import stat
import urllib.error
import urllib.request
from email.message import Message
from pathlib import Path
from typing import Any

import image_creator
import pytest
from PIL import Image

GUIDE = Path(__file__).parents[2] / "references" / "guide.md"

FAKE_CODEX = """#!/usr/bin/env bash
cat > /dev/null
id="thread-$$-$RANDOM"
mkdir -p "$CODEX_HOME/generated_images/$id"
cp "$FAKE_PNG" "$CODEX_HOME/generated_images/$id/exec-1.png"
printf '{"type":"thread.started","thread_id":"%s"}\\n' "$id"
printf 'TRACE codex_http_client::transport: POST to https://chatgpt.com/backend-api/codex/images/generations: %s\\n' "$FAKE_TRACE_BODY" >&2
"""

# Shadows a real chezmoi, so no test reads this machine's keyring. It answers
# only the exact OpenRouter lookup, and holds a key only when
# FAKE_KEYRING_OPENROUTER is set
FAKE_CHEZMOI = """#!/bin/sh
echo "$*" >> "$FAKE_CHEZMOI_LOG"
if [ "$*" != "secret keyring get --service=openrouter --user=api_key" ]; then
  echo "unexpected call: $*" >&2
  exit 64
fi
if [ -n "$FAKE_KEYRING_OPENROUTER" ]; then echo "$FAKE_KEYRING_OPENROUTER"; exit 0; fi
echo "chezmoi: secret not found in keyring" >&2
exit 1
"""


def png_bytes(width: int, height: int, mode: str = "RGB") -> bytes:
    buffer = io.BytesIO()
    Image.new(
        mode, (width, height), (200, 30, 30) if mode == "RGB" else (200, 30, 30, 0)
    ).save(buffer, "PNG")
    return buffer.getvalue()


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A machine with no backend until a test adds one."""
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))
    # No fleet skill: the controller takes the script's own default
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.delenv("FLEET_ACTIVE_MODELS", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path / "bin"))
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("FAKE_KEYRING_OPENROUTER", raising=False)
    monkeypatch.setenv("FAKE_CHEZMOI_LOG", str(tmp_path / "chezmoi.log"))
    image_creator.openrouter_key.cache_clear()
    (tmp_path / "bin").mkdir()
    chezmoi = tmp_path / "bin" / "chezmoi"
    chezmoi.write_text(FAKE_CHEZMOI)
    chezmoi.chmod(chezmoi.stat().st_mode | stat.S_IEXEC)
    return tmp_path


@pytest.fixture
def plan_login(env: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Add a logged-in fake Codex that returns a 1254x1254 PNG."""
    home = env / "codex-home"
    home.mkdir()
    (home / "auth.json").write_text(
        json.dumps({"auth_mode": "chatgpt", "tokens": {"access_token": "t"}})
    )
    codex = env / "bin" / "codex"
    codex.write_text(FAKE_CODEX)
    codex.chmod(codex.stat().st_mode | stat.S_IEXEC)
    fake_png = env / "fake.png"
    fake_png.write_bytes(png_bytes(1254, 1254))
    monkeypatch.setenv("FAKE_PNG", str(fake_png))
    monkeypatch.setenv("PATH", f"{env / 'bin'}:/usr/bin:/bin")
    return env


def run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    code = image_creator.main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def success(code: int, stdout: str) -> dict[str, Any]:
    """The one JSON line a success answers with, on stdout."""
    assert code == 0
    assert stdout.count("\n") == 1
    answer = json.loads(stdout)
    assert answer["ok"] is True
    return answer


def failure(stdout: str, stderr: str) -> dict[str, Any]:
    """The answer that ends stderr after a failure, which leaves stdout empty."""
    assert stdout == ""
    answer = json.loads(stderr.splitlines()[-1])
    assert answer["ok"] is False
    return answer


def test_fit_size_returns_canonical_sizes() -> None:
    assert image_creator.fit_size(1.0, 1024 * 1024) == (1024, 1024)
    assert image_creator.fit_size(1.5, 1536 * 1024) == (1536, 1024)
    assert image_creator.fit_size(16 / 9, 2560 * 1440) == (2560, 1440)
    assert image_creator.fit_size(9 / 16, 2560 * 1440) == (1440, 2560)


@pytest.mark.parametrize(
    ("size", "problem"),
    [
        ("1000x1000", "multiples of 16"),
        ("4096x2160", "3840"),
        ("3840x1024", "3 times"),
        ("512x512", "655,360"),
        ("wide", "WIDTHxHEIGHT"),
    ],
)
def test_parse_size_names_the_broken_rule(size: str, problem: str) -> None:
    with pytest.raises(image_creator.UsageError, match=problem):
        image_creator.parse_size(size)


def test_the_guide_names_each_model_and_quality() -> None:
    guide = GUIDE.read_text()
    for model in image_creator.MODELS.values():
        assert f"`{model}`" in guide
    assert ", ".join(f"`{q}`" for q in image_creator.QUALITIES) in guide
    assert f"default `{image_creator.DEFAULT_QUALITY}`" in guide


def gif_bytes(frames: int) -> bytes:
    images = [Image.new("RGB", (64, 64), (i * 40, 0, 0)) for i in range(frames)]
    buffer = io.BytesIO()
    images[0].save(
        buffer, "GIF", save_all=True, append_images=images[1:], duration=200, loop=0
    )
    return buffer.getvalue()


def test_no_backend_is_a_usage_error(
    env: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out, err = run(
        capsys, "generate", "--prompt", "a cat", "--out", str(env / "cat.png")
    )
    assert code == 2
    assert failure(out, err) == {
        "ok": False,
        "errors": [
            "plan backend unavailable: codex is not on PATH; no paid fallback was selected"
        ],
        "help": "image_creator.py --help",
    }


def test_plan_is_the_default_backend_and_makes_one_image(
    plan_login: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = plan_login / "hero.png"
    code, stdout, _ = run(
        capsys,
        "generate",
        "--aspect",
        "16:9",
        "--prompt",
        "A hero",
        "--out",
        str(out),
        "--dry-run",
    )
    receipt = success(code, stdout)
    assert receipt["backend"] == "plan"
    assert receipt["outputs"] == [str(out)]
    assert receipt["prompt"] == "A hero\nAspect ratio: 16:9, landscape."


def test_openrouter_key_never_changes_the_default_mode(
    plan_login: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    code, stdout, _ = run(
        capsys,
        "generate",
        "--prompt",
        "poster",
        "--out",
        str(plan_login / "out.png"),
        "--dry-run",
    )
    receipt = success(code, stdout)
    assert receipt["backend"] == "plan"
    assert not (plan_login / "chezmoi.log").exists()


def test_no_plan_does_not_fall_back_to_paid_openrouter(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    code, _, err = run(
        capsys,
        "generate",
        "--prompt",
        "poster",
        "--out",
        str(env / "out.png"),
        "--dry-run",
    )
    assert code == 2
    assert "no paid fallback was selected" in err


@pytest.mark.parametrize("model", ["flare", "sunburst"])
@pytest.mark.parametrize("command", ["generate", "edit"])
def test_explicit_model_uses_openrouter_image_protocol(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    model: str,
    command: str,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    original = png_bytes(1024, 1024)
    source = env / "input.png"
    source.write_bytes(original)
    out = env / "out.png"

    def respond(request: urllib.request.Request, timeout: int) -> io.BytesIO:
        assert request.full_url == "https://openrouter.ai/api/v1/images"
        assert request.get_header("Authorization") == "Bearer sk-test"
        assert request.get_method() == "POST"
        assert isinstance(request.data, bytes)
        expected = {
            "model": f"openai/gpt-image-2.6-{model}",
            "prompt": "poster",
            "quality": "high",
            "background": "auto",
            "output_format": "png",
            "n": 1,
        }
        if command == "edit":
            expected["size"] = "1024x1024"
            expected["input_references"] = [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": "data:image/png;base64,"
                        + base64.b64encode(original).decode(),
                    },
                }
            ]
        assert json.loads(request.data) == expected
        return io.BytesIO(
            json.dumps(
                {
                    "data": [
                        {
                            "b64_json": base64.b64encode(original).decode(),
                            "media_type": "image/png",
                        }
                    ],
                    "usage": {"cost": 0.013},
                    "size": "1024x1024",
                }
            ).encode()
        )

    monkeypatch.setattr(image_creator.urllib.request, "urlopen", respond)
    args = [
        command,
        "--model",
        model,
        "--prompt",
        "poster",
        "--out",
        str(out),
    ]
    if command == "edit":
        args += ["--image", str(source)]
    code, stdout, err = run(capsys, *args)
    assert err == ""
    assert success(code, stdout) == {
        "ok": True,
        "files": [{"path": str(out), "width": 1024, "height": 1024}],
        "backend": "openrouter",
        "cost": 0.013,
    }
    assert out.read_bytes() == original


def test_the_keyring_key_wins_over_the_variable(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_KEYRING_OPENROUTER", "sk-keyring")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-env")
    image = png_bytes(1024, 1024)
    sent: list[str | None] = []

    def respond(request: urllib.request.Request, timeout: int) -> io.BytesIO:
        sent.append(request.get_header("Authorization"))
        body = {"data": [{"b64_json": base64.b64encode(image).decode()}]}
        return io.BytesIO(json.dumps(body).encode())

    monkeypatch.setattr(image_creator.urllib.request, "urlopen", respond)
    out = env / "out.png"
    code, stdout, err = run(
        capsys, "generate", "--model", "flare", "--prompt", "poster", "--out", str(out)
    )
    assert err == ""
    assert "sk-keyring" not in stdout
    assert success(code, stdout)["files"][0]["path"] == str(out)
    assert sent == ["Bearer sk-keyring"]
    assert (env / "chezmoi.log").read_text().splitlines() == [
        "secret keyring get --service=openrouter --user=api_key"
    ]
    assert run(capsys, "doctor")[1] == (
        '{"ok":true,"plan":{"ready":false,"detail":"codex is not on PATH"},'
        '"openrouter":{"ready":true,"detail":"the keyring holds the OpenRouter key"}}\n'
    )


@pytest.mark.parametrize(
    ("status", "attempts", "error"),
    [
        (
            502,
            1,
            (
                "OpenRouter API 502 (502): upstream; the request may have made and "
                "billed an image: check your OpenRouter activity before you run it again"
            ),
        ),
        (429, 3, "OpenRouter API 429 (429): upstream; retry later"),
    ],
)
def test_a_paid_request_retries_only_a_429(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    status: int,
    attempts: int,
    error: str,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-env")
    sent: list[str] = []

    def respond(request: urllib.request.Request, timeout: int) -> io.BytesIO:
        sent.append(request.full_url)
        body = io.BytesIO(b'{"error":{"message":"upstream"}}')
        raise urllib.error.HTTPError(request.full_url, status, "fail", Message(), body)

    monkeypatch.setattr(image_creator.urllib.request, "urlopen", respond)
    monkeypatch.setattr(image_creator.time, "sleep", lambda seconds: None)
    out = env / "out.png"
    code, stdout, err = run(
        capsys, "generate", "--model", "flare", "--prompt", "poster", "--out", str(out)
    )
    assert len(sent) == attempts
    assert code == 1
    assert failure(stdout, err)["errors"] == [error]
    assert not out.exists()


def test_without_any_openrouter_key_the_error_says_how_to_add_one(
    env: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(
        capsys,
        "generate",
        "--model",
        "flare",
        "--prompt",
        "poster",
        "--out",
        str(env / "out.png"),
        "--dry-run",
    )
    assert code == 2
    assert (
        "OpenRouter backend unavailable: no OpenRouter key; run `chezmoi secret "
        "keyring set --service=openrouter --user=api_key`, or set OPENROUTER_API_KEY"
    ) in err


def test_sunburst_defaults_to_high_quality(
    plan_login: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    code, stdout, _ = run(
        capsys,
        "generate",
        "--aspect",
        "3:2",
        "--prompt",
        "A product",
        "--model",
        "sunburst",
        "--out",
        str(plan_login / "p.png"),
        "--dry-run",
    )
    receipt = success(code, stdout)
    assert receipt["backend"] == "openrouter"
    assert receipt["request"] == {
        "model": "openai/gpt-image-2.6-sunburst",
        "quality": "high",
        "size": "1872x1248",
        "background": "auto",
        "output_format": "png",
        "n": 1,
    }


def test_openrouter_without_a_model_is_refused(
    plan_login: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    out = str(plan_login / "x.png")
    argv = ["generate", "--backend", "openrouter", "--prompt", "x", "--out", out]
    code, _, err = run(capsys, *argv)
    assert code == 2
    assert "--backend openrouter needs --model flare or --model sunburst" in err


def test_the_plan_refuses_a_gif(
    plan_login: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(
        capsys, "generate", "--prompt", "x", "--out", str(plan_login / "x.gif")
    )
    assert code == 2
    assert "the Codex plan does not produce GIF yet" in err


@pytest.mark.parametrize(("frames", "ok"), [(4, True), (1, False)])
def test_a_gif_request_keeps_the_animation_and_puts_the_aspect_in_the_prompt(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    frames: int,
    ok: bool,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    animation = gif_bytes(frames)
    sent: list[dict[str, Any]] = []

    def post(route: str, body: dict[str, Any]) -> dict[str, Any]:
        sent.append(body)
        return {"data": [{"b64_json": base64.b64encode(animation).decode()}]}

    monkeypatch.setattr(image_creator, "api_post", post)
    out = env / "wave.gif"
    code, stdout, err = run(
        capsys,
        "generate",
        "--model",
        "flare",
        "--aspect",
        "16:9",
        "--prompt",
        "A mascot waves",
        "--out",
        str(out),
    )
    assert sent == [
        {
            "model": "openai/gpt-image-2.6-flare",
            "prompt": "A mascot waves\nAspect ratio: 16:9, landscape.",
            "quality": "high",
            "background": "auto",
            "output_format": "gif",
            "n": 1,
        }
    ]
    assert out.read_bytes() == animation
    if ok:
        assert success(code, stdout)["files"][0]["path"] == str(out)
    else:
        assert failure(stdout, err)["errors"] == ["wave.gif has one frame; inspect it"]


def test_api_only_flags_on_the_plan_backend_are_refused(
    plan_login: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(
        capsys,
        "generate",
        "--backend",
        "plan",
        "--quality",
        "max",
        "--prompt",
        "x",
        "--out",
        str(plan_login / "x.png"),
    )
    assert code == 2
    assert "--quality needs --model" in err


def test_transparent_jpeg_is_refused(
    plan_login: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, _, err = run(
        capsys,
        "generate",
        "--transparent",
        "--prompt",
        "x",
        "--out",
        str(plan_login / "x.jpg"),
    )
    assert code == 2
    assert "JPEG has no alpha channel" in err


def test_existing_output_is_kept_without_overwrite(
    plan_login: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = plan_login / "keep.png"
    out.write_bytes(b"old")
    code, _, err = run(
        capsys, "generate", "--candidates", "1", "--prompt", "x", "--out", str(out)
    )
    assert code == 2
    assert "already exists" in err
    assert out.read_bytes() == b"old"


def test_plan_run_writes_the_image_at_the_exact_requested_size(
    plan_login: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "FAKE_TRACE_BODY",
        json.dumps({"prompt": "A banner\nAspect ratio: 16:9, landscape."}),
    )
    out = plan_login / "banner.webp"
    code, stdout, err = run(
        capsys,
        "generate",
        "--candidates",
        "1",
        "--size",
        "1536x864",
        "--prompt",
        "A banner",
        "--out",
        str(out),
        "-v",
    )
    assert success(code, stdout) == {
        "ok": True,
        "files": [{"path": str(out), "width": 1536, "height": 864}],
        "backend": "plan",
    }
    with Image.open(out) as image:
        assert image.format == "WEBP"
    # -v adds the notes and the full receipt on stderr; stdout stays the answer
    assert "banner.webp: upscaled 1254x1254 by 1.22x to reach 1536x864" in err
    assert '"prompt_verbatim": true' in err


def test_plan_run_fails_when_codex_changed_the_prompt(
    plan_login: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_TRACE_BODY", json.dumps({"prompt": "something else"}))
    code, stdout, err = run(
        capsys,
        "generate",
        "--candidates",
        "1",
        "--prompt",
        "A cat",
        "--out",
        str(plan_login / "cat.png"),
    )
    assert code == 1
    assert failure(stdout, err) == {
        "ok": False,
        "errors": ["Codex changed the prompt before sending it; inspect the result"],
        "files": [{"path": str(plan_login / "cat.png"), "width": 1254, "height": 1254}],
    }


def test_transparent_plan_request_sets_the_tool_flag() -> None:
    assert "Set transparent_background to true. " in image_creator.plan_instruction(
        "A fox", [], transparent=True
    )
    assert "transparent_background" not in image_creator.plan_instruction(
        "A fox", [], transparent=False
    )


def test_transparent_plan_run_fails_when_codex_sent_an_opaque_request(
    plan_login: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prompt = f"A fox\n{image_creator.TRANSPARENT_LINE}"
    monkeypatch.setenv(
        "FAKE_TRACE_BODY", json.dumps({"prompt": prompt, "background": "opaque"})
    )
    code, stdout, err = run(
        capsys,
        "generate",
        "--transparent",
        "--prompt",
        "A fox",
        "--out",
        str(plan_login / "fox.png"),
    )
    assert code == 1
    assert failure(stdout, err)["errors"] == [
        "Codex did not request a transparent background; retry once",
        "fox.png has no alpha channel; retry with a transparent background",
    ]


def test_transparent_request_without_alpha_fails(
    plan_login: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("FAKE_TRACE_BODY", "{}")
    code, stdout, err = run(
        capsys,
        "generate",
        "--candidates",
        "1",
        "--transparent",
        "--prompt",
        "A fox",
        "--out",
        str(plan_login / "fox.png"),
    )
    assert code == 1
    assert failure(stdout, err)["errors"] == [
        "fox.png has no alpha channel; retry with a transparent background"
    ]
    assert (plan_login / "fox.png").exists()


def test_alpha_report_reads_a_real_cutout() -> None:
    image = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    image.paste((255, 0, 0, 254), (25, 25, 75, 75))
    assert image_creator.alpha_report(image) == {
        "fully_opaque": False,
        "transparent_share": 0.75,
        "near_opaque_share": 0.25,
        "corners_transparent": True,
    }


def test_sent_request_reads_the_codex_trace_line() -> None:
    line = (
        "2026-09-28T13:32:43.908904Z TRACE endpoint_session.execute_with{http.method=POST}: "
        "codex_http_client::transport: POST to https://chatgpt.com/backend-api/codex/images/generations: "
        '{"prompt":"A red circle on white.","background":"auto","model":"gpt-image-2","quality":"auto","size":"auto"}'
    )
    sent = image_creator.sent_request(f"noise\n{line}\n")
    assert sent is not None
    assert (sent["prompt"], sent["background"]) == ("A red circle on white.", "auto")


@pytest.mark.parametrize(
    ("input_size", "expected_target", "expected_line"),
    [
        ((1536, 864), "1536x864", "Aspect ratio: 16:9, landscape."),
        ((1000, 750), None, "Aspect ratio: 4:3, landscape."),
    ],
)
def test_edit_keeps_the_first_input_shape(
    plan_login: Path,
    capsys: pytest.CaptureFixture[str],
    input_size: tuple[int, int],
    expected_target: str | None,
    expected_line: str,
) -> None:
    source = plan_login / "source.png"
    source.write_bytes(png_bytes(*input_size))
    code, stdout, _ = run(
        capsys,
        "edit",
        "--image",
        str(source),
        "--prompt",
        "Change only the color.",
        "--out",
        str(plan_login / "edited.png"),
        "--dry-run",
    )
    receipt = success(code, stdout)
    assert receipt.get("target_size") == expected_target
    assert receipt["prompt"] == f"Change only the color.\n{expected_line}"


@pytest.mark.parametrize("format", ["jpeg", "webp", "png"])
def test_api_output_preserves_original_bytes(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    format: str,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    image = Image.effect_noise((128, 128), 70).convert("RGB")
    buffer = io.BytesIO()
    image.save(buffer, format.upper())
    original = buffer.getvalue()
    monkeypatch.setattr(
        image_creator,
        "api_post",
        lambda route, body: {
            "data": [{"b64_json": base64.b64encode(original).decode()}],
        },
    )
    out = env / f"out.{format}"
    code, stdout, err = run(
        capsys,
        "generate",
        "--model",
        "flare",
        "--prompt",
        "texture",
        "--out",
        str(out),
    )
    assert err == ""
    assert success(code, stdout)["files"] == [
        {"path": str(out), "width": 128, "height": 128}
    ]
    assert out.read_bytes() == original


def test_api_mismatches_fail_and_list_only_delivered_files(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    buffer = io.BytesIO()
    Image.new("RGBA", (1024, 1024), (255, 0, 0, 255)).save(buffer, "PNG")
    monkeypatch.setattr(
        image_creator,
        "api_post",
        lambda route, body: {
            "data": [{"b64_json": base64.b64encode(buffer.getvalue()).decode()}],
            "size": "1024x1024",
            "quality": "low",
            "background": "opaque",
            "output_format": "webp",
        },
    )
    out = env / "out.png"
    code, stdout, err = run(
        capsys,
        "generate",
        "--model",
        "flare",
        "--prompt",
        "sticker",
        "--out",
        str(out),
        "--size",
        "1536x864",
        "--quality",
        "high",
        "--transparent",
        "--candidates",
        "2",
    )
    assert code == 1
    assert failure(stdout, err) == {
        "ok": False,
        "errors": [
            "requested 2 images but received 1; inspect the outputs",
            "requested quality=high, API reported low",
            "requested size=1536x864, API reported 1024x1024",
            "requested background=transparent, API reported opaque",
            "requested output_format=png, API reported webp",
            "out-1.png is 1024x1024, requested 1536x864",
            "out-1.png is fully opaque; retry with a transparent background",
        ],
        "files": [{"path": str(env / "out-1.png"), "width": 1024, "height": 1024}],
    }
    assert not (env / "out-2.png").exists()


@pytest.mark.parametrize(
    ("argv", "error"),
    [
        (["--json"], "unrecognized arguments: --json"),
        (["--model", "best"], "argument --model: invalid choice: 'best'"),
    ],
)
def test_a_usage_error_answers_in_json_with_the_help_command(
    plan_login: Path,
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
    error: str,
) -> None:
    out = str(plan_login / "x.png")
    code, stdout, err = run(capsys, "generate", "--prompt", "x", "--out", out, *argv)
    assert code == 2
    answer = failure(stdout, err)
    assert answer["errors"][0].startswith(error)
    assert answer["help"] == "image_creator.py generate --help"
    assert not (plan_login / "x.png").exists()


@pytest.mark.parametrize("where", ["before", "after"])
def test_verbose_works_before_and_after_the_command(
    plan_login: Path, capsys: pytest.CaptureFixture[str], where: str
) -> None:
    argv = [
        "generate",
        "--prompt",
        "x",
        "--out",
        str(plan_login / "x.png"),
        "--dry-run",
    ]
    argv = ["-v", *argv] if where == "before" else [*argv, "-v"]
    code, stdout, err = run(capsys, *argv)
    assert success(code, stdout)["backend"] == "plan"
    assert "backend plan: Codex plan is the default" in err


def test_each_command_help_prints_its_own_flags_and_answer(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, stdout, err = run(capsys, "generate", "--help")
    assert (code, err) == (0, "")
    assert "--prompt-file" in stdout
    assert "answer: one JSON line on stdout" in stdout
    code, stdout, _ = run(capsys, "--help")
    assert code == 0
    assert "{generate,edit,doctor}" in stdout


@pytest.mark.parametrize(
    ("raised", "code", "answer"),
    [
        (KeyboardInterrupt(), 130, {"ok": False, "errors": ["interrupted"]}),
        (
            RuntimeError("boom"),
            1,
            {
                "ok": False,
                "errors": ["RuntimeError: boom"],
                "rerun": "image_creator.py generate --prompt x --out x.png --debug",
            },
        ),
    ],
)
def test_an_interrupt_or_a_bug_still_answers(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    raised: BaseException,
    code: int,
    answer: dict[str, Any],
) -> None:
    def fail(*_: object) -> None:
        raise raised

    monkeypatch.setattr(image_creator, "job_from_args", fail)
    got, stdout, err = run(capsys, "generate", "--prompt", "x", "--out", "x.png")
    assert got == code
    assert failure(stdout, err) == answer


def test_doctor_without_any_backend_fails(
    env: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, stdout, err = run(capsys, "doctor")
    assert code == 1
    assert failure(stdout, err)["errors"] == [
        "plan backend unavailable: codex is not on PATH",
        (
            "OpenRouter backend unavailable: no OpenRouter key; run `chezmoi secret "
            "keyring set --service=openrouter --user=api_key`, or set OPENROUTER_API_KEY"
        ),
    ]


def test_a_save_failure_keeps_the_images_already_written(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    good = base64.b64encode(png_bytes(1024, 1024)).decode()
    monkeypatch.setattr(
        image_creator,
        "api_post",
        lambda route, body: {
            "data": [
                {"b64_json": good},
                {"b64_json": base64.b64encode(b"junk").decode()},
            ]
        },
    )
    out = env / "out.png"
    code, stdout, err = run(
        capsys,
        "generate",
        "--model",
        "flare",
        "--prompt",
        "sticker",
        "--out",
        str(out),
        "--candidates",
        "2",
    )

    assert code == 1
    answer = failure(stdout, err)
    assert answer["errors"][0].startswith("could not save out-2.png: ")
    assert [Path(item["path"]).name for item in answer["files"]] == ["out-1.png"]


def test_a_malformed_api_image_fails_without_a_paid_rerun_hint(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    monkeypatch.setattr(
        image_creator, "api_post", lambda route, body: {"data": [{"b64_json": "%%"}]}
    )

    code, stdout, err = run(
        capsys,
        "generate",
        "--model",
        "flare",
        "--prompt",
        "x",
        "--out",
        str(env / "x.png"),
    )

    assert code == 1
    answer = failure(stdout, err)
    assert answer["errors"][0].startswith("OpenRouter returned 1 image(s) that are not")
    assert "rerun" not in answer


def test_a_malformed_candidate_still_saves_its_valid_sibling(
    env: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    good = base64.b64encode(png_bytes(1024, 1024)).decode()
    monkeypatch.setattr(
        image_creator,
        "api_post",
        lambda route, body: {"data": [{"b64_json": good}, {"b64_json": "%%"}]},
    )

    code, stdout, err = run(
        capsys,
        "generate",
        "--model",
        "flare",
        "--prompt",
        "x",
        "--out",
        str(env / "x.png"),
        "--candidates",
        "2",
    )

    assert code == 1
    answer = failure(stdout, err)
    assert [Path(item["path"]).name for item in answer["files"]] == ["x-1.png"]
    assert any(
        error.startswith("OpenRouter returned 1 image(s)") for error in answer["errors"]
    )


def test_the_plan_controller_is_terra_or_the_fleet_registrys(
    env: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert image_creator.plan_controller() == "gpt-6.1-terra"
    resolver = env / "home/.pi/agent/skills/fleet/scripts/active_models.py"
    resolver.parent.mkdir(parents=True)
    (resolver.parents[1] / "references").mkdir()
    (resolver.parents[1] / "references/active-models.toml").write_text("")
    resolver.write_text(
        "import json, sys\n"
        "assert sys.argv[-2:] == ['resolve', 'terra']\n"
        "print(json.dumps({'ok': True, 'id': 'gpt-9-terra'}))\n"
    )
    assert image_creator.plan_controller() == "gpt-9-terra"
    resolver.unlink()
    with pytest.raises(image_creator.ScriptError, match="fleet resolver"):
        image_creator.plan_controller()
