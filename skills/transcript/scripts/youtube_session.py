"""Verify a YouTube session and renew it in the fnox vault, never in a plaintext file."""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import select
import shlex
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import tomllib
import warnings
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from http.cookiejar import Cookie, DefaultCookiePolicy, LoadError, MozillaCookieJar
from pathlib import Path
from urllib.parse import urlencode

import httpx

LOGIN_URL = "https://www.youtube.com/watch?v=EIEc43CxIvY"
# The only copy of the session: an age-encrypted fnox entry with `as_file = true`,
# so `fnox exec` hands a consumer the path of a temporary 0600 file it then removes
VAULT_KEY = "YOUTUBE_COOKIES_TXT"
VAULT_LABEL = f"fnox:{VAULT_KEY}"
# The fnox store inside a worktree of pascalandy/dotfiles
VAULT_SOURCE = "dot_config/private_fnox/private_config.toml"
# Where chezmoi deploys that store on each machine, relative to the home folder
DEPLOYED_STORE = Path(".config/fnox/config.toml")
FNOX_TIMEOUT = 15
# Exit code of the child shell when `as_file` did not hand it a file path
NOT_A_FILE = 97
HTTP_LOGGERS = ("httpcore", "httpx")
# Keep standard user-local fnox installs reachable when a desktop app has a short PATH.
FNOX_CANDIDATES = (
    "fnox",
    str(Path.home() / ".local/bin/fnox"),
    str(Path.home() / ".local/share/fnox/fnox"),
)
SESSION_CONFIG = Path("transcript/youtube-session.toml")
# The command run from the skills checkout; `transcript` is not on PATH
REFRESH_COMMAND = "just transcript-auth-refresh"
REFRESH_HINT = (
    f"Run '{REFRESH_COMMAND}' from the skills checkout on a machine with a desktop, "
    "then sign in to YouTube in the window it opens"
)
# YouTube's sign-in handoff refuses next=/robots.txt as an invalid forwarding
# parameter and drops the login, so the handoff lands on the home page.
SIGNIN_URL = "https://accounts.google.com/ServiceLogin?" + urlencode(
    {
        "service": "youtube",
        "continue": "https://www.youtube.com/signin?"
        + urlencode({"action_handle_signin": "true", "next": "/"}),
    }
)
# .youtube.com cookies that only a signed-in account carries
LOGIN_COOKIES = frozenset({"SID", "__Secure-1PSID", "__Secure-3PSID", "LOGIN_INFO"})
SIGNIN_TIMEOUT = 600
SIGNIN_POLL = 2.0
DEVTOOLS_TIMEOUT = 15
STOP_GRACE = 30
BROWSER_CANDIDATES = {
    "darwin": (
        "/Applications/Helium.app/Contents/MacOS/Helium",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ),
    "linux": ("helium", "chromium", "google-chrome-stable", "chromium-browser"),
}
# Without these, the browser asks the OS keyring for its cookie key, which
# prompts on macOS and blocks over SSH; DevTools hands over decrypted values
KEYRING_FLAGS = {
    "darwin": ("--use-mock-keychain",),
    "linux": ("--password-store=basic",),
}
# chezmoi names the dotfiles clone; a short desktop PATH can miss Homebrew
CHEZMOI_CANDIDATES = (
    "chezmoi",
    "/opt/homebrew/bin/chezmoi",
    str(Path.home() / ".local/bin/chezmoi"),
)
LANDING_TITLE = "chore(secrets): refresh the YouTube cookies ciphertext"
LANDING_BODY = (
    "YouTube no longer accepted the Transcript session stored in the vault.\n\n"
    f"`{REFRESH_COMMAND}` exported the YouTube cookies of a fresh sign-in, checked them "
    f"against YouTube, then wrote them into `{VAULT_KEY}`. This diff replaces only "
    "that encrypted value."
)
LANDING_TIMEOUT = 120
# `just merge` waits for the PR to be mergeable, then deploys on every machine
MERGE_TIMEOUT = 3600


class SessionError(RuntimeError):
    """A safe session diagnostic, containing no cookie values or raw responses."""


class SessionNetworkError(SessionError):
    """A free session check failed temporarily, before any paid work."""


def _config_path() -> Path:
    config_home = Path(os.environ.get("XDG_CONFIG_HOME", ""))
    if not config_home.is_absolute():
        config_home = Path.home() / ".config"
    return config_home / SESSION_CONFIG


def _read_config(path: Path) -> dict[str, object]:
    """The optional local settings; a missing file means every default."""
    try:
        with path.open("rb") as stream:
            return tomllib.load(stream)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        raise SessionError(
            f"YouTube session configuration could not be read as TOML. Fix {path}; "
            "see references/youtube-auth-refresh.md"
        ) from None


