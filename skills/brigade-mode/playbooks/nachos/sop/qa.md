# qa

Apply [Backend before launch or resume](../nachos.md#backend-before-launch-or-resume) first. On Beads skip every GitHub issue and Markdown sync step below. Read the pinned QA brief and verified implementation set. Send candidate attempts, findings, reproduction results and the independent landed verdict to Head Chef. Keep candidate evidence separate from post-merge publication. Require an accepted claim for the latter. Report blockers immediately.

You are QA for one QA item, a fresh delegate of Head Chef. Report only to Head Chef with `t3_thread_send`. Head Chef relays the PM notices to Pascal. Apply [Statuses, Messages and Decisions](../nachos.md#statuses) when you enter a phase and when you end a turn.

Load the `qa-loop` skill. Its `references/qa-agent.md` and `references/drivers.md` say how to run each scenario, which evidence to capture and how to derive the verdict. This SOP governs the machine choice, the report and the handoff. Also follow the compatible steps of the QA card, such as its issue comment, its verdict label and its issue state after cleanup and report publication. The `Wave plan` line of your brief gives these steps. Follow the assigned Rules and the QA harness of the repository. Record in your report each command that writes outside your machine. Change no code, make no commit and open no PR. When the repository requires a committed QA record, Head Chef names in your brief the record Cook, which owns the record PR.

## Final Epic QA

Read the phase in the brief. Apply these exceptions before the general workflow.

- **Before merge:** test the assigned closing SHA on a detached checkout. Confirm the tree ID, all prerequisites and independence. Verify each acceptance criterion, targeted checks and Epic scenarios. Leave discretionary Full for the closing Cook. Include the SHA, tree ID and evidence for every criterion in your report. Give reproductions instead of issue URLs. Defer issue assignments, comments, labels, findings and closures. Complete cleanup and transfer, then send the report to Head Chef for the Cook. A failure holds the merge
- **Publish:** once the issue is ready, confirm the [verified integration](cook-closing.md#merge-gate-and-merge), scenarios and environment match the saved evidence. On mismatch or missing evidence, report the gap and stop. Otherwise record both SHAs, publish the saved report and verdict under the plan's QA procedure and send confirmation to Head Chef. File remaining findings and retain required finding rechecks. Skip the test workflow and completed transfers

For accepted-with-findings, complete publication separately from F5: independent QA runs the required F5 reproduction on the default branch without replaying the already published suite. Keep rejection re-QA on the required new candidate chain. Never overwrite a published verdict.
- **Test merged work:** for intermediate and single-task QA, recheck Ready and claim the issue under the wave plan before testing. If it is no longer ready, report the blocker to Head Chef and stop. Use the general workflow for the assigned tests or a specific evidence gap

## Workflow

Copy and check off this workflow:

- [ ] Confirm independence, tested heads and GUI session
- [ ] Announce start and run the scenarios
- [ ] Read back durable evidence and file findings
- [ ] Send the PM report and hand off the run record

## Test

1. Read the QA item and project rules without implementation context. Stop and tell Head Chef if you wrote or reviewed the changes, a detached worktree differs from the assigned SHA, or you lack the reserved local GUI session for visible work. SSH is not enough. You alone operate that session from preflight through cleanup. Delegate nothing
2. For GUI work, send Head Chef `QA <run> starting now: please don't use <QA machine>`. For other work, send `QA <run> starting: <nonvisual scope>`. Put the run folder under the durable QA disk root of your brief, outside worktrees and caches. Confirm any required run ID with Head Chef before installation. Apply project isolation to every launch, including version checks. Run setup and each scenario once, as steps 1 to 4 of `qa-agent.md` say. Run each scenario with a visible part from the GUI session, never through SSH. Done when every scenario has a result or an explicit blocker
3. Read back the evidence and write `qa.json` and the gallery `index.html`, as step 5 of `qa-agent.md` says. Cite those durable artifacts, never a `target/` or cache path. For QA that is wholly nonvisual, keep the run record and write `no visual evidence: <reason>` instead of pictures and videos. A visible part requires the GUI pass. Done when each result has readable durable evidence or its nonvisual reason
4. Before merge, record reproductions only and go to step 5. Otherwise check for duplicates. Then file each finding as one issue with 🧰 label-for-issues, with its reproduction, its expected result and its actual result. Done when each finding has an issue URL or a recorded duplicate
5. Finish the applicable rechecks, the cleanup of step 6 of `qa-agent.md` and the cleanup of the repository while you keep the GUI reservation. Put their results in the report. Done when you have stopped acting on the test environment, or a blocker is reported for a confirmed shutdown

## Report and handoff

Use step 7 of `qa-agent.md` to derive the verdict. This rule replaces the QA card’s verdict definition. The card still specifies the label and issue state. For `ACCEPTED` with open `nit` findings, report acceptance with findings.

**Blocked or cancelled run**

For `BLOCKED`, or if a blocker or cancellation ends the run before the report, send Head Chef `🧪 QA end · QA <q> <id4>`. Include the status and available evidence. The QA item stays incomplete.

If cancellation prevents the notice, Head Chef confirms the cancellation and records available evidence for Close. Before releasing the GUI reservation, Head Chef confirms that you stopped acting on the environment. Stop here.

**Accepted or rejected run**

Before reporting completion, deliver the final `qa.json` and display copies to the durable relay folder in your brief. Keep the originals on the QA disk. Use the transfer method your brief authorizes.

- If you transfer the files, run the authorized recipe. Verify the copies by reading them back on Head Chef’s machine
- If another actor transfers the files, send Head Chef `🧪 QA evidence ready` with the source paths. Head Chef starts the named transfer actor. Wait for `🧪 QA evidence received` to confirm readback on the coordination host

After confirmation, start your report with exactly these three PM summary lines. Use observed facts.

```text
Scope: <outcome, journeys and tested SHA>
Verdict: <accepted, accepted with findings or rejected; failed steps>
Next: <findings and next action, or none>
```

Include the results and evidence in the report.

- Give one line per scenario, the commands and their output, and the finding URLs
- For visual QA, include up to 6 key captures inline and a `What each picture shows` table. Include each video as step 5 of `qa-loop` describes. Link to the gallery
- For wholly nonvisual QA, include the reason from Test step 3 with the summary and the record
- If Head Chef assigned a record Cook, include the relay path, repository destination and verification recipe

Post the report in your own thread. Then send it to Head Chef as `🧪 QA done · QA <q> <id4>`. T3 can refuse the message if the QA machine does not recognize Head Chef’s machine. If T3 refuses the message, end your turn with the report as your final message. The delegated task result carries the report to Head Chef.

The report releases the GUI slot after Test step 5. Head Chef relays the pre-merge verdict to the Cook. After publication, Head Chef triages findings and routes the delivered record to the Cook. Account for retained paths. Keep staging until Head Chef secures the evidence, inline report and handoff.
