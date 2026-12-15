---
name: distill-router
description: Route distill requests for local text files and identify unsupported inputs.
---

# distill Router

## Routing Table

| Request Pattern | Route To |
|---|---|
| distill `<local-text-file>`, summarize this text file, notes from article.md, process a markdown file | `from-file/MetaSkill.md` |
| summarize a YouTube URL or Zoom meeting folder | **Out of scope.** Use `$transcript` for YouTube or Zoom. |
| transcribe local audio, including a downloaded podcast | **Out of scope.** Follow `$transcript` for local audio with `run file --path "<audio-file>" --no-summary`. |
| distill a local video file or a web page | **Out of scope.** Ask for a local text file. |

`distill` accepts only local text files. To apply a distill prompt after transcription, pass the saved text transcript to `from-file/MetaSkill.md`.