def _config_string(settings: dict[str, object], key: str, path: Path) -> str:
    value = settings.get(key)
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise SessionError(f"Set {key} to a non-empty TOML string in {path}")
    return value


def _probe_user_agent() -> str:
    path = _config_path()
    settings = _read_config(path)
    if "user_agent" in settings:
        value = _config_string(settings, "user_agent", path).strip()
        if not value.isascii() or not value.isprintable():
            raise SessionError(f"Set user_agent to a printable ASCII string in {path}")
        return value

    from yt_dlp.utils.networking import std_headers

    return std_headers["User-Agent"]


def load_cookie_jar(path: Path) -> MozillaCookieJar:
    """Load a jar, suppressing parser warnings and secret-bearing exceptions."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            jar = MozillaCookieJar(str(path))
            jar.load(ignore_discard=True, ignore_expires=True)
            if not any(jar):
                raise LoadError
            for cookie in jar:
                if cookie.expires == 0:
                    cookie.expires = None  # Netscape/yt-dlp use 0 for session cookies.
        return jar
    except (OSError, ValueError):
        raise SessionError(
            "Cookies file is unreadable, empty, or not Netscape format. "
            "Replace it with a fresh YouTube cookies export."
        ) from None


def logged_in_flag(body: str) -> bool | None:
    """Read the server's configuration, never infer login from a public video."""
    flags = []
    decoder = json.JSONDecoder()
    for match in re.finditer(r"ytcfg\.set\(\s*", body):
        try:
            value, _ = decoder.raw_decode(body[match.end() :])
        except ValueError:
            continue
        if isinstance(value, dict) and isinstance(value.get("LOGGED_IN"), bool):
            flags.append(value["LOGGED_IN"])
    return flags[0] if flags and len(set(flags)) == 1 else None


@contextlib.contextmanager
def _quiet_http_transport() -> Iterator[None]:
    """Silence httpx and httpcore for the session check.

    Their debug records print request and response headers, Set-Cookie included,
    and --debug would copy them to stderr. The check's own diagnostics stay."""
    prefixes = tuple(HTTP_LOGGERS) + tuple(f"{each}." for each in HTTP_LOGGERS)

    def keep(record: logging.LogRecord) -> bool:
        return not (record.name in HTTP_LOGGERS or record.name.startswith(prefixes))

    # A filter on the root handlers also drops records from child loggers
    # created during the check or set to DEBUG explicitly.
    handlers = list(logging.getLogger().handlers)
    for each in handlers:
        each.addFilter(keep)
    try:
        yield
    finally:
        for each in handlers:
            each.removeFilter(keep)


class _KeepSavedCookies(DefaultCookiePolicy):
    """A response cannot replace a cookie, so the check judges the saved file."""

    def set_ok(self, cookie: Cookie, request: object) -> bool:
        return False


def check_session(path: Path, *, timeout: float = 25) -> None:
    """Require a positive YouTube login response for the cookies saved in `path`."""
    jar = load_cookie_jar(path)
    jar.set_policy(_KeepSavedCookies())
    user_agent = _probe_user_agent()
    try:
        with (
            _quiet_http_transport(),
            httpx.Client(
                cookies=jar,
                headers={"User-Agent": user_agent},
                follow_redirects=True,
                timeout=timeout,
            ) as client,
        ):
            response = client.get(LOGIN_URL)
    except httpx.HTTPError:
        raise SessionNetworkError(
            "YouTube session could not be checked because of a network failure. "
            "Retry 'transcript auth check'"
        ) from None
    if response.status_code == 429 or response.status_code >= 500:
        raise SessionNetworkError(
            f"YouTube session check returned HTTP {response.status_code}. "
            "Retry 'transcript auth check' later"
        )
    flag = logged_in_flag(response.text) if response.status_code == 200 else None
    if flag is False:
        raise SessionError(
            f"YouTube refused the stored session: it expired or was signed out. {REFRESH_HINT}"
        )
    if flag is not True or response.url.host not in {"www.youtube.com", "youtube.com"}:
        raise SessionError(
            "YouTube did not confirm a signed-in session. "
            f"Run 'transcript auth check' or renew it. {REFRESH_HINT}"
        )


