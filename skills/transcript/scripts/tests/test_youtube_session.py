"""The fnox vault holds the session; reading, renewal and pre-paid authentication."""

from __future__ import annotations

import json
import logging
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
import transcript
import youtube_session as session
import youtube_smoke

REAL_FNOX_RUN = session._fnox_run
REAL_STALE_STORE = session.stale_store

URL = "https://www.youtube.com/watch?v=EIEc43CxIvY"
VALUE = "synthetic-session-must-not-appear-in-diagnostics"


@pytest.fixture(autouse=True)
def isolated_session_config(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))


def write_cookies(path: Path, value: str = VALUE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t0\tSID\t{value}\n",
        encoding="utf-8",
    )


LABEL = session.VAULT_LABEL
COOKIES = f"# Netscape HTTP Cookie File\n.youtube.com\tTRUE\t/\tTRUE\t0\tSID\t{VALUE}\n"
STORE_LINE = 'YOUTUBE_COOKIES_TXT= { provider = "age", value = "CIPHERTEXT" }'


class FakeFnox:
    """A stand-in for `_fnox_run` that keeps the vault value in memory."""

    def __init__(self, *, listed: bool = True, stored: str | None = COOKIES) -> None:
        self.listed = listed
        self.stored = stored
        self.calls: list[list[str]] = []
        self.stdin: list[str | None] = []

    def __call__(self, arguments, *, stdin=None, timeout=15):
        arguments = list(arguments)
        self.calls.append(arguments)
        self.stdin.append(stdin)
        ok = subprocess.CompletedProcess(arguments, 0, "", "")
        if arguments == ["list"]:
            key = (
                f" {session.VAULT_KEY}  provider (age) [file]\n" if self.listed else ""
            )
            return subprocess.CompletedProcess(arguments, 0, key, "")
        if "set" in arguments:
            self.stored = stdin
            store = Path(arguments[arguments.index("-c") + 1])
            kept = [
                line
                for line in store.read_text(encoding="utf-8").splitlines()
                if not line.startswith(session.VAULT_KEY)
            ]
            store.write_text("\n".join([*kept, STORE_LINE, ""]), encoding="utf-8")
            return ok
        if "exec" in arguments and self.stored is not None:
            target = Path(arguments[-1])
            if arguments[-2] == "sh" and "cmp" in arguments[-3]:
                same = target.read_text(encoding="utf-8") == self.stored
                return subprocess.CompletedProcess(arguments, 0 if same else 1, "", "")
            target.write_text(self.stored, encoding="utf-8")
            return ok
        return subprocess.CompletedProcess(arguments, 1, "", "no such secret")


def writes(fnox: FakeFnox) -> list[list[str]]:
    """The vault calls beyond the `fnox --version` presence probe."""
    return [call for call in fnox.calls if call != ["--version"]]


def use_vault(monkeypatch, fnox: FakeFnox) -> FakeFnox:
    monkeypatch.setattr(session, "_fnox_run", fnox)
    return fnox


def test_the_vault_is_the_cookie_source_when_no_cookies_file_is_given(
    monkeypatch, capsys
) -> None:
    fnox = use_vault(monkeypatch, FakeFnox())
    monkeypatch.setattr(
        transcript, "validate_env", lambda *_a: pytest.fail("credentials")
    )

    assert transcript.select_youtube_auth(None) == transcript.CookieFile(
        verify_session=True
    )
    assert transcript.main(["run", "youtube", "--url", URL, "--dry-run"]) == 0
    answer = json.loads(capsys.readouterr().out)
    assert answer["source"]["cookies_file"] == LABEL
    assert answer["pending_checks"][0] == (
        "the YouTube session: a real run checks that the stored cookies still sign in"
    )
    # A dry run names the source from `fnox list`, never from a decryption
    assert all(call == ["list"] for call in fnox.calls)


def test_an_explicit_cookies_file_wins_over_the_vault(monkeypatch, tmp_path) -> None:
    fnox = use_vault(monkeypatch, FakeFnox())
    explicit = tmp_path / "mine.txt"
    write_cookies(explicit)

    selected = transcript.select_youtube_auth(explicit)

    assert selected == transcript.CookieFile(explicit.resolve())
    assert not selected.verify_session and fnox.calls == []


@pytest.mark.parametrize("fnox", [None, FakeFnox(listed=False)])
def test_without_a_vault_entry_runs_stay_anonymous(monkeypatch, fnox) -> None:
    monkeypatch.setattr(session, "_fnox_run", fnox or (lambda *_a, **_k: None))

    assert transcript.select_youtube_auth(None) == "anonymous"


def test_an_enclosing_fnox_exec_provides_the_cookie_file(monkeypatch, tmp_path) -> None:
    outer = tmp_path / "outer-cookies.txt"
    outer.write_text(COOKIES, encoding="utf-8")
    monkeypatch.setenv(session.VAULT_KEY, str(outer))
    monkeypatch.setattr(
        session, "_fnox_run", lambda *_a, **_k: pytest.fail("fnox ran again")
    )

    source = transcript.select_youtube_auth(None)
    with transcript.private_cookie_file(source) as copy:
        assert copy != outer and copy.read_text(encoding="utf-8") == COOKIES


