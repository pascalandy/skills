# Review Loop Specification

## 1. Purpose and Review Surface

This specification governs iterative adversarial code and plan reviews. A review
evaluates only the target diff, plan document, or explicitly named file set.
Functional execution of the full application belongs to the QA verifier, never
to the code review loop.

## 2. Severity Classification

Every finding raised during a review round carries one severity label:

- `blocker`: correctness defect, security flaw, broken contract, or missing
  required proof that prevents approval.
- `should`: material maintainability, clarity, or edge-case gap that should be
  addressed before merge.
- `nit`: minor stylistic note that never blocks approval on its own.

A round yields `VERDICT: APPROVE` only when zero `blocker` and zero `should`
items remain open.

## 3. Empirical Verification Requirement

Before accepting or disputing any reviewer finding, the author must empirically
verify the claim against the actual source files, tests, or runtime behavior.
Do not blindly patch code to appease a reviewer, and do not dismiss a finding
without quoting the line or command output that refutes it.

## 4. Round Budget and Stuck Stop Rule

Default round budgets depend on review tier:

- Standard diff review: maximum 3 rounds.
- Deep architecture or cross-cutting review: maximum 5 rounds.

Strict stop rule: stop immediately and mark the review `stuck` if the round
budget expires with unresolved `blocker` or `should` findings, or if any single
item remains disputed after two reasoned exchanges. Escalate the unresolved
ledger to the user to decide.

## 5. Edit Scope Inside a Review Loop

While resolving verified findings during a review loop, edit only the subject's
local files within the declared review scope. Do not commit, push, or post
external comments automatically unless the calling workflow explicitly enables
those actions.

Every accepted fix must be followed by re-running the affected test suite and
re-sending only the updated diff and open item IDs to the next review round.

## 6. Cross-Provider Independence

The reviewer model must run on a provider distinct from the implementer's
provider whenever multiple enabled providers exist. If no eligible reviewer
model is reachable on any permitted provider, report the blocker and stop;
never silently self-review as a substitute.

## 7. Ledger Format

Maintain one cumulative finding ledger across all rounds of a review:

- Stable finding ID (`F1`, `F2`, ...).
- File path and line anchor.
- Status (`open`, `resolved`, `disputed`, `deferred`).
- Verification evidence (command and exit status, or source line quote).

## 8. Interaction with Functional QA

Code review and functional QA operate as two independent gates. Outside an
explicitly waived docs-only change, both verdicts must cover the exact same
candidate commit SHA. Any code fix made after functional QA passed invalidates
the prior QA verdict and requires re-verification on the new commit.

Notice the procedural tension with the planning protocol's QA budget: code
review permits up to 3–5 rounds with local edits between rounds, whereas
planning escalates to the product manager after just 2 consecutive QA
rejections.

## 9. Handling Refusals and Mismatches

If a review runner returns mismatched model metadata, incomplete output, or a
policy refusal, discard the unverified verdict, report the mismatch, and retry
only with an eligible fallback candidate.

## 10. Closing a Review Loop

Close the review loop immediately upon receiving `VERDICT: APPROVE` with zero
open `blocker` or `should` items. Report the final round count, verified
head SHA, full finding ledger, and verification command results.
