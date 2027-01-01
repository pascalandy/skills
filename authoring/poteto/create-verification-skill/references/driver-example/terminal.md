# Terminal commands for Notes

The harness passes arguments after `--` to the CLI. Use a disposable profile. Supply the test inputs from the procedure or brief.

| Operation | Command |
|---|---|
| Search | `control-notes cli -- notes search "$QUERY" --format json` |
| Create | `control-notes cli -- notes create --title "$TITLE" --body "$BODY" --format json` |

Capture the command, stdout, stderr and exit code under the test ID. The default output targets human readers. Use JSON for stable field names.
