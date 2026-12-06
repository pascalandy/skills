# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Check the TLA+ models of the minestrone route of brigade-mode with TLC.

Each model `<Model>.tla` has scenario configs `<Model>.<scenario>.cfg` and one
`<Model>.mutations.toml`. A new model of the folder plugs in with no change here.

- Each scenario must hold: every invariant, every property, no deadlock
- Each `[[mutation]]` removes rules from one scenario, and TLC must then report
  the rule it names. A mutation with `finding` is a counterexample of the route
  before the rule was added; one with `seed` puts back a bug from git history
- Each `[[reach]]` names an invariant that says one state is never reached;
  TLC must violate it
- Each `[[open]]` is a counterexample the route still has: its scenario must
  still break the rule it names, so a fix shows up here
- Each `[[heavy]]` scenario holds too, but only the recording below checks it
- Each `[[anchor]]` quotes the prose of a rule: the text must stay in its file,
  relative to the skill folder, so that an edit that removes the rule fails

TLC and Java come from `TLA2TOOLS` and `JAVA` when set, then from mise, with
the pins of the statechart skill. Without mise, `java` comes from the PATH and
the pinned jar is downloaded once.

Run it with `just check --only brigade-minestrone-models`. With
`BRIGADE_MODELS_RECORD=1` set, it also rewrites `<Model>.tlc/`: `summary.md`
with every run, its verdict and its distinct states, and the full TLC output
of each counterexample and each seeded bug.
"""

import fcntl
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import pytest

MODELS = Path(__file__).resolve().parent
SKILL = MODELS.parents[2]
# The statechart skill owns the TLC and Java pins
PINS = MODELS.parents[5] / "authoring/poteto/statechart/scripts/run.ts"
TIMEOUT = 900
RECORD = os.environ.get("BRIGADE_MODELS_RECORD") == "1"
TABLE = "| Run | Kind | Expects | Verdict | Distinct states | Depth |"


@dataclass(frozen=True)
class Run:
    name: str
    kind: str  # holds, heavy, mutation, reach or open
    model: str
    config: str
    deadlock: bool
    expects: str  # "nothing", a rule, or "a property"
    trace: bool  # record the full TLC output


def tables() -> dict[str, dict]:
    return {
        path.name.removesuffix(".mutations.toml"): tomllib.loads(
            path.read_text(encoding="utf-8")
        )
        for path in sorted(MODELS.glob("*.mutations.toml"))
    }


TABLES = tables()


def section(config: str, name: str) -> list[str]:
    """The names below one heading of a TLC config."""
    found = re.search(rf"(?m)^{name}\n((?:  \S.*\n)*)", config)
    return found[1].split() if found else []


def only(config: str, rule: str, kind: str) -> str:
    """The config with `rule` as its one invariant or property."""
    return f"{config[: config.index('INVARIANTS')]}{kind}\n  {rule}\n"


def read(scenario: str) -> str:
    return (MODELS / f"{scenario}.cfg").read_text(encoding="utf-8")


def mutated(config: str, mutation: dict) -> tuple[str, bool, str]:
    """The config of a mutation, its deadlock check and the verdict it expects."""
    for rule in mutation["off"]:
        config, count = re.subn(rf"(?m)^  {rule} = TRUE$", f"  {rule} = FALSE", config)
        assert count == 1, f"the config sets no rule {rule} to TRUE"
    breaks = mutation["breaks"]
    if breaks == "nothing":
        return config, True, "nothing"
    if breaks in section(config, "PROPERTIES"):
        # A property that fails on a deadlock must be the rule that TLC reports
        return only(config, breaks, "PROPERTIES"), False, "a property"
    assert breaks in section(config, "INVARIANTS"), breaks
    return only(config, breaks, "INVARIANTS"), False, breaks


def mutation_name(mutation: dict) -> str:
    scenario = mutation["scenario"].split(".", 1)[1]
    return f"{scenario}-{'+'.join(mutation['off'])}-{mutation['breaks']}"


def runs() -> list[Run]:
    found: list[Run] = []
    for model, table in TABLES.items():
        aside = {
            entry["scenario"]
            for entry in table.get("open", []) + table.get("heavy", [])
        }
        heavy = {entry["scenario"] for entry in table.get("heavy", [])}
        for path in sorted(MODELS.glob(f"{model}.*.cfg")):
            if path.stem in aside - heavy:
                continue
            kind = "heavy" if path.stem in heavy else "holds"
            found.append(
                Run(path.stem, kind, model, read(path.stem), True, "nothing", False)
            )
        for mutation in table.get("mutation", []):
            config, deadlock, expects = mutated(read(mutation["scenario"]), mutation)
            trace = "seed" in mutation or "finding" in mutation
            found.append(
                Run(
                    mutation_name(mutation),
                    "mutation",
                    model,
                    config,
                    deadlock,
                    expects,
                    trace,
                )
            )
        for reach in table.get("reach", []):
            config = only(read(reach["scenario"]), reach["rule"], "INVARIANTS")
            found.append(
                Run(reach["rule"], "reach", model, config, False, reach["rule"], False)
            )
        for entry in table.get("open", []):
            config = only(read(entry["scenario"]), entry["breaks"], "INVARIANTS")
            name = f"{entry['scenario'].split('.', 1)[1]}-open-{entry['breaks']}"
            found.append(Run(name, "open", model, config, False, entry["breaks"], True))
    return found


RUNS = runs()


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


def mise(*args: str) -> str | None:
    """The answer of one mise command, or None when it fails."""
    done = subprocess.run(
        ["mise", *args],
        capture_output=True,
        text=True,
        check=False,
        cwd=MODELS,
        env={**os.environ, "MISE_CEILING_PATHS": str(MODELS)},
    )
    return done.stdout.strip() if done.returncode == 0 else None


def downloaded(url: str, checksum: str, folder: Path) -> Path:
    """The pinned jar in `folder`, downloaded once and checked."""
    jar = folder / f"tla2tools-{checksum[:12]}.jar"
    if not jar.is_file():
        partial = jar.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=120) as reply:
            partial.write_bytes(reply.read())
        partial.replace(jar)
    found = hashlib.sha256(jar.read_bytes()).hexdigest()
    if found != checksum:
        jar.unlink()
        raise RuntimeError(f"{url} has the checksum {found}, not {checksum}")
    return jar


def cache() -> Path:
    """A folder on disk: the jar, and the state files of the recording."""
    root = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    folder = root / "brigade-minestrone-models"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def tools() -> tuple[str, str]:
    """The Java binary and the TLC jar."""
    if jar := os.environ.get("TLA2TOOLS"):
        return os.environ.get("JAVA", "java"), jar
    tlc_tool, url, checksum, java_tool = pins()
    folder = cache()
    # One pytest worker installs; the others wait for it
    with (folder / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if shutil.which("mise"):

            def found() -> tuple[str | None, str | None]:
                return mise("where", tlc_tool), mise(
                    "which", "java", "--tool", java_tool
                )

            where, java = found()
            if not where or not java:
                mise("install", java_tool, tlc_tool)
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


def run_tlc(tools: tuple[str, str], run: Run, folder: Path) -> str:
    """What TLC prints for one run, on a copy of the models."""
    java, jar = tools
    for model in MODELS.glob("*.tla"):
        shutil.copy(model, folder)
    (folder / "run.cfg").write_text(run.config, encoding="utf-8")
    # TLC unpacks its standard modules in the temp folder: one folder for each
    # run, or two runs at the same time read a module that the other writes
    (folder / "tmp").mkdir()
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
            *(() if run.deadlock else ("-deadlock",)),
            "-metadir",
            str(folder / "states"),
            "-config",
            "run.cfg",
            f"{run.model}.tla",
        ],
        capture_output=True,
        text=True,
        check=False,
        cwd=folder,
        timeout=TIMEOUT,
    )
    return done.stdout + done.stderr


def verdict(output: str) -> str:
    """The rule that TLC reports as broken, "nothing", or its error."""
    if found := re.search(r"Error: Invariant (\w+) is violated", output):
        return found[1]
    if "Error: Temporal properties were violated" in output:
        return "a property"
    if "Error: Deadlock reached" in output:
        return "deadlock"
    if "Model checking completed. No error has been found." in output:
        return "nothing"
    return output[-2000:]


def check(run: Run, tlc: tuple[str, str], folder: Path) -> None:
    assert verdict(run_tlc(tlc, run, folder)) == run.expects


@pytest.mark.parametrize(
    "run", [r for r in RUNS if r.kind == "holds"], ids=lambda r: r.name
)
def test_each_rule_of_a_scenario_holds(
    run: Run, tlc: tuple[str, str], tmp_path: Path
) -> None:
    assert section(run.config, "INVARIANTS"), "the scenario checks no invariant"
    assert section(run.config, "PROPERTIES"), "the scenario checks no property"
    check(run, tlc, tmp_path)


@pytest.mark.parametrize(
    "run", [r for r in RUNS if r.kind == "mutation"], ids=lambda r: r.name
)
def test_a_mutation_breaks_the_rule_that_it_names(
    run: Run, tlc: tuple[str, str], tmp_path: Path
) -> None:
    check(run, tlc, tmp_path)


@pytest.mark.parametrize(
    "run", [r for r in RUNS if r.kind == "reach"], ids=lambda r: r.name
)
def test_each_state_is_reachable(
    run: Run, tlc: tuple[str, str], tmp_path: Path
) -> None:
    check(run, tlc, tmp_path)


@pytest.mark.parametrize(
    "run", [r for r in RUNS if r.kind == "open"], ids=lambda r: r.name
)
def test_an_open_counterexample_still_breaks_its_rule(
    run: Run, tlc: tuple[str, str], tmp_path: Path
) -> None:
    check(run, tlc, tmp_path)


def declared(model: str) -> set[str]:
    text = (MODELS / f"{model}.tla").read_text(encoding="utf-8")
    return set(re.findall(r"(?m)^  (R[A-Z]\w+)[,\s]", text))


@pytest.mark.parametrize("model", sorted(TABLES))
def test_each_rule_of_a_model_has_a_mutation(model: str) -> None:
    """A rule without a mutation is a rule that nothing proves."""
    rules = declared(model)
    assert rules, f"{model}.tla declares no rule"
    covered = {
        rule
        for mutation in TABLES[model].get("mutation", [])
        for rule in mutation["off"]
    }
    assert rules - covered == set(), f"{model}: no mutation removes these rules"


@pytest.mark.parametrize("model", sorted(TABLES))
def test_a_rule_that_nothing_detects_says_why(model: str) -> None:
    for mutation in TABLES[model].get("mutation", []):
        assert (mutation["breaks"] == "nothing") == ("why" in mutation), mutation
    for entry in TABLES[model].get("open", []) + TABLES[model].get("heavy", []):
        assert "why" in entry, entry


@pytest.mark.parametrize("model", sorted(TABLES))
def test_the_prose_of_each_anchored_rule_is_still_there(model: str) -> None:
    for anchor in TABLES[model].get("anchor", []):
        assert anchor["rule"] in declared(model), anchor["rule"]
        prose = " ".join((SKILL / anchor["file"]).read_text(encoding="utf-8").split())
        assert " ".join(anchor["text"].split()) in prose, (
            f"{anchor['file']} no longer says what {anchor['rule']} models: {anchor['text']}"
        )


def summary_rows(model: str) -> list[str]:
    path = MODELS / f"{model}.tlc" / "summary.md"
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    return [line for line in lines if line.startswith("| `")]


@pytest.mark.parametrize("model", sorted(TABLES))
def test_the_recorded_summary_lists_each_run(model: str) -> None:
    """Rerun with BRIGADE_MODELS_RECORD=1 when a run is added or removed."""
    recorded = {
        tuple(cell.strip() for cell in row.split("|")[1:4])
        for row in summary_rows(model)
    }
    wanted = {(f"`{r.name}`", r.kind, r.expects) for r in RUNS if r.model == model}
    assert recorded == wanted


def depth(output: str) -> str:
    found = re.search(r"depth of the complete state graph search is (\d+)", output)
    return found[1] if found else "partial"


def distinct(output: str) -> str:
    found = re.findall(r"([\d,]+) distinct states found", output)
    return found[-1].replace(",", "") if found else "?"


@pytest.mark.skipif(
    not RECORD, reason="set BRIGADE_MODELS_RECORD=1 to rewrite <Model>.tlc/"
)
def test_record(tlc: tuple[str, str]) -> None:
    """Run every scenario, heavy one included, and rewrite the recorded output."""

    def one(run: Run) -> tuple[Run, str]:
        # The liveness graph of a heavy scenario outgrows a tmpfs /tmp
        with tempfile.TemporaryDirectory(dir=cache()) as folder:
            return run, run_tlc(tlc, run, Path(folder))

    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        done = list(pool.map(one, RUNS))
    for model in TABLES:
        folder = MODELS / f"{model}.tlc"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        rows = []
        for run, output in done:
            if run.model != model:
                continue
            found = verdict(output)
            rows.append(
                f"| `{run.name}` | {run.kind} | {run.expects} | "
                f"{found if len(found) < 60 else 'error'} | {distinct(output)} | {depth(output)} |"
            )
            if run.trace or found != run.expects:
                (folder / f"{run.name}.out").write_text(output, encoding="utf-8")
        (folder / "summary.md").write_text(
            f"# {model}: TLC runs\n\nWritten by `check_models.py` with "
            "`BRIGADE_MODELS_RECORD=1`. A broken run stops at its first error, so its "
            "state count is partial. Each `.out` file holds the full TLC output of a "
            "counterexample, a seeded bug or a run whose verdict differs from what it expects.\n\n"
            f"{TABLE}\n|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n",
            encoding="utf-8",
        )
    assert all(verdict(output) == run.expects for run, output in done)
