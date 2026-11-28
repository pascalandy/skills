---
name: "web-research"
description: "Use for any web research or web scout: « délègue une recherche », « délègue un scout », « fais une recherche », a search on X or Twitter such as « fais une recherche sur X », « dans X » or « sur Twitter », or a named web tool such as « avec Tavily », « avec Firecrawl », « avec Exa », including dictated spellings like « ta vidéo », « Tavilly », « fire crawl », « exact » or « exa ». Not for reading local files or the codebase."
kind: "general"
configuration-is-needed: true
---

Delegate each web task through a 4-level ladder, starting at the level the task needs and climbing only when a result falls short.

## Steps

```
Web research progress:
- [ ] Step 1: Starting level chosen
- [ ] Step 2: Route confirmed
- [ ] Step 3: Delegate briefed
- [ ] Step 4: Result checked
- [ ] Step 5: Climbed or done
```

**Step 1: Starting level chosen.** When the request names X or Twitter as the source, follow [X source](#x-source) instead of the ladder. When the request names a tool, start at that tool's level (see [Named tool](#named-tool)). Otherwise pick by depth, defaulting to Level 1:

| Task | Start at |
|---|---|
| Quick fact, general web search, official docs lookup, or reading a known public page | Level 1 |
| Structured multi-URL extraction or site map | Level 2 |
| Extract a blocked or JS-rendered page, or crawl a site | Level 3 |
| Semantic discovery ("find things like X") or deep research | Level 4 |

Done when one level is chosen per subtask.

**Step 2: Route confirmed.** In T3 Code, load `$t3-runtime`. Reuse an earlier `orchestrator_capabilities` answer that lists the level's model. Otherwise call it, with `search` set to that model when the short list omits it, and note the provider instance that lists it and can run a child task. A model missing from both answers has no route. When the first candidate's route is missing, confirm the next candidate's route instead (see [The ladder](#the-ladder)). Done when the route exists; no route counts as a failed attempt in Step 5. When you cannot delegate, go to [Run the levels yourself](#run-the-levels-yourself).

**Step 3: Delegate briefed.** For several independent subtasks, launch one delegate per subtask. Delegate each to its level's agent from [The ladder](#the-ladder) with this brief, filled in:

```
Web task, collect facts only. Do not delegate. Do not analyze.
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

**Step 5: Climbed or done.** When an attempt is blocked, empty, without sources, too thin for the question, or failed a Step 4 check, go up one level and return to Step 2. At level 1, when the first candidate made the failed attempt, run the next candidate from [The ladder](#the-ladder) once, through Steps 2 to 4, before level 2. At level 4, report its error, or the shortfall when no error came back. On a [named tool](#named-tool), report and stop instead. Done when the facts answer the question, or you report the failure.

## The ladder

1. Native web tools: the built-in web tool for a Codex candidate, WebSearch and WebFetch for a Claude candidate. When the first candidate's attempt fails (Step 5), try the next candidate with its native web tools before level 2
2. `$tavily`
3. `$firecrawl`
4. Pi with the `exa` extension (`exa_search`, `exa_fetch`, `exa_answer`)

Levels 1 to 3 delegate to the candidates of the `web-research` delegation profile, in order. Read them with `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile web-research`; each candidate gives its driver, model ID and effort. Level 4 delegates to Pi with the alias `terra`: `active_models.py resolve terra --pi` gives its Pi ID on this machine and its default effort. If a command fails, report its error before launching a delegate. Without the fleet skill, take a fast Codex model, then a fast Claude model, from `orchestrator_capabilities`, each at its default effort.

- **Codex candidate**: `delegate_task` with the Codex provider instance from Step 2, the candidate's model, and `target.options` `reasoningEffort` set to the candidate's effort and `serviceTier: "default"`
- **Claude candidate**: `delegate_task` with the Claude provider instance from Step 2, the candidate's model, and `target.options.effort` set to the candidate's effort
- **Pi delegation**: `delegate_task` with `target.providerInstanceId: "pi"`, the Pi ID, and `target.options.thinking` set to the alias's default effort
- **First candidate unavailable** (provider off, usage limit reached, or delegation fails): use the next candidate at the same level, with that level's tool
- **Level 4 has no fallback** (see Step 5)

## X source

For a search on X (Twitter), delegate one task per topic to Grok, which searches X natively. `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py resolve grok` gives the alias's ID and default effort; without the fleet skill, take the newest Grok that `orchestrator_capabilities` lists, at its default effort. Call `delegate_task` with the provider instance whose driver is `grok`, that ID, and `target.options.reasoningEffort` set to that effort. Send the Step 3 brief with `Tool: Grok native X search`, and check the result with Step 4. When Grok has no route or its attempt fails, report the exact error, or the shortfall when no error came back, and stop: the ladder does not apply. When you cannot delegate, search X yourself if your harness is Grok; otherwise report that and stop.

## Named tool

Tavily is level 2, Firecrawl level 3, Exa level 4. Start at the named tool's level directly. When it fails or falls short, report the exact error, or the shortfall when no error came back, name the next level when one exists, and stop. Climb only when the user says so. A candidate swap at the same level keeps the named tool and is not a climb.

## Run the levels yourself

Do not use web tools yourself while you can delegate. When you cannot delegate, because you are a delegated agent, in a headless run, or outside T3 Code, run the current level yourself with its level's tool. Check the tool you actually used and each fact's source URL; a level whose tool is unavailable counts as a failed attempt. Then apply Step 5, including its named-tool stop, but skip the level 1 next-candidate attempt; when it climbs, run the next level the same way.

## Known limits

- Codex's native web tool cannot read npm hosts: `www.npmjs.com` returns 403 and `registry.npmjs.org` refuses it (checked with Terra 6.1 on 2026-11-19; the first version of this skill noted the same with Luna). For a fact on an npm host, start level 1 with the profile's Claude candidate, which reads `registry.npmjs.org`
