---
name: "search-online"
id: "749963"
description: "Use for any web research or scout, including X or Twitter, or a request naming Tavily, Firecrawl, or Exa, even dictated as « ta vidéo », « Tavilly », « fire crawl » or « exact ». Not for local files or the codebase."
kind: "general"
configuration-is-needed: true
---

Choose the tool by how to reach the sources. Unless the user explicitly requests a scout or a workflow that assigns one, [run the levels yourself](#run-the-levels-yourself). Permission to delegate tool calls alone never authorizes a scout. For authorized scouts, choose the profile by the reasoning needed and respect the user's model limits.

## Steps

```
Web research progress:
- [ ] Step 1: Profile and starting level chosen
- [ ] Step 2: Route confirmed
- [ ] Step 3: Delegate briefed
- [ ] Step 4: Result checked
- [ ] Step 5: Escalate or finish
```

**Step 1: Profile and starting level chosen.** For X or Twitter, follow [X source](#x-source) instead. Respect explicit model and effort choices. For each other task, pick the profile first.

- `web-research` for direct lookups and fixed extraction, even across many documents. Example: collect the supported versions from 50 release notes
- `web-research-complex` immediately for ambiguous questions, conflicting sources or multi-step reasoning. Example: determine which migration rules apply when the guide and release notes disagree

Use the [named tool](#named-tool) when specified. Otherwise pick the tool by access needs, defaulting to level 1.

| Task | Start at |
|---|---|
| Quick fact, general web search, official docs lookup, or reading a known public page | Level 1 |
| Structured multi-URL extraction or site map | Level 2 |
| Extract a blocked or JS-rendered page, or crawl a site | Level 3 |
| Semantic discovery ("find things like X") or deep research | Level 4 |

For instance, a complex question about two public pages can start at level 1 with the complex profile.

**Step 2: Route confirmed.** When you cannot delegate, go to [Run the levels yourself](#run-the-levels-yourself). In T3 Code, load `$t3-runtime`. Resolve the candidates from [The ladder](#the-ladder). Check `orchestrator_capabilities` for an enabled child provider, model and effort, reusing earlier results. Search by model if the short list omits it. If an explicit choice is unavailable, report it and stop unless the user allowed a fallback. Otherwise try the next eligible candidate. No route counts as a failed attempt in Step 5.

**Step 3: Delegate briefed.** For several independent subtasks, launch one delegate per subtask. Delegate each to its level's agent from [The ladder](#the-ladder) with this brief, filled in:

```
Web task. Collect facts and sources yourself. For complex tasks, trace which facts support each interpretation and flag unresolved conflicts. Leave the final conclusion to the lead.
Tool: <level tool>. Do not use any other web tool.
Task: <one page or one topic>.
Return: each raw fact with its source URL; the exact tools or commands called, in order; any error, block, or empty result, word for word.
If a page fails, record its error word for word and continue with other relevant pages, using the same tool. Stop and report only when the tool itself is unavailable or no relevant page can be read. Do not switch tools.
```

Done when each delegate is running with one page or one topic.

**Step 4: Result checked.** When a delegate returns:

1. Check the returned provider, model, and options match the candidate
2. Read the child thread with `t3_thread_read` and `view: "activity"` (using your harness's T3 MCP fallback when `t3_thread_read` is omitted from direct tools; if unreachable, count the check as failed). Confirm the real tool calls used the level's tool and note the model and tool observed per scout; the summary alone is not proof
3. Check every fact carries a source URL

Done when each check passes or you name the one that failed. A failed check counts as a failed attempt in Step 5.

**Step 5: Escalate or finish.** Stop when verified facts answer the question. Respect [named tool](#named-tool) limits on failure.

- If verified sources reveal a reasoning problem during delegated research at levels 1 to 3, switch once from `web-research` to `web-research-complex` at the same level, subject to explicit choices. Pass the evidence and unresolved question. Keep the complex profile on later levels. If the evidence is sufficient and no further escalation applies, report any remaining ambiguity
- For blocked, empty, unverified or insufficient sources, repeat Steps 2 to 4 at the next level. At level 1, first try the next eligible candidate once if one remains. At level 4, report the exact error or missing evidence and stop

## The ladder

1. Native web tools: the built-in web tool for a Codex candidate, WebSearch and WebFetch for a Claude candidate
2. `$tavily`
3. `$firecrawl`
4. Pi with the `exa` extension (`exa_search`, `exa_fetch`, `exa_answer`)

Use `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile <profile>` and take candidates in order. For level 4, pass `web-research-complex --pi` to the same command because Exa requires Pi. Report resolver errors before launching. Without fleet, use a capable reasoning model for complex work or a fast model for collection, at its default effort, with a Pi route for Exa.

- **Codex candidate**: `delegate_task` with the Codex provider instance from Step 2, the candidate's model, and `target.options` `reasoningEffort` set to the candidate's effort and `serviceTier: "default"`
- **Claude candidate**: `delegate_task` with the Claude provider instance from Step 2, the candidate's model, and `target.options.effort` set to the candidate's effort
- **Pi delegation**: `delegate_task` with `target.providerInstanceId: "pi"`, the Pi ID, and `target.options.thinking` set to the candidate's effort
- **First candidate unavailable** (provider off, usage limit reached, or delegation fails): use the next candidate at the same level, with that level's tool
- **Level 4 has no fallback** (see Step 5)

## X source

For a search on X (Twitter), delegate one task per topic to Grok, which searches X natively. `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py resolve grok` gives the alias's ID and default effort; without the fleet skill, take the newest Grok that `orchestrator_capabilities` lists, at its default effort. Call `delegate_task` with the provider instance whose driver is `grok`, that ID, and `target.options.reasoningEffort` set to that effort. Send the Step 3 brief with `Tool: Grok native X search`, and check the result with Step 4. When Grok has no route or its attempt fails, report the exact error, or the shortfall when no error came back, and stop: the ladder does not apply. When you cannot delegate, search X yourself if your harness is Grok; otherwise report that and stop.

## Named tool

Tavily is level 2, Firecrawl level 3, Exa level 4. Start at the named tool's level directly. When it fails or falls short, report the exact error, or the shortfall when no error came back, name the next level when one exists, and stop. Climb only when the user says so. A candidate swap at the same level keeps the named tool and is not a climb.

## Run the levels yourself

Use this path by default, as a delegated agent, in a headless run or outside T3 Code. Choose the starting level in Step 1 and run its tool yourself. For X, follow the no-delegation case in [X source](#x-source). Check the tool used and each fact's source URL. An unavailable tool counts as a failed attempt. Apply Step 5, including the named-tool stop, skipping all candidate changes. Run any next level the same way.

## Known limits

- Codex's native web tool failed on npm hosts on 2026-11-19. For npm, prefer the profile's Claude candidate at level 1 if present. Otherwise start at level 2 unless the user named a tool
