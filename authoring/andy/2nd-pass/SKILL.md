---
name: "2nd-pass"
description: "Use when the user asks for a `2pass` or a second pass, fresh-eyes review, final cleanliness check, or pre-delivery audit of work and related artifacts."
kind: "general"
---

# 2nd Pass

Review the requested deliverable against the user's requirements and the evidence available. Identify concrete mistakes, missing requirements, contradictions, or defects that affect its use.

Inspect related docs, skills, and project files only when the deliverable or current changes directly affect them. State the review boundary before expanding a check. Record unrelated pre-existing issues separately rather than turning the pass into a general project audit.

If the change leaves a page in `/docs` out of date, use `andy-mode ; docs` only when the fix is authorized and assigned to you. Otherwise, report the affected page.

## Quality Bar

The deliverable must satisfy the requested outcome and its direct dependencies. Correct in-scope defects when fixes are authorized; otherwise report them with evidence.

Ensure we follow the DRY principle (don't repeat yourself)

Stop when the deliverable and its direct effects have been checked and each finding is fixed, explicitly accepted, or reported as unresolved. Rerun only checks invalidated by a correction or needed to settle a remaining finding. Do not add another review solely to obtain a cleaner verdict.

## Return the review

When another workflow requests a review step, return the checks performed, findings, and unresolved decisions in its format. Continue with the caller's next step. For example, after checking issue drafts, return any unclear wording to the drafting step.

For a standalone review, including one routed through `andy-mode`, use the following report unless the user specifies a format.

### A) Your Analysis

List proof of work from previous steps plus a completion audit.

### B) Needs My Input

Include this section only if input is needed.

If a finding needs the user's product judgment, use `andy-mode ; sparring`. Ask for missing routine authorization in one line. Reuse authorization already granted. If the user or `oem` specifies a question format, use that format and use sparring only to reason.

For each unresolved decision, include:

- why autonomous action is risky
- options
- recommendation
- confidence
- evidence that would change your mind
