# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Check the TLA+ models of rolling-wave-planning with TLC.

Each scenario config must hold: every invariant, every property, no deadlock.
Each mutation of mutations.toml removes rules from one scenario, and TLC must
then report what the mutation names.

TLC and Java come from `TLA2TOOLS` and `JAVA` when set, then from mise, with
the pins of the statechart skill. Without mise, `java` comes from the PATH and
the pinned jar is downloaded once.

Run it with `just check --only rolling-wave-models`. pytest takes the file by
its path: its name keeps the rolling-wave-planning suite from collecting it.
"""

import fcntl
import hashlib
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
import tomllib

MODELS = Path(__file__).resolve().parent
# The statechart skill owns the TLC and Java pins
PINS = MODELS.parents[5] / "authoring/poteto/statechart/scripts/run.ts"
MUTATIONS = tomllib.loads((MODELS / "mutations.toml").read_text(encoding="utf-8"))[
    "mutation"
]
SCENARIOS = sorted(path.stem for path in MODELS.glob("*.cfg"))
TIMEOUT = 600
MISE_TIMEOUT = 30
MISE_INSTALL_TIMEOUT = 300
DOWNLOAD_TIMEOUT = 120
LOCK_TIMEOUT = 300


def pins() -> tuple[str, str, str, str]:
    """The mise tool, URL and checksum of TLC, and the mise tool of Java."""
    text = PINS.read_text(encoding="utf-8")
    tlc = re.search(
        r'"(http:tla2tools\[url=([^,\]]+),checksum=sha256:(\w+)\]@[^"]+)"', text
    )
    java = re.search(r'JAVA_TOOL = "([^"]+)"', text)
    if tlc is None or java is None:
        raise RuntimeError(f"{PINS} no longer names the TLC and Java tools")
    return tlc[1], tlc[2], tlc[3], java[1]


def mise(*args: str, timeout: float = MISE_TIMEOUT) -> str | None:
    """The answer of one mise command, or None when it fails."""
    try:
        done = subprocess.run(
            ["mise", *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
            cwd=MODELS,
            env={**os.environ, "MISE_CEILING_PATHS": str(MODELS)},
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(
            f"mise {' '.join(args)} timed out after {timeout:g}s; "
            "check network or set TLA2TOOLS and JAVA"
        ) from None
    return done.stdout.strip() if done.returncode == 0 else None


@contextmanager
def exclusive_lock(path: Path, timeout: float = LOCK_TIMEOUT) -> Iterator[None]:
    """Hold an exclusive lock on `path`, failing after `timeout` seconds."""
    deadline = time.monotonic() + timeout
    with path.open("w") as handle:
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise RuntimeError(
                        f"timed out after {timeout:g}s waiting for lock {path}; "
                        "check for a stalled pytest worker or remove the lock file"
                    ) from None
                time.sleep(0.1)
        yield


def _set_reply_timeout(reply: object, remaining: float) -> None:
    """Tighten the underlying socket timeout of a urllib response to `remaining`."""
    raw = getattr(getattr(reply, "fp", None), "raw", None)
    sock = getattr(raw, "_sock", None)
    if sock is not None and hasattr(sock, "settimeout"):
        sock.settimeout(remaining)


def downloaded(
    url: str, checksum: str, folder: Path, *, timeout: float = DOWNLOAD_TIMEOUT
) -> Path:
    """The pinned jar in `folder`, downloaded once and checked."""
    jar = folder / f"tla2tools-{checksum[:12]}.jar"
    if not jar.is_file():
        partial = jar.with_suffix(".part")
        deadline = time.monotonic() + timeout
        try:
            with (
                urllib.request.urlopen(url, timeout=timeout) as reply,
                partial.open("wb") as out,
            ):
                read_chunk = getattr(reply, "read1", reply.read)
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError("download deadline exceeded")
                    _set_reply_timeout(reply, remaining)
                    chunk = read_chunk(65536)
                    if not chunk:
                        break
                    out.write(chunk)
            partial.replace(jar)
        except (TimeoutError, urllib.error.URLError) as error:
            partial.unlink(missing_ok=True)
            if isinstance(error, urllib.error.URLError) and not isinstance(
                error.reason, TimeoutError
            ):
                raise
            raise RuntimeError(
                f"downloading {url} timed out after {timeout:g}s; "
                "check network or set TLA2TOOLS"
            ) from None
        except BaseException:
            partial.unlink(missing_ok=True)
            raise
    found = hashlib.sha256(jar.read_bytes()).hexdigest()
    if found != checksum:
        jar.unlink()
        raise RuntimeError(f"{url} has the checksum {found}, not {checksum}")
    return jar


def tools() -> tuple[str, str]:
    """The Java binary and the TLC jar."""
    if jar := os.environ.get("TLA2TOOLS"):
        return os.environ.get("JAVA", "java"), jar
    tlc_tool, url, checksum, java_tool = pins()
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    folder = cache / "rolling-wave-models"
    folder.mkdir(parents=True, exist_ok=True)
    # One pytest worker installs; the others wait for it
    with exclusive_lock(folder / "lock"):
        if shutil.which("mise"):

            def found() -> tuple[str | None, str | None]:
                return mise("where", tlc_tool), mise(
                    "which", "java", "--tool", java_tool
                )

            where, java = found()
            if not where or not java:
                mise("install", java_tool, tlc_tool, timeout=MISE_INSTALL_TIMEOUT)
                where, java = found()
            if where and java:
                return java, str(Path(where) / "tla2tools.jar")
        if java := shutil.which("java"):
            return java, str(downloaded(url, checksum, folder))
    raise RuntimeError(
        "no Java: install mise, or set TLA2TOOLS to tla2tools.jar and JAVA to a java binary"
    )


@pytest.fixture(scope="session")
def tlc() -> tuple[str, str]:
    return tools()


def section(config: str, name: str) -> list[str]:
    """The names below one heading of a TLC config."""
    found = re.search(rf"(?m)^{name}\n((?:  \S.*\n)*)", config)
    return found[1].split() if found else []


def mutated(config: str, mutation: dict) -> tuple[str, bool]:
    """The config of a mutation, and whether TLC checks it for deadlock."""
    for value, rules in (("FALSE", mutation["off"]), ("TRUE", mutation.get("on", []))):
        for rule in rules:
            config, count = re.subn(
                rf"(?m)^  {rule} = (TRUE|FALSE)$", f"  {rule} = {value}", config
            )
            assert count == 1, f"the config has no rule {rule}"
    breaks = mutation["breaks"]
    if breaks == "nothing":
        return config, True
    temporal = breaks in section(config, "PROPERTIES")
    assert temporal or breaks in section(config, "INVARIANTS"), breaks
    head = config[: config.index("INVARIANTS")]
    kind = "PROPERTIES" if temporal else "INVARIANTS"
    # A property that fails on a deadlock must be the rule that TLC reports
    return f"{head}{kind}\n  {breaks}\n", not temporal


def run_tlc(
    tools: tuple[str, str],
    spec: str,
    config: str,
    folder: Path,
    deadlock: bool,
    *,
    timeout: float = TIMEOUT,
) -> str:
    """What TLC prints for one config, run on a copy of the models."""
    java, jar = tools
    for model in MODELS.glob("*.tla"):
        shutil.copy(model, folder)
    (folder / "run.cfg").write_text(config, encoding="utf-8")
    # TLC unpacks its standard modules in the temp folder: one folder for each
    # run, or two runs at the same time read a module that the other writes
    (folder / "tmp").mkdir()
    try:
        done = subprocess.run(
            [
                java,
                "-XX:+UseParallelGC",
                f"-Djava.io.tmpdir={folder / 'tmp'}",
                "-cp",
                jar,
                "tlc2.TLC",
                "-workers",
                "1",
                *(() if deadlock else ("-deadlock",)),
                "-metadir",
                str(folder / "states"),
                "-config",
                "run.cfg",
                f"{spec}.tla",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
            cwd=folder,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"TLC timed out after {timeout:g}s on {spec}.tla") from None
    return done.stdout + done.stderr


def verdict(output: str) -> str:
    """The rule that TLC reports as broken, "nothing", or its error."""
    if found := re.search(r"Error: Invariant (\w+) is violated", output):
        return found[1]
    if "Error: Temporal properties were violated" in output:
        return "a property"
    if found := re.search(r"Error: Action property (\w+) is violated", output):
        return found[1]
    if "Error: Deadlock reached" in output:
        return "deadlock"
    if "Model checking completed. No error has been found." in output:
        return "nothing"
    return output[-2000:]


def name(mutation: dict) -> str:
    rules = "+".join(mutation["off"]) + "".join(
        f"+{g}=on" for g in mutation.get("on", [])
    )
    return f"{mutation['scenario']}-{rules}-{mutation['breaks']}"


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_each_rule_of_a_scenario_holds(
    scenario: str, tlc: tuple[str, str], tmp_path: Path
) -> None:
    config = (MODELS / f"{scenario}.cfg").read_text(encoding="utf-8")
    assert section(config, "INVARIANTS"), "the scenario checks no invariant"
    assert section(config, "PROPERTIES"), "the scenario checks no property"
    output = run_tlc(tlc, scenario.split(".")[0], config, tmp_path, deadlock=True)
    assert verdict(output) == "nothing"


@pytest.mark.parametrize("mutation", MUTATIONS, ids=name)
def test_a_mutation_breaks_the_rule_that_it_names(
    mutation: dict, tlc: tuple[str, str], tmp_path: Path
) -> None:
    scenario = mutation["scenario"]
    config = (MODELS / f"{scenario}.cfg").read_text(encoding="utf-8")
    config, deadlock = mutated(config, mutation)
    output = run_tlc(tlc, scenario.split(".")[0], config, tmp_path, deadlock)
    expected = mutation["breaks"]
    if expected in section(config, "PROPERTIES"):
        expected = "a property"
    assert verdict(output) == expected


def test_each_rule_of_each_model_has_a_mutation() -> None:
    """A rule without a mutation is a rule that nothing proves."""
    for model in MODELS.glob("*.tla"):
        rules = set(
            re.findall(r"(?m)^  (R[A-Z]\w+),", model.read_text(encoding="utf-8"))
        )
        rules |= set(
            re.findall(r"(?m)^  (R[A-Z]\w+)\s+\\\*", model.read_text(encoding="utf-8"))
        )
        assert rules, f"{model.name} declares no rule"
        covered = {
            rule
            for mutation in MUTATIONS
            if mutation["scenario"].split(".")[0] == model.stem
            for rule in mutation["off"]
        }
        assert rules - covered == set(), (
            f"{model.name}: no mutation removes these rules"
        )


def test_a_rule_that_nothing_detects_says_why() -> None:
    for mutation in MUTATIONS:
        assert (mutation["breaks"] == "nothing") == ("why" in mutation), name(mutation)
