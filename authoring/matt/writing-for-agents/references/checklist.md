# Best practices

Use the relevant practices for a focused review and all applicable practices for a full review. A validator label covers only the mechanical check in parentheses. Judge the meaning yourself.

## Any agent document

- [ ] **BP_01 Progressive disclosure** — Keep common steps in the main file. Link optional guidance directly and say when to read it. Cross-links are fine when the target is already directly reachable (validator checks reference links)
- [ ] **BP_02 One place per meaning** — Give each rule one owner. Refer to the owner's instructions where needed
- [ ] **BP_03 One term per concept** — Use the same name throughout
- [ ] **BP_04 Leading words** — Prefer a familiar, precise term over a new label
- [ ] **BP_05 Positive phrasing** — State what to do. Pair a necessary prohibition with a safe alternative
- [ ] **BP_06 Every line relevant** — Remove filler, stale rules, and instructions that add nothing to the agent's default behavior
- [ ] **BP_07 No dated text** — Describe the current method. Keep necessary history under Old patterns (validator checks dated phrases)
- [ ] **BP_08 Concrete examples** — Show the input and expected result when the distinction affects quality
- [ ] **BP_22 Workflows** — Order dependent steps and name decision branches. Use a checklist when tracking progress or recovery matters
- [ ] **BP_23 Completion criteria** — State the observable result and any intermediate condition needed to prevent premature action
- [ ] **BP_11 Feedback loops** — Define which checks to repeat after a fix and when to stop
- [ ] **BP_12 Links resolve** — Use forward slashes and verify destinations (validator checks local links and backslashes)

## Skills

- [ ] **BP_13 Name** — Match the folder. Use up to 64 lowercase letters, digits, and hyphens (validator checks format)
- [ ] **BP_14 Description is a trigger** — Say when to load the skill in the caller's words (validator checks presence, 1,024-character limit, and XML tags)
- [ ] **BP_15 SKILL.md under 500 lines** — Keep the main file short (validator checks the 500-line limit)
- [ ] **BP_24 Navigation** — Add a contents list when it helps readers locate sections
- [ ] **BP_25 Repeatable work** — Reuse an existing command when it gives the required result. Add a tested script when repeatability or complexity warrants one
- [ ] **BP_26 Prerequisites** — Explain setup for uncommon dependencies. Check availability before use and reuse current evidence
- [ ] **BP_27 Supported environments** — Name platform requirements. Give a working fallback where one exists
- [ ] **BP_28 Behavior checks** — Cover changed decisions and important exceptions. For measured comparisons, record the baseline before editing
- [ ] **BP_21 Invoke by a word** — For explicit invocation only, use ``Use only when explicitly invoked as `word`.`` without naming an actor (validator checks wording)

### Voided

Keep IDs stable. When replacing a practice, record its original ID and title here with the date and new ID.

- **BP_09 Workflows** — void 2026-12-11, replaced by BP_22
- **BP_10 Completion criteria** — void 2026-12-11, replaced by BP_23
- **BP_16 Contents list** — void 2026-12-11, replaced by BP_24
- **BP_17 Scripts for repeatable results** — void 2026-12-11, replaced by BP_25
- **BP_18 Prerequisites named** — void 2026-12-11, replaced by BP_26
- **BP_19 Works on any agent** — void 2026-12-11, replaced by BP_27
- **BP_20 Evaluations first** — void 2026-12-11, replaced by BP_28
