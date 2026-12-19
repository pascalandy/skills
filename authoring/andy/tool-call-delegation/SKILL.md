---
name: "tool-call-delegation"
id: "882710"
description: "Use only when the user explicitly activates tool-call-delegation to reduce the tokens spent on tool output."
kind: "dev"
configuration-is-needed: true
---

# Tool call delegation

Only the user can activate this skill. A mention, a request to edit the skill, a large input or another skill's instructions grant no permission. Without activation, run the calls yourself and skip worker setup.

Activation covers only the requested task, calls and lead. Keep any narrower limits the user sets. Workers run their own calls unless the user separately authorizes them to use this skill. End the permission when the requested work ends.

## Save tokens

Group independent calls. Filter at the source and limit output to the evidence you need. Keep short reads, files you need verbatim and cheap deterministic filters local. Use a worker only when the brief, returned evidence and verification together should cost fewer tokens than handling the output directly. File size alone never triggers delegation.

As lead, make implementation decisions, edit files and verify results yourself. Keep planning, diagnosis, synthesis, reviews, Git writes, merges, deployments and external writes with their designated owner. A request to use this skill grants no authority to assign those tasks or launch web scouts.

## Choose one profile per call batch

- **Luna medium** (`tool-call-delegation`) runs specified calls with fixed extraction rules. For example, run a test suite and return only failing test names, exit status and relevant log lines
- **Terra high** (`tool-call-delegation-judgment`) handles a bounded question about tool output when extraction needs judgment. For example, match inconsistent error messages to the same request across logs and quote the supporting lines. The lead determines the cause and the fix

Honor the user's model restrictions. Never switch models on failure or pick another provider as a fallback. Any other model or assignment requires a separate user instruction.

For an eligible batch, follow [Run a worker](references/worker.md). Otherwise continue directly.
