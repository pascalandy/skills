"""
Host guard of `tavily_curl`, the shell function in SKILL.md.

The function adds the Tavily key to the request, so it must refuse any URL
outside https://api.tavily.com/ before it reads the key. On 2026-12-07 an agent
sent the key to makerworld.com through it; this suite keeps that from coming back.

Each test sources the function straight from SKILL.md and runs it with fake
`curl` and `fnox` on PATH. The fakes log their calls, so a refused call proves
that no request started and that the key was never read.

Run:
    just check --only tavily
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SKILL_MD = Path(__file__).resolve().parents[2] / "SKILL.md"
FAKE_KEY = "tvly-fake-test-key"

SHELLS = [s for s in ("bash", "zsh") if shutil.which(s)]


def functions_from_skill() -> str:
    """Return the bash block of SKILL.md that defines `tavily_curl`."""
    blocks = re.findall(r"```bash\n(.*?)```", SKILL_MD.read_text(), re.S)
    matches = [b for b in blocks if "tavily_curl() {" in b]
    assert len(matches) == 1, "SKILL.md must define tavily_curl in one bash block"
    return matches[0]


@pytest.fixture
def sandbox(tmp_path: Path) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (tmp_path / "functions.sh").write_text(functions_from_skill())
    # Fake curl: log argv and the header it reads on stdin, send nothing.
    (bin_dir / "curl").write_text(
        '#!/bin/sh\nprintf "%s\\n" "$@" > "$SANDBOX/curl.args"\ncat > "$SANDBOX/curl.stdin"\n'
    )
    # Fake fnox: log the call, then run the command after `--` with a fake key.
    (bin_dir / "fnox").write_text(
        '#!/bin/sh\necho called > "$SANDBOX/fnox.log"\n'
        'while [ "$1" != "--" ]; do shift; done; shift\n'
        f'TAVILY_API_KEY={FAKE_KEY} exec "$@"\n'
    )
    for name in ("curl", "fnox"):
        (bin_dir / name).chmod(0o755)
    return tmp_path


def run(sandbox: Path, shell: str, *args: str, env_key: str | None = None):
    env = {
        "PATH": f"{sandbox / 'bin'}:{os.environ['PATH']}",
        "HOME": str(sandbox),
        "SANDBOX": str(sandbox),
    }
    if env_key:
        env["TAVILY_API_KEY"] = env_key
    script = f'. "{sandbox}/functions.sh"; tavily_curl "$@"'
    return subprocess.run(
        [shell, "-c", script, "tavily_curl", *args],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("shell", SHELLS)
@pytest.mark.parametrize("env_key", [None, FAKE_KEY], ids=["fnox", "env"])
@pytest.mark.parametrize(
    "args",
    [
        ["-X", "POST", "https://example.com", "-d", "{}"],
        ["-X", "POST", "https://makerworld.com"],
        ["-X", "POST", "http://api.tavily.com/search"],
        ["-X", "POST", "https://api.tavily.com.example.com/search"],
        ["-X", "POST", "https://api.tavily.com@example.com/search"],
        ["https://api.tavily.com/search", "https://example.com"],
        ["--url", "https://example.com"],
        ["https://api.tavily.com/search", "--url=https://example.com/"],
        ["https://api.tavily.com/search", "https:/example.com/"],
        ["https://api.tavily.com/search", "https:///example.com/"],
        ["-X", "POST", "example.com"],
    ],
    ids=[
        "other-host",
        "incident",
        "plain-http",
        "suffix-host",
        "userinfo",
        "second-url",
        "url-flag",
        "url-equals",
        "one-slash",
        "three-slashes",
        "no-scheme",
    ],
)
def test_refuses_other_urls_before_reading_key(sandbox, shell, env_key, args):
    result = run(sandbox, shell, *args, env_key=env_key)

    assert result.returncode == 2
    assert "tavily_curl: " in result.stderr
    assert "https://api.tavily.com/" in result.stderr
    assert not (sandbox / "curl.args").exists(), "curl must not start"
    assert not (sandbox / "fnox.log").exists(), "the key must not be read"


@pytest.mark.parametrize("shell", SHELLS)
@pytest.mark.parametrize("env_key", [None, FAKE_KEY], ids=["fnox", "env"])
def test_sends_key_to_tavily_api(sandbox, shell, env_key):
    body = '{"urls": ["https://example.com/article"]}'
    result = run(
        sandbox,
        shell,
        "-X",
        "POST",
        "https://api.tavily.com/extract",
        "-d",
        body,
        env_key=env_key,
    )

    assert result.returncode == 0, result.stderr
    curl_args = (sandbox / "curl.args").read_text().splitlines()
    assert curl_args[:5] == ["-q", "-sS", "--proto", "=https", "-H"]
    assert "https://api.tavily.com/extract" in curl_args
    assert body in curl_args
    header = (sandbox / "curl.stdin").read_text()
    assert header == f"Authorization: Bearer {FAKE_KEY}\n"
    assert (sandbox / "fnox.log").exists() == (env_key is None)
