---
name: "create-verification-skill"
id: "946236"
description: "Use only when explicitly invoked as `create-verification-skill`."
kind: "dev"
---

# Create a verification skill

Read [the agent runtime contract](../poteto-mode/references/agent-runtime.md) before using runtime tools, loading related skills, or delegating. Use only capabilities and model IDs verified in this session.

Create a project-local `verify-<app>` skill that another agent can use to launch, drive and observe the real app. The project's `docs/qa/` procedures say what to test. Keep reusable commands in the skill.

## 1. Inspect the project

Read the project instructions and `docs/qa/INDEX.md` when present. Check which surfaces the procedures use. Ask the user only for details you cannot observe.

- **Surface:** what does a user actually touch? A web UI, a CLI/TUI, a desktop app, an API, a mobile app, a library? A repo can have several; pick the primary one and note the rest.
- **Run:** how does the app start locally? Prefer the repo's own documented dev command (package scripts, Makefile, README quickstart). Note ports, env vars, seed data, auth.
- **Drive:** how can an agent interact with it programmatically? Existing harnesses first — Playwright/Cypress specs, expect scripts, PTY helpers, curl-able endpoints, a debug port. Only then pick a generic recipe: browser/CDP for web and Electron, a tmux/PTY harness for CLI/TUI, plain HTTP for services.
- **Observe:** what evidence can be captured? Screenshots, terminal transcripts, response bodies, logs, exit codes, DB state.
- **Isolate:** can two instances run side by side (ports, data dirs, profiles)? If not, say so in the generated skill: refusing to double-drive a shared instance beats corrupting the user's session.

If startup needs an unused asset such as an empty static directory, document how to create and remove it safely. If the app still cannot build or start, report the blocker and stop.

## 2. Generate the driver instructions

Resolve and load `writing-for-agents` through the runtime contract. If the authority cannot be resolved, report the missing dependency and stop before generation.

Use the project's established skill source or a directory the runtime discovers. For a portable source such as `.agents/skills/verify-<app>/`, verify discovery or document explicit loading. Write `<skill_dir>/SKILL.md` with YAML frontmatter. Set `name` to `verify-<app>` and describe the app, surfaces and trigger.

Point the reader to `docs/qa/INDEX.md` for shared preparation, targets, evidence roots and links to each goal. Refer to the relevant procedures by path. Without a procedure, take the goal, steps and expected observations from the brief. Keep test cases, expected product behavior and run records out of the skill. For new reusable tests, refer the requester to `diataxis-docs`.

Include these sections with commands you verified in this project. For examples of reusable controls, see the [Notes driver](references/driver-example/README.md), its [browser controls](references/driver-example/browser.md) and [terminal commands](references/driver-example/terminal.md).

- **Launch** — Give exact build and start commands for an empty data directory. Include migrations, fixture loading and a check that the app is usable. For a short-lived CLI or TUI, build once and start each drive in an isolated PTY or tmux session
- **Doctor** — Give a read-only check for the process, build identity, port ownership and authentication. Run it before driving the app and after an unexpected result
- **Drive** — Identify each surface and its driver. Supply commands with real selectors, prompt strings or route paths. Prefer stable handles over coordinates
- **Evidence** — Show how to capture user actions, results and side effects in the assigned external run folder. Use the real user path. Restrict mocks to external boundaries the product already isolates. For dry runs, verify which files, network calls and Git refs the command actually touches
- **Cleanup** — Stop only the processes the run started, after verifying their identity. Remove disposable state and confirm that proof artifacts survive teardown
- **Helpers** — Make each supplied script executable and show its invocation in the skill

## 3. Prove the generated skill

1. Choose one authorized test from a procedure or a one-off goal from the brief. Use disposable data. Respect the test's prerequisites and permission limits
2. Execute each instruction in the intended agent shell. Launch the app, run Doctor, drive the selected path and capture evidence. Run cleanup after each attempt, even on failure
3. Verify that the evidence still opens after cleanup. Fix driver errors and repeat the run. Report product failures without weakening the expected observations
4. Report the tested revision, surface, test ID, evidence path and limitations. If you used a substitute environment, list the setup steps the real target still needs. Mark an unexecuted skill as a draft

Use `maintain-verification-skill` to check the driver when the app changes.
