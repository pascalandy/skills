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

## Brigade epic

For an epic assignment, follow the QA step of `brigade skill run` first. Decline if you wrote or reviewed the epic or any of its tasks. Verify the submitted revision. Read the epic and task criteria. [Choose scenarios](scenarios.md) for the affected goals and prepare your own brief using the project launch instructions. Run the steps below for evidence. After cleanup, follow Brigade's submission rules before returning, including on an early block.

- Exercise real output for every criterion, including a failing case. If a procedure conflicts with the intended behavior, tell the Head Chef so the Cook can correct it. Verify the correction against the assigned candidate. Keep the expectation when the product fails
- Submit your own verdict on the tested revision with `brigade check submit --kind qa`. Use Brigade's JSON report with one concrete observation per criterion. The gallery's `qa.json` describes scenarios and stays in the run folder
- Use `--verdict reject` for a failed criterion. For an unobservable criterion, submit `--verdict incomplete` with the reason. Include every other user-visible defect in the observations even when all criteria pass. Follow Brigade's verdict rules for the submission and report the round verdict separately
- Use temporary submission files in the epic workspace outside `docs/`. Check optional artifacts for secrets. After Brigade copies them, remove your submission files. Keep the durable evidence outside the repository. Report the submission, observations, copied artifact paths and any blocker to the Head Chef. Leave PM questions, retries and integration to the Head Chef

## 1. Preflight

Run this preflight before setup or capture. At the first failure, clean up under step 6, reply `VERDICT: BLOCKED` with the command and its output, and stop. Apply step 6 to every exit, including launch failures and interruptions.

- Before setup or claiming a desktop, confirm the target, access mode, drivers (including the browser for web), reservation procedure and run folder. If the brief and project rules leave a choice unresolved, report the missing input as blocked. Do not guess
- Check the agent host with `hostname`. Verify the QA target separately using the brief's identity check, including the guest identity when the target is a guest. Check each driver where it runs, `ffmpeg` and `ffprobe` where video is recorded and verified, and `uv` on the host that builds the gallery (`uv --version`). `drivers.md`, the file beside this one, gives the command that shows each one is available. Complete these checks before setup or capture
- Before any claim or log entry, create the durable run folder outside repositories, caches and temporary folders. Use an exclusive create such as `mkdir "$RUN"` with an existing parent. If it already exists or creation fails, stop without writing into it or claiming the desktop. Create `shots/`, `flows/` and `terminal/` inside the new folder
- For interactive work, claim the named desktop using the host procedure and attempt ID. Check for other users as the procedure requires. Without a lock service, confirm exclusive use with the agent that assigned the round. If busy or uncertain, wait outside the desktop or report the blocker. Never displace another owner
- Keep each action, PID, driver and capture bound to the verified target
- A scenario with a visible part needs a screen you can capture: capture the assigned surface, confirm its identity and image size, then delete the test capture. For a headless browser use its own screenshot

## 2. Launch

Check authorization before each effect, including preparation and cleanup. If permission is missing, block the affected work. Follow the project's launch procedure in the brief. For a checkout, obtain the assigned revision and prove it with `git -C <checkout> rev-parse HEAD` before building. For an exported build, transfer it to the QA target and use the project command there to verify the build ID against the assigned commit. Print the identity check and its output. If the required identity is missing or differs from the brief, reply `VERDICT: BLOCKED` and stop. Start the app, then verify it is reachable from inside the target before running scenarios. The app is ready when it is usable, not when a process answers. Record the PID of each process you start.

## 3. Scenarios

Use the shared preparation, then each procedure's starting state. Run the brief in dependency order before reading any diff or pull request discussion. If any `after` predecessor did not pass, mark the dependent scenario `blocked` and continue independent scenarios. Never repeat an uncertain effect without checking its state and authorization.

Use the brief's surface and project driver for each action. Use `drivers.md` for the corresponding driver and capture commands when applicable. Name each evidence file with the scenario ID of the brief, where the examples below write `S<n>`.

- Take the path a user takes. Do not call an internal function, a test-only endpoint or the database to produce a result
- Prefer a stable handle, such as an accessibility name or a prompt string, to screen coordinates
- Do one action, then read the result before the next action
- Capture the action and the resulting state, not only the last screen
- When the user would rely on a side effect, such as a file written, check it in a second view
- When a login or a permission prompt appears, do not answer it. The scenario is `blocked`
- Keep what is not part of a scenario out of the evidence: capture the window of the app, or crop to it

