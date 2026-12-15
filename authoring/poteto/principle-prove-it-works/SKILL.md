---
name: "principle-prove-it-works"
id: "755883"
description: "Use before declaring done, before acting on a claim or hypothesis, or when asked to prove something empirically."
kind: "dev"
role: "helper"
---

# Prove It Works

Prove empirically: verify each claim, hypothesis, and theory against what you observed. Label what you could not verify. Verify every output by checking the real thing directly: run the feature, read the actual value, inspect the diff. Proxies (file mtimes, self-reports, cached output, "it compiles") do not count. Re-read live state before saying what is true now, and state what a count or an absence claim covered. When a check fails, suspect the observation method before the system.

Script the check when you can. A deterministic script that reruns the comparison beats a one-time look. Keep its output where the human can see it, and commit it only when the trail must be auditable later (the **show-me-your-work** skill).
