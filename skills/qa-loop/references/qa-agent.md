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

Run this preflight before setup or capture. At the first failure, clean up under step 6, reply `VERDICT: BLOCKED` with the command and its output, and stop. Apply step 6 to every exit, including launch failures and interruptions.

- Before setup or claiming a desktop, confirm the target, access mode, drivers (including the browser for web), reservation procedure and run folder. If the brief and project rules leave a choice unresolved, report the missing input as blocked. Do not guess
- Check the agent host with `hostname`. Verify the QA target separately using the brief's identity check, including the guest identity when the target is a guest. Check each driver where it runs, `ffmpeg` and `ffprobe` where video is recorded and verified, and `uv` on the host that builds the gallery (`uv --version`). `drivers.md`, the file beside this one, gives the command that shows each one is available. Complete these checks before setup or capture
- Before any claim or log entry, create the durable run folder outside repositories, caches and temporary folders. Use an exclusive create such as `mkdir "$RUN"` with an existing parent. If it already exists or creation fails, stop without writing into it or claiming the desktop. Create `shots/`, `flows/` and `terminal/` inside the new folder
- For interactive work, claim the named desktop using the host procedure and attempt ID. Check for other users as the procedure requires. Without a lock service, confirm exclusive use with the coordinator. If busy or uncertain, wait outside the desktop or report the blocker. Never displace another owner
- Keep each action, PID, driver and capture bound to the verified target
- A scenario with a visible part needs a screen you can capture: capture the assigned surface, confirm its identity and image size, then delete the test capture. For a headless browser use its own screenshot

## 2. Launch

Get the brief's commit as the brief says. Print the command that proves the commit and its output, such as `git -C <checkout> rev-parse HEAD`. Prepare and build inside the QA target using the project's procedure, starting from an empty target when it is a fresh guest. Verify the build ID against the brief's commit inside the target with the project command. If the commit or build identity is missing or differs from the brief, reply `VERDICT: BLOCKED` and stop. Start the app, then verify it is reachable from inside the target before running scenarios. The app is ready when it is usable, not when a process answers. Record the PID of each process you start.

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

Transfer guest files to the durable host run folder, preserving relative paths. Open each file you will cite there and print its facts: the pixel size of an image, the duration and codec of a video, the byte size of a transcript. A file that does not open is not evidence: capture it again. When you cannot, and the table of step 3 requires that file, the scenario is `not run`.

Write `qa.json` in the run folder:

```json
{
  "run": "<run id>", "commit": "<sha>", "machine": "<agent host>",
  "target": "<verified QA target>", "drivers": "<actual tools and browser>",
  "model": "<model>", "effort": "<effort>",
  "scenarios": [{"id": "S1", "surface": "gui", "expected": "…", "observed": "…", "result": "pass", "evidence": ["shots/S1-01.png", "flows/S1.mp4"]}],
  "findings": [{"id": "F1", "severity": "should", "scenario": "S2", "claim": "…", "steps": "…", "expected": "…", "observed": "…", "evidence": ["shots/S2-03.png"]}],
  "verdict": "REJECTED", "untested": ["…"]
}
```

Then write the gallery, `index.html` in the run folder, with the `scripts/gallery.py` of this skill: `uv run <skill folder>/scripts/gallery.py "$RUN"`. It checks that each evidence path in `qa.json` exists in the run folder. Fix each error it names, and run it again until it answers `{"ok":true,...}`.

## 6. Clean up

In each environment stop only your own processes, by PID after confirming identity. Close the driver sessions you opened. Keep the run folder. Remove disposable data after confirming evidence transfer. Finish any project cleanup while still holding the desktop. Release only your own desktop reservation after shutdown and report the target and release. If shutdown is uncertain, keep the reservation and tell the coordinator. Follow the calling workflow's handoff rules.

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
Target: <verified environment, drivers, reservation status>
Independence: fresh session on <machine>, no implementation context
```

When a piece of evidence is not the real thing (such as an emulated screen size or invented data), say what produced it.