def test_vault_cookies_exist_only_in_a_private_temporary_copy(
    monkeypatch, tmp_path
) -> None:
    fnox = use_vault(monkeypatch, FakeFnox())
    seen = []

    with transcript.private_cookie_file(transcript.CookieFile()) as copy:
        seen.append(copy)
        assert copy.read_text(encoding="utf-8") == COOKIES
        assert copy.stat().st_mode & 0o777 == 0o600
        assert copy.parent.stat().st_mode & 0o777 == 0o700

    assert not seen[0].exists() and not seen[0].parent.exists()
    exec_call = fnox.calls[0]
    assert exec_call[:6] == [
        "exec",
        "--only",
        session.VAULT_KEY,
        "--if-missing",
        "error",
        "--",
    ]
    assert VALUE not in " ".join(exec_call)


def test_fnox_candidates_move_on_only_when_the_executable_is_missing(
    monkeypatch,
) -> None:
    tried = []

    def run(command, **_kwargs):
        tried.append(command[0])
        if command[0] != session.FNOX_CANDIDATES[2]:
            raise FileNotFoundError
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(session, "run_process", run)
    assert REAL_FNOX_RUN(["list"]) is not None
    assert tried == list(session.FNOX_CANDIDATES)

    tried.clear()

    def broken(command, **_kwargs):
        tried.append(command[0])
        raise subprocess.TimeoutExpired(command, 15)

    monkeypatch.setattr(session, "run_process", broken)
    with pytest.raises(session.SessionError):
        REAL_FNOX_RUN(["list"])
    assert tried == [session.FNOX_CANDIDATES[0]]


@pytest.mark.parametrize("queued", [False, True])
def test_vault_session_is_verified_before_credentials_and_paid_work(
    monkeypatch, capsys, queued
) -> None:
    use_vault(monkeypatch, FakeFnox())
    checked = []

    def reject(path, **_k):
        checked.append(path.read_text(encoding="utf-8"))
        raise session.SessionError("Session expired. Run 'transcript auth refresh'")

    monkeypatch.setattr(session, "check_session", reject)
    monkeypatch.setattr(
        transcript, "validate_env", lambda *_a: pytest.fail("credentials")
    )
    urls = [URL, "https://www.youtube.com/watch?v=QwpTAk_IiyU"] if queued else [URL]
    assert transcript.main(["run", "youtube", "--url", *urls, "--no-summary"]) == 1
    output = capsys.readouterr()
    assert checked == [COOKIES]
    assert output.out == "" and "fix: just transcript-auth-refresh" in output.err
    assert VALUE not in output.err


def test_an_accepted_vault_session_reaches_credentials(monkeypatch) -> None:
    use_vault(monkeypatch, FakeFnox())
    monkeypatch.setattr(session, "check_session", lambda *_a, **_k: None)
    reached = []

    def credentials(*_a):
        reached.append(True)
        raise transcript.CredentialError("stop here")

    monkeypatch.setattr(transcript, "validate_env", credentials)

    assert transcript.main(["run", "youtube", "--url", URL, "--no-summary"]) == 1
    assert reached == [True]


@pytest.mark.parametrize(
    "flag,status", [(True, 200), (False, 200), (None, 200), (None, 429)]
)
def test_check_requires_positive_server_login_and_keeps_diagnostics_private(
    monkeypatch, capsys, flag, status
) -> None:
    use_vault(monkeypatch, FakeFnox())
    original = httpx.Client

    def respond(request):
        assert VALUE in request.headers["cookie"]
        body = "ytcfg.set(" + json.dumps({"LOGGED_IN": flag}) + ");" + VALUE
        return httpx.Response(status, text=body)

    monkeypatch.setattr(
        session.httpx,
        "Client",
        lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(respond)),
    )
    code = transcript.main(["auth", "check"])
    output = capsys.readouterr()
    assert code == (0 if flag is True else 75 if status == 429 else 1)
    assert VALUE not in output.out + output.err
    if code == 0:
        assert json.loads(output.out) == {
            "ok": True,
            "authenticated": True,
            "file": LABEL,
        }
    else:
        assert output.out == ""


def test_check_without_a_vault_entry_names_the_refresh(monkeypatch, capsys) -> None:
    use_vault(monkeypatch, FakeFnox(listed=False))

    assert transcript.main(["auth", "check"]) == 1
    assert "just transcript-auth-refresh" in capsys.readouterr().err


def test_the_session_check_keeps_http_transport_logs_out_of_debug(
    monkeypatch, tmp_path, caplog
) -> None:
    cookies = tmp_path / "cookies.txt"
    write_cookies(cookies)
    set_cookie = "SID=synthetic-set-cookie-value; Path=/"

    def respond(request):
        # What httpcore's debug records carry for a real response
        for name in session.HTTP_LOGGERS:
            logging.getLogger(f"{name}.http11").debug(
                "receive_response_headers.complete return_value=%r",
                [(b"Set-Cookie", set_cookie.encode())],
            )
        body = "ytcfg.set(" + json.dumps({"LOGGED_IN": True}) + ");"
        return httpx.Response(200, text=body, headers={"Set-Cookie": set_cookie})

    original = httpx.Client
    monkeypatch.setattr(
        session.httpx,
        "Client",
        lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(respond)),
    )
    # A caller may set DEBUG on a child logger explicitly; the guard still holds
    child = logging.getLogger("httpcore.http11")
    before = child.level
    child.setLevel(logging.DEBUG)
    try:
        with caplog.at_level(logging.DEBUG):
            session.check_session(cookies)
            child.debug("after the check")
    finally:
        child.setLevel(before)

    assert "synthetic-set-cookie-value" not in caplog.text
    assert "after the check" in caplog.text  # the loggers work again afterwards
    assert not child.disabled