def signin_browser() -> str:
    """The Chromium-family browser that opens the sign-in window.

    `browser` in the local settings wins; otherwise the first installed candidate."""
    path = _config_path()
    settings = _read_config(path)
    if "browser" in settings:
        configured = _config_string(settings, "browser", path)
        found = shutil.which(str(Path(configured).expanduser()))
        if found is None:
            raise SessionError(
                f"Set browser to an installed browser executable in {path}"
            )
        return found
    for candidate in BROWSER_CANDIDATES.get(sys.platform, ()):
        found = shutil.which(candidate)
        if found is not None:
            return found
    raise SessionError(
        "No Chromium-family browser was found for the sign-in window. Install Helium "
        f"or Chromium, or set browser to its executable in {path}"
    )


def _browser_command(browser: str, profile: Path, *extra: str) -> list[str]:
    return [
        browser,
        f"--user-data-dir={profile}",
        "--no-first-run",
        "--no-default-browser-check",
        *KEYRING_FLAGS.get(sys.platform, ()),
        *extra,
    ]


def _stop(process: subprocess.Popen) -> None:
    """SIGTERM lets Chromium write its profile and exit; then nothing of it may
    outlive the call, since the profile directory is about to be deleted."""
    if process.poll() is None:
        process.terminate()
    try:
        process.wait(timeout=STOP_GRACE)
    except subprocess.TimeoutExpired:
        pass
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(process.pid, signal.SIGKILL)
    process.wait()


def _youtube_rows(profile: Path) -> set[str]:
    """Names of the unpartitioned YouTube cookies the profile wrote to disk.

    Names are plain text; values stay encrypted and unread. Chromium writes
    new cookies within about 30 seconds, so this lags the browser."""
    for relative in ("Default/Network/Cookies", "Default/Cookies"):
        database = profile / relative
        if not database.is_file():
            continue
        try:
            with contextlib.closing(
                sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True, timeout=1)
            ) as connection:
                columns = {
                    row[1] for row in connection.execute("PRAGMA table_info(cookies)")
                }
                partition = (
                    " AND top_frame_site_key = ''"
                    if "top_frame_site_key" in columns
                    else ""
                )
                rows = connection.execute(
                    "SELECT name FROM cookies WHERE (host_key = '.youtube.com' "
                    f"OR host_key = 'youtube.com' OR host_key LIKE '%.youtube.com'){partition}"
                ).fetchall()
        except sqlite3.Error:
            return set()
        return {str(name) for (name,) in rows}
    return set()


def _sign_in(browser: str, profile: Path, *, timeout: float) -> None:
    """Show Google's YouTube sign-in in a plain browser and close it once the
    YouTube handoff saved a login cookie.

    This browser runs without DevTools: Chromium marks a browser started with
    --remote-debugging-pipe as automated (navigator.webdriver), and Google may
    refuse to sign in such a browser."""
    try:
        process = subprocess.Popen(
            _browser_command(browser, profile, SIGNIN_URL),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            process_group=0,
        )
    except OSError:
        raise SessionError(f"The sign-in browser {browser} could not start") from None
    try:
        print(
            "Sign in to YouTube in the browser window that opened. It closes by "
            "itself about half a minute after YouTube saves the account.",
            file=sys.stderr,
            flush=True,
        )
        deadline = time.monotonic() + timeout
        while True:
            exited = process.poll() is not None
            if LOGIN_COOKIES & _youtube_rows(profile):
                return
            if exited:
                raise SessionError(
                    "The sign-in window closed before YouTube saved the account. "
                    f"Rerun '{REFRESH_COMMAND}' and sign in in the window it opens"
                )
            if time.monotonic() > deadline:
                raise SessionError(
                    f"No YouTube sign-in finished within {int(timeout // 60)} minutes. "
                    f"Rerun '{REFRESH_COMMAND}' and sign in in the window it opens"
                )
            time.sleep(SIGNIN_POLL)
    finally:
        _stop(process)


class DevTools:
    """Chromium's DevTools protocol on --remote-debugging-pipe.

    Messages are JSON ending in NUL: the browser reads file descriptor 3 and
    writes 4. A pipe needs no TCP port, so no other local user can attach."""

    def __init__(self, to_browser: int, from_browser: int) -> None:
        self._out = to_browser
        self._in = from_browser
        self._buffer = b""
        self._id = 0

    def call(self, method: str, **params: object) -> dict:
        self._id += 1
        message = json.dumps({"id": self._id, "method": method, "params": params})
        try:
            os.write(self._out, message.encode() + b"\0")
        except OSError:
            raise SessionError(
                "The browser exited while its cookies were read"
            ) from None
        deadline = time.monotonic() + DEVTOOLS_TIMEOUT
        while True:
            while b"\0" not in self._buffer:
                left = deadline - time.monotonic()
                ready, _, _ = select.select([self._in], [], [], max(left, 0))
                chunk = os.read(self._in, 1 << 16) if ready else None
                if not chunk:
                    raise SessionError(
                        "The browser exited while its cookies were read"
                        if chunk == b""
                        else f"The browser did not answer {method}"
                    )
                self._buffer += chunk
            raw, self._buffer = self._buffer.split(b"\0", 1)
            reply = json.loads(raw)
            if reply.get("id") != self._id:
                continue  # an event, or the reply to an earlier call
            if "error" in reply:
                raise SessionError(f"The browser refused {method}")
            return reply.get("result", {})

    def close(self) -> None:
        for each in (self._out, self._in):
            with contextlib.suppress(OSError):
                os.close(each)


