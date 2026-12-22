import json
import os
import resource
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import tomllib

SCRIPT = Path(__file__).resolve().parents[1] / "headless.py"
PACKAGE = SCRIPT.parents[1]
SHIPPED = PACKAGE / "config.toml"

CONFIG = """\
harness = "codex"

[codex]
model = "gpt-6.1-sol"
reasoning-level = "xhigh"

[claude]
model = "claude-opus-5-5"
reasoning-level = "xhigh"

[grok]
model = "grok-4.7"
reasoning-level = "xhigh"

[pi]
provider = "openai-codex"
model = "gpt-6.1-sol"
reasoning-level = "high"
"""

STUB = """\
import json, os, subprocess, sys, time
from pathlib import Path

name, args = Path(sys.argv[0]).name, sys.argv[1:]
if args[:2] in (["login", "status"], ["auth", "status"]):
    sys.exit(1 if os.environ.get("STUB_AUTH_FAIL") else 0)
if args == ["models"]:
    signed_out = os.environ.get("STUB_AUTH_FAIL")
    print("You are not authenticated." if signed_out else "You are logged in.")
    sys.exit(0)
# Grok reads its prompt from --prompt-file and ignores stdin
prompt = sys.stdin.read()
if "--prompt-file" in args:
    prompt = Path(args[args.index("--prompt-file") + 1]).read_text()
with open(os.environ["STUB_LOG"], "a") as log:
    trust = os.environ.get("GROK_FOLDER_TRUST")
    log.write(json.dumps({"argv": args, "stdin": prompt, "trust": trust}) + "\\n")
if os.environ.get("STUB_TOUCH"):
    with open(os.environ["STUB_TOUCH"], "a") as edited:
        edited.write("changed by the child\\n")
if os.environ.get("STUB_RESTAGE"):
    target = Path(os.environ["STUB_RESTAGE"])
    working = target.read_bytes()
    target.write_text("restaged by the child\\n")
    subprocess.run(["git", "add", target.name], cwd=target.parent, check=True)
    target.write_bytes(working)
if os.environ.get("STUB_CORRUPT_INDEX"):
    Path(".git/index").write_bytes(b"not an index")
if os.environ.get("STUB_LINGER"):
    print("partial stdout", flush=True)
    print("partial stderr", file=sys.stderr, flush=True)
    subprocess.Popen([sys.executable, "-c", (
        "import os, signal, sys, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        "open(sys.argv[1], 'w').write(str(os.getpid())); time.sleep(60)"
    ), os.environ["STUB_LINGER"]])
    # Exit only once the descendant runs, so the launcher has a process to stop
    linger = Path(os.environ["STUB_LINGER"])
    while not (linger.exists() and linger.read_text()):
        time.sleep(0.01)
    if not os.environ.get("STUB_LINGER_EXIT"):
        time.sleep(60)
answer = os.environ.get("STUB_ANSWER", "No findings.")
if name == "codex":
    model = args[args.index("-m") + 1]
    print(f"model: {model}\\nsession id: stub-codex-session", file=sys.stderr)
    Path(args[args.index("-o") + 1]).write_text(answer)
elif name == "grok":
    session = args[args.index("--resume" if "--resume" in args else "--session-id") + 1]
    model = args[args.index("-m") + 1]
    served = os.environ.get("STUB_SERVED", model)
    error = os.environ.get("STUB_ERROR")
    for event in (
        {"type": "system", "subtype": "init", "session_id": session, "model": model},
        {"type": "assistant", "message": {"model": served, "content": []},
         "parent_tool_use_id": None, "session_id": session},
        {"type": "result", "subtype": error or "success", "is_error": bool(error),
         "result": answer, "stop_reason": os.environ.get("STUB_STOP", "end_turn"),
         "errors": [f"{error} details"] if error else None, "session_id": session},
    ):
        print(json.dumps(event))
else:
    session = args[args.index("--resume" if "--resume" in args else "--session-id") + 1]
    denied = [{"tool_name": "Edit"}] if os.environ.get("STUB_DENY") else []
    print(json.dumps({
        "type": "result",
        "is_error": False,
        "result": answer,
        "session_id": session,
        "permission_denials": denied,
        "modelUsage": {args[args.index("--model") + 1]: {}},
    }))
sys.exit(int(os.environ.get("STUB_EXIT", "0")))
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    checkout = tmp_path / "repo"
    checkout.mkdir()
    (checkout / "README.md").write_text("demo\n")
    for command in (
        ["git", "init", "-q"],
        ["git", "add", "-A"],
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
    ):
        subprocess.run(command, cwd=checkout, check=True)
    return checkout


@pytest.fixture
def env(tmp_path: Path) -> dict[str, str]:
    stubs = tmp_path / "bin"
    stubs.mkdir()
    for name in ("codex", "claude", "grok"):
        stub = stubs / name
        stub.write_text(f"#!{sys.executable}\n{STUB}")
        stub.chmod(0o755)
    (tmp_path / "config.toml").write_text(CONFIG)
    home = tmp_path / "home"
    home.mkdir()
    base = {k: v for k, v in os.environ.items() if k != "FLEET_ACTIVE_MODELS"}
    return {
        **base,
        # A home without the fleet skill, so the launcher's own defaults apply
        "HOME": str(home),
        "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}",
        "STUB_LOG": str(tmp_path / "calls.jsonl"),
        "TMPDIR": str(tmp_path),
    }


def command(
    cwd: Path, args: tuple[str, ...], prompt: str | None, shipped: bool = False
) -> list[str]:
    own: list[str] = ["--cwd", str(cwd)]
    if prompt is not None:
        prompt_file = cwd.parent / "prompt.md"
        prompt_file.write_text(prompt)
        own += ["--prompt-file", str(prompt_file)]
    if not shipped:
        own += ["--config", str(cwd.parent / "config.toml")]
    split = args.index("--") if "--" in args else len(args)
    return [sys.executable, str(SCRIPT), *args[:split], *own, *args[split:]]


def launch(
    env: dict[str, str],
    cwd: Path,
    *args: str,
    prompt: str | None = "Review README.md.",
    **stub: str,
):
    return subprocess.run(
        command(cwd, args, prompt),
        env={**env, **stub},
        capture_output=True,
        text=True,
        check=False,
    )


def start(env: dict[str, str], cwd: Path, *args: str, **stub: str):
    return subprocess.Popen(
        command(cwd, args, "Review README.md."),
        env={**env, **stub},
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def alive(pid: int) -> bool:
    state = subprocess.run(
        ["ps", "-o", "stat=", "-p", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    return bool(state) and not state.startswith("Z")


def wait_for(path: Path) -> int:
    deadline = time.monotonic() + 15
    while not (path.exists() and path.read_text()):
        assert time.monotonic() < deadline, f"{path} never appeared"
        time.sleep(0.05)
    return int(path.read_text())


def calls(env: dict[str, str]) -> list[dict]:
    log = Path(env["STUB_LOG"])
    return (
        [json.loads(line) for line in log.read_text().splitlines()]
        if log.exists()
        else []
    )


def answered(done: subprocess.CompletedProcess[str]) -> dict:
    """The one JSON line the launcher answers with: all of stdout on success, or
    the last line of stderr, with stdout empty, on failure."""
    if done.returncode == 0:
        [line] = done.stdout.splitlines()
    else:
        assert done.stdout == ""
        line = done.stderr.splitlines()[-1]
    body = json.loads(line)
    assert body["ok"] is (done.returncode == 0)
    return body


def errors(done: subprocess.CompletedProcess[str]) -> str:
    return "\n".join(answered(done)["errors"])


def test_codex_review_runs_unsandboxed_and_answers_with_the_model_that_ran(env, repo):
    done = launch(env, repo, "codex", "--review-only")

    assert done.returncode == 0, done.stderr
    run = answered(done)
    assert [run["model"], run["effort"], run["session"], run["changed"]] == [
        "gpt-6.1-sol",
        "xhigh",
        "stub-codex-session",
        [],
    ]
    [call] = calls(env)
    assert call["argv"][:4] == [
        "exec",
        "-C",
        str(repo),
        "--dangerously-bypass-approvals-and-sandbox",
    ]
    assert call["argv"][4:8] == [
        "-m",
        "gpt-6.1-sol",
        "-c",
        'model_reasoning_effort="xhigh"',
    ]
    assert call["argv"][-1] == "-"
    assert "--ephemeral" not in call["argv"] and "--json" not in call["argv"]
    assert call["stdin"].startswith("Mode: review only. Report your findings only.")
    assert call["stdin"].endswith("\n\nReview README.md.")


def test_claude_fix_may_edit_and_lists_the_changed_file(env, repo):
    done = launch(
        env, repo, "claude", "--review-fix", STUB_TOUCH=str(repo / "README.md")
    )

    assert done.returncode == 0, done.stderr
    run = answered(done)
    assert run["changed"] == ["README.md"]
    assert run["model"] == "claude-opus-5-5"
    [call] = calls(env)
    assert call["argv"][:2] == ["-p", "--model"]
    assert "--dangerously-skip-permissions" in call["argv"]
    assert call["argv"][call["argv"].index("--output-format") + 1] == "json"
    assert "--session-id" in call["argv"]
    assert call["stdin"].startswith("Mode: review and fix. You may edit files in")


def test_grok_review_reads_the_prompt_file_without_its_edit_tools(env, repo):
    review = launch(env, repo, "grok", "--review-only")
    fix = launch(env, repo, "grok", "--review-fix")

    assert review.returncode == 0, review.stderr
    assert fix.returncode == 0, fix.stderr
    run = answered(review)
    assert [run["model"], run["effort"], run["changed"]] == ["grok-4.7", "xhigh", []]
    review_call, fix_call = calls(env)
    argv = review_call["argv"]
    assert argv[:2] == ["--cwd", str(repo)]
    assert Path(argv[argv.index("--prompt-file") + 1]).name == "prompt.md"
    assert review_call["stdin"].startswith("Mode: review only.")
    assert argv[argv.index("--reasoning-effort") + 1] == "xhigh"
    assert {"--always-approve", "--no-leader", "--no-auto-update"} <= set(argv)
    assert argv[argv.index("--output-format") + 1] == "streaming-messages-json"
    assert run["session"] == argv[argv.index("--session-id") + 1]
    tools = argv[argv.index("--disallowed-tools") + 1].split(",")
    assert {"search_replace", "write"} <= set(tools)
    assert "--disallowed-tools" not in fix_call["argv"]
    assert "--sandbox" not in argv and "--sandbox" not in fix_call["argv"]
    assert fix_call["stdin"].startswith("Mode: review and fix.")
    assert review_call["trust"] == fix_call["trust"] == "0"


@pytest.mark.parametrize("target", ["codex", "claude", "grok"])
@pytest.mark.parametrize("mode", ["--review-only", "--code-review", "--review-fix"])
def test_each_mode_answers_with_the_file_that_holds_the_answer(env, repo, target, mode):
    prompt = "Review README.md."
    args = ()
    if mode == "--code-review":
        prompt = None
        args = ("--base", "HEAD") if target == "claude" else ("--uncommitted",)
    answer = "# Review\n\n" + "A finding with its reason.\n" * 80 + "End of review."
    done = launch(env, repo, target, mode, *args, prompt=prompt, STUB_ANSWER=answer)

    assert done.returncode == 0, done.stderr
    run = answered(done)
    assert set(run) == {"ok", "file", "model", "effort", "session", "changed"}
    file = Path(run["file"])
    assert file.is_absolute() and file.name == "answer.md"
    assert file.read_text(encoding="utf-8") == answer
    assert (file.parent / "run.json").is_file()
    assert done.stderr == ""


def test_grok_answers_with_the_model_that_answered_not_the_one_requested(env, repo):
    done = launch(env, repo, "grok", "--review-only", STUB_SERVED="grok-4.7-build-fast")

    assert done.returncode == 0, done.stderr
    assert answered(done)["model"] == "grok-4.7-build-fast"


def test_a_review_that_edits_the_checkout_fails(env, repo):
    done = launch(
        env, repo, "codex", "--review-only", STUB_TOUCH=str(repo / "README.md")
    )

    assert done.returncode == 1
    run = answered(done)
    assert run["errors"] == ["the review-only run changed the checkout: README.md"]
    assert run["changed"] == ["README.md"]


@pytest.mark.parametrize(
    ("target", "stub", "message"),
    [
        ("codex", {"STUB_ANSWER": ""}, "codex gave no answer"),
        (
            "codex",
            {"STUB_ANSWER": "Review was interrupted. Please re-run /review"},
            "interrupted",
        ),
        ("claude", {"STUB_DENY": "1"}, "Claude was denied Edit"),
        ("claude", {"STUB_EXIT": "1"}, "claude exited 1"),
        ("grok", {"STUB_ANSWER": ""}, "grok gave no answer"),
        (
            "grok",
            {"STUB_ERROR": "error_during_execution", "STUB_EXIT": "1"},
            (
                "Grok ended with an error: error_during_execution: "
                "error_during_execution details"
            ),
        ),
        ("grok", {"STUB_STOP": "refusal"}, "Grok stopped with refusal"),
    ],
)
def test_an_unusable_answer_fails(env, repo, target, stub, message):
    done = launch(env, repo, target, "--review-only", **stub)

    assert done.returncode == 1
    run = answered(done)
    assert message in "\n".join(run["errors"])
    assert Path(run["file"]).is_file()
    assert run["session"]


def test_an_unknown_effort_is_refused_before_launch(env, repo):
    done = launch(env, repo, "claude", "--review-only", "--effort", "minimal")

    assert done.returncode == 2
    assert answered(done) == {
        "ok": False,
        "errors": [
            "--effort minimal is not one of low, medium, high, xhigh, max for claude"
        ],
        "help": "headless.py --help",
    }
    assert calls(env) == []


@pytest.mark.parametrize(
    ("target", "login"), [("codex", "codex login"), ("grok", "grok login")]
)
def test_a_missing_login_names_the_command_that_fixes_it(env, repo, target, login):
    done = launch(env, repo, target, "--review-only", STUB_AUTH_FAIL="1")

    assert done.returncode == 1
    assert errors(done) == f"{target} is not logged in; run '{login}', then rerun"
    assert calls(env) == []


def test_flags_after_double_dash_reach_the_child(env, repo):
    done = launch(env, repo, "codex", "--review-only", "--", "-c", 'web_search="live"')

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert call["argv"][8:10] == ["-c", 'web_search="live"']


def test_resume_continues_the_named_session(env, repo):
    codex = launch(env, repo, "codex", "--review-fix", "--resume", "abc")
    claude = launch(env, repo, "claude", "--review-fix", "--resume", "def")
    grok = launch(env, repo, "grok", "--review-fix", "--resume", "ghi")

    assert codex.returncode == 0 and claude.returncode == 0 and grok.returncode == 0
    codex_call, *others = calls(env)
    assert codex_call["argv"][:3] == ["exec", "resume", "abc"]
    for call, session in zip(others, ("def", "ghi")):
        assert call["argv"][call["argv"].index("--resume") + 1] == session
        assert "--session-id" not in call["argv"]
    assert answered(grok)["session"] == "ghi"


def test_a_usage_error_answers_in_one_json_line_with_the_help_hint(env, repo):
    done = launch(env, repo, "claude", "--review-only", "--json")

    assert done.returncode == 2
    assert done.stderr.splitlines() == [
        (
            '{"ok":false,"errors":["unrecognized arguments: --json"],'
            '"help":"headless.py --help"}'
        )
    ]
    assert calls(env) == []


def test_a_folder_outside_git_leaves_changes_unchecked(env, tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()
    quiet = launch(env, folder, "codex", "--review-only")
    verbose = launch(env, folder, "codex", "--review-only", "-v")

    assert quiet.returncode == 0, quiet.stderr
    assert answered(quiet)["changed"] is None
    assert quiet.stderr == ""
    assert "is not a Git checkout, so file changes go unchecked" in verbose.stderr
    call, _ = calls(env)
    assert "--skip-git-repo-check" in call["argv"]


def test_claude_review_only_runs_without_its_file_editing_tools(env, repo):
    review = launch(env, repo, "claude", "--review-only")
    fix = launch(env, repo, "claude", "--review-fix")

    assert review.returncode == 0 and fix.returncode == 0
    review_call, fix_call = calls(env)
    denied = review_call["argv"].index("--disallowedTools")
    assert review_call["argv"][denied + 1] == "Edit,Write,NotebookEdit"
    assert "--disallowedTools" not in fix_call["argv"]


@pytest.mark.parametrize("access", [(), ("--review-only", "--review-fix")])
def test_exactly_one_access_flag_is_required(env, repo, access):
    done = launch(env, repo, "codex", *access)

    assert done.returncode == 2
    assert answered(done)["help"] == "headless.py --help"
    assert calls(env) == []


@pytest.mark.parametrize("when", ["before the run", "after the run"])
def test_a_checkout_git_cannot_read_fails_the_run(env, repo, when):
    stub = {"STUB_TOUCH": str(repo / "README.md")}
    if when == "before the run":
        (repo / ".git" / "index").write_bytes(b"not an index")
    else:
        stub["STUB_CORRUPT_INDEX"] = "1"
    done = launch(env, repo, "codex", "--review-only", **stub)

    assert done.returncode == 1
    assert f"cannot read the Git state of {repo.resolve()} {when}" in errors(done)
    if when == "before the run":
        assert calls(env) == []
        assert "files" not in answered(done)
    else:
        files = {Path(path).name: Path(path) for path in answered(done)["files"]}
        assert set(files) == {"prompt.md", "stdout.log", "stderr.log", "answer.md"}
        assert all(path.is_file() for path in files.values())
        assert files["answer.md"].read_text() == "No findings."


def test_review_only_fails_when_only_the_staged_content_changed(env, repo):
    readme = repo / "README.md"
    readme.write_text("staged\n")
    subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
    readme.write_text("working\n")
    done = launch(env, repo, "codex", "--review-only", STUB_RESTAGE=str(readme))

    assert readme.read_text() == "working\n"
    assert done.returncode == 1
    assert errors(done) == "the review-only run changed the checkout: README.md"


def test_a_receipt_write_failure_reports_the_saved_answer(env, repo):
    def quota():
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024, 1024))

    done = subprocess.run(
        command(repo, ("codex", "--review-only"), "Review README.md."),
        env={**env, "STUB_ANSWER": "x" * 900},
        preexec_fn=quota,
        capture_output=True,
        text=True,
        check=False,
    )

    assert (done.returncode, done.stdout) == (1, "")
    assert "File too large" in errors(done)
    files = {Path(path).name: Path(path) for path in answered(done)["files"]}
    assert set(files) == {
        "prompt.md",
        "stdout.log",
        "stderr.log",
        "answer.md",
        "run.json",
    }
    assert all(path.is_file() for path in files.values())
    assert files["answer.md"].read_text() == "x" * 900
    assert len(calls(env)) == 1


def test_a_timeout_kills_descendants_that_ignore_sigterm(env, repo, tmp_path):
    pid_file = tmp_path / "linger.pid"
    done = launch(
        env, repo, "codex", "--review-fix", "--timeout", "1s", STUB_LINGER=str(pid_file)
    )

    assert done.returncode == 1
    assert "codex ran past --timeout" in errors(done)
    files = {Path(path).name: Path(path) for path in answered(done)["files"]}
    assert set(files) == {"prompt.md", "stdout.log", "stderr.log"}
    assert "Review README.md." in files["prompt.md"].read_text()
    assert files["stdout.log"].read_text() == "partial stdout\n"
    assert files["stderr.log"].read_text() == "partial stderr\n"
    assert not alive(wait_for(pid_file))


@pytest.mark.parametrize(
    ("number", "code", "word"),
    [(signal.SIGINT, 130, "interrupted"), (signal.SIGTERM, 143, "terminated")],
)
def test_an_interrupt_kills_descendants_that_ignore_sigterm(
    env, repo, tmp_path, number, code, word
):
    pid_file = tmp_path / "linger.pid"
    process = start(env, repo, "codex", "--review-fix", STUB_LINGER=str(pid_file))
    descendant = wait_for(pid_file)
    process.send_signal(number)
    stdout, stderr = process.communicate(timeout=60)

    assert process.returncode == code
    assert stdout == ""
    answer = json.loads(stderr.splitlines()[-1])
    assert answer["ok"] is False
    assert answer["errors"] == [word]
    files = {Path(path).name: Path(path) for path in answer["files"]}
    assert set(files) == {"prompt.md", "stdout.log", "stderr.log"}
    assert "Review README.md." in files["prompt.md"].read_text()
    assert files["stdout.log"].read_text() == "partial stdout\n"
    assert files["stderr.log"].read_text() == "partial stderr\n"
    assert not alive(descendant)


def test_descendants_left_after_the_child_exits_are_stopped(env, repo, tmp_path):
    pid_file = tmp_path / "linger.pid"
    done = launch(
        env,
        repo,
        "codex",
        "--review-only",
        STUB_LINGER=str(pid_file),
        STUB_LINGER_EXIT="1",
    )

    assert done.returncode == 0, done.stderr
    assert done.stderr == ""
    assert not alive(wait_for(pid_file))


# The IDs the shipped aliases take without the fleet skill
STANDALONE: dict[str, str] = {
    "sol": "gpt-6.2-sol",
    "astra": "gpt-6.3-astra",
    "opus": "claude-opus-5-6",
    "grok": "grok-4.7",
}


@pytest.mark.parametrize("name", [None, "codex", "claude", "grok"])
def test_the_shipped_config_reaches_each_cli(env, repo, name):
    shipped = tomllib.loads(SHIPPED.read_text())
    table = shipped[name or shipped["harness"]]
    args = ("--review-only",) if name is None else (name, "--review-only")
    done = subprocess.run(
        command(repo, args, "Review README.md.", shipped=True),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert STANDALONE[table["model"]] in call["argv"]
    if (name or shipped["harness"]) in ("claude", "grok"):
        flag = "--effort" if name == "claude" else "--reasoning-effort"
        assert call["argv"][call["argv"].index(flag) + 1] == table["reasoning-level"]
    else:
        assert f'model_reasoning_effort="{table["reasoning-level"]}"' in call["argv"]
    assert answered(done)["effort"] == table["reasoning-level"]


def test_the_shipped_codex_and_pi_defaults_use_astra_at_medium():
    shipped = tomllib.loads(SHIPPED.read_text())

    for name in ("codex", "pi"):
        assert shipped[name]["model"] == "astra"
        assert shipped[name]["reasoning-level"] == "medium"


def test_without_a_cli_name_the_config_harness_runs(env, repo, tmp_path):
    config = tmp_path / "config.toml"
    config.write_text(
        config.read_text().replace('harness = "codex"', 'harness = "claude"')
    )
    done = launch(env, repo, "--review-only")

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert call["argv"][:3] == ["-p", "--model", "claude-opus-5-5"]


def test_model_and_effort_flags_win_over_the_config(env, repo):
    done = launch(
        env, repo, "codex", "--review-only", "--model", "gpt-6-astra", "--effort", "low"
    )

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert call["argv"][4:8] == [
        "-m",
        "gpt-6-astra",
        "-c",
        'model_reasoning_effort="low"',
    ]


def test_a_harness_the_launcher_cannot_run_points_to_its_reference(env, repo, tmp_path):
    config = tmp_path / "config.toml"
    config.write_text(config.read_text().replace('harness = "codex"', 'harness = "pi"'))
    done = launch(env, repo, "--review-only")

    assert done.returncode == 2
    assert 'sets harness = "pi", which the launcher does not run yet (#281)' in errors(
        done
    )
    assert "references/pi/MetaSkill.md" in errors(done)
    assert calls(env) == []


@pytest.mark.parametrize(
    ("edit", "message"),
    [
        (
            ('reasoning-level = "xhigh"', 'reasoning-level = "hihg"'),
            "[codex] reasoning-level 'hihg' is not one of low, medium, high, xhigh, max, ultra",
        ),
        (
            ("[codex]\n", '[codex]\nprovider = "openai"\n'),
            "[codex] takes no provider; codex picks its own",
        ),
        (
            ('provider = "openai-codex"\n', ""),
            "[pi] needs provider, since several providers serve one model",
        ),
        (('harness = "codex"', 'harness = "gemini"'), "harness must be one of codex"),
        (("[claude]", "[gemini]"), "unknown key 'gemini'"),
        (
            ('model = "gpt-6.1-sol"\n', 'model = "gpt-6.1-sol"\nthinking = "x"\n'),
            "unknown key 'thinking'",
        ),
        (("[codex]", "codex = ["), "is not valid TOML"),
        (
            ('harness = "codex"', 'harness = "codex"\nopencode = "x"'),
            "opencode must be a [opencode] table",
        ),
    ],
)
def test_an_invalid_config_names_the_file_and_the_key(
    env, repo, tmp_path, edit, message
):
    config = tmp_path / "config.toml"
    config.write_text(config.read_text().replace(*edit, 1))
    done = launch(env, repo, "codex", "--review-only")

    assert done.returncode == 1
    found = answered(done)["errors"]
    assert any(error.startswith(str(config)) and message in error for error in found)
    assert calls(env) == []


def test_a_missing_config_says_how_to_point_at_another(env, repo, tmp_path):
    (tmp_path / "config.toml").unlink()
    done = launch(env, repo, "codex", "--review-only")

    assert done.returncode == 1
    assert "cannot read the config" in errors(done)
    assert "pass --config FILE" in errors(done)


def test_the_docs_repeat_no_model_from_the_config():
    shipped = tomllib.loads(SHIPPED.read_text())
    models = {
        str(STANDALONE.get(table["model"], table["model"]))
        for table in shipped.values()
        if isinstance(table, dict)
    }
    repeats = [
        f"{doc.relative_to(PACKAGE)} names {model}"
        for doc in PACKAGE.rglob("*.md")
        for model in models
        if model in doc.read_text()
    ]

    assert repeats == []


def test_code_review_runs_codex_review_read_only_on_the_review_model(env, repo):
    subprocess.run(["git", "branch", "main"], cwd=repo, check=False)
    done = launch(env, repo, "--code-review", "--base", "main", prompt=None)

    assert done.returncode == 0, done.stderr
    run = answered(done)
    assert [run["model"], run["effort"]] == ["gpt-6.1-sol", "xhigh"]
    [call] = calls(env)
    assert call["argv"][:2] == ["exec", "review"]
    assert call["argv"][2:6] == [
        "-c",
        'sandbox_mode="read-only"',
        "-c",
        'approval_policy="never"',
    ]
    assert 'review_model="gpt-6.1-sol"' in call["argv"]
    assert "--dangerously-bypass-approvals-and-sandbox" not in call["argv"]
    assert call["argv"][-2:] == ["--base", "main"]


def test_flags_after_double_dash_cannot_lift_the_code_review_sandbox(env, repo):
    done = launch(
        env,
        repo,
        "--code-review",
        "--uncommitted",
        "--",
        "-c",
        'sandbox_mode="danger-full-access"',
        prompt=None,
    )

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    argv = call["argv"]
    theirs = argv.index('sandbox_mode="danger-full-access"')
    assert theirs < argv.index('sandbox_mode="read-only"')
    assert theirs < argv.index('review_model="gpt-6.1-sol"')


@pytest.mark.parametrize(
    "flag", ["--dangerously-bypass-approvals-and-sandbox", "--yolo"]
)
def test_code_review_rejects_sandbox_bypass_before_launch(env, repo, flag):
    done = launch(env, repo, "--code-review", "--uncommitted", "--", flag, prompt=None)

    assert done.returncode == 2
    assert f"{flag} defeats the read-only sandbox required by --code-review" in errors(
        done
    )
    assert calls(env) == []


def test_a_codex_flag_before_double_dash_is_a_usage_error(env, repo):
    done = launch(env, repo, "codex", "--review-only", "-c", 'web_search="live"')

    assert done.returncode == 2
    assert "unrecognized arguments: -c" in errors(done)
    assert calls(env) == []


def test_code_review_passes_its_diff_target(env, repo):
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    uncommitted = launch(env, repo, "--code-review", "--uncommitted", prompt=None)
    commit = launch(
        env, repo, "--code-review", "--commit", sha, "--title", "Fix it", prompt=None
    )

    assert uncommitted.returncode == 0 and commit.returncode == 0, commit.stderr
    uncommitted_call, commit_call = calls(env)
    assert uncommitted_call["argv"][-1:] == ["--uncommitted"]
    assert commit_call["argv"][-4:] == ["--commit", sha, "--title", "Fix it"]


@pytest.mark.parametrize("flag", ["--base", "--commit"])
def test_a_diff_target_git_cannot_find_stops_before_launch(env, repo, flag):
    done = launch(env, repo, "--code-review", flag, "origin/gone", prompt=None)

    assert done.returncode == 2
    assert f"{flag} origin/gone names no commit" in errors(done)
    assert "run 'git fetch'" in errors(done)
    assert calls(env) == []


def test_code_review_with_a_prompt_file_sends_custom_instructions(env, repo):
    done = launch(env, repo, "--code-review", prompt="Focus on error handling.")

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert call["argv"][-1] == "-"
    assert call["stdin"] == "Focus on error handling."


def test_code_review_runs_codex_even_when_the_config_harness_is_claude(
    env, repo, tmp_path
):
    config = tmp_path / "config.toml"
    config.write_text(
        config.read_text().replace('harness = "codex"', 'harness = "claude"')
    )
    done = launch(env, repo, "--code-review", "--uncommitted", prompt=None)

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert call["argv"][:2] == ["exec", "review"]


def test_claude_code_review_types_review_with_the_effort_and_a_range(env, repo):
    subprocess.run(["git", "branch", "main"], cwd=repo, check=False)
    done = launch(env, repo, "claude", "--code-review", "--base", "main", prompt=None)

    assert done.returncode == 0, done.stderr
    run = answered(done)
    assert [run["model"], run["effort"]] == ["claude-opus-5-5", "xhigh"]
    [call] = calls(env)
    argv = call["argv"]
    assert argv[:2] == ["-p", "/review xhigh --max-findings default main...HEAD"]
    assert call["stdin"] == ""
    assert argv[argv.index("--disallowedTools") + 1] == "Edit,Write,NotebookEdit"
    rule = argv[argv.index("--append-system-prompt") + 1]
    assert "do not commit, push, merge, or post comments" in rule


def test_claude_code_review_compares_a_commit_with_its_parent(env, repo):
    (repo / "NOTES.md").write_text("notes\n")
    for command in (
        ["git", "add", "NOTES.md"],
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "notes"],
    ):
        subprocess.run(command, cwd=repo, check=True)
    done = launch(
        env,
        repo,
        "claude",
        "--code-review",
        "--commit",
        "HEAD",
        "--effort",
        "low",
        prompt=None,
    )

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert call["argv"][1] == "/review low --max-findings default HEAD^..HEAD"


@pytest.mark.parametrize("state", ["unstaged", "staged", "staged, then undone"])
def test_claude_code_review_of_a_base_refuses_uncommitted_tracked_changes(
    env, repo, state
):
    (repo / "README.md").write_text("edited\n")
    if state != "unstaged":
        subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
    if state == "staged, then undone":
        (repo / "README.md").write_text("demo\n")
    done = launch(env, repo, "claude", "--code-review", "--base", "HEAD", prompt=None)

    assert done.returncode == 2
    assert "tracked files have uncommitted changes: README.md" in errors(done)
    assert calls(env) == []


def test_claude_code_review_of_a_base_needs_shared_history(env, repo):
    branch = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    for command in (
        ["git", "switch", "-q", "--orphan", "other"],
        [
            "git",
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@t",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "other",
        ],
        ["git", "switch", "-q", branch],
    ):
        subprocess.run(command, cwd=repo, check=True)
    done = launch(env, repo, "claude", "--code-review", "--base", "other", prompt=None)

    assert done.returncode == 2
    assert "--base other shares no history with HEAD" in errors(done)
    assert calls(env) == []


def test_claude_code_review_of_a_base_ignores_untracked_files(env, repo):
    (repo / "draft.md").write_text("draft\n")
    done = launch(env, repo, "claude", "--code-review", "--base", "HEAD", prompt=None)

    assert done.returncode == 0, done.stderr
    assert answered(done)["changed"] == []


def test_grok_code_review_types_review_with_the_local_or_main_target(env, repo):
    subprocess.run(
        ["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True
    )
    main = launch(
        env, repo, "grok", "--code-review", "--base", "origin/main", prompt=None
    )
    (repo / "draft.md").write_text("draft\n")
    local = launch(env, repo, "grok", "--code-review", "--uncommitted", prompt=None)

    assert main.returncode == 0, main.stderr
    assert local.returncode == 0, local.stderr
    main_call, local_call = calls(env)
    assert main_call["argv"][2:4] == ["-p", "/review --main"]
    assert local_call["argv"][2:4] == ["-p", "/review --local"]
    argv = local_call["argv"]
    rule = argv[argv.index("--rules") + 1]
    assert "do not commit, push, merge, or post comments" in rule
    assert "full text of the review file" in rule
    assert "--prompt-file" not in argv and "--disallowed-tools" not in argv
    assert argv[argv.index("--sandbox") + 1] == "read-only"


def test_a_code_review_that_edits_the_checkout_fails(env, repo):
    done = launch(
        env,
        repo,
        "--code-review",
        "--uncommitted",
        prompt=None,
        STUB_TOUCH=str(repo / "README.md"),
    )

    assert done.returncode == 1
    assert "the code-review run changed the checkout: README.md" in errors(done)


@pytest.mark.parametrize(
    ("args", "prompt", "message"),
    [
        (
            ("--code-review",),
            None,
            "needs exactly one of --base, --uncommitted, --commit",
        ),
        (("--code-review", "--base", "main"), "x", "needs exactly one of"),
        (("--code-review", "--uncommitted", "--resume", "abc"), None, "cannot resume"),
        (
            ("claude", "--code-review", "--uncommitted"),
            None,
            "run codex --code-review --uncommitted",
        ),
        (("claude", "--code-review"), "x", "use --review-only"),
        (
            ("claude", "--code-review", "--prompt-file", "."),
            None,
            "use --review-only",
        ),
        (
            ("claude", "--code-review", "--commit", "HEAD", "--title", "t"),
            None,
            "--title works only with codex --code-review",
        ),
        (
            ("claude", "--code-review", "--commit", "HEAD", "--title", ""),
            None,
            "--title works only with codex --code-review",
        ),
        (("claude", "--code-review", "--commit", "HEAD"), None, "has no parent"),
        (("grok", "--code-review", "--commit", "HEAD"), None, "has no commit target"),
        (
            ("grok", "--code-review", "--base", "HEAD"),
            None,
            "compares with origin/master only",
        ),
        (("grok", "--code-review"), "x", "use --review-only"),
        (("grok", "--review-only", "--effort", "ultra"), "x", "for grok"),
        (
            ("codex", "--review-only", "--base", "main"),
            "x",
            "--base works only with --code-review",
        ),
        (
            ("codex", "--review-only", "--title", "t"),
            "x",
            "--title works only with --code-review",
        ),
        (("codex", "--review-fix"), None, "--review-fix needs --prompt-file"),
    ],
)
def test_code_review_usage_errors_stop_before_launch(env, repo, args, prompt, message):
    done = launch(env, repo, *args, prompt=prompt)

    assert done.returncode == 2
    assert message in errors(done)
    assert calls(env) == []


def test_grok_code_review_of_main_needs_a_clean_checkout(env, repo):
    subprocess.run(
        ["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True
    )
    named = launch(env, repo, "grok", "--code-review", "--base", "HEAD", prompt=None)
    (repo / "draft.md").write_text("draft\n")
    dirty = launch(
        env, repo, "grok", "--code-review", "--base", "origin/main", prompt=None
    )

    assert named.returncode == 2 and dirty.returncode == 2
    assert "compares with origin/main only" in errors(named)
    assert "needs a clean checkout" in errors(dirty)
    assert "these files have changes: draft.md" in errors(dirty)
    assert calls(env) == []


def test_code_review_outside_git_is_a_usage_error(env, tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()
    done = launch(env, folder, "--code-review", "--uncommitted", prompt=None)

    assert done.returncode == 2
    assert "is not a Git checkout" in errors(done)
    assert calls(env) == []


RESOLVER = """\
import json, os, sys
args = sys.argv[1:]
with open(os.environ["RESOLVER_LOG"], "a") as log:
    log.write(json.dumps(args) + "\\n")
