# Local adaptations

These are the explicit differences from the imported Matt procedures. Keep upstream wording in the imported files. Change integration rules here instead of editing those bodies.

## Planning boundary

Matt-mode prepares implementation. Permitted work includes reading the codebase, researching constraints, discussing interfaces and testing strategy, and writing authorized specs, plans, domain documentation, and GitHub tickets. Code excerpts inside planning documents express decisions; they are not application changes.

Do not write or modify application code, runnable prototypes, implementation tests, or deployment configuration. Do not implement through subagents, merge, or deploy. Delegate only bounded research and inspection while retaining the same planning scope.

When an upstream procedure calls for execution, leave the affected decision unresolved and identify the missing evidence or prerequisite. Its execution instructions do not expand this mode's authority. Resolve upstream `prototype` calls as a handoff to `poteto-mode`, not as a local procedure to run.

## Scope and authorization

Carry the caller's requested result and authority through every procedure. A discussion-only request stays in conversation, including proposed terminology. An explicit `grill-with-docs` request authorizes its glossary and qualifying ADR work. Reading a repository alone does not authorize documentation. A spec, map, or ticket request authorizes that artifact within the requested scope.

Honor decisions and approvals already given. Ask only for unresolved choices. For `to-spec`, retain the upstream check of proposed test seams when they need a decision, without reopening agreed seams or restarting the interview. Mark unresolved decisions as blockers rather than declaring a draft ready for an agent. For `to-tickets`, an approved breakdown or explicit authorization to choose granularity satisfies the review step.

Publish planning artifacts to GitHub or another tracker when requested. Except for the `to-tickets` default below, a procedure name alone does not authorize external publication. An implementation request is a handoff to `poteto-mode`; it does not convert Matt-mode into an execution workflow.

## Project decisions and glossary

These rules override upstream file locations and templates, including those for separate contexts. Keep the upstream criteria for offering an ADR.

Read the project's instructions and existing decisions, including any in `docs/adr/`. Make small corrections in the existing record. Never create a second decision directory.

For new decisions, follow `diataxis-docs`. It owns the record format and index. Use one project directory even for decisions about a single domain. The first record might be `docs/north-star/decisions/D001-short-name.md`.

If decisions live elsewhere or local rules forbid that path, propose the text and path in chat. Ask for permission to reconcile the layout before writing. If `diataxis-docs` or its decision instructions are unavailable, report the gap and keep the draft in chat.

Treat `CONTEXT.md` as a reference to the project glossary. Use `domain-ontology` for `docs/glossary/`. If the project uses only `CONTEXT.md`, read and update it in place.

## Workspace and tracker

For `to-tickets`, honor an explicit destination; otherwise, default to GitHub using the repository selected by `gh`, then the sole GitHub remote. Ask only if the destination is ambiguous. An approved breakdown authorizes publication without another confirmation. If no GitHub destination exists, `gh` needs setup, or publication fails, save one full ticket per file using the shared export conventions of andy-mode's `idea` route, named `ticket-01-<slug>.md` within the dated effort folder. Return issue links or local paths, report publication failures, and ask the user to configure `gh` when needed. For local export, read `references/export-artifacts.md` from the active `andy-mode` skill directory, as the `idea` route does.

Read `references/workspace.md` before the first artifact write or when resuming a map. Interpret upstream `/setup-matt-pocock-skills` references as resolving those conventions. No setup command or installation is required to start. Prefer the supplied destination and existing configuration. The local fallback is a tracker adapter, not a different specification format.

Use the complete upstream spec and ticket templates, with these adaptations:

- Arrange every section of the spec in the layout below. Keep the headings "The problem (CMO)" and "The outcome (FMO)", and do not explain CMO or FMO in the body
- Write the visible part, above For the agent, for the end user who decides. The agent doing the work reads the details
- In the spec's Problem Statement, restate the user's goal and the problem in your own words
- Number the spec's user stories `US_101`, `US_102`, and onward, as `- US_101: As an <actor>, I want a <feature>, so that <benefit>`. List the use cases, including edge cases, under User Stories
- Answer N/A in a section that does not apply, unless the template says to omit it, and add a section when the work needs one
- For tickets, append the For the agent block without its Implementation Decisions and Testing Decisions

```md
## The problem (CMO)

### Problem Statement

REF: <#N in the issue's repository, owner/repo#N in another>

## The outcome (FMO)

### Solution

### User Stories

### Out of Scope

## How we'll know it works

<The observable results that prove the outcome, each with the command, scenario, or artifact that checks it>

## 👨🏻‍🍳 For the agent

<details>
<summary>👨🏻‍🍳 Details</summary>

### Implementation Decisions

### Testing Decisions

<The test seams and prior art. Do not repeat the results of How we'll know it works>

### Further Notes

Technical details, evidence, approaches considered, blast radius, non-functional requirements, and links to related issues or PRs.

</details>
```

Record agreed implementation and testing decisions using the supplied evidence. Inspect existing code and primary sources to resolve factual questions. Keep proposed technical choices visibly distinct from decisions the user has made.

## Runtime and dependencies

Resolve upstream named Skill calls through the Matt-mode route table or its shared skills. For an upstream call to the `research` Skill, such as a Wayfinder `research` ticket, send web research to `search-online`; the subagent does other research, such as reading the codebase or local resources, directly. When another workflow needs just domain modeling or codebase design, it reads this contract and that procedure directly. It retains its original task and authority.

Use the active harness's available research and delegation capabilities. Keep delegated work read-only except for the authorized findings document. Use actual context limits rather than upstream's fixed session-size estimates. If delegation is unavailable, investigate facts directly and report the limitation. Human decisions still require the human's answers.