def _start_reader(browser: str, profile: Path) -> tuple[subprocess.Popen, DevTools]:
    """Reopen a closed profile headless on a blank page, with a DevTools pipe."""
    to_read, to_write = os.pipe()
    from_read, from_write = os.pipe()

    def wire() -> None:  # in the child, before exec: the pipe's fixed descriptors
        os.dup2(to_read, 3)
        os.dup2(from_write, 4)

    try:
        process = subprocess.Popen(
            _browser_command(
                browser,
                profile,
                "--headless=new",
                "--remote-debugging-pipe",
                "about:blank",
            ),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            pass_fds=(3, 4),
            preexec_fn=wire,  # noqa: PLW1509 - only dup2 runs between fork and exec
            process_group=0,
        )
    except OSError:
        for each in (to_read, to_write, from_read, from_write):
            os.close(each)
        raise SessionError(f"The browser {browser} could not start") from None
    os.close(to_read)
    os.close(from_write)
    return process, DevTools(to_write, from_read)


def _youtube_cookies(devtools: DevTools) -> list[dict]:
    return [
        cookie
        for cookie in devtools.call("Storage.getCookies").get("cookies", [])
        if isinstance(cookie, dict)
        and (
            (domain := str(cookie.get("domain", "")).lstrip(".")) == "youtube.com"
            or domain.endswith(".youtube.com")
        )
        and "partitionKey" not in cookie
        and cookie.get("name")
    ]


def _read_cookies(browser: str, profile: Path) -> list[dict]:
    """The decrypted YouTube cookies of the closed sign-in profile.

    This second run loads no page, so no site sees its DevTools pipe, and the
    browser hands over values the disk only holds encrypted."""
    process, devtools = _start_reader(browser, profile)
    try:
        return _youtube_cookies(devtools)
    finally:
        with contextlib.suppress(SessionError):
            devtools.call("Browser.close")
        devtools.close()
        _stop(process)


def _write_netscape(path: Path, cookies: list[dict]) -> None:
    """Write DevTools cookies in the Netscape format yt-dlp and the check read."""
    lines = ["# Netscape HTTP Cookie File"]
    for cookie in cookies:
        domain = str(cookie["domain"])
        expires = 0 if cookie.get("session") else max(int(cookie.get("expires", 0)), 0)
        lines.append(
            "\t".join(
                [
                    domain,
                    "TRUE" if domain.startswith(".") else "FALSE",
                    str(cookie.get("path") or "/"),
                    "TRUE" if cookie.get("secure") else "FALSE",
                    str(expires),
                    str(cookie["name"]),
                    str(cookie["value"]),
                ]
            )
        )
    path.write_text("\n".join([*lines, ""]), encoding="utf-8")


def _export_signin(path: Path, *, timeout: float = SIGNIN_TIMEOUT) -> None:
    """Sign in through a browser this call owns, then save its YouTube cookies.

    The browser runs on a temporary profile. It closes before the cookies are
    read, and the profile is deleted after, so no browser is left that could
    rotate the saved session."""
    if sys.platform == "linux" and not (
        os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY")
    ):
        raise SessionError(
            "The sign-in window needs a desktop session, and this shell has no display. "
            f"Run '{REFRESH_COMMAND}' in a terminal on the desktop"
        )
    browser = signin_browser()
    with tempfile.TemporaryDirectory(prefix="transcript-signin-") as directory:
        profile = Path(directory)
        _sign_in(browser, profile, timeout=timeout)
        cookies = _read_cookies(browser, profile)
    if not any(each["name"] in LOGIN_COOKIES for each in cookies):
        raise SessionError(
            "The browser saved no YouTube login. "
            f"Rerun '{REFRESH_COMMAND}' and sign in in the window it opens"
        )
    _write_netscape(path, cookies)


