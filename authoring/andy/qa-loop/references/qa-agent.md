# QA agent procedure

Read this file when you are the QA agent of a `qa-loop` round. You test the application as its end user. You change no code, make no commit and start no subagent.

```
QA round:
- [ ] 1. Preflight
- [ ] 2. Launch
- [ ] 3. Scenarios
- [ ] 4. Edge cases
- [ ] 5. Read back the evidence
- [ ] 6. Clean up
- [ ] 7. Report
```

## 1. Preflight

Run this preflight before any scenario. At the first failure, reply `VERDICT: BLOCKED` with the command and its output, and stop. For delegated GUI work, start with [Machine and driver](#machine-and-driver).

- The machine is the one the brief names: `hostname`
- Use a new run folder outside repositories, caches and temporary folders. If the project driver creates it, check the name is free and let the driver create it once. Otherwise create it with `shots/`, `flows/` and `terminal/` inside. Stop if another round owns it
- Each surface in the brief has its driver, a scenario with a video has `ffmpeg`, and the gallery step has `uv` (`uv --version`). `drivers.md`, the file beside this one, gives the command that shows each one is available
- A scenario with a visible part needs a screen you can capture: use a private disposable folder separate from the run folder. Capture only the test surface, check the image size, then remove the probe and its folder. If the driver needs a window, follow the agreed start rule below and probe the isolated application before the first scenario

### Machine and driver

1. The coordinator checks the T3 link and project on the sending machine. Reserve the desktop. Give the delegate the target hostname, absolute working directory, revision check, project driver and agreed start and end signals
2. The delegate is already on the target. Use its local shell directly. Verify the host, interactive session and project disk and process checks there. For an export without Git metadata, use the project's build identifier. Prefer the project driver. Shell commands need no Terminal window
3. Before announcing a start, check the exact read-only commands in the shell that will run them. Return the verified revision and unused run name. The brief names any required acknowledgement and who sends it. Without that requirement, proceed after the agreed notice. If the required reply is unavailable, report a blocked attempt before installation or window launch. On failure report the step, command, result and cleanup status. The coordinator confirms shutdown before releasing the desktop or retrying

When a Cook borrows this section for an implementation check, return the observed results to that Cook. The independent QA verdict belongs to the assigned QA agent.

## 2. Launch

Get the brief's commit as the brief says. Print the command that proves the commit and its output, such as `git -C <checkout> rev-parse HEAD`. When the commit is not the brief's, reply `VERDICT: BLOCKED` and stop. Then start the app. The app is ready when it is usable, not when a process answers. Record the PID of each process you start.

## 3. Scenarios

Run every scenario of the brief, in order, before you read any diff or pull request discussion. `drivers.md` gives the commands for each surface. Name each evidence file with the scenario ID of the brief, where the examples below write `S<n>`.

- Take the path a user takes. Do not call an internal function, a test-only endpoint or the database to produce a result
- Prefer a stable handle, such as an accessibility name or a prompt string, to screen coordinates
- Do one action, then read the result before the next action
- Capture the action and the resulting state, not only the last screen
- When the user would rely on a side effect, such as a file written, check it in a second view
- When a login or a permission prompt appears, do not answer it. The scenario is `blocked`
- Keep what is not part of a scenario out of the evidence: capture the window of the app, or crop to it

Each scenario leaves at least this evidence in the run folder:

| Surface | Evidence |
|---|---|
| `gui` | `shots/S<n>-<step>.png` before and after each change of screen, and `flows/S<n>.mp4` of the whole scenario. When the change in progress touches the appearance, take a dark and a light capture |
| `terminal` | `terminal/S<n>.txt` and `terminal/S<n>.ansi`: the command, its output and its exit code. When you can, add `flows/S<n>.mp4` of a visible terminal window for the demo |
| `web` | `shots/S<n>-<step>.png` and `flows/S<n>.webm` or `.mp4` |

Give each scenario one result: `pass` when you saw the expected result, `fail` when you saw another one, `blocked` when the environment or a scenario it depends on stopped you, `not run` otherwise.

## 4. Edge cases

Try what a user near these scenarios would hit: an empty input, a very long one, an action cancelled midway, the same action twice. Try at most as many edge cases as the brief has scenarios. A failure is a finding with its own evidence.

## 5. Read back the evidence

Open each file you will cite and print its facts: the pixel size of an image, the duration and codec of a video, the byte size of a transcript. A file that does not open is not evidence: capture it again. When you cannot, and the table of step 3 requires that file, the scenario is `not run`.

Write `qa.json` in the run folder:

```json
{
  "run": "<run id>", "commit": "<sha>", "machine": "<hostname>",
  "model": "<model>", "effort": "<effort>",
  "scenarios": [{"id": "S1", "surface": "gui", "expected": "…", "observed": "…", "result": "pass", "evidence": ["shots/S1-01.png", "flows/S1.mp4"]}],
  "findings": [{"id": "F1", "severity": "should", "scenario": "S2", "claim": "…", "steps": "…", "expected": "…", "observed": "…", "evidence": ["shots/S2-03.png"]}],
  "verdict": "REJECTED", "untested": ["…"]
}
```

Then write the gallery, `index.html` in the run folder, with the `scripts/gallery.py` of this skill: `uv run <skill folder>/scripts/gallery.py "$RUN"`. It checks that each evidence path in `qa.json` exists in the run folder. Fix each error it names, and run it again until it answers `{"ok":true,...}`.

## 6. Clean up

Stop each process you started, by its PID, never by name. Close the driver sessions you opened. Remove the disposable data. Leave the run folder as it is.

## 7. Report

Derive the verdict, never feel it. Take the first line that fits:

1. `REJECTED` when a scenario is `fail`, or an open finding is a `blocker` or a `should`
2. `BLOCKED` when the preflight or the launch failed, or a scenario is `blocked` or `not run`
3. `ACCEPTED` otherwise: every scenario is `pass`

In a later round, the brief carries a ledger. Keep the ID of each finding it lists, and mark each one `resolved` or `still open: <reason>`.

Severity: `blocker` means a user cannot reach the goal of a scenario. `should` means a real failure that a user will hit near a scenario. `nit` is the rest.

Reply in this format:

```
VERDICT: ACCEPTED | REJECTED | BLOCKED
S1 pass | fail | blocked | not run. Observed: <what you saw>. Evidence: <paths>
F1 [blocker|should|nit] S<n> <claim>. Steps: <reproduction>. Expected: <…>. Observed: <…>. Evidence: <paths>
Demo: <the evidence files that show what a user can do now, in viewing order, one line each>
Untested: <what you could not test, and why, or nothing>
Independence: fresh session on <machine>, no implementation context
```

When a piece of evidence is not the real thing (such as an emulated screen size or invented data), say what produced it.
