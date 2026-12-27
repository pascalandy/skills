---
name: "writing-for-agents"
id: "356478"
description: "Use when creating, editing, or reviewing a skill, AGENTS.md, CLAUDE.md, or another document agents read. Also use for skill evaluations."
kind: "general"
---

# Writing for agents

Write instructions that tell the agent when to act, what to do, and when to stop. Return the work and findings in the requested format.

## Choose the scope

Choose by effect, even for a one-line change.

- **Review only** — Leave files unchanged. Check the requested scope against the [best practices](references/checklist.md). For a full review, cover every applicable practice and the instructions the target depends on
- **Small edit** — If behavior stays the same, edit only the requested wording. Leave unrelated lines alone
- **Behavior change** — Before editing, ask which instruction owns the decision. Who acts, what starts and stops the work, and which exceptions take precedence? Check callers, references, and examples for conflicts. Cover each changed branch and one case that should stay the same
- **Terminology change** — Find the definition and search for both names. Check whether the same actor still makes the same decision under the same conditions. If the answer changes, follow the behavior checks too
- **New skill or redesign** — Define the trigger, inputs, result, and stopping condition. Use the [best practices](references/checklist.md) to check the whole design. Test the decisions that matter most

Write evaluation scenarios or run agent evaluations only on request. For comparisons, follow [Run evaluations](references/scripts-and-evals.md#run-evaluations) before editing. If the required baseline cannot run, leave the target unchanged, report the blocker, and stop.

## Write and verify

**Keep dependencies directional.** Global instructions route agents to specialized skills. Each specialized skill owns its procedure and should be usable independently. Keep cross-cutting preferences in the global instructions.

1. When editing or drafting, state what the agent should do. Pair necessary prohibitions with a safe alternative. Write each rule once. Keep common steps in the main file and link optional detail where needed
2. Read the affected instructions together. Check who acts, which rule takes precedence, and what happens on failure. For changed decisions, run relevant project tests. Walk through cases the tests miss. Distinguish walkthroughs from test runs
3. For a document such as a skill or `AGENTS.md`, load `writing-standard` if available to check the clarity of the text you changed or reviewed. If its advice conflicts with this skill, follow this skill
4. For each skill, validate its folder. For other documents, check the affected links and instructions directly
5. For new or edited files, fix in-scope errors and rerun affected checks until they pass or a blocker prevents further work

Report the outcome, checks performed, and any exceptions. For reviews, list findings by impact with a file, line, and concrete fix. Include the practice ID where useful. Show a full checklist or formal style audit only on request.

## Validate a skill

Check `uv --version` ([install uv](https://docs.astral.sh/uv/getting-started/installation/)). Run the validator from the writing-for-agents folder.

```bash
uv run scripts/validate_skill.py <absolute-path-to-target-skill>
```

A clean run prints `{"ok":true}`. Findings, including warnings, cause exit 1. Read the findings in the last line of stderr. Explain any warnings you keep. Report unrelated errors separately. The validator checks the main file, its direct Markdown links and [references reached through playbooks](references/writing-levers.md#bp_01-progressive-disclosure). It cannot verify agent behavior.

## Consult only as needed

- [Writing guidance](references/writing-levers.md) for unclear terms, repeated rules, or when to load a reference
- [Patterns](references/patterns.md) for examples, branching workflows, and stopping conditions
- [Skill format](references/skill-format.md) for names, triggers, supported agents, and layout
- [Scripts and evaluations](references/scripts-and-evals.md) before writing a script or running measured evaluations
