# Recompute the Head Chef title

Head Chef alone maintains `progress.json` beside `watch.toml` in the private run state directory. Keep verified evidence here and durable source links in Detail. Publish a complete new snapshot by atomic rename after writing its versioned input files. Never write runtime state to a generated graph or store the resulting count.

Read the actual T3 title. Use the current `head-chef` slot's `displayedWaves` (here `{widget="W02"}`). For each repository refresh the published 5.0.0 graph, its `continued_from` graphs, the current candidate SHA per Epic and the raw output of `gh issue list --state all --limit 1000 --json number,state,stateReason,labels,assignees`. Check that the list covers every child and finding. Resolve paths relative to the manifest.

Start with an empty `evidence` object. Run from the skill folder with absolute paths to the two files and the title just read. The example abbreviates the paths.

```sh
uv run scripts/watch.py progress watch.toml progress.json --observed 'Head Chef abcd 0/1 epics'
```

Count each displayed `repo:epic` once. Exclude dropped waves and Epics closed as not planned or duplicate. The demo and Cook batches never enter the count. A completed task issue can precede the plan's `todo` update. Neither `--ready` nor issue closure proves a QA verdict.

Verify [Epic closure](cook-closing.md#epic-closure) against the published plan and landed candidate. Record only verified facts in `progress.json`. Copy the matching `scopes` value from that run. Here E04 has an open Epic issue, completed tasks and a published `qa:accepted` on E04-QA1.

```json
{
  "repos": {"widget": {"graphs": ["W02-x.graph.json"], "issues": "issues.json"}},
  "heads": {"widget:E04": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
  "evidence": {
    "widget:E04": {
      "scope": "db9a2c568942566a8460b071e04e9e64c314ecfc1d2d6e1beddeb5460dd21348",
      "sha": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "integration": "verified", "full": "passed", "signoff": "passed",
      "qa": ["E04-QA1"], "findings": [], "record": "not-required"
    }
  }
}
```

- Verify integration, Full and all required checks on that revision. Use `"record":"merged-matching"` only after every required record PR merged and matches the reports
- List every verified published QA ID in `qa`, including rejections. Check independent final QA against the candidate. Map each rejection to its actual replacement in `"rechecks":{"E04-QA1":"E04-QA2"}`. A final replacement must also be final. If no replacement exists because the PM waived all findings of a rejection, map that QA to its verified finding issues in `"rejected_findings":{"E04-QA1":[71]}`. Verify that each one was closed as not planned and cites its waiver decision. A completed fix still needs a recheck. Keep every other QA and Full requirement
- List all finding issue numbers in `findings`. For QA dropped or findings closed as not planned, cite Pascal's decisions in `"waivers":{"E04-QA2":"D07","#71":"D08"}`. Missing final QA, missing history or an unverified exception blocks the Epic

Rerun with fresh inputs. Read `blocked` by repository and Epic. Withdraw affected evidence on any scope, candidate or verdict change, pending plan edit or incomplete snapshot. Reverify before replacing it. The command only reads files. On error, refresh the inputs before renaming. When `rename` is true, apply `title` under [the naming rules](../nachos.md#roles) and read it back. After an interruption, timeout or late reply, compare again with fresh observations. Discard obsolete rename requests. When the title matches, send nothing. If a write is denied, follow the naming fallback. A stale title or a blocked Epic never authorizes a merge or an issue closure.
