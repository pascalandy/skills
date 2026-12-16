# W123 · Numbered sequence diagram

This sequence gives **🍳 Cook · Epic Check 01** responsibility for verifying and merging an Epic. The agent number stays separate from the Epic ID. Cook 1 owns the E123 stack while Cook N works on an independent Epic. E124 is the next eligible Epic. Head Chef owns the plan. Head Chef logs the task and QA outcomes in dependency order.

[Editable HTML and SVG](epic-check.html)


## Reading the sequence

- **2.3–2.5** cover Loop 1 for a high PR. The two [barrages](../../references/glossary.md#barrages) check the change and its blast radius
- **3.1–3.4** hand off the same closing slot and worktree to Epic Check, then run both Loop 2 seats on the complete stack
- **3.5–3.8** Head Chef launches independent QA after Loop 2. Once QA passes with evidence, Epic Check runs discretionary Full on the same candidate
- **3.9–3.11** keep fixes with Epic Check, the sole writer after the hand-off. Refresh docs, tests and required reviews, then repeat QA before Full. A blocked run holds advancement
- **3.12** merges only after all required gates pass on that revision. **4.1–4.5** record the QA verdict and evidence, certify delivery and hand off. A mismatch holds merge

## Scope

The [Onigiri roles](onigiri.md#roles) and [QA procedure](sop/head-chef.md#final-epic-qa) govern a run. Mandatory earlier checks, QA waivers and permitted fast-track skips follow the procedure.

