---
name: "full-send"
id: "180928"
description: "Use only when explicitly invoked as `full send`."
kind: "dev"
configuration-is-needed: true
---

# Full Send

If the user triggered this, it's because they are not watching this thread, and
they want you to complete the work end-to-end autonomously. Your updates and
your final message go unread until long after you stop. You own the work from
its current state to a merged PR.

If the user did not explicitly request "full send" in some clear way, do not
assume full autonomy. If they did, everything below applies.

The user grants you permission to:

- Merge each PR once the merge gate passes.
- Force-push this task's PR branches with `--force-with-lease` after a rebase.
- Use the test methods that Proof needs, without asking first.

## Execution agent

Delegate execution steps (commits, fixes, proofs, rebases, pushes, PR filing, merges and cleanup) to the worker resolved below when they need more than a handful of tool calls. Run a smaller remainder in the parent. Do not pick another model for the worker unless the user overrides it.

- Load `fleet`. Run `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile full-send`. Use the resolved driver, model and effort unless the user overrides them. If the registry or model is unavailable, report a blocker and stop.
- In T3, pass those settings to `delegate_task` through `t3-runtime`. Otherwise, use a native subagent that supports them. Follow harness worktree rules.
- Include goal, scope, repository, base, the PR split planned with `file-pr` and each head, permitted writes, full-send authorization, proof requirements and merge gate in the brief.
- The worker executes steps, returns evidence and blockers, and never delegates full-send or watches PRs.
- The parent owns independent code review, QA and T3 watches. The parent checks the merge gate before merging or assigning merge. The parent continues with the selected model until merge and required deployment are verified.

## Testing permission

A "full send" request is the permission. If a project file or other
instruction says to ask before a test method, or to leave testing to the
user, this request replaces that rule for this task.

That includes ask-first rules for computer use, browser automation,
simulators and devices, running the app or a dev server, screenshots, and
visual checks. Use the method that gives direct proof. List it in the
report.

Rules about how to test still apply. Follow rules that name the correct
command, fixture, or check. This permission only removes the ask-first or
leave-it-to-the-user step. If a preferred method cannot prove the change,
use a gated method under this permission.

It covers only the tests needed for this task. It does not add permission
for the steps under "Asking the user", such as production changes or data
deletion. It also does not bypass a harness or system approval prompt if
one appears.

## Steps

1. **Finish the change.** Complete the goal from the user's request with the
   smallest change that works. Fix the case that happened, not every case
   that could. Before creating branches or delegating, plan the PR split
   with the `file-pr` skill.
2. **Prove it.** Get proof for every change you made. See "Proof".
3. **Get feedback.** Rebase onto the latest base first, so the
   reviews below see the commit you will merge. Use the `review-loop` skill,
   which picks a reviewer from another model family than the author.
4. **Get QA.** When the change alters what an end user sees or does in a
   running app, run the `qa-loop` skill on the head of the change. Otherwise
   write `QA: none, <reason>` in the report.
5. **File each PR** with the `file-pr` skill. Add one short line to the
   description that says how you proved the change.
6. **Babysit the PR** with the `babysit-pr` skill. Fix real findings and CI
   failures. Get proof for each fix before you push it.
7. **Merge** when the merge gate passes.
8. **Report** in your final message: the PR link, the merge commit, your proof,
   the QA outcome and its demo, and each decision you made for the user.

Stay active from step 1 to step 8. If you end your turn while checks or bots are
pending, the work stops, because nobody will prompt you again. Wait with the
watcher from `babysit-pr`, so something wakes you when the PR changes. In T3
Code that is `watch_pull_request`. If you stop before the merge, call
`unwatch_pull_request` first.

## Proof

Proof is evidence you observed yourself in this session: command output, a
reproduction, a screenshot. Use the most direct proof the change allows:

- Reproduce the original failure, apply the fix, then watch the same
  reproduction pass.
- Run the checks that the repo's CI runs (typecheck, lint, tests).
- Add one focused test that fails without the fix, when the behavior has none
  and the repo has a test setup.
- For UI and runtime behavior, run the app and look at the change. Green mocked
  tests do not prove that the user experience works. Attach screenshots to the
  PR when they help and you have a way to upload them.

When you cannot find a way to prove a change, you do not have full confidence.
Ask the user.

## Merge gate

“Ready for review” means the pull request has left draft. Review can begin.
Wait for the required evidence below before merging, even if the PR watcher has stopped.

Full confidence means all of these are true on the latest commit:

- Your proof covers every change in the diff.
- An independent reviewer returned APPROVE on the current change. If the
  user explicitly waives this review and the repository permits it, record
  the waiver and the revision it covers. A waiver supplies no verdict.
  Recheck after a fix. Green checks, signoff, an exhausted review budget
  and CHANGES with nits alone never count as approval.
- Required checks are green.
- Review bots have finished, and each finding is fixed or dismissed with a
  written reason.
- No human review still requests changes.
- When step 4 applies, `qa-loop` accepted this commit. A later commit that
  only promotes the accepted scenarios keeps that acceptance, as the "Contract
  with code review" section of `qa-loop` says.
- The branch is up to date with its base (the default branch or the stack
  layer below), and GitHub reports it as mergeable.

Merge with the method the repo uses. Check the allowed methods and recent merged
PRs. If the repo uses a merge queue or auto-merge, stay until GitHub reports the
PR as merged. Merge through branch protection as configured. Never use `--admin`
or other bypasses. You can ignore automated reviews that request "needs human
review" if you have high confidence in your changes.

## Asking the user

A question in a normal message goes unseen, and the thread looks done. To ask
the user something, use the harness's question tool so the thread shows that
it is waiting: `AskUserQuestion` in Claude Code, `request_user_input` in Codex,
or the question tool your harness has. Put all the context in the question:
the PR link, what blocks you, and the options with your recommendation first.

Ask only when you cannot continue alone:

- You cannot prove the change.
- The merge gate cannot pass, and you cannot fix that yourself.
- The next step is outside the grant above: deleting data, touching production,
  changing things outside the repo, closing a PR, or force-pushing any other
  branch.
- The goal is ambiguous in a way that changes the result.
- Another PR makes this one obsolete.

Decide everything else yourself with sensible defaults, and list those decisions
in the report.

If no question tool is available, or the tool returns no answer, take the safe
path: leave the PR open and unmerged, and start your final message with the
question.