@pytest.mark.parametrize("failure", ["exit", "timeout"])
def test_a_failed_vault_listing_is_an_error_not_an_absent_entry(
    monkeypatch, capsys, failure
) -> None:
    def run(command, **_kwargs):
        if failure == "timeout":
            raise subprocess.TimeoutExpired(command, 15)
        return subprocess.CompletedProcess(command, 2, "", "boom")

    monkeypatch.setattr(session, "_fnox_run", REAL_FNOX_RUN)
    monkeypatch.setattr(session, "run_process", run)
    monkeypatch.setattr(session, "FNOX_CANDIDATES", ("fnox",))
    monkeypatch.delenv(session.VAULT_KEY, raising=False)

    with pytest.raises(session.SessionError):
        session.vault_available()
    # No transport is chosen: a run cannot slip into anonymous access
    with pytest.raises(transcript.ConfigurationError):
        transcript.select_youtube_auth(None)
    assert transcript.main(["auth", "check"]) == 1
    error = capsys.readouterr().err
    assert (
        "not in the vault" not in error and "just transcript-auth-refresh" not in error
    )


def test_a_missing_fnox_or_an_omitting_listing_is_the_only_anonymous_fallback(
    monkeypatch,
) -> None:
    monkeypatch.delenv(session.VAULT_KEY, raising=False)
    monkeypatch.setattr(session, "_fnox_run", lambda *_a, **_k: None)
    assert session.vault_available() is False
    use_vault(monkeypatch, FakeFnox(listed=False))
    assert session.vault_available() is False


class ShellFnox:
    """A `_fnox_run` that runs the child shell command with the vault value in
    $YOUTUBE_COOKIES_TXT, and PATH shims that record any external call."""

    def __init__(self, tmp_path: Path, value: str) -> None:
        shims = tmp_path / "shims"
        shims.mkdir()
        self.calls = tmp_path / "external-calls"
        for name in ("cp", "cmp", "test"):
            shim = shims / name
            shim.write_text(f'#!/bin/sh\necho "$@" >> "{self.calls}"\n')
            shim.chmod(0o755)
        self.env = {"PATH": f"{shims}:/usr/bin:/bin", session.VAULT_KEY: value}

    def __call__(self, arguments, *, stdin=None, timeout=15):
        arguments = list(arguments)
        if "set" in arguments:
            store = Path(arguments[arguments.index("-c") + 1])
            store.write_text(f"[secrets]\n{STORE_LINE[:-1]}, as_file = true }}\n")
            return subprocess.CompletedProcess(arguments, 0, "", "")
        command = arguments[arguments.index("--") + 1 :]
        return subprocess.run(
            command, env=self.env, capture_output=True, text=True, check=False
        )


def test_a_vault_value_that_is_not_a_file_never_reaches_an_external_command(
    monkeypatch, tmp_path
) -> None:
    raw = "synthetic-raw-value-not-a-path"
    monkeypatch.delenv(session.VAULT_KEY, raising=False)
    shell = ShellFnox(tmp_path, raw)
    monkeypatch.setattr(session, "_fnox_run", shell)
    destination = tmp_path / "copy.txt"
    candidate = tmp_path / "candidate.txt"
    write_cookies(candidate)

    with pytest.raises(session.SessionError, match="as_file") as copied:
        session.copy_vault_cookies(destination)
    root = make_dotfiles(tmp_path)
    with pytest.raises(session.SessionError, match="as_file") as written:
        session.write_vault(candidate, session.vault_source(root))

    assert not shell.calls.exists() and not destination.exists()
    assert raw not in f"{copied.value} {written.value}"


def git(directory: Path, *arguments: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=test",
            "-c",
            "user.email=test@example.com",
            "-C",
            str(directory),
            *arguments,
        ],
        check=True,
        capture_output=True,
    )


def make_clone(tmp_path: Path) -> Path:
    """An ordinary dotfiles clone holding the fnox store, like chezmoi's source."""
    clone = tmp_path / "dotfiles-clone"
    store = clone / session.VAULT_SOURCE
    store.parent.mkdir(parents=True)
    store.write_text('[secrets]\nOTHER= { provider = "age", value = "X" }\n')
    git(clone, "init", "-q")
    git(clone, "add", ".")
    git(clone, "commit", "-q", "-m", "init")
    return clone


def make_dotfiles(tmp_path: Path, name: str = "dotfiles-worktree") -> Path:
    """A linked worktree of that clone, the only folder a refresh may write."""
    clone = make_clone(tmp_path)
    root = tmp_path / name
    git(clone, "worktree", "add", "-q", "--no-checkout", "-b", "refresh", str(root))
    store = root / session.VAULT_SOURCE
    store.parent.mkdir(parents=True)
    shutil.copyfile(clone / session.VAULT_SOURCE, store)
    return root


