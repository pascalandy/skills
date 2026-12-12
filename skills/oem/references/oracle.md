# Consult the oracle

Request a read-only second opinion from the other model family. You keep the decision.

- Pick the profile from your own model family, in any harness. A Claude model reads `oracle-claude`, any other family reads `oracle-codex`. Run `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile <profile>` and send its first candidate a brief through `delegate_task` inside T3 Code, or through `$headless` elsewhere. If the script is missing, say the oracle is unavailable and continue
- Give a self-contained brief with context, the smallest set of files, one question, what you tried with exact errors, constraints, and the answer format. Check each claim against the code before you act on it
- Reserve GPT-6 Pro for explicit requests through `$gpt-pro`. Exclude it from oracle selection
