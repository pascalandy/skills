---
name: "2nd-pass"
id: "593854"
description: "Use when the user asks for a `2pass` or a second pass, fresh-eyes review, final cleanliness check, or pre-delivery audit of work and related artifacts."
kind: "general"
---

# 2nd Pass

Review the requested deliverable against the user's requirements and the evidence available. Identify concrete mistakes, missing requirements, contradictions, or defects that affect its use.

Inspect related docs, skills, and project files only when the deliverable or current changes directly affect them. State the review boundary before expanding a check. Record unrelated pre-existing issues separately rather than turning the pass into a general project audit.

If a repository change leaves a page in `/docs` out of date, use `diataxis-docs` in update mode when available and when the fix is authorized and assigned to you; before writing local docs, run the pre-write capture of `andy-mode ; wiki-map` (`references/wiki-map/postflight.md`), and after doc checks pass, run its post-write prefilter and bounded postflight. Otherwise, report the affected page.

## Quality Bar

The deliverable must satisfy the requested outcome and its direct dependencies. Correct in-scope defects when fixes are authorized; otherwise report them with evidence.

Ensure we follow the DRY principle (don't repeat yourself)

Stop when the deliverable and its direct effects have been checked and each finding is fixed, explicitly accepted, or reported as unresolved. Rerun only checks invalidated by a correction or needed to settle a remaining finding. Do not add another review solely to obtain a cleaner verdict.

## Return the review

For a review step, return the checks performed, findings, and unresolved decisions to the caller. For example, send unclear issue drafts back for revision before publication.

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