@pytest.mark.parametrize("accepted", [True, False])
def test_refresh_verifies_then_writes_only_the_vault_never_a_plaintext_file(
    tmp_path, monkeypatch, accepted
) -> None:
    root = make_dotfiles(tmp_path)
    store = root / session.VAULT_SOURCE
    before = store.read_text()
    fnox = use_vault(monkeypatch, FakeFnox(stored=None))
    export_paths = []

    def export(path):
        export_paths.append(path)
        write_cookies(path)

    def verify(path, **_kwargs):
        assert VALUE in path.read_text()
        assert writes(fnox) == []  # verified before any vault write
        if not accepted:
            raise session.SessionError("Sign in again")

    monkeypatch.setattr(session, "_export_signin", export)
    monkeypatch.setattr(session, "check_session", verify)

    if not accepted:
        with pytest.raises(session.SessionError):
            session.refresh_session(root)
        assert writes(fnox) == [] and store.read_text() == before
        return
    changes, steps = session.refresh_session(root)

    assert changes == [["update", f"{LABEL} in {store}"]]
    set_call = next(call for call in fnox.calls if "set" in call)
    assert set_call[set_call.index("set") :] == [
        "set",
        session.VAULT_KEY,
        "--provider",
        "age",
        "--from-file",
        "/dev/stdin",
    ]
    assert set_call[set_call.index("-c") + 1] == str(store)
    assert fnox.stdin[fnox.calls.index(set_call)] == fnox.stored
    assert VALUE in fnox.stored and VALUE not in json.dumps(fnox.calls)
    # fnox set dropped as_file; refresh restores it on the entry's line
    assert (
        'YOUTUBE_COOKIES_TXT= { provider = "age", value = "CIPHERTEXT", as_file = true }'
        in store.read_text()
    )
    assert "OTHER=" in store.read_text()
    # The export lived in a temporary directory that is gone, and no cookie file remains
    assert export_paths and not export_paths[0].exists()
    files = sorted(
        path.name
        for path in tmp_path.rglob("*")
        if path.is_file() and ".git" not in path.parts and path.name != ".git"
    )
    # the clone's tracked store and the worktree's checkout of it, nothing else
    assert files == ["private_config.toml"] * 2
    assert "just merge" in " ".join(steps) and VALUE not in " ".join(steps)


def test_refresh_steps_start_in_the_quoted_dotfiles_worktree(
    tmp_path, monkeypatch
) -> None:
    root = make_dotfiles(tmp_path, "dotfiles worktree")
    use_vault(monkeypatch, FakeFnox(stored=None))
    monkeypatch.setattr(session, "_export_signin", lambda path: write_cookies(path))
    monkeypatch.setattr(session, "check_session", lambda *_a, **_k: None)

    _, steps = session.refresh_session(root)

    in_root = f"cd {shlex.quote(str(root))} && "
    handoff = steps[:-1]  # the last step re-checks the session from anywhere
    assert len(handoff) == 5 and all(step.startswith(in_root) for step in handoff)
    assert "auth check" in steps[-1]
    assert next(step for step in steps if "gh pr create" in step) == (
        in_root + "git push -u origin HEAD && gh pr create --fill"
    )


