---
name: "maintain-verification-skill"
id: "513579"
description: "Use when the user invokes `maintain-verification-skill` or asks to audit a project's existing verification skill."
kind: "dev"
---

# Maintain a verification skill

Read [the agent runtime contract](../poteto-mode/references/agent-runtime.md) before using runtime tools, loading related skills, or delegating. Use only capabilities and model IDs verified in this session.

Check that the project's `verify-<app>` skill can still launch, drive and observe the real app. Use `docs/qa/` for what to test. Keep the audit read-only when requested.

## Scope

Find the project skill by its launch and driver instructions. Check the project's skill source and directories the runtime discovers. If several match, ask which one. If none match, stop and point to `create-verification-skill`.

Limit edits to the skill's instructions, tools and fixtures. Preserve product code and tests. Report missing or stale procedures for the project owner to address with `diataxis-docs`. Do not store procedures or run results in the skill.

Before editing, resolve and load `writing-for-agents` through the runtime contract. If the authority cannot be resolved, report the missing dependency and leave the edit gate unmet.

## Compare the driver with the project

1. Read project instructions, the verification skill and its helpers. When present, read `docs/qa/INDEX.md` and the linked procedures. Check the skill's links to the index and relevant goals. If a legacy feature map exists, use it to identify controls and gaps. Propose conversion without extending the map
2. For independent source checks, use parallel read-only Researchers when authorized. Only the maintainer drives the app or edits files. Compare every documented entry point with current source and recent changes. Check commands, selectors, build identity, isolation, readiness, capture and cleanup. Cite concrete paths for missing or changed controls
3. Match each entry point to a test that exercises it. For gaps, derive an authorized one-off case from the requested goal. Keep a list of uncovered paths. Group compatible cases by starting state and preserve dependencies and permissions

## Exercise the driver

Use the verified launch instructions. Drive a shared server or UI serially. Start each short-lived CLI in an isolated session. Exercise every entry point at least once, even when the source looks unchanged. Respect any narrower scope the requester sets.

- Run Doctor before the first drive, on every fresh session and after each unexpected result. If the process is healthy but the UI is stuck, reset to a known state or relaunch
- If a stale Doctor check fails, correct it within scope and retry once. Restart only what the fix invalidates. If the check still fails, report the blocker
- Capture the action and resulting state. Verify side effects independently. For an unreachable path, record the attempted route and the missing prerequisite. Leave it unverified
- Clean up each attempt, including failed runs. On shared instances, remove only the state you created. After the last drive, stop your own instances. Confirm that the evidence still opens in the external run folder

## Correct and report

For a read-only audit, report proposed corrections and stop without edits. Otherwise fix stale driver commands or missing controls within scope. Make helper scripts executable and document their invocation. Repeat the affected live checks and cleanup after each correction. Report product failures with reproductions and preserve the original expectations.

Keep run notes outside the repository. Report the revision, entry points and test IDs exercised, evidence paths, uncovered paths and blockers.

- **Clean** — All requested paths ran and the driver needs no changes. Open no PR
- **Changed** — Review each changed file. Deliver the proven driver corrections together in one PR when authorized
- **Blocked** — Verification or safe delivery could not finish. Name the missing prerequisite or unverified correction. Open no PR
