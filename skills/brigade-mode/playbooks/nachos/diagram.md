# W123 · Numbered sequence diagram

This sequence gives **🍳 Cook · Epic Check 01** responsibility for verifying and merging an Epic. The agent number stays separate from the Epic ID. In this example, the first assignment is E123 and the next is E124; only the Product Owner closes E123 at wave review.

[Editable HTML and SVG](epic-check.html) · [Full-resolution screenshot](epic-check.png)

![W123. Cooks implement E123 and pass it to Epic Check. Epic Check gets both Loop 2 approvals, then Head Chef launches independent QA. After QA passes, Epic Check runs discretionary Full, corrects failures through QA again, merges under the gates and hands off. Head Chef continues at 0.3 with E124; the Product Owner closes the Epic at wave review.](epic-check.png)

## Reading the sequence

- **2.3–2.5** cover Loop 1 for a high PR. The two [barrages](../../references/glossary.md#barrages) check the change and its blast radius
- **3.1–3.4** hand off the same closing slot and worktree to Epic Check, then run both Loop 2 seats on the complete stack
- **3.5–3.8** Head Chef launches independent QA after Loop 2. Once QA passes with evidence, Epic Check runs discretionary Full on the same candidate
- **3.9–3.11** send failures to the owning Cook, refresh docs, tests and required reviews, and repeat QA before Full. A blocked run holds advancement
- **3.12** merges only after all required gates pass on that revision. **4.1–4.5** compare actual landed work with the verified integration, publish QA evidence without replay, certify delivery and hand off. A mismatch holds closure
- **5.1** Head Chef continues at 0.3 with E124 in the same wave. Only the Product Owner closes the Epic at wave review; F5 remains separate

## Scope

The [Nachos roles](nachos.md#roles) and [QA procedure](sop/head-chef.md#final-epic-qa) govern a run. Head Chef relays the QA verdict; Product Owner closes the issue at wave review.

To refresh the screenshot, open the HTML in Chromium in dark mode at a viewport width of 924 CSS pixels and a device scale factor of 2. Capture the full page as `epic-check.png`. Check the literal Epic Check title, scoped green groups, red failure path, barrage labels and return arrows before replacing the image.
