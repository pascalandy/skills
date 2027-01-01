# Choose scenarios for a round

Use the files at the commit under test. The author prepares the brief for standalone QA. For a Brigade epic, the independent QA agent works from the assigned criteria and procedures without reading the implementation diff.

## Select the tests

When a change adds or alters a repeatable user goal, its author adds or updates the procedure in that change.

When present, read `docs/qa/INDEX.md` for machines, targets, evidence roots, shared preparation and links to the procedures. Check the index against the files, including product subfolders. If the index is missing, inspect the files directly and resolve setup from project instructions or the brief. Each `docs/qa/<user-goal>.yml` covers one goal. Use the [test procedure guide](../../diataxis-docs/references/test-procedures.md) and its [schema](../../diataxis-docs/references/qa.schema.json) to interpret the files. Report invalid procedures and mark affected coverage blocked.

- **Current scope** — Compare the candidate with the merge base of the change and its target branch. For a stack, use the branch directly below. Compare tests by stable ID across files. Select added and edited tests, including every test affected by a change to shared setup or file-level instructions. A deleted test cannot run. Report any resulting gap
- **Unchanged procedures** — If the change affects a goal without editing its tests, use the existing tests for that goal. Do the same for a named goal without a comparison base. Cover the requested behavior even when the diff selects nothing
- **Full regression on request** — Include every test in every procedure at the assigned commit, including new tests. Report missing files or coverage. Never report an empty selection as a pass
- **Brigade epic** — Follow the procedures for all affected goals. Cover every criterion of the epic and its tasks, including a failing case, even when no procedure changed

If a project still uses a QA map (`plan/qa.md` or `docs/qa.md`), read it for goals without procedures. Use its environment and setup, scenario IDs, surfaces, actions, expectations and dependencies. Use Current for a change, including prerequisites from Regression. For full regression, include both sections. Prefer the procedure for any duplicate ID. Leave the map unchanged and propose conversion with `diataxis-docs`.

Report missing procedures to the author. For checks nobody will repeat, write one-off scenarios with user actions and observable expectations directly in the brief. Give them unused IDs such as `S1` and `S2`. Include a refusal or error when a user can encounter one. With no test suite, report any one-off coverage separately from the unavailable full regression.

## Prepare the brief

1. Carry over the environment, shared preparation, file-specific `prepare`, `pitfalls` and `cleanup`. Keep the procedure path with its scenarios. Separate incompatible targets into independent runs and account for every run in the report
2. Turn each selected test into one scenario. Keep its `id`, ordered `steps`, every observation in `expected`, and any `after` dependencies. Include all predecessors recursively, once each, before their dependants, even on a retry. Each gets its own result. Keep each chain on the same target
3. Identify the surface from the user actions and the project's `verify-<app>` driver instructions when available. Otherwise use the project setup and [surface drivers](drivers.md). A desktop window uses `gui`, a shell command uses `terminal`, and a browser page uses `web`. Name each surface and driver in the brief, in order of use. If unresolved, block that scenario. Keep surface labels out of the YAML
4. Identify authorized actions by ID, including setup and cleanup effects. An `approval` field describes required permission. It never grants it. Preserve the authorized scope across retries. For an uncertain prior effect, inspect the state before acting again. If already complete, verify and record the outcome without repeating the action

For example, if a branch adds `search-clear` and `search-empty` to a browser procedure, select both. If `search-clear` requires unchanged `search-match`, include `search-match` first. A failure there blocks `search-clear`. Run independent `search-empty` from its required starting state.
