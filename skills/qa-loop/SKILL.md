---
name: "qa-loop"
id: "442172"
description: "Use when the user says 'qa loop', asks for QA or a functional review of a running app, or when another skill hands over a change or a wave for QA."
kind: "dev"
---

# qa-loop

Test an application the way its end user uses it, in rounds. The subject is a running build at one commit. `review-loop` reads the diff, but this skill uses the app.

An agent always does QA. The [glossary](docs/glossary/01-taxonomy.md) defines each term used here, such as check, QA, UAT, demo, scenario and finding. When two of these terms seem to mean the same thing, read the glossary.

## Choose your role

- **Standalone QA** — For a change or a requested regression, follow the author loop below. An agreed fix needs no Brigade commands, even in a Brigade project
- **Assigned standalone QA agent** — Follow [the QA agent procedure](references/qa-agent.md) for one round. Do not launch another agent
- **Brigade epic** — Follow `brigade skill run` first. After both reviews pass, the Head Chef launches an independent QA agent for the submitted revision, even for a one-task epic. The full check may run alongside QA. The QA agent follows [the wave instructions](references/qa-agent.md#brigade-epic) and stops after reporting to the Head Chef. Brigade controls retries and integration. Skip the standalone loop

## Standalone roles

- **Author**: the agent that runs this skill. It pins the subject, starts each QA agent, fixes the findings and reports to the PM. It never gives the verdict on its own work
- **QA agent**: a fresh agent session on the QA machine, with no implementation context. It drives the app, captures the evidence and gives the verdict. It changes no code. Exclude anyone who wrote or reviewed the work under test
- **PM**: the user. The PM watches the demo and does the UAT. No step of a round waits for the PM

## QA agent

- Model: use the first candidate's driver, model and effort from `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile qa-loop`. Without fleet, use a fast reasoning model at `high` effort. A model, driver or effort the user or calling playbook names wins
- Machine: the one the user names, else the project environment in the brief, else the `qa` role of the fleet skill. With none of these, the current machine, and only for scenarios with no visible part
- QA target: resolve the execution environment on that machine from the request, project setup and any local fleet procedure before delegating. A host with no separate environments has one native target. For a fleet machine, load its host procedure even when the request names it directly. Keep a scenario and its prerequisites together. If the required target or driver is unavailable, report the blocker. Never silently change the target, browser or driver
- T3: find the QA machine with `t3_environment_links` and a project on it with `t3_project_list`. Call `orchestrator_capabilities` with that `environmentId` and `search` set to the model name. Start each round with `delegate_task` (`role: "test"`, `mode: "async"`, a new `clientRequestId`), passing `target.environmentId`, `target.projectId`, `target.model` set to the chosen ID, an enabled provider matching the candidate's driver, and the effort in that driver's option (`effort` for `claudeAgent`, `thought_level` for `antigravity`, `reasoningEffort` for `codex`). Read the child thread and record the model it executed
- Outside T3, use only the launch instructions from `cc-loop` (Claude), `ag-loop` (Antigravity) or `codex-loop` (Codex). Start a fresh session on the QA machine with the QA brief and the chosen model and effort. Keep `review-loop` out of that session. A visible surface needs a session that can capture the screen. Plain SSH cannot do that
- No route to the model or to the machine: report the obstacle. Do not substitute a model, and do not run the scenarios yourself

## Budget

- 3 rounds. A round count the user names wins. Round 1 runs every selected scenario. A later round runs each scenario without a valid pass, those that the fix touches or adds, those with an open finding, and their prerequisites
- One QA agent per round, with no subagents. Separate loops may run on independent desktops. Only one agent operates or records a given desktop at a time. Headless work may share a target when processes, profiles, paths and ports are isolated. Honor stricter project reservations and isolate performance measurements
- Keep a ledger: finding id, severity, scenario, your answer, evidence path
- A timeout, an error, no reply, or the end of the budget is not acceptance. Before you replace a QA agent that failed, cancel it and confirm that it stopped

```
QA loop:
- [ ] 1. Subject
- [ ] 2. Start the QA agent
- [ ] 3. Answer the report
- [ ] 4. Next round
- [ ] 5. Stop and report
```

## 1. Subject

State the goal and what is out of scope in 1-2 sentences. Then pin three things.

**Commit.** Test the head of the change before merge. For a separate regression request, pin the requested revision or the current HEAD. Run the project's checks on that commit first. Send only a build that passes them.

**Scenarios.** [Choose scenarios](references/scenarios.md) from the project's `docs/qa/` procedures or write one-off scenarios in the brief. Read `docs/qa/INDEX.md` when available. Resolve the QA machine and target for each run. Keep results and evidence outside `docs/` and wave files.

**Launch.** Give commands to obtain the pinned commit, build it and start it with disposable data. Use a separate checkout or the project's build export. For an export, include the command to match the build ID to the assigned commit. Leave existing clones untouched. Take commands from `verify-<app>`, then the setup guide linked by the project or `AGENTS.md`. Include readiness checks, driver commands and teardown.

Done when the commit, the launch commands and every scenario are written in the brief.

## 2. Start the QA agent

Send this brief. The QA agent gets no history.

```
QA only. Do not edit code, commit, push, or start subagents. Use disposable data.
Load the qa-loop skill. Follow references/qa-agent.md, with references/drivers.md for the commands.
Goal: <goal> Out of scope: <scope>
Commit: <sha> Repo: <path or URL> Launch: <commands, or the verification skill>
Machine: <QA agent host> Target: <environment and identity check>
Access: <exclusive desktop or headless> Drivers: <per surface, including browser>
Reservation: <host procedure and unique attempt ID, or manual coordination>
Run folder: <absolute durable host path>/<run id> Transfer: <guest to host if needed>
Preparation and cleanup: <shared and per procedure, including pitfalls>
Authorized effects: <IDs and limits, including preparation and cleanup>
Scenarios: <procedure path or one-off goal>
<id> [<surfaces>] after <IDs or none> <steps> => <all expected observations>
```

The run id is `<date>-<short sha>-r<round>`. For concurrent runs append a filesystem-safe target label and a unique attempt suffix. For a single run, add a suffix such as `-2` when that folder exists already. The evidence root comes from the project environment in the brief, else it is `qa-runs/<project>` in the home folder of the QA machine. Write it as an absolute path. When the QA machine does not have this skill, paste [qa-agent.md](references/qa-agent.md) and [drivers.md](references/drivers.md) into the brief, and copy [gallery.py](scripts/gallery.py) to the QA machine and give its path in the brief.

Keep the subject unchanged while the round runs. Wait for the QA agent's reply. Do not poll, and do not start a second QA agent for this round. After interruption, confirm the agent and its processes stopped before releasing its reservation or retrying. Use a fresh attempt ID on retry.

Done when the QA agent replied, or its session ended without a reply.

## 3. Answer the report

The QA agent replies in the format that `qa-agent.md` gives: a verdict, one line per scenario, the findings, the demo files and what stayed untested.

1. Match the reported target and drivers to the brief. Treat a mismatch as untested. Check the report against its evidence before you trust it. Fetch the files it names from the QA machine to a local folder outside the repository, and open them. Verify that every assigned ID has a result on the assigned commit. A capture or a transcript that does not show what its line claims voids that line: the scenario becomes `not run`
2. Check the verdict against the rule in [qa-agent.md](references/qa-agent.md#7-report). A verdict that breaks the rule is not acceptance
3. Answer each finding:
   - The evidence shows the failure: agree. If fixes are in scope, make the smallest fix on a new commit. For a test-only request, record each confirmed failure and stop as rejected after reviewing all findings
   - The evidence is ambiguous: reproduce the steps on the QA machine, or decline with that reason
   - If the scenario conflicts with the intended behavior, document the mismatch in the ledger. Correct the brief or have the procedure owner correct the test before rerunning it. Preserve the expectation when the product is wrong
   - You disagree: say why, with evidence
   - The finding is a `nit` or out of scope: decline it in one line, and list it as a follow-up
4. Update the ledger and rerun the project's checks

Done when each finding has a fix, a reproduction, a reason for declining it or evidence for a dispute.

## 4. Next round

Unless step 3 stopped the loop, start another round while budget remains and one of these is true:

- A `blocker` or `should` finding is open
- The commit changed since the last round
- A scenario of the last round has no valid `pass`, such as a corrected scenario or a voided line
- The last round gave no valid reply

After a `BLOCKED` verdict, remove the obstacle first. When you cannot, stop as blocked.

Use a fresh QA agent. Send the brief again with the current commit, only the scenarios to rerun, and the ledger (`fixed:`, `disagree:` or `declined:`, with evidence).

Done when the new round has its reply, or no round is needed.

## 5. Stop and report

- **Accepted**: `ACCEPTED` on the current commit, and every selected ID has a verified pass that no later fix touched, across all required targets. Resolve any remaining concern first
- **Rejected**: the QA agent reproduced a failure and the request excludes fixes
- **Stuck**: a finding stays disputed after two replies, or the budget ends. For a dispute, show both sides in 2-3 lines each. List each finding that is still open. The PM decides
- **Blocked**: the QA machine, a driver or the launch failed, or a required input or permission is missing. Say what is needed

Record the verdict and tested commit in the QA report. Keep run results out of the procedures.

Report to the PM, starting with exactly these lines:

```
Demo ready: <what a user can do now, in plain words>
Outcome: <accepted | rejected | stuck | blocked> on <sha>, <n> rounds, QA agent <model> <effort if verified>
Scenarios: <S1 pass, S2 pass, ...>
Findings: <fixed and declined, each with its reason, or none>
Evidence: <the run folder and its index.html gallery, for each round, on the QA machine>
Untested: <what no round covered, or nothing>
```

Then show the demo in the conversation. Show up to 6 key captures inline and a `What each picture shows` table that describes each capture in words. When a scenario has a video, show the video. For a `terminal` scenario, quote the key lines of its transcript and name the file. Use the local copies of step 3. The demo asks the PM for no answer and blocks nothing.

When the loop ends rejected, stuck or blocked, write `No demo: <reason>` in place of the `Demo ready:` line. Then show the evidence of the failure instead.

Done when the PM has the report and the demo or failure evidence.

## Contract with code review

| | Code review (`review-loop`) | Functional review (`qa-loop`) |
|---|---|---|
| Subject | A diff from a base commit | A running build at a commit |
| The reviewer | Reads the code | Uses the app as a user |
| The reviewer never | Uses the app as its evidence | Reads the diff before it has run every scenario |
| A finding cites | `file:line` | A scenario, its steps and an evidence path |
| It is silent on | Whether a user can do the task | Structure, naming and tests |

The author’s proof comes from checks and a real run before both reviews. Reusing that proof supplies neither the code reviewer’s verdict on the diff nor the QA agent’s verdict on the running build.

For a standalone change, both reviews approve the same commit before merge. Only an explicit user waiver permitted by the repository can excuse code review for that revision. Record it separately from the QA verdict. A fix after either review restarts both on the new commit.