def test_refresh_refuses_a_folder_that_is_not_a_dotfiles_worktree(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(session, "_export_signin", lambda *_a: pytest.fail("export"))
    with pytest.raises(session.SessionError, match="not a dotfiles worktree"):
        session.refresh_session(tmp_path)


def test_refresh_refuses_the_ordinary_clone_and_a_subfolder(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(session, "_export_signin", lambda *_a: pytest.fail("export"))
    worktree = make_dotfiles(tmp_path)
    clone = tmp_path / "dotfiles-clone"
    nested = worktree / "dot_config" / "private_fnox"
    (nested / session.VAULT_SOURCE).parent.mkdir(parents=True)
    (nested / session.VAULT_SOURCE).touch()

    for refused in (clone, nested):
        with pytest.raises(session.SessionError, match="linked git worktree"):
            session.refresh_session(refused)
    assert session.vault_source(worktree) == worktree / session.VAULT_SOURCE


def make_remote_dotfiles(tmp_path: Path) -> tuple[Path, Path]:
    """A bare origin and the clone chezmoi applies from, with origin/HEAD set."""
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    seed = make_clone(tmp_path)
    git(seed, "push", "-q", str(origin), "HEAD:main")
    clone = tmp_path / "chezmoi-source"
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    return origin, clone


class FakeTools:
    """Real git; chezmoi names the clone, gh and just only record their call."""

    def __init__(
        self, clone: Path, *, merge_fails: bool = False, merged: bool = False
    ) -> None:
        self.clone = clone
        self.merge_fails = merge_fails
        self.merged = merged
        self.calls: list[tuple[list[str], str | None]] = []

    def __call__(self, command, *, input=None, timeout=None, capture=True, cwd=None):
        command = list(command)
        self.calls.append((command, cwd))
        if command[0].endswith("chezmoi"):
            return subprocess.CompletedProcess(command, 0, f"{self.clone}\n", "")
        if command[:3] == ["gh", "pr", "create"]:
            url = "https://github.com/example/dotfiles/pull/7"
            return subprocess.CompletedProcess(command, 0, f"{url}\n", "")
        if command[:3] == ["gh", "pr", "view"]:
            state = "MERGED" if self.merged else "OPEN"
            return subprocess.CompletedProcess(command, 0, f"{state}\n", "")
        if command == ["just", "merge"]:
            return subprocess.CompletedProcess(
                command, int(self.merge_fails), None, None
            )
        return session._run_process(command, input=input, timeout=timeout, cwd=cwd)


def test_refresh_without_a_worktree_lands_the_vault_change_then_cleans_up(
    tmp_path, monkeypatch, capsys
) -> None:
    origin, clone = make_remote_dotfiles(tmp_path)
    tools = FakeTools(clone)
    monkeypatch.setattr(session, "run_process", tools)
    for name in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{name}_NAME", "test")
        monkeypatch.setenv(f"GIT_{name}_EMAIL", "test@example.com")
    use_vault(monkeypatch, FakeFnox(stored=None))
    monkeypatch.setattr(session, "_export_signin", lambda path: write_cookies(path))
    monkeypatch.setattr(session, "check_session", lambda *_a, **_k: None)

    code = transcript.main(["auth", "refresh"])

    output = capsys.readouterr()
    assert code == 0, output.err
    answer = json.loads(output.out)
    assert answer["changes"][-1] == [
        "merge",
        "https://github.com/example/dotfiles/pull/7",
    ]
    assert answer["next"] == ["just transcript-cli auth check"]
    worktree = next(cwd for command, cwd in tools.calls if command == ["just", "merge"])
    assert next(cwd for command, cwd in tools.calls if command[0] == "gh") == worktree
    # The pushed branch carries one commit that changes only the vault entry
    branches = subprocess.run(
        ["git", "-C", str(origin), "branch", "--list", "chore/youtube-cookies-*"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert len(branches) == 1
    changed = subprocess.run(
        ["git", "-C", str(origin), "diff", "--name-only", f"main..{branches[0]}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    assert changed == [session.VAULT_SOURCE]
    # The clone chezmoi applies from never changed, and the worktree is gone
    status = subprocess.run(
        ["git", "-C", str(clone), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert status == "" and not Path(worktree).exists()
    worktrees = subprocess.run(
        ["git", "-C", str(clone), "worktree", "list"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    assert len(worktrees) == 1


@pytest.mark.parametrize("failure", ["refused", "merge", "deploy"])
def test_refresh_without_a_worktree_keeps_it_only_once_the_vault_changed(
    tmp_path, monkeypatch, capsys, failure
) -> None:
    origin, clone = make_remote_dotfiles(tmp_path)
    tools = FakeTools(
        clone, merge_fails=failure != "refused", merged=failure == "deploy"
    )
    monkeypatch.setattr(session, "run_process", tools)
    for name in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{name}_NAME", "test")
        monkeypatch.setenv(f"GIT_{name}_EMAIL", "test@example.com")
    use_vault(monkeypatch, FakeFnox(stored=None))
    monkeypatch.setattr(session, "_export_signin", lambda path: write_cookies(path))

    def check(*_a, **_k):
        if failure == "refused":
            raise session.SessionError("YouTube refused the stored session")

    monkeypatch.setattr(session, "check_session", check)

    code = transcript.main(["auth", "refresh"])

    error = json.loads(capsys.readouterr().err.splitlines()[-1])["errors"][0]
    assert code == 1
    worktrees = subprocess.run(
        ["git", "-C", str(clone), "worktree", "list", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    if failure == "refused":
        assert "saved as the sign-in window closed" in error
        assert "stored session" not in error
        assert worktrees.count("worktree ") == 1
        assert all(command[0] != "gh" for command, _cwd in tools.calls)
    elif failure == "merge":
        assert worktrees.count("worktree ") == 2
        kept = next(cwd for command, cwd in tools.calls if command == ["just", "merge"])
        assert kept in error and "just merge" in error
    else:
        # The PR merged and only the deploy missed a machine: nothing is left to finish
        assert worktrees.count("worktree ") == 1
        assert "landed in https://github.com/example/dotfiles/pull/7" in error
        assert "waits in" not in error


def test_refresh_dry_run_without_a_worktree_names_the_clone_and_writes_nothing(
    tmp_path, monkeypatch, capsys
) -> None:
    _origin, clone = make_remote_dotfiles(tmp_path)
    tools = FakeTools(clone)
    monkeypatch.setattr(session, "run_process", tools)
    monkeypatch.setattr(
        session, "refresh_and_land", lambda *_a, **_k: pytest.fail("mutation")
    )

    code = transcript.main(["auth", "refresh", "--dry-run"])

    answer = json.loads(capsys.readouterr().out)
    assert code == 0
    assert answer["changes"][0] == ["create", f"worktree of {clone} from origin/HEAD"]
    assert [command[0] for command, _cwd in tools.calls] == ["chezmoi"]


def test_refresh_dry_run_names_the_vault_without_opening_a_browser_or_writing(
    tmp_path, monkeypatch, capsys
) -> None:
    root = make_dotfiles(tmp_path)
    monkeypatch.setattr(
        session, "refresh_session", lambda *_a, **_k: pytest.fail("mutation")
    )
    code = transcript.main(
        ["auth", "refresh", "--dry-run", "--dotfiles-worktree", str(root)]
    )
    answer = json.loads(capsys.readouterr().out)
    assert code == 0
    assert answer["changes"] == [
        ["update", f"{LABEL} in {root / session.VAULT_SOURCE}"]
    ]


def test_refresh_leaves_no_ssh_or_target_file_options() -> None:
    help_text = transcript.build_parser().format_help()
    for retired in ("--to", "youtube-targets"):
        assert retired not in help_text
    assert not hasattr(session, "targets_file") and not hasattr(session, "session_file")


# A stand-in browser. Without --remote-debugging-pipe it is the sign-in window:
# it writes a cookie database whose YouTube login rows appear shortly after it
# starts, then waits for SIGTERM. With the pipe it is the headless reader that
# answers DevTools on file descriptors 3 and 4. Each launch appends its arguments.
FAKE_BROWSER = r"""
import json, os, signal, sqlite3, sys, time
from pathlib import Path
record = Path(os.environ["FAKE_BROWSER_RECORD"])
mode = os.environ.get("FAKE_BROWSER_MODE", "signs-in")
with record.open("a") as stream:
    stream.write(json.dumps(sys.argv[1:]) + "\n")
profile = Path(next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--user-data-dir=")))
value = os.environ["FAKE_BROWSER_VALUE"]
login = [(".youtube.com", "__Secure-3PSID", ""), (".youtube.com", "SID", ""),
         ("music.youtube.com", "PREF", ""), (".google.com", "SID", ""),
         ("notyoutube.com", "SID", ""), (".youtube.com", "LOGIN_INFO", "https://example.com")]
if "--remote-debugging-pipe" not in sys.argv:
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    database = profile / "Default" / "Network" / "Cookies"
    database.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(database)
    db.execute("CREATE TABLE cookies (host_key TEXT, name TEXT, top_frame_site_key TEXT)")
    db.execute("INSERT INTO cookies VALUES ('.youtube.com', 'YSC', '')")
    db.commit()
    if mode == "closes":
        sys.exit(0)
    time.sleep(0.2)
    if mode.startswith("signs-in"):
        db.executemany("INSERT INTO cookies VALUES (?, ?, ?)", login)
        db.commit()
    while True:
        time.sleep(1)
def cookie(domain, name, **extra):
    return {"domain": domain, "name": name, "value": value, "path": "/",
            "expires": 4102444800.5, "secure": True, "session": False, **extra}
signed_in = [
    cookie(".youtube.com", "__Secure-3PSID"),
    cookie(".youtube.com", "SID"),
    cookie("music.youtube.com", "PREF", session=True, expires=-1),
    cookie(".google.com", "SID"),
    cookie("notyoutube.com", "SID"),
    cookie(".youtube.com", "LOGIN_INFO", partitionKey={"topLevelSite": "https://example.com"}),
]
if mode.endswith("reader-anonymous"):
    signed_in = [cookie(".youtube.com", "YSC")]
buffer = b""
while True:
    chunk = os.read(3, 65536)
    if not chunk:
        break
    buffer += chunk
    while b"\0" in buffer:
        raw, buffer = buffer.split(b"\0", 1)
        message = json.loads(raw)
        if message["method"] == "Browser.close":
            os.write(4, json.dumps({"id": message["id"], "result": {}}).encode() + b"\0")
            sys.exit(0)
        result = {"cookies": signed_in} if message["method"] == "Storage.getCookies" else {}
        os.write(4, json.dumps({"id": 0, "method": "Some.event"}).encode() + b"\0")
        os.write(4, json.dumps({"id": message["id"], "result": result}).encode() + b"\0")
"""


@pytest.fixture
def fake_browser(tmp_path, monkeypatch):
    """Point the local settings at the stand-in browser; return its launch record."""
    script = tmp_path / "fake_browser.py"
    script.write_text(FAKE_BROWSER, encoding="utf-8")
    browser = tmp_path / "fake-browser"
    browser.write_text(
        f'#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(script))} "$@"\n',
        encoding="utf-8",
    )
    browser.chmod(0o755)
    config = tmp_path / "config/transcript/youtube-session.toml"
    config.parent.mkdir(parents=True)
    config.write_text(f"browser = {json.dumps(str(browser))}\n", encoding="utf-8")
    record = tmp_path / "browser-launches.jsonl"
    monkeypatch.setenv("FAKE_BROWSER_RECORD", str(record))
    monkeypatch.setenv("FAKE_BROWSER_VALUE", VALUE)
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.setattr(session, "SIGNIN_POLL", 0.05)
    monkeypatch.setattr(session, "STOP_GRACE", 5)
    return record


def launches(record: Path) -> list[list[str]]:
    return [json.loads(line) for line in record.read_text().splitlines()]


def test_renewal_signs_in_a_plain_browser_then_reads_it_closed(
    tmp_path, monkeypatch, capsys, fake_browser
) -> None:
    root = make_dotfiles(tmp_path)
    fnox = use_vault(monkeypatch, FakeFnox(stored=None))
    checked = []

    def verify(path, **_kwargs):
        checked.append(path.read_text())

    monkeypatch.setattr(session, "check_session", verify)

    code = transcript.main(["auth", "refresh", "--dotfiles-worktree", str(root)])

    output = capsys.readouterr()
    assert code == 0, output.err
    assert "Sign in to YouTube in the browser window that opened" in output.err
    assert VALUE not in output.out + output.err
    window, reader = launches(fake_browser)
    # Google sees a browser without DevTools; only the page-less reader has the pipe
    assert window[-1] == session.SIGNIN_URL
    assert not any("remote-debugging" in a or "headless" in a for a in window)
    assert {"--remote-debugging-pipe", "--headless=new", "about:blank"} <= set(reader)
    assert not any(a.startswith("--remote-debugging-port") for a in window + reader)
    profiles = {a for a in window + reader if a.startswith("--user-data-dir=")}
    assert len(profiles) == 1  # the reader opens the profile the window signed in
    profile = Path(profiles.pop().split("=", 1)[1])
    assert not profile.exists()  # nothing is left that could rotate the session
    rows = {
        (fields[0], fields[4], fields[5])
        for fields in (line.split("\t") for line in fnox.stored.splitlines())
        if len(fields) == 7
    }
    assert rows == {
        (".youtube.com", "4102444800", "__Secure-3PSID"),
        (".youtube.com", "4102444800", "SID"),
        ("music.youtube.com", "0", "PREF"),
    }
    assert checked and checked[-1] == fnox.stored


def test_a_window_closed_before_sign_in_names_the_rerun(
    tmp_path, monkeypatch, capsys, fake_browser
) -> None:
    root = make_dotfiles(tmp_path)
    monkeypatch.setenv("FAKE_BROWSER_MODE", "closes")
    fnox = use_vault(monkeypatch, FakeFnox(stored=None))
    monkeypatch.setattr(
        session, "check_session", lambda *_a, **_k: pytest.fail("check")
    )

    code = transcript.main(["auth", "refresh", "--dotfiles-worktree", str(root)])

    error = json.loads(capsys.readouterr().err.splitlines()[-1])["errors"][0]
    assert code == 1 and writes(fnox) == []
    assert "window closed before YouTube saved the account" in error
    assert session.REFRESH_COMMAND in error
    assert len(launches(fake_browser)) == 1  # no reader after a failed sign-in


def test_a_sign_in_that_never_finishes_times_out_and_stops_the_browser(
    tmp_path, monkeypatch, fake_browser
) -> None:
    monkeypatch.setenv("FAKE_BROWSER_MODE", "waits")
    started = []
    real_popen = session.subprocess.Popen

    def popen(*args, **kwargs):
        started.append(real_popen(*args, **kwargs))
        return started[-1]

    monkeypatch.setattr(session.subprocess, "Popen", popen)

    with pytest.raises(session.SessionError, match="No YouTube sign-in finished"):
        session._export_signin(tmp_path / "cookies.txt", timeout=0.5)
    assert started and all(process.poll() is not None for process in started)


def test_a_reader_without_a_login_refuses_the_export(
    tmp_path, monkeypatch, fake_browser
) -> None:
    monkeypatch.setenv("FAKE_BROWSER_MODE", "signs-in, reader-anonymous")
    with pytest.raises(session.SessionError, match="saved no YouTube login"):
        session._export_signin(tmp_path / "cookies.txt")
    assert not (tmp_path / "cookies.txt").exists()


def test_a_linux_shell_without_a_display_fails_before_starting_a_browser(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    for name in ("DISPLAY", "WAYLAND_DISPLAY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(session, "_sign_in", lambda *_a, **_k: pytest.fail("browser"))

    with pytest.raises(session.SessionError, match="needs a desktop session"):
        session._export_signin(tmp_path / "cookies.txt")


def test_no_installed_browser_names_the_setting(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        session, "BROWSER_CANDIDATES", {sys.platform: ("no-such-browser",)}
    )
    with pytest.raises(session.SessionError, match="set browser to its executable"):
        session.signin_browser()
    config = tmp_path / "config/transcript/youtube-session.toml"
    config.parent.mkdir(parents=True)
    config.write_text('browser = "/no/such/browser"\n', encoding="utf-8")
    with pytest.raises(session.SessionError, match="installed browser executable"):
        session.signin_browser()


def test_a_missing_landing_tool_fails_before_the_sign_in(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        session.shutil, "which", lambda tool: None if tool == "gh" else f"/bin/{tool}"
    )
    use_vault(monkeypatch, FakeFnox(stored=None))
    monkeypatch.setattr(session, "dotfiles_clone", lambda: pytest.fail("clone"))
    monkeypatch.setattr(session, "_export_signin", lambda *_a: pytest.fail("sign-in"))

    code = transcript.main(["auth", "refresh"])

    error = json.loads(capsys.readouterr().err.splitlines()[-1])["errors"][0]
    assert code == 1 and error.startswith("gh not found")


def test_the_check_judges_the_saved_cookies_not_ones_a_redirect_replaces(
    tmp_path, monkeypatch
) -> None:
    cookies = tmp_path / "cookies.txt"
    write_cookies(cookies, "stale-value")
    client = httpx.Client

    def respond(request):
        if request.url.path == "/watch":
            return httpx.Response(
                302,
                headers={
                    "Location": "https://www.youtube.com/landing",
                    "Set-Cookie": "SID=fresh-value; Domain=.youtube.com; Path=/; Secure",
                },
            )
        signed_in = "SID=fresh-value" in request.headers.get("Cookie", "")
        return httpx.Response(
            200, text=f'ytcfg.set({{"LOGGED_IN": {"true" if signed_in else "false"}}});'
        )

    monkeypatch.setattr(
        session.httpx,
        "Client",
        lambda **kwargs: client(**kwargs, transport=httpx.MockTransport(respond)),
    )

    with pytest.raises(session.SessionError, match="refused"):
        session.check_session(cookies)


def renew_origin(tmp_path: Path, origin: Path, ciphertext: str) -> None:
    """Land a renewal on origin from another machine; the local clone stays behind."""
    other = tmp_path / "other-machine"
    git(tmp_path, "clone", "-q", str(origin), str(other))
    store = other / session.VAULT_SOURCE
    store.write_text(
        store.read_text()
        + f'{session.VAULT_KEY}= {{ provider = "age", value = "{ciphertext}", as_file = true }}\n'
    )
    git(other, "commit", "-q", "-am", "renew")
    git(other, "push", "-q", "origin", "HEAD:main")


def deploy(home: Path, ciphertext: str) -> None:
    store = home / session.DEPLOYED_STORE
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(
        f'[secrets]\n{session.VAULT_KEY}= {{ provider = "age", value = "{ciphertext}", as_file = true }}\n'
    )


PUBLISHED = COOKIES.replace(VALUE, "published-session")


class TwoStoreFnox(FakeFnox):
    """The deployed store holds the vault value; a store passed with -c, the
    published one, decrypts to another session."""

    def __call__(self, arguments, *, stdin=None, timeout=15):
        arguments = list(arguments)
        if "exec" in arguments and arguments.index("exec") > arguments.index("-c"):
            self.calls.append(arguments)
            Path(arguments[-1]).write_text(PUBLISHED, encoding="utf-8")
            return subprocess.CompletedProcess(arguments, 0, "", "")
        return super().__call__(arguments, stdin=stdin, timeout=timeout)


def stale_machine(tmp_path, monkeypatch, *, clone_state="behind", published_works=True):
    origin, clone = make_remote_dotfiles(tmp_path)
    renew_origin(tmp_path, origin, "RENEWED")
    home = tmp_path / "home"
    deploy(home, "RENEWED" if clone_state == "current" else "OLD")
    if clone_state == "dirty":
        (clone / "notes.md").write_text("work in progress")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(session, "run_process", FakeTools(clone))
    monkeypatch.setattr(session, "stale_store", REAL_STALE_STORE)
    use_vault(monkeypatch, TwoStoreFnox())

    def check(path, **_kwargs):
        if not (published_works and "published-session" in path.read_text()):
            raise session.SessionError("YouTube refused the stored session")

    monkeypatch.setattr(session, "check_session", check)


@pytest.mark.parametrize(
    "clone_state, published_works",
    [("behind", True), ("dirty", True), ("current", True), ("behind", False)],
)
def test_a_refused_run_names_this_machines_store_only_when_the_published_one_works(
    tmp_path, monkeypatch, capsys, clone_state, published_works
) -> None:
    stale_machine(
        tmp_path, monkeypatch, clone_state=clone_state, published_works=published_works
    )
    monkeypatch.setattr(
        transcript, "validate_env", lambda *_a: pytest.fail("credentials")
    )

    code = transcript.main(["run", "youtube", "--url", URL, "--no-summary"])

    error = json.loads(capsys.readouterr().err.splitlines()[-1])["errors"][0]
    assert code == 1
    if clone_state == "current" or not published_works:
        assert "fix: just transcript-auth-refresh" in error
        assert "published" not in error
        return
    assert "different YouTube session than the published dotfiles store" in error
    assert "the published one works" in error and "No renewal is needed" in error
    assert ("uncommitted changes" in error) == (clone_state == "dirty")
    assert "chezmoi apply --source" in error and "transcript-auth-refresh" not in error
    assert "RENEWED" not in error and "OLD" not in error
    assert "published-session" not in error


def test_auth_check_names_this_machines_store_with_its_fix(
    tmp_path, monkeypatch, capsys
) -> None:
    stale_machine(tmp_path, monkeypatch)

    code = transcript.main(["auth", "check"])

    error = json.loads(capsys.readouterr().err.splitlines()[-1])["errors"][0]
    assert code == 1
    assert "the published one works" in error and "chezmoi apply" in error


def test_an_enclosing_fnox_exec_skips_the_store_comparison(
    tmp_path, monkeypatch, capsys
) -> None:
    stale_machine(tmp_path, monkeypatch)
    outer = tmp_path / "outer-cookies.txt"
    outer.write_text(COOKIES)
    monkeypatch.setenv(session.VAULT_KEY, str(outer))

    assert session.stale_store() is None


def test_a_download_failure_after_a_confirmed_session_does_not_blame_it(
    monkeypatch, capsys
) -> None:
    use_vault(monkeypatch, FakeFnox())
    monkeypatch.setattr(session, "check_session", lambda *_a, **_k: None)
    monkeypatch.setattr(transcript, "validate_env", lambda *_a: "deepgram-key")

    def ytdlp(command, **_kwargs):
        stderr = (
            "WARNING: [youtube] n challenge solving failed\n"
            f"ERROR: [youtube] EIEc43CxIvY: The page needs to be reloaded (SID={VALUE})\n"
        )
        return subprocess.CompletedProcess(command, 1, "", stderr)

    monkeypatch.setattr(transcript, "run_child", ytdlp)

    code = transcript.main(["run", "youtube", "--url", URL, "--no-summary"])

    output = capsys.readouterr()
    error = json.loads(output.err.splitlines()[-1])["errors"][0]
    assert code != 0
    assert "sign-in check passed before the download, then yt-dlp failed" in error
    assert "The page needs to be reloaded (SID=[redacted])" in error
    assert "session expired" not in error and "transcript-auth-refresh" not in error
    assert VALUE not in output.err


def test_a_temporary_download_failure_keeps_yt_dlp_s_error(monkeypatch, capsys) -> None:
    use_vault(monkeypatch, FakeFnox())
    monkeypatch.setattr(session, "check_session", lambda *_a, **_k: None)
    monkeypatch.setattr(transcript, "validate_env", lambda *_a: "deepgram-key")
    monkeypatch.setattr(
        transcript,
        "run_child",
        lambda command, **_k: subprocess.CompletedProcess(
            command, 1, "", "ERROR: unable to download video data: HTTP Error 503\n"
        ),
    )

    code = transcript.main(["run", "youtube", "--url", URL, "--no-summary"])

    error = json.loads(capsys.readouterr().err.splitlines()[-1])["errors"][0]
    assert code == transcript.TEMPORARY
    assert "sign-in check passed before the download" in error
    assert "HTTP Error 503" in error and "temporary network failure" in error


def test_the_transport_check_does_not_ask_to_renew_a_session_it_verified(
    monkeypatch, capsys
) -> None:
    use_vault(monkeypatch, FakeFnox())
    checked = []
    monkeypatch.setattr(session, "check_session", lambda *_a, **_k: checked.append(1))
    monkeypatch.setattr(
        transcript,
        "run_child",
        lambda command, **_k: subprocess.CompletedProcess(
            command,
            1,
            "",
            "ERROR: [youtube] EIEc43CxIvY: The page needs to be reloaded\n",
        ),
    )

    code = youtube_smoke.main([URL])

    error = json.loads(capsys.readouterr().err.splitlines()[-1])["errors"][0]
    assert code == 1 and checked
    assert "The page needs to be reloaded" in error
    assert "transcript-auth-refresh" not in error and "--debug" in error
