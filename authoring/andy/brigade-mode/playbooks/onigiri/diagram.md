# W123 · Numbered sequence diagram

This sequence gives **🍳 Cook · Epic Check 01** responsibility for verifying and merging an Epic. The agent number stays separate from the Epic ID. Cook 1 owns the E123 stack while Cook N works on an independent Epic. E124 is the next eligible Epic. Head Chef owns the plan and logs the settling final-QA verdict and findings on `Cards merged`, once the landed revisions match the tested integration, then task `done` events in dependency order.

[Editable HTML and SVG](epic-check.html) · [Full-resolution screenshot](epic-check.png)

![Sequence for planning, implementation, QA, merge and post-merge task completion](epic-check.png)

## Reading the sequence

- **2.3–2.5** cover Loop 1 for a high PR. The two [barrages](../../references/glossary.md#barrages) check the change and its blast radius
- **3.1–3.4** hand off the same closing slot and worktree to Epic Check, then run both Loop 2 seats on the complete stack
- **3.5–3.8** Head Chef launches independent QA after Loop 2; Epic Check runs discretionary Full. A Full fix is a retest under the same QA ID. On rejection, Head Chef relays the `Epic QA result` and Epic Check fixes the candidate in place; QA tests its new SHA under the same QA ID
- **3.9–3.11** keep fixes with Epic Check, the sole writer after the hand-off. Refresh docs, tests and required reviews, then rerun QA and discretionary Full (in parallel on the new frozen candidate SHA when permitted). Rejected attempts are not logged as verdicts; the settling verdict and findings are logged once
- **3.12** merges only after all required gates pass on that revision. **4.1–4.5** verify the landed revision, log the settling final-QA verdict and findings, then task `done` in dependency order, and hand off. A mismatch holds completion

## Scope

The [Onigiri roles](onigiri.md#roles) and [QA procedure](sop/head-chef.md#final-epic-qa) govern a run. Mandatory earlier checks, QA waivers and permitted fast-track skips follow the procedure.

To refresh the screenshot, open the HTML in Chromium in dark mode at a viewport width of 924 CSS pixels and a device scale factor of 2, the same 1848-pixel width as the existing PNG. Capture the full page with no scrollbar as `epic-check.png`; make sure no content is cut and the pixel height covers every row through the last phase. Check the literal Epic Check title, scoped green groups, red failure path, barrage labels and return arrows before replacing the image.

