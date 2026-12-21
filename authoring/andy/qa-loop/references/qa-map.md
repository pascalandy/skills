# QA map

Read this file when a project has no QA map yet, when a change adds scenarios, when QA accepts a change, or when a wave ends.

The QA map is one file that tells any agent how to test the project end to end: the environments, the setup, and two graphs of scenarios. Put it where the project already keeps its QA playbook, such as `plan/qa.md` of a wave plan, else in `docs/qa.md`.

## Template

````markdown
# <Project>: QA map

Verification skill: `verify-<app>` (or none)

## Environments

| Name | Machine | Target | Evidence root | Tools |
|---|---|---|---|---|
| qa | <QA machine> | <environment and identity check> | `<absolute host path>` | <drivers and tools> |

## Setup

| Step | After | Command or tool | Expected result |
|---|---|---|---|
| prepare | — | `<build command>` | exit 0 |
| start | prepare | `<start command>` | <how to tell the app is usable> |
| cleanup | every scenario | `<stop command>` | no process of this run is left |

## Regression

What already works. It runs at the end of a wave, or on request.

| Scenario | After | Surface | User does | User sees | Accepted at |
|---|---|---|---|---|---|
| signup | start | web | Opens the sign-up page, enters an email and a password, submits | The dashboard, with the email in the header | `<sha>` |

## Current

What the change in progress adds or modifies. `qa-loop` tests it.

| Scenario | After | Surface | User does | User sees |
|---|---|---|---|---|
| export | signup | gui | Opens a note, chooses File > Export as PDF, saves | A PDF with the note's title on the desktop |
````

## Rules

- Name a target per environment when the host offers several. Include the desktop reservation procedure, driver checks and evidence transfer in setup. For maps without a target, resolve it with the host procedure before launch
- The `After` column makes the rows a dependency graph. A row runs after each row it names. When a row fails, the scenarios that depend on it are `blocked`, not `fail`
- A row of either graph is one scenario: what a user does, and a result the user can see. `Surface` is `gui`, `terminal` or `web`. A row of `Setup` is a step, not a scenario
- A scenario ID is a short stable name. It stays the same when the scenario moves from one graph to the other
- When the `After` of a current scenario names a regression scenario, that scenario is a prerequisite. The brief puts its actions at the start of the current scenario's steps, and its surface beside the scenario's own, such as `[web, gui]`, so that the preflight checks both drivers. It gets no result of its own. When the prerequisite fails, the current scenario is `blocked`
- Keep one regression scenario per user goal, not one per screen. When a feature is removed, remove its scenario
- When the project has a verification skill, `User does` cites its feature file instead of repeating the recipe

## Promotion

When QA accepts a change, move its rows from `Current` to `Regression`. Fill `Accepted at` with the accepted commit. A row that replaces an older regression scenario takes its place.

- Outside a plan, the author does the promotion in the same pull request
- In a wave plan, the Coordinator promotes accepted scenarios at the wave review

## Regression at the end of a wave

A wave gets one regression QA item, blocked by every task of the wave. It is a regression round on the default branch, and it follows the steps of `qa-loop`. Its findings go to the plan's triage. It does not gate the wave review.

Outside a plan, the regression graph runs when the user asks.
