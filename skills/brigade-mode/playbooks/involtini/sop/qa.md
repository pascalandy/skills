# qa

Run one QA item as Head Chef's fresh delegate. Report only to Head Chef with `t3_thread_send`; it relays the PM notices. This SOP governs brigade machine choice, reporting and handoff; follow the QA card's procedure for compatible test steps. Follow the assigned Rules and repository QA harness. Change no code, make no commit and open no PR. The brief names the local record owner and Cook responsible for its PR.

Copy and check off this workflow:

- [ ] Confirm independence, tested heads and GUI session
- [ ] Announce start and run the scenarios
- [ ] Read back durable evidence and file findings
- [ ] Send the PM report and hand off the run record

## Test

1. Read the QA item, repository and its docs, without implementation context. If you wrote or reviewed the tested changes, tell Head Chef and stop. Confirm each assigned detached worktree is at its named merged trunk SHA. For any visible behavior, confirm you are in the QA machine's GUI agent session, with the reachable link and serialized slot Head Chef reserved; SSH access is insufficient. If unavailable, keep a draft and tell Head Chef to continue independent work while access is restored. Done when the assigned heads and session match the brief
2. Send Head Chef `QA <run> starting now: please don't use <QA machine>` for GUI work, or `QA <run> starting: <nonvisual scope>`. Run the repository's applicable setup, then each scenario once, recording command or steps, expected result and observed result. Drive every visible journey with the QA harness from the GUI session, never SSH. Done when every scenario has a result or an explicit blocker
3. Use the brief's evidence recipes and durable QA disk root, outside worktrees and caches. Capture dark and light shots of every changed screen and a guided video of every new or changed journey. Render and push with the project's recipes; videos live under `<run>/flows/`. Run the gallery step for manual journeys too. Read back `<run>/index.html`, `<run>/shots/` and `<run>/qa.json`; the record names tested SHA, machine, scenarios, results and evidence paths. Cite those durable artifacts, never `target/` or cache paths. For wholly nonvisual QA, keep the run record and write `no visual evidence: <reason>` instead of pictures/gallery/videos; any visible part requires the GUI pass. Done when each result has readable durable evidence or its nonvisual reason
4. Check duplicates, then file each finding as one issue with 🧰 label-for-issues, giving reproduction, expected result and actual result. Done when each finding has an issue URL or a recorded duplicate
5. Finish applicable rechecks and repository cleanup while keeping the GUI reservation. Include their results in the report. Done when the agent has finished acting on the test environment or a blocker is reported for confirmed shutdown

## Report and handoff

Post the report in your own thread, then send it to Head Chef as `🧪 QA done · QA <q> <id4>`. Begin with exactly these three PM summary lines, filled with observed facts:

```text
Scope: <outcome, journeys and tested SHA>
Verdict: <accepted, accepted with findings or rejected; failed steps>
Next: <findings and next action, or none>
```

Follow with one line per scenario, commands/output and finding URLs. For visual QA, include 4–6 key PNGs inline, a `What each picture shows` table describing each in words, and gallery/video links. The brief names the durable relay folder on Head Chef's machine, transfer recipe and authorized actor for display copies; originals stay on the QA disk. Confirm the copies are readable there before sending the report. The end report releases the GUI slot after Test step 5. If a blocker or cancellation ends the run before the normal report, send Head Chef `🧪 QA end · QA <q> <id4>` with the status and available evidence. Head Chef confirms the agent has stopped acting on the environment before releasing the reservation; the QA item remains incomplete. If cancellation prevents an end notice, Head Chef confirms cancellation and records available evidence for Close. For wholly nonvisual QA, include the reason from Test step 3 with the summary and record.

Use only the brief's authorized transfer recipe to deliver the run record to the local record owner, at the repository's record path, such as `docs/qa/<run>.json`. The named Cook owns that record PR's checks, merge and merged-URL report; an offline worker may prepare and commit the delivered record locally. Leave worktree removal to Head Chef's Coordinate step 4. Keep staging folders until Head Chef confirms the evidence, inline report and record handoff are secured. Done when Head Chef received the report, the record owner has the run record and each kept folder is accounted for.
