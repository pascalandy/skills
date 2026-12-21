# QA task

Read this file when you test an epic, or recheck a finding, for a rolling-wave plan. Get your card from the Coordinator: the output of `plan_graph.py show <QA ID>`. It gives the scenarios, the tasks that you verify with their acceptance items, and the QA machine.

On every exit after preflight starts, including an early stop, follow step 6 of `qa-loop/references/qa-agent.md` and the project cleanup steps. Report any reservation you cannot safely release.

1. Confirm that this session runs on the QA machine of the card, and that you did not write or review any task that you test. Otherwise stop and tell the Coordinator
   Confirm the brief matches the card’s `qa_target` when present. Follow the QA agent preflight for the selected environment before setup. Stop on a mismatch and keep the same target through cleanup. Report the verified target and drivers with the evidence
2. Test the revision that the Coordinator gives you: the combined candidate of the epic before merge, or the default branch. Record its SHA
3. Run the `needs` checks of the tasks and the setup steps of `plan/qa.md`. If one fails, report the command and its output to the Coordinator and stop
4. Run each scenario before you read a diff. Then run each acceptance item of each verified task. Then examine the edge cases near the scenarios
5. Capture the evidence with the `qa-loop` skill and the recipes of `plan/qa.md`: commands and output, screenshots and a guided video for each changed journey
6. Describe each finding: steps to reproduce, expected result, actual result and severity (`blocker`, `should` or `nit`). Give the first verdict that matches:
   - `rejected`: a scenario, an acceptance item or a check fails, or a `blocker` or `should` finding is open
   - If no rejection applies but a scenario, acceptance item or required check is untested or lacks evidence, report the gap to the Coordinator. Leave QA incomplete without a verdict. Include earlier tasks in `verifies` when checking coverage
   - `accepted-with-findings`: each scenario passes and only `nit` findings remain
   - `accepted`: in all other cases
7. Do the cleanup steps of `plan/qa.md`
8. Send the Coordinator a report: three lines for the PM (scope, verdict, next step), the scenario and acceptance results, the required checks, the findings, the evidence paths, the tested SHA and the line `Independence: fresh session on <QA machine>, no implementation context`

The QA session changes no code, makes no commit and opens no PR. The Coordinator logs the `verdict` and each `finding`.

**Recheck a finding.** Run its reproduction on the default branch. Report the result to the Coordinator, who logs `finding_closed` when it passes.
