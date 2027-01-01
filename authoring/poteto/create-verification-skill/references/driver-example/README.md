# Notes driver example

This example assumes a project with a `control-notes` harness and a `notes` CLI. Use the project's own commands in a generated skill.

Read `docs/qa/INDEX.md` for the target, fixtures, evidence root and procedure links. Use the selected procedure or brief for inputs, actions and expected observations.

- Give each run a private `NOTES_DATA_DIR` and an unused port. Check that both tools are on `PATH`
- Run `control-notes doctor` before driving the app. Match the reported URL, data directory and build revision to this run
- Use the [browser controls](browser.md) for a web page and the [terminal commands](terminal.md) for a shell
- Keep captures under the assigned run folder and name them by test ID. For a mutation, check persistence from a second user-facing view
- Restore disposable data and stop only processes started for the run. Keep the evidence
