---
description: "Draw a statechart that TLC checks, and show it in an HTML page with the rules that break."
---

# Statechart

1. Follow `statechart` without changing the model bounds. Exit 0 means all rules hold. Exit 1 means a rule broke. For any other exit, report the failure and stop. Read `report.md` and check that the report lists each rule as holding, breaking, or not checked. If the report is missing or incomplete, report the problem and stop.
2. If `chart.mmd` exists, render it with `pele` and `--no-theme`, put the SVG inline in the page, and set pele's CSS variables from the page tokens. Next to the chart, show each rule that breaks, the reader's sentence for it, and its path. Finish when each breaking state in the chart matches a rule shown beside it.
3. If `chart.mmd` is missing, continue only on exit 0 when the report says the command omitted the chart because TLC reached more than 500 states. Otherwise report the missing chart and stop. Skip Pele and show the state count, the reason for the omission, and each rule's status on the page.
4. Run shared verification. Confirm that the report or chart stays legible at both widths, including any states, arrows, and marks.

Return the chart, its Mermaid source, and the steps it hides, or the report when TLC exceeded the chart budget without a violation. In both cases, say what the model leaves out and give the command that makes the files again.
