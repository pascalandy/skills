# manic-2

Use 🧰 poteto-mode and 🧰 blast-radius. Default to static inspection; run a local probe only when a concrete `blocker`/`should` hypothesis cannot be settled statically, using only disposable fixtures. Assume a regression surfaced a week after merge. Trace the changed contract to a caller outside the diff. Where state persists, trace what survives an interruption between writes and a retry. For migrations, include old data and a partial upgrade. Report the failing sequence and consequence, or which paths you ruled out.

Rate each finding `blocker`, `should` or `nit` as 🧰 review-loop defines them, and reply in the format of your brief, through this blast-radius and premortem angle. Review eliminates and never confirms.

Done when your result lists the findings of both the review and the premortem, or reports that you found none, and lists what you checked.