alias = args[-1]
ids = {"sol": "gpt-9-sol", "opus": "claude-opus-9"}
if alias not in ids:
    print(json.dumps({"ok": False, "errors": [f"unknown alias {alias}"]}), file=sys.stderr)
    sys.exit(1)
print(json.dumps({"ok": True, "alias": alias, "id": ids[alias]}))
"""


def fleet_skill(env: dict[str, str], resolver: bool = True) -> Path:
    """Install a fake fleet skill in the test home; its resolver logs each call."""
    scripts = Path(env["HOME"]) / ".pi/agent/skills/fleet/scripts"
    scripts.mkdir(parents=True)
    (scripts.parent / "references").mkdir()
    (scripts.parent / "references/active-models.toml").write_text("schema = 1\n")
    if resolver:
        (scripts / "active_models.py").write_text(RESOLVER)
    env["RESOLVER_LOG"] = str(Path(env["HOME"]) / "resolver.jsonl")
    return Path(env["RESOLVER_LOG"])


def test_an_installed_fleet_registry_resolves_the_config_alias(env, repo, tmp_path):
    log = fleet_skill(env)
    (tmp_path / "config.toml").write_text(CONFIG.replace('"gpt-6.1-sol"', '"sol"', 1))
    done = launch(env, repo, "codex", "--review-only")

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert call["argv"][call["argv"].index("-m") + 1] == "gpt-9-sol"
    assert [json.loads(line) for line in log.read_text().splitlines()] == [
        ["resolve", "sol"]
    ]


def test_an_injected_registry_reaches_the_resolver(env, repo, tmp_path):
    log = fleet_skill(env)
    env["FLEET_ACTIVE_MODELS"] = str(tmp_path / "models.toml")
    done = launch(env, repo, "codex", "--review-only", "--model", "opus")

    assert done.returncode == 0, done.stderr
    assert json.loads(log.read_text()) == [
        "--registry",
        str(tmp_path / "models.toml"),
        "resolve",
        "opus",
    ]


def test_an_explicit_model_id_skips_the_registry(env, repo):
    fleet_skill(env, resolver=False)
    done = launch(env, repo, "codex", "--review-only", "--model", "gpt-6.2-astra")

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert call["argv"][call["argv"].index("-m") + 1] == "gpt-6.2-astra"


def test_a_missing_resolver_or_unknown_alias_fails_before_the_child(env, repo):
    fleet_skill(env, resolver=False)
    done = launch(env, repo, "codex", "--review-only", "--model", "sol")
    assert done.returncode == 1
    assert "fleet resolver" in errors(done) and "is missing" in errors(done)

    (Path(env["HOME"]) / ".pi/agent/skills/fleet/scripts/active_models.py").write_text(
        RESOLVER
    )
    done = launch(env, repo, "codex", "--review-only", "--model", "terra")
    assert done.returncode == 1
    assert "unknown alias terra" in errors(done)
    assert not Path(env["STUB_LOG"]).exists()


def test_a_fleet_skill_without_its_registry_keeps_the_own_defaults(env, repo):
    (Path(env["HOME"]) / ".pi/agent/skills/fleet/scripts").mkdir(parents=True)
    done = launch(env, repo, "codex", "--review-only", "--model", "sol")

    assert done.returncode == 0, done.stderr
    [call] = calls(env)
    assert call["argv"][call["argv"].index("-m") + 1] == "gpt-6.2-sol"


def test_an_installed_resolver_without_its_registry_fails_before_the_child(env, repo):
    fleet_skill(env)
    registry = (
        Path(env["HOME"]) / ".pi/agent/skills/fleet/references/active-models.toml"
    )
    registry.unlink()
    done = launch(env, repo, "codex", "--review-only", "--model", "sol")

    assert done.returncode == 1
    assert "fleet registry" in errors(done) and "is missing" in errors(done)
    assert calls(env) == []


def test_an_unknown_alias_in_the_config_fails_without_the_fleet(env, repo, tmp_path):
    (tmp_path / "config.toml").write_text(CONFIG.replace('"gpt-6.1-sol"', '"luna"', 1))
    done = launch(env, repo, "codex", "--review-only")

    assert done.returncode == 1
    assert "model 'luna' is not a known alias" in errors(done)
