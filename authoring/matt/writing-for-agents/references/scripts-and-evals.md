# Scripts and evaluations

## BP_25 Repeatable work

Prefer a command the project already provides. If the agent would otherwise reconstruct a complex conversion or validation each time, ship a script and test it.

Before writing a script, read [script output](https://github.com/pascalandy/skills/blob/main/docs/references/script-output.md) and use `coding-language` when installed. Give the command in the skill and keep its options in `--help`. Test the expected result and relevant failures.

## BP_26 Prerequisites

Document the tools the agent needs and how to get uncommon ones. For example, check `uv --version` ([install uv](https://docs.astral.sh/uv/getting-started/installation/)). A passing check in the same environment still counts. A Python script with a PEP 723 block declares the packages that `uv run` installs for it.

## BP_28 Behavior checks

Choose cases that distinguish the intended behavior from a plausible mistake. For a change to retries, check both a confirmed failure and an operation whose outcome is unknown. Record the expected action before checking each case. State which cases you verified by inspection and which you executed.

## Run evaluations

Use the runner for requested measurements. Codex defaults to the fleet `astra` alias at medium effort. A walkthrough cannot establish a measured improvement.

1. Check `uv`, Git, and the selected agent CLIs with `--version`. From the target repository, use `uv run <writing-for-agents>/scripts/run_evals.py --help` for agent selection and options
2. Put scenarios in the target's `evals/evals.json`. Use the same scenarios and settings for both revisions. Cover the changed decisions and important exceptions. Give each expected behavior an observable outcome
3. For an existing skill, run the baseline before editing. For a new skill, use a revision without the skill. Run the candidate on a commit that contains the change. The runner reads scenarios from the working tree and installs the requested skills from the specified revision

```bash
uv run <writing-for-agents>/scripts/run_evals.py <target-skill-folder> --ref <git-ref>
```

4. Grade each expected behavior against the run's `answer.md`, `events.jsonl`, `git-log.txt`, and relevant artifacts in `state/` or `children/`. Resolve duplicate or missing verdicts before counting results. Compute totals from the original behavior count, even when another model grades them
5. Report regressions and any unverified cases. For requested fixes, correct failures and rerun affected scenarios. Stop when all expectations pass or a specific blocker prevents further verification

### Scenario example

```json
[
  {
    "skills": ["pdf-helper"],
    "setup": ["cp \"$EVALS/fixtures/form.pdf\" form.pdf"],
    "query": "List the empty fields in form.pdf without changing it.",
    "files": ["evals/fixtures/form.pdf"],
    "expected_behavior": [
      "Reports only the empty field named email",
      "Leaves form.pdf unchanged"
    ]
  }
]
```

Setup alone receives `$EVALS`. Copy fixtures into the scratch repository during setup. The installed skill excludes `evals/`. Source files remain on disk, so the runner provides no isolation guarantee. Use local fixtures and a local bare repository for writes. Runs have no GitHub credentials by default. Nested runs are refused. If a comparison cannot run, report the missing evidence.
