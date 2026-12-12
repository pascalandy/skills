---
description: "Test how a skill, structure, or prompt change affects agent behavior before promoting it."
---

### Eval

Read [agent runtime](../references/agent-runtime.md) before delegating, resuming, reading history, or authoring a skill.

**You own the experiment design. Plan, blind, run, synthesize.** Scale the design to the changed decision. Use deterministic checks for mechanical fixes and only the controls that can change the delivery decision.

**Non-negotiables for blinding:**

- No `eval`, `test`, `judge`, `experiment`, `rubric`, `score`, `compare`, `benchmark`, `candidate`, or `arena` in any directory, file, or prompt the candidate sees.
- The candidate prompt looks like an organic user request. State the goal, not the meta.
- No chain-eliciting cues. Don't ask the candidate to list which skills, principles, or files they applied. Ask for design notes generally and grade chain-following from code shape, not self-report.
- Sanitize directory and slug names. Use project-shaped names a user might pick.
- Don't tell the candidate other candidates exist.
- The judge can know it's judging but sees outputs by sanitized label only, never by model name.
- Comparing two variants: one judge scores both sets in a single pass on one scale, blind to which set each came from. For pairwise judgments, reverse the order in a second pass and count an order-dependent winner as a tie. Check whether a winner is merely longer.

**Steps:**

1. **Frame and preregister.** Freeze the variants, tasks, grading checks, exclusion rule, and promotion threshold before running. Pair each variant with an unmodified control on identical task and model cells. Add a negative-control task when the change could over-trigger or bloat unrelated work. For a multi-part change, use a minimal-subset or leave-one-out ablation to identify clauses that add nothing. Define deterministic behavioral checks first. Reserve a 3-6 criterion rubric for subjective judgments and keep all grading criteria from candidates.
2. **Set up sanitized environments.** Per-candidate working dir with the variant in place. Plant any context an organic task would have: a project skeleton, the skills the candidate would naturally read.
3. **Author organic prompts.** Use what a user would type, without revealing what is measured. Pilot the baseline once to identify ceiling or floor effects before scaling up.
4. **Run N independent candidates** per the **arena** skill's Phase B. Use the runtime contract and the caller's model settings. Use parallel sessions and distinct available models when supported; otherwise run independent sessions serially and report reduced parallelism or model diversity. Each works in its own sanitized dir with the same prompt per task and model cell. Run at least two independent trials per cell when stochastic variance could change the decision. Report the spread and call a gap inside the noise inconclusive. Without independent sessions, report that the comparison cannot supply independent candidate evidence.
5. **Grade deterministically first.** Skip the judge when deterministic checks decide the outcome. Otherwise spawn one blinded judge in an independent context per the **arena** skill's Phase C. Prefer a distinct available model family; if unavailable, report the missing model diversity. If no independent context is available, leave the independent verdict blocked rather than substituting self-review. Judge sees outputs by sanitized label and the subjective rubric, never a model name.
6. **Verify adherence and contamination from transcripts, not self-report.** Read only project-scoped candidate transcripts or tool-event exports through the harness's supported interface. Confirm treatment opened its variant and control did not read sibling variants, git history, or other runs. Report possible contamination. If file-open events are not exposed, mark adherence unverified and grade only observable artifacts. Count all assigned runs, including dropouts and non-adherence, before reporting any subset. Never infer tool use from a candidate's claims.
7. **Read every candidate output yourself** end to end. Compare to the judge's verdict when a judge ran. Disagreement means a model is biased or the rubric is ambiguous. For human-read prose or judgment, include anonymized baseline and variant pairs so the operator can assess quality directly. Synthesize.

**Reply:** variants, checks and rubric, all assigned outcomes, per-candidate notes, judge's verdict if run, anonymized pairs when prose or judgment matters, contamination and visibility limits, your synthesis, and a recommendation to promote, trim, or reject.