Collect evidence for each surface a scenario uses. Add a surface suffix when filenames would collide. Keep the files in the run folder.

| Surface | Evidence |
|---|---|
| `gui` | `shots/S<n>-<step>.png` before and after each change of screen, and `flows/S<n>.mp4` of the whole scenario. When the change in progress touches the appearance, take a dark and a light capture |
| `terminal` | `terminal/S<n>.txt` and `terminal/S<n>.ansi`: the command, its output and its exit code. When you can, add `flows/S<n>.mp4` of a visible terminal window for the demo |
| `web` | `shots/S<n>-<step>.png` and `flows/S<n>.webm` or `.mp4` |

Give each scenario one result: `pass` when you saw every expected observation, `fail` when any observation contradicted the expectation, `blocked` when the environment or a scenario it depends on stopped you, `not run` otherwise.

## 4. Edge cases

Within the authorized scope and with disposable data, try nearby edge cases such as an empty input, a very long one, an action cancelled midway, the same action twice. Try at most as many edge cases as the brief has scenarios. A failure is a finding with its own evidence.

## 5. Read back the evidence

Transfer guest files to the durable host run folder, preserving relative paths. Open each file you will cite there and print its facts: the pixel size of an image, the duration and codec of a video, the byte size of a transcript. A file that does not open is not evidence: capture it again. When you cannot, and the table of step 3 requires that file, the scenario is `not run`.

Write `qa.json` in the run folder. Include every scenario with its actual ID. For example, a failed scenario might produce this record.

```json
{
  "run": "<run id>", "commit": "<sha>", "machine": "<agent host>",
  "target": "<verified QA target>", "drivers": "<actual tools and browser>",
  "model": "<model>", "effort": "<effort>",
  "scenarios": [{"id": "S1", "surface": "gui", "expected": "…", "observed": "…", "result": "fail", "evidence": ["shots/S1-01.png", "shots/S1-02.png", "flows/S1.mp4"]}],
  "findings": [{"id": "F1", "severity": "should", "scenario": "S1", "claim": "…", "steps": "…", "expected": "…", "observed": "…", "evidence": ["shots/S1-02.png"]}],
  "verdict": "REJECTED", "untested": []
}
```

Then write the gallery, `index.html` in the run folder, with the `scripts/gallery.py` of this skill: `uv run <skill folder>/scripts/gallery.py "$RUN"`. It checks that each evidence path in `qa.json` exists in the run folder. Fix each error it names, and run it again until it answers `{"ok":true,...}`.

## 6. Clean up

Run authorized procedure cleanup before removing its data or stopping the app. In each environment stop only your own processes, by PID after confirming identity. Close the driver sessions you opened. Keep the run folder. Remove disposable data after confirming evidence transfer. Finish project cleanup while still holding the desktop. Release only your own desktop reservation after shutdown and report the target and release. If shutdown is uncertain, keep the reservation and tell the agent that assigned the round. Follow the calling workflow's handoff rules.

## 7. Report

For the round report, take the first line that fits. Include the tested commit and every assigned ID.

1. `REJECTED` when a scenario is `fail`, or an open finding is a `blocker` or a `should`
2. `BLOCKED` when the preflight or the launch failed, or a scenario is `blocked` or `not run`
3. `ACCEPTED` otherwise: every scenario is `pass`

In a later round, the brief carries a ledger. Keep the ID of each finding it lists, and mark each one `resolved` or `still open: <reason>`.

Severity: `blocker` means a user cannot reach the goal of a scenario. `should` means a real failure that a user will hit near a scenario. `nit` is the rest.

Reply in this format:

```
VERDICT: ACCEPTED | REJECTED | BLOCKED
Commit: <sha>
<id> pass | fail | blocked | not run. Observed: <what you saw>. Evidence: <paths>
F1 [blocker|should|nit] <id> <claim>. Steps: <reproduction>. Expected: <…>. Observed: <…>. Evidence: <paths>
Demo: <the evidence files that show what a user can do now, in viewing order, one line each>
Untested: <what you could not test, and why, or nothing>
Target: <verified environment, drivers, reservation status>
Independence: fresh session on <machine>, no implementation context
```

When a piece of evidence is not the real thing (such as an emulated screen size or invented data), say what produced it.
