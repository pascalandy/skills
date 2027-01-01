# Browser controls for Notes

Use accessible names from the current snapshot. Supply values from the selected test. These are independent examples of harness commands.

| Control | Command |
|---|---|
| Accessible tree | `control-notes browser snapshot --aria --path "$RUN/$ID.aria.txt"` |
| Toolbar button | `control-notes browser click --role button --name "New note"` |
| Title field | `control-notes browser fill --role textbox --name "Title" --value "$TITLE"` |
| Search shortcut | `control-notes browser press --key "/"` |
| Search field | `control-notes browser fill --role searchbox --name "Search notes" --value "$QUERY"` |
| Screenshot | `control-notes browser screenshot --path "$RUN/$ID-$STEP.png"` |

Check focus before using a shortcut. In an editor, the slash key inserts text. Wait for the results list or empty status after a query changes.
