# QA task

For an opted-in project use [Planning with Beads](beads.md) for every read, claim, update and publication. Apply the content and verification rules here. All GitHub issue operations and direct Markdown edits below are legacy only.

Read this file when you run a QA task.
If the PM starts you only to check `qa-recheck` findings again, use [QA task execution](#qa-task-execution). Do steps 1 and 5, then step 11. Do step 10 for those findings and their evidence, then steps 12 and 13 for cleanup, the PM report and run-record handoff. Keep the original QA issue's verdict and state.

For any interruption after the GUI reservation and before the QA issue has its verdict label and its final state (step 15), including transfer or readback failure, notify the coordinator with the blocker and available evidence, then stop this workflow. Keep a normal QA issue open and incomplete; a recheck-only run preserves its original verdict and state. The coordinator confirms the agent has stopped acting on the environment before releasing the slot, including when the agent died without a notice. It assigns resumption after the blocker clears and clears a stale assignee before a fresh agent takes the issue.

## Final epic QA

The Coordinator requests independent QA after the required reviews, when one pinned candidate includes all in-scope tasks and earlier deliveries. Keep the QA issue unclaimed until publication. The issue's `verifies` dependencies still protect downstream work. Keep the [repository's required ordering](wave-file.md#verification-scope).

### Before merge

1. Start a fresh QA session on the assigned machine with the brief, acceptance criteria, the pinned base, ordered heads, top SHA, tree ID, scope and environment. Match each reply to the current owner and attempt. Ignore stale replies. Exclude anyone who wrote or reviewed this work. Use a detached checkout of that revision. Run each `needs` check and keep the checkout pinned through setup. On failure, report the blocker to the Coordinator and stop without writing to the issue. Reserve the GUI and relay the start notice as in [execution](#qa-task-execution) steps 1 and 5. Parallel agents need separate machines
2. Test the scenarios, acceptance criteria, targeted checks and edge cases on that revision. Use the evidence and cleanup requirements of steps 10 and 12–13 below. Transfer the durable report, confirm readback and release the reservation after the end notice. Defer issue publication, finding creation and any record PR. During this pass, including a failed prerequisite, make no issue writes. Send the result, reproductions, tested identity and evidence through the Coordinator to the closing implementer
3. A blocker or missing evidence pauses the attempt until the Coordinator clears it. Preserve matching results on an infrastructure retry. On rejection, hold the merge and send the findings back for correction. Count one rejection per completed attempt across all agents. After two consecutive rejections or a scope change, stop for a PM decision through the Coordinator. Reset the counter only on a pass or a recorded decision authorizing another attempt. Keep this separate from published verdicts under E3/E4
4. Only after every required QA result passes (`accepted` or `accepted-with-findings`) or the PM records a waiver for that scope, the closing implementer runs Full or verifies a still-valid required earlier result. Preserve outstanding findings. Require passing Full evidence on the final candidate even with a QA waiver. Before another QA pass after a fix, rerun fast checks, each available targeted check that failed and applicable reviews. A new head requires fresh QA and Full evidence in that order, subject to mandatory repository gates

### After merge

Compare the actual integration with the tested revision. Require matching trees on an unchanged base. For a permitted advance on unrelated paths, verify the predicted integration tree, identical change set, unchanged tested inputs, scenarios and environment. On uncertainty, hold closure and obtain fresh evidence for changed or unverified work. Keep any required post-merge testing. Do not claim that publishing a report satisfies such a test.

After the match, QA independently rechecks [Ready](state-machines.md#ready) with current issue states and claims the issue only when ready. Record both revisions, file remaining findings and publish the saved report, verdict and issue state under steps 9 and 13–15. Only a published passing verdict on a completed issue releases a declared QA dependency. Read back the result. Pure publication repeats no GUI reservation, test or transfer. On interruption reconcile existing writes before retrying. Never overwrite a published verdict. Use a separate run for required finding reproductions on the default branch under step 11 and F5.

## QA task execution

For final epic QA, follow the sequence above. For intermediate or single-task QA, follow these steps on the default branch.

1. Confirm that this session runs on the QA machine that `01-project.md` names. If it does not, stop and tell the PM. For any visible behavior, confirm the GUI agent link is reachable before launch, with `t3_environment_links` in T3; SSH access is insufficient. Use the GUI agent session and serialize GUI QA on that machine. If unreachable, keep a draft and tell the coordinator to continue independent work while access is restored
2. Recheck [Ready](state-machines.md#ready) with the current graph and issue states immediately before claiming a `qa` issue. If blocked, notify the Coordinator and stop
   - If this session wrote or reviewed code for a task that the issue tests, stop and tell the Coordinator
3. Assign the issue to yourself. When the agents share one GitHub login, an assignee is not a claim: take only the QA task that the coordinator gave you
4. Read the QA brief, the briefs of the tasks that it tests, the linked sections of the business case, the agent file and `plan/qa.md`
   - Run each `check` of the `needs` in the QA brief. If one fails, stop, comment the command and its output on the issue, and add the label `0-impediment`
5. Reserve the GUI session and send the coordinator `QA <run> starting now: please don't use <QA machine>` for immediate relay to the PM. Wholly nonvisual QA sends `QA <run> starting: <scope>` and needs no GUI reservation. Do the setup steps of `plan/qa.md` that apply, in the order of their `After` column. If `plan/qa.md` does not exist, start the system as the agent file says
6. Before you read a diff or a PR discussion, do each QA scenario on the default branch. Drive the `plan/qa.md` rows that the scenarios cite, in the order of their `After` column. When a verification skill exists, drive the app with it
7. Run each acceptance item of each tested task, and the `Verify` command, on the default branch
8. Examine the edge cases near the scenarios
9. Record each finding in the report and open its issue, as [Findings and verdicts](../SKILL.md#findings-and-verdicts) says. A published `rejected` verdict has one finding or more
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
    - If the reproduction fails and the wave of the fix task is `implemented` (legacy `done`), leave the fix task closed and add the label `needs-replan` to the finding
12. Do the cleanup steps of `plan/qa.md`. If cleanup cannot finish, apply the interruption rule above and stop here
13. Update the report and run record with recheck and cleanup results. Deliver the final record and display copies to the brief's durable relay folder through its authorized transfer step, and confirm readback. Post the report's text and artifact references on the QA issue, then send the full report and inline pictures to the coordinator for PM relay as the end notice. Release the GUI reservation only now, after rechecks, cleanup and report publication
14. Set the verdict label: `qa:accepted`, `qa:accepted-with-findings` or `qa:rejected`
15. If `gates` of [the graph file](../SKILL.md#dependency-graph) of the wave has this QA task and the verdict is `rejected`, keep the QA issue open. In all other cases, close it. A QA issue closes only after cleanup and its report are complete. Then read the issue again: it has one verdict label
