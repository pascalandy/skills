# QA task

Read this file when you are the QA agent and you do a QA task.
If the PM starts you only to check `qa-recheck` findings again, use [QA task execution](#qa-task-execution). Do steps 1 and 5, then step 11. Do step 10 for those findings and their evidence, then steps 12 and 13 for cleanup, the PM report and run-record handoff. Keep the original QA issue's verdict and state.

For any interruption after the GUI reservation and before the QA issue has its verdict label and its final state (step 15), including transfer or readback failure, notify the coordinator with the blocker and available evidence, then stop this workflow. Keep a normal QA issue open and incomplete; a recheck-only run preserves its original verdict and state. The coordinator confirms the agent has stopped acting on the environment before releasing the slot, including when the agent died without a notice. It assigns resumption after the blocker clears and clears a stale assignee before a fresh agent takes the issue.

## Final epic QA

The Coordinator requests this pass when the closing revision contains all in-scope tasks, including earlier merged work. The implementer runs the full check on the same revision. A PM waiver follows the existing waiver rules. Keep repository requirements for a deployed environment or separate checks.

1. Before merge, use a fresh QA session with the brief, pinned revision, tree ID and test environment. Check independence, all `needs`, access, and coverage of each task in `verifies`. Work on a detached checkout of that revision. Leave the QA issue unclaimed and its verdict unset until [Ready](state-machines.md#ready) holds
2. Use steps 1 and 4–8 of [QA task execution](#qa-task-execution) on this revision in place of the default branch. Verify every acceptance item and the cross-task scenarios. Capture the report and durable evidence as in step 10. Clean up, confirm evidence transfer and release the reservation as in steps 12–13. Defer issue writes. Report any blocker without a pass
3. Send the verdict, tested SHA, tree ID, evidence and any reproductions through the Coordinator to the implementer. On failure, hold the merge. The implementer fixes the work, refreshes the full check and requests independent QA on the new revision. Keep each attempt. Escalate a scope change or two consecutive rejections to the PM. Never overwrite a published verdict
4. Require a passing full check and a passing verdict on the same final revision before the closing merge. A recorded PM waiver can replace only the QA verdict. Keep all other gates. A change to the candidate invalidates both. Once the QA issue is ready, an independent QA agent performs steps 1–3, compares the landed tree with the tested tree and verifies that the scenarios, environment and evidence still match. For a match, publish the saved report and finish steps 9–15 without repeating tests, cleanup or transfers already completed. Include both SHAs. Keep required finding rechecks. If the result cannot be matched, hold closure and run steps 4–15 on the landed revision for the changed or unverified scope

## QA task execution

For final epic QA, follow the sequence above. For intermediate or single-task QA, follow these steps on the default branch.

1. Confirm that this session runs on the QA machine that `01-project.md` names. If it does not, stop and tell the PM. For any visible behavior, confirm the GUI agent link is reachable before launch, with `t3_environment_links` in T3; SSH access is insufficient. Use the GUI agent session and serialize GUI QA on that machine. If unreachable, keep a draft and tell the coordinator to continue independent work while access is restored
2. Take a ready issue with the label `qa`: each of its blockers is closed as completed, and it has no assignee and no stop label
   - If this session wrote or reviewed code for a task that the issue tests, stop and tell the Product Owner
3. Assign the issue to yourself. When the agents share one GitHub login, an assignee is not a claim: take only the QA task that the coordinator gave you
4. Read the QA brief, the briefs of the tasks that it tests, the linked sections of the business case, the agent file and `plan/qa.md`
   - Run each `check` of the `needs` in the QA brief. If one fails, stop, comment the command and its output on the issue, and add the label `0-impediment`
5. Reserve the GUI session and send the coordinator `QA <run> starting now: please don't use <QA machine>` for immediate relay to the PM. Wholly nonvisual QA sends `QA <run> starting: <scope>` and needs no GUI reservation. Do the setup steps of `plan/qa.md` that apply, in the order of their `After` column. If `plan/qa.md` does not exist, start the system as the agent file says
6. Before you read a diff or a PR discussion, do each QA scenario on the default branch. Drive the `plan/qa.md` rows that the scenarios cite, in the order of their `After` column. When a verification skill exists, drive the app with it
7. Run each acceptance item of each tested task, and the `Verify` command, on the default branch
8. Examine the edge cases near the scenarios
9. Open one issue for each finding, as [Findings and verdicts](../SKILL.md#findings-and-verdicts) says. A `rejected` verdict has one finding or more
10. Prepare the QA report and capture its evidence before cleanup. Keep the GUI reservation through the end notice. The report contains:
    - A summary of 3 lines for the PM: outcome and tested scope; verdict and failed steps; findings and next action
    - The scenarios that you ran
    - The evidence: commands/output and the durable run folder on the QA disk, outside worktrees and caches, with `index.html`, `shots/` and `qa.json` naming tested SHA, machine, scenarios, results and evidence paths. Run the gallery step for manual journeys too. Capture dark/light shots of every changed screen and a guided video of every new or changed journey; publish videos under `<run>/flows/` with the project's render/push recipes, then read back the artifacts
    - For the PM conversation, 4–6 inline key PNGs, a `What each picture shows` table describing each in words, and gallery/video links. Use the brief's durable relay folder and transfer recipe to deliver display copies to the coordinator; originals stay on the QA disk. The QA issue comment keeps the text, table and durable artifact references, rather than Markdown images pointing at local files. For wholly nonvisual QA, keep the summary and run record and write `no visual evidence: <reason>` instead of pictures/gallery/videos. Any visible part requires the GUI pass
    - The findings
    - The verdict
    - The line `Independence: fresh session on <QA machine>, no implementation context; verified PRs #57 #58`

    The QA session changes no code, makes no commit and opens no PR. The brief names an authorized transfer actor and the implementer responsible for the record PR's checks and merge under the project's delivery instructions. Stage the final record in the durable relay folder at step 13; that implementer or its local worker commits it for the small PR. Retain both implementation and QA worktrees until all QA testing them has reported and durable evidence and the committed record are secured; then the coordinator removes clean, merged worktrees with `git worktree remove`, without `--force`
11. For each open `qa-finding` issue whose fix task is closed, or that has the label `qa-recheck`, run its reproduction on the default branch and comment the evidence
    - Remove the label `qa-recheck`
    - If the reproduction passes, close the finding
    - If the reproduction fails and the finding has a fix task in the active wave, open the fix task again
    - If the reproduction fails and the wave of the fix task is `done`, leave the fix task closed and add the label `needs-replan` to the finding
12. Do the cleanup steps of `plan/qa.md`. If cleanup cannot finish, apply the interruption rule above and stop here
13. Update the report and run record with recheck and cleanup results. Deliver the final record and display copies to the brief's durable relay folder through its authorized transfer step, and confirm readback. Post the report's text and artifact references on the QA issue, then send the full report and inline pictures to the coordinator for PM relay as the end notice. Release the GUI reservation only now, after rechecks, cleanup and report publication
14. Set the verdict label: `qa:accepted`, `qa:accepted-with-findings` or `qa:rejected`
15. If `gates` of [the graph file](../SKILL.md#dependency-graph) of the wave has this QA task and the verdict is `rejected`, keep the QA issue open. In all other cases, close it. A QA issue closes only after cleanup and its report are complete. Then read the issue again: it has one verdict label