def _run_process(
    command: Sequence[str],
    *,
    input: str | None = None,
    timeout: float | None = None,
    capture: bool = True,
    cwd: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a child; without capture its output goes to stderr, keeping stdout for
    the answer."""
    return subprocess.run(
        list(command),
        input=input,
        stdout=subprocess.PIPE if capture else sys.stderr,
        stderr=subprocess.PIPE if capture else None,
        text=True,
        timeout=timeout,
        cwd=cwd,
        check=False,
    )


# transcript.py swaps in its own child runner, which stops a child gently on a
# signal or deadline; this default keeps the module usable on its own
run_process = _run_process


def _fnox_run(
    arguments: Sequence[str], *, stdin: str | None = None, timeout: float = FNOX_TIMEOUT
) -> subprocess.CompletedProcess[str] | None:
    """Run fnox from the first candidate that exists; None when none is installed.

    Only a missing executable moves on to the next candidate. Output stays captured
    and callers never print it, because it can hold cookie values."""
    for fnox in FNOX_CANDIDATES:
        try:
            return run_process([fnox, *arguments], input=stdin, timeout=timeout)
        except FileNotFoundError:
            continue
        except (OSError, subprocess.SubprocessError):
            raise SessionError(
                f"fnox could not run to reach {VAULT_LABEL}. Check 'fnox list'"
            ) from None
    return None


def _outer_vault_file() -> Path | None:
    """The temporary file an enclosing `fnox exec --only YOUTUBE_COOKIES_TXT` made."""
    value = os.environ.get(VAULT_KEY, "")
    try:
        return Path(value) if value and Path(value).is_file() else None
    except (OSError, ValueError):
        return None


def vault_available() -> bool:
    """True when the vault holds the session. Reads no secret: `fnox list` names keys.

    False only when fnox is not installed or a successful listing omits the key,
    the two cases where a run may go anonymous. A failed or timed-out listing
    raises, because it says nothing about whether the entry exists."""
    if _outer_vault_file() is not None:
        return True
    result = _fnox_run(["list"])
    if result is None:
        return False
    if result.returncode:
        raise SessionError(
            f"'fnox list' failed, so {VAULT_LABEL} could not be checked. "
            "Fix fnox, then retry"
        )
    return re.search(rf"(?m)^\s*{re.escape(VAULT_KEY)}\s", result.stdout) is not None


def _file_script(command: str) -> str:
    """A child shell script that runs `command` only when $YOUTUBE_COOKIES_TXT is a
    file. Without `as_file`, the variable holds the raw value, and the builtin
    `test` keeps it out of any external command's arguments."""
    return f'test -f "${VAULT_KEY}" || exit {NOT_A_FILE}; {command}'


def _require_as_file(result: subprocess.CompletedProcess[str]) -> None:
    if result.returncode == NOT_A_FILE:
        raise SessionError(
            f"{VAULT_LABEL} is not exposed as a file: its entry lacks as_file = true. "
            "Restore it in the dotfiles fnox store, then retry"
        )


def copy_vault_cookies(destination: Path) -> None:
    """Copy the vault session into `destination`, a file the caller made private.

    An enclosing `fnox exec` already provides the temporary file; otherwise one
    `fnox exec` provides it for the length of the copy and removes it."""
    outer = _outer_vault_file()
    if outer is not None:
        try:
            destination.write_bytes(outer.read_bytes())
        except OSError:
            raise SessionError(f"{VAULT_LABEL} could not be read") from None
        return
    result = _fnox_run(
        [
            "exec",
            "--only",
            VAULT_KEY,
            "--if-missing",
            "error",
            "--",
            "/bin/sh",
            "-c",
            _file_script(f'cp -- "${VAULT_KEY}" "$1"'),
            "sh",
            str(destination),
        ]
    )
    if result is None:
        raise SessionError(
            f"fnox was not found, so {VAULT_LABEL} cannot be read. "
            "Install fnox as docs/secrets/how-to/fnox.md in pascalandy/dotfiles describes"
        )
    _require_as_file(result)
    if result.returncode:
        raise SessionError(
            f"{VAULT_LABEL} could not be read from fnox. Check that 'fnox list' "
            f"shows it with as_file = true. {REFRESH_HINT}"
        )


def _entry_has_as_file(source: Path) -> bool:
    try:
        entry = tomllib.loads(source.read_text(encoding="utf-8"))["secrets"][VAULT_KEY]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return isinstance(entry, dict) and entry.get("as_file") is True


def _ensure_as_file(source: Path) -> None:
    """`fnox set` can drop `as_file = true`; restore it on the entry's own line."""
    if _entry_has_as_file(source):
        return
    text = source.read_text(encoding="utf-8")
    pattern = re.compile(rf"(?m)^({re.escape(VAULT_KEY)}\s*=\s*\{{.*?)\s*\}}[ \t]*$")
    patched, count = pattern.subn(r"\1, as_file = true }", text, count=1)
    if count != 1:
        raise SessionError(f"{VAULT_KEY} has no inline entry in {source}")
    source.write_text(patched, encoding="utf-8")
    if not _entry_has_as_file(source):
        raise SessionError(f"Could not keep as_file = true on {VAULT_KEY}")


def vault_source(worktree: Path) -> Path:
    """The fnox store of a dotfiles worktree, which must contain it.

    The folder must be the root of a linked git worktree: the ordinary clone, which
    chezmoi applies from, is never written."""
    root = worktree.expanduser().resolve()
    source = root / VAULT_SOURCE
    hint = "Create one as docs/secrets/how-to/fnox.md in pascalandy/dotfiles describes"
    if not source.is_file():
        raise SessionError(
            f"{root} is not a dotfiles worktree: {VAULT_SOURCE} is missing. {hint}"
        )
    try:
        git = run_process(
            [
                "git",
                "-C",
                str(root),
                "rev-parse",
                "--path-format=absolute",
                "--show-toplevel",
                "--git-dir",
                "--git-common-dir",
            ],
            timeout=FNOX_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError):
        raise SessionError("git could not run to check the dotfiles worktree") from None
    paths = git.stdout.split("\n") if git.returncode == 0 else []
    if (
        len(paths) < 3
        or Path(paths[0]).resolve() != root
        or Path(paths[1]).resolve() == Path(paths[2]).resolve()
    ):
        raise SessionError(
            f"{root} is not the root of a linked git worktree of the dotfiles repo. {hint}"
        )
    return source


def write_vault(candidate: Path, source: Path) -> None:
    """Encrypt the verified candidate into the entry of `source`, then read it back."""
    store = ["-c", str(source)]
    result = _fnox_run(
        [
            "--no-daemon",
            "--non-interactive",
            *store,
            "set",
            VAULT_KEY,
            "--provider",
            "age",
            "--from-file",
            "/dev/stdin",
        ],
        stdin=candidate.read_text(encoding="utf-8"),
    )
    if result is None or result.returncode:
        raise SessionError(f"fnox could not write {VAULT_LABEL} into {source}")
    _ensure_as_file(source)
    check = _fnox_run(
        [
            "--no-daemon",
            "--non-interactive",
            *store,
            "exec",
            "--only",
            VAULT_KEY,
            "--if-missing",
            "error",
            "--",
            "/bin/sh",
            "-c",
            _file_script(f'cmp -s -- "${VAULT_KEY}" "$1"'),
            "sh",
            str(candidate),
        ]
    )
    if check is not None:
        _require_as_file(check)
    if check is None or check.returncode:
        raise SessionError(
            f"{VAULT_LABEL} in {source} does not read back as the verified export"
        )


def refresh_session(
    worktree: Path, *, timeout: float = 60
) -> tuple[list[list[str]], list[str]]:
    """Export, verify, then write the session into a dotfiles worktree's vault.

    The export lives in a private temporary directory for the length of the call.
    A failed export or verification leaves the worktree untouched. Returns the
    changes and the steps that still land them, since the vault changes only
    once the dotfiles PR merges."""
    source = vault_source(worktree)
    if _fnox_run(["--version"]) is None:
        raise SessionError(
            f"fnox not found, so {VAULT_LABEL} could not be written. Install fnox as "
            "docs/secrets/how-to/fnox.md in pascalandy/dotfiles describes"
        )
    with tempfile.TemporaryDirectory(prefix="transcript-renew-") as directory:
        candidate = Path(directory) / "cookies.txt"
        candidate.touch(mode=0o600)
        _export_signin(candidate)
        try:
            check_session(candidate, timeout=min(timeout, 25))
        except SessionNetworkError:
            raise
        except SessionError:
            raise SessionError(
                "YouTube refused the cookies saved as the sign-in window closed. "
                f"Rerun '{REFRESH_COMMAND}' and sign in again"
            ) from None
        write_vault(candidate, source)
    root = source.parents[2]
    in_root = f"cd {shlex.quote(str(root))} &&"
    steps = [
        f"{in_root} git diff --stat   # only {VAULT_SOURCE} changes, one encrypted value",
        f"{in_root} git add {VAULT_SOURCE}",
        f"{in_root} git commit -m 'chore(secrets): refresh the YouTube cookies ciphertext'",
        f"{in_root} git push -u origin HEAD && gh pr create --fill",
        f"{in_root} just merge   # a values-only diff merges without review",
        "uv run <skills checkout>/authoring/andy/transcript/scripts/transcript.py auth check",
    ]
    return [["update", f"{VAULT_LABEL} in {source}"]], steps


def _landing_step(
    command: Sequence[str],
    *,
    cwd: Path,
    capture: bool = True,
    timeout: float = LANDING_TIMEOUT,
) -> str:
    """Run one landing command in `cwd`; return its stdout or raise with its last line."""
    try:
        result = run_process(command, timeout=timeout, capture=capture, cwd=str(cwd))
    except (OSError, subprocess.SubprocessError):
        raise SessionError(f"'{shlex.join(command[:3])}' could not run") from None
    if result.returncode:
        detail = (result.stderr or "").strip().splitlines()[-1:] if capture else []
        raise SessionError(
            f"'{shlex.join(command[:3])}' failed"
            + (f": {detail[0]}" if detail else f" with status {result.returncode}")
        )
    return (result.stdout or "").strip()


def _pr_merged(pr: str, cwd: Path) -> bool:
    with contextlib.suppress(SessionError):
        state = ["gh", "pr", "view", pr, "--json", "state", "--jq", ".state"]
        return _landing_step(state, cwd=cwd) == "MERGED"
    return False


def dotfiles_clone() -> Path:
    """The dotfiles clone chezmoi applies from; a refresh branches off it, never writes it."""
    for chezmoi in CHEZMOI_CANDIDATES:
        try:
            result = run_process([chezmoi, "source-path"], timeout=FNOX_TIMEOUT)
        except FileNotFoundError:
            continue
        except (OSError, subprocess.SubprocessError):
            break
        if result.returncode == 0 and result.stdout.strip():
            return Path(result.stdout.strip())
        break
    raise SessionError(
        "chezmoi could not name the dotfiles clone. Install chezmoi, or pass "
        "--dotfiles-worktree with a worktree of pascalandy/dotfiles"
    )


def _entry_ciphertext(text: str) -> str | None:
    try:
        entry = tomllib.loads(text)["secrets"][VAULT_KEY]
    except (ValueError, KeyError, TypeError):
        return None
    value = entry.get("value") if isinstance(entry, dict) else None
    return value if isinstance(value, str) else None


@dataclass(frozen=True)
class StaleStore:
    """This machine uses another session than the published store, which works."""

    message: str
    fix: str


def _published_session_works(store_text: str) -> bool:
    """Decrypt the published entry alone, through fnox, and ask YouTube about it."""
    with tempfile.TemporaryDirectory(prefix="transcript-published-") as directory:
        store = Path(directory) / "config.toml"
        store.write_text(store_text, encoding="utf-8")  # ciphertexts only
        candidate = Path(directory) / "cookies.txt"
        candidate.touch(mode=0o600)
        result = _fnox_run(
            [
                "--no-daemon",
                "--non-interactive",
                "-c",
                str(store),
                "exec",
                "--only",
                VAULT_KEY,
                "--if-missing",
                "error",
                "--",
                "/bin/sh",
                "-c",
                _file_script(f'cp -- "${VAULT_KEY}" "$1"'),
                "sh",
                str(candidate),
            ]
        )
        if result is None or result.returncode:
            return False
        try:
            check_session(candidate)
        except SessionError:
            return False
        return True


def _quiet_git(arguments: Sequence[str], clone: Path) -> str:
    """A git command that can never prompt: empty stdin and a short deadline."""
    try:
        result = run_process(
            ["git", *arguments], input="", timeout=FNOX_TIMEOUT, cwd=str(clone)
        )
    except (OSError, subprocess.SubprocessError):
        raise SessionError(f"'git {arguments[0]}' could not run") from None
    if result.returncode:
        raise SessionError(f"'git {arguments[0]}' failed")
    return result.stdout or ""


def stale_store() -> StaleStore | None:
    """Tell whether a refused session comes from this machine's store rather
    than from a session that needs renewing.

    It answers only when this machine runs from the deployed fleet store, that
    store's entry differs from the published one, and the published session
    works. Only a refused session pays for this. None when it cannot tell."""
    if _outer_vault_file() is not None:
        return None  # an enclosing `fnox exec` chose the session, not the store
    deployed_path = Path.home() / DEPLOYED_STORE
    try:
        clone = dotfiles_clone()
        _quiet_git(["fetch", "--quiet", "origin"], clone)
        published = _quiet_git(["show", f"origin/HEAD:{VAULT_SOURCE}"], clone)
        dirty = _quiet_git(["status", "--porcelain"], clone).strip()
        deployed = deployed_path.read_text(encoding="utf-8")
    except (SessionError, OSError):
        return None
    ours, theirs = _entry_ciphertext(deployed), _entry_ciphertext(published)
    if ours is None or theirs is None or ours == theirs:
        return None
    try:
        if not _published_session_works(published):
            return None
    except (SessionError, OSError):
        return None
    why = (
        "has uncommitted changes, so the fleet deploy leaves it alone"
        if dirty
        else "has not applied the latest renewal"
    )
    quoted = shlex.quote(str(clone))
    fix = (
        f'cd {quoted} && git fetch -q && tmp="$(mktemp -d)" && '
        'git worktree add -q --detach "$tmp" origin/HEAD && '
        f'chezmoi apply --source "$tmp" ~/{DEPLOYED_STORE}; '
        'git worktree remove --force "$tmp"'
    )
    return StaleStore(
        f"This machine uses a different YouTube session than the published dotfiles "
        f"store, and the published one works: {deployed_path} differs from origin "
        f"because the clone {clone} {why}. No renewal is needed. Deploy only the "
        "vault from origin, without touching that clone",
        fix,
    )


def _require_landing_tools() -> None:
    """Fail before the sign-in, not after it, when the renewal could not land."""
    missing = [tool for tool in ("git", "gh", "just") if shutil.which(tool) is None]
    if _fnox_run(["--version"]) is None:
        missing.append("fnox")
    if missing:
        raise SessionError(
            f"{', '.join(missing)} not found, so a renewal could not land. "
            f"Install {'it' if len(missing) == 1 else 'them'}, then rerun '{REFRESH_COMMAND}'"
        )


def refresh_and_land(*, timeout: float = 60) -> tuple[list[list[str]], list[str]]:
    """Renew the session in a fresh dotfiles worktree, then land it on every machine.

    The worktree branches off the clone's origin/HEAD in a temporary folder. A
    failed export, check or vault write removes it: a store that does not read back
    as the verified export must never land, and a rerun starts with a new
    sign-in. A failure while landing a verified store keeps it and names it, so
    `just merge` there can finish the landing."""
    _require_landing_tools()
    clone = dotfiles_clone()
    _landing_step(["git", "fetch", "--quiet", "origin"], cwd=clone)
    branch = f"chore/youtube-cookies-{time.strftime('%Y%m%d-%H%M%S')}"
    worktree = Path(tempfile.mkdtemp(prefix="dotfiles-youtube-cookies-"))
    _landing_step(
        [
            "git",
            "worktree",
            "add",
            "--quiet",
            "-b",
            branch,
            str(worktree),
            "origin/HEAD",
        ],
        cwd=clone,
    )

    def remove_worktree() -> None:
        with contextlib.suppress(SessionError):
            _landing_step(
                ["git", "worktree", "remove", "--force", str(worktree)], cwd=clone
            )
            _landing_step(["git", "branch", "-D", branch], cwd=clone)

    try:
        changes, _steps = refresh_session(worktree, timeout=timeout)
    except BaseException:
        remove_worktree()
        raise
    pr = None
    try:
        _landing_step(["git", "add", "--all"], cwd=worktree)
        changed = _landing_step(
            ["git", "diff", "--cached", "--name-only"], cwd=worktree
        )
        if changed.splitlines() != [VAULT_SOURCE]:
            raise SessionError(f"the worktree changed more than {VAULT_SOURCE}")
        _landing_step(["git", "commit", "--quiet", "-m", LANDING_TITLE], cwd=worktree)
        _landing_step(["git", "push", "--quiet", "-u", "origin", "HEAD"], cwd=worktree)
        pr = _landing_step(
            ["gh", "pr", "create", "--title", LANDING_TITLE, "--body", LANDING_BODY],
            cwd=worktree,
        ).splitlines()[-1]
        _landing_step(
            ["just", "merge"], cwd=worktree, capture=False, timeout=MERGE_TIMEOUT
        )
    except SessionError as error:
        # `just merge` also fails when the PR merged but a machine skipped the deploy
        if pr is not None and _pr_merged(pr, worktree):
            remove_worktree()
            raise SessionError(
                f"The renewed session landed in {pr}, but 'just merge' did not deploy "
                "it on every machine: read its report above. A machine whose dotfiles "
                "clone it left alone keeps its old session until that clone is clean "
                "and pulled"
            ) from None
        raise SessionError(
            f"{error}. The renewed session waits in {worktree} on branch {branch}: "
            "finish there by committing, pushing and opening the PR if missing, "
            "then run 'just merge'"
        ) from None
    remove_worktree()
    return [*changes, ["merge", pr]], ["just transcript-cli auth check"]
