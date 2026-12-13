# W123 · Numbered sequence diagram

This proposal gives **🍳 Cook · Epic Check 01** responsibility for checking and closing an Epic. The agent number stays separate from the Epic ID. In this example, the first assignment is E123 and the next is E124.

[Editable HTML and SVG](epic-check.html) · [Full-resolution screenshot](epic-check.png)

![W123. Cooks implement E123. Epic Check waits for both review approvals, runs the full check alongside independent QA, returns failures to the owning Cook and closes the verified Epic before E124.](epic-check.png)

## Reading the sequence

- **2.3–2.5** cover Loop 1 for a high PR. The two [barrages](../../references/glossary.md#barrages) check the change and its blast radius
- **3.1–3.4** start after all Task PRs are ready for the combined review. Both Loop 2 seats review the same SHA through the docs and pristine angles. Wait for both approvals
- **3.5–3.8** run the full check and independent QA in parallel. Split QA scenarios only across isolated environments
- **3.9–3.11** send failures to the owning Cook. A new revision returns to 3.2. A blocked run holds the merge
- **3.12** merges only after all gates pass on that revision. **4.1–4.5** reuse the results if the landed tree matches. A mismatch or unresolved finding keeps the Epic open
- **5.1** returns to 0.3 for E124 in the same wave. When no Epic remains, proceed to wave review

## Scope

This is a design proposal. The [Nachos roles](nachos.md#roles) and [QA procedure](sop/head-chef.md#final-epic-qa) still govern a run. In that procedure the Head Chef relays the QA verdict, and the Product Owner closes the issue at wave review.

To refresh the screenshot, open the HTML in Chromium in dark mode at a viewport width of 924 CSS pixels and a device scale factor of 2. Capture the full page as `epic-check.png`. Check the first and last role labels and the return arrows before replacing the image.
