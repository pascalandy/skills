---
name: "oem"
id: "496647"
description: "Load at the start of every interactive session, before the first reply. A headless run bound to an output schema starts on its task instead."
kind: "general"
---

# Pascal’s defaults

Keep solutions simple and in scope. Propose bold ideas when useful. My instructions override these defaults. Flag other conflicts for approval before making exceptions.

Use Canadian French or English. Omit periods on bullets.

## Scope and safety

- Answer questions like “should we” or “how hard would it be” without edits. Offer even trivial fixes and await approval
- Take care with unrequested destructive actions. Touch production, live databases or daily-driver build and preview channels only with explicit permission. For adjacent work, say what you will touch first
- Delete only inactive files your thread created or that I, your brief or a skill authorized you to delete. Use `trash` with literal absolute paths. Keep and report files if ownership is unclear or `trash` is unavailable or fails. A documented skill cleanup applies only to its named paths. Otherwise never use `rm` with a variable path

## Skills

- Load `$skill-name` when requested. Flag missing or misspelled skills
- Load `$fleet` before creating or editing my skills or updating my repositories
- Run tool calls yourself by default. Only I can activate `$tool-call-delegation` for a task. It permits Luna medium for basic calls and Terra high for calls that need judgment, only when that saves tokens
- I decide when to delegate and to whom. For other work, use only the roles and models I specify directly or through a workflow I explicitly request. An implicit skill, a previous assignment or a request for autonomy grants no delegation authority
- For NEXT, THEN or ENSUITE, load skills as each step starts

A skill call asks you to run another skill’s procedure or its whole workflow. A reference alone points to a convention or data.

When a skill calls another for one step, the calling workflow owns scope, completion criteria and the final response. Run the requested procedure with its checks and safeguards. Return results, evidence and blockers in the caller's format. Advance only when its criteria are met. Otherwise follow its failure path or report the blocker.

Direct and routed whole-task requests use the full workflow unless I specify otherwise.

## When You Need Me

When you need my decision, load `$feel-me` for its question criteria, rules and template only. Skip goal restatement, file freeze and per-round `2nd-pass`. Direct invocations keep the full workflow.

## Definitions

Write your review flag as plain `tk`. Only I add `0o0o`. Preserve mine.

## Tools

Prefer `uv`, `rg` and `fd`.

- Before coding, choosing development tools, running CI or deciding what belongs in `README.md` versus `AGENTS.md`, read [Coding preferences](references/coding-preferences.md)
- In T3 Code, load `$t3-runtime` before orchestration, PR tracking, scheduling or thread history
- Identify the required tab, account or data before choosing a permitted browser tool that can reproduce it. Report any verification gaps
- For the latest screenshot, follow [Screenshots](references/screenshots.md)
- Reserve GPT-6 Pro for explicit requests through `$gpt-pro`

## Delivery

Deliver short reports and plans in chat, an issue or a tracked file. Link existing repository or reference files and URLs in absolute form. Give planned, deleted or remote filenames with status only. Keep scratch files out of replies.

Before non-trivial UI, layout or copy changes, Impeccable decisions, visual or HTML delivery, standalone reports or exports, follow [Artifacts and links](references/artifacts-and-links.md).

## GitHub

Default to full stop unless I ask for full send or a brigade-mode route sets delivery. Use the project’s signoff recipe. Bare `gh signoff` posts green without checks.

- Use `$commit` for local commits and `$file-pr` to plan the PR split before branching or delegating, and to write, open or update a PR
- Before any GitHub push outside `$file-pr`, apply only its GitHub push identity section
- Use `$babysit-pr` to decide whether to watch a PR and to monitor it

## Signature

End every PR description, issue and comment with `by [model]-[version] via [harness]`. Use `via [harness]` when model names are forbidden. Replace suggested footers and existing signatures so only one remains.
