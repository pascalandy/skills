# Review a run

Use the scope of the calling playbook. Review the named session, or the current one by default. If a workflow requests both routes, collect once and assign each finding to one route. Reuse the same evidence and decisions if the second route runs later. Suggest changes only. Leave the environment and plan untouched.

## Collect evidence

1. Compare the requested outcome with what happened, including failed, stopped and recovered work. Read relevant messages, tool results, diffs and checks. In T3 follow `t3-runtime` for scoped history. Check the actual events behind a summary
2. Trace detours even after success. Which instruction or tool did the agent use? What did it expect, what happened, who intervened, what did the workaround cost and what still needs attention? Cite safe excerpts of the result, command and exit code when available. Describe what a screenshot shows. Keep durable references
3. Account for every user intervention that changed the work. Reuse Interventions from `diagnose` when available. Distinguish a gap the agent could have prevented, a decision the user owns and a deliberate process gate
4. Name missing attempts, sources and conclusions they prevent. Continue with supported observations. Request missing evidence only through the caller's allowed channel when it could change a decision. Never reconstruct unseen steps

## Decide once per cause

Group observations by the mechanism that failed and the change that would prevent it. Keep the source, role and consequence of each distinct occurrence. Several accounts of one attempt count once. Reconsider isolated workarounds together across roles, batches and returns, including ones previously dismissed. Separate observed facts from suspected causes.

Inspect the existing rule, check or tool. Keep a finding when evidence shows a repeatable risk and a specific change would help the next run. A single occurrence can expose a reusable defect. Explain dismissals, including a one-off mistake, an unavoidable outside failure or a required wait. Retain a workaround worth repeating even when no change is needed.

- For a missing, broken or unwired deterministic check, or a wider process or environment gap, use `retro-global`. Check the repository's recipes and hooks first
- For a judgment call where a loaded skill sent the agent astray, use `retro-skill-usage`. Cite the file and line or section, the step it affected and the conflict or omission. Keep the smallest complete fix, even across files or roles

When only one route runs, flag evidence outside its scope for the other route and leave publication to that route. Load `writing-for-agents` before proposing changes to skills or steering files. Rank findings by impact, recurrence and effort. For each, give the owner, smallest change, check that distinguishes before from after and a nearby case to preserve.

## Follow the issue

1. Identify the owning repository. Use the project for local instructions or checks, `pascalandy/skills` for skills and `pascalandy/dotfiles` for global configuration it tracks. Keep findings without an owner or outside `pascalandy` in the report. Honor the caller's permissions and issue limits. Without permission to publish, return the proposed action privately
2. Before any external search or draft, remove secrets, private names, session and thread IDs, hostnames, local paths, private links and unrelated conversation. Use public repository-relative paths and a minimal reproducible example. Omit unsafe quotes, screenshots and PR references. If the evidence cannot travel safely, keep the finding private
3. Check known links and search by cause and affected skill or tool across both issue types. Use `gh issue list -R <owner/repo> --state all --limit 1000 --search "<topic>"`. Narrow a saturated search. Read matches, comments and the closing rationale. Follow replacements to their current issue. If lookup fails or the outcome is unclear, defer the write
4. Reuse an open issue. Draft a comment only for new evidence or a changed outcome. For a closed issue, keep its link and rationale in the report. Draft a linked follow-up only for a demonstrated regression or when the evidence meets a stated condition for reconsideration. With no match, draft one issue per distinct finding
5. Prove proposed commands, flags and messages against applicable cases using source at a named revision or a throwaway run. State proof and limits in the details. Run `2nd-pass` on drafts
6. Recheck permission, privacy, remaining budget and duplicates immediately before writing. Publish the highest-ranked eligible drafts first. Label new issues `1-needs-triage` and `2-type:postmortem`, falling back to `2-type:task` where needed. Read back each issue or comment and return its link. Reconcile uncertain writes before retrying

## Return the result

Report what you examined. Account for each gap with its verified link, proposed follow-up, deferral and reason, or dismissal and reason. Include findings beyond the publication cap. For incomplete coverage, identify what remains unexamined and who can check it. Reserve `no findings` for an examined scope with no supported finding. Say what you checked and why apparent detours did not qualify.

Give the next owner the trigger, action to take or avoid, expected result and relevant ticket. At the next matching run, check the current rule and ticket against that same scenario. Report whether the change worked, failed again or remains unverified. On a return, review only new evidence and any earlier decision it changes.

## Draft an issue

Write in the conversation's language with `concise`. Use `type(scope): subject` with the skill or affected area as scope. Use `fix` for wrong behavior, `docs` for unclear instructions and `feat` for missing behavior. Name the change in the imperative without a trailing period.

Use the matching wrapper, `<retro-global>…</retro-global>` or `<retro-skill-usage>…</retro-skill-usage>`. Keep the headings below. Fill the problem and change sections from the matching playbook. Use N/A where needed. Write the visible part so the end user can decide without opening the details. Aim for under 45 lines for a skill issue.

````md
## The problem (CMO)

**Agent role:** <assigned role or solo>

**Problem Statement:** <the end user's goal and the obstacle>

<area or use cases and exclusions>

REF: <#N or owner/repo#N, including the session PR when safe>

### Analogy

<one everyday example in plain words>

- **What should happen:** <expected>
- **What happened in <PR or session>:** <actual>

<playbook-specific evidence and FMO sections>

## How we'll know it works

1. **Before the change:** <observed failure or detour>
2. **After the change:** <same scenario and expected result>
3. **Nothing else changes:** <case to preserve>

## 👨🏻‍🍳 For the agent

<details>
<summary>👨🏻‍🍳 Details</summary>

<technical evidence, proof and limits, alternatives, risks, affected callers and related links>

</details>
````
