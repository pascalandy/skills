# Delivery and Stack Merge Specification

## 1. Pull Request Splitting and Stacking

Keep each pull request focused on one reviewable unit of work:

- Unrelated changes belong in separate pull requests.
- Dependent changes that build on each other form an ordered stack from trunk
  upward (`trunk <- PR1 <- PR2 <- PR3`).
- Shared foundational helpers live in the bottom layer rather than being
  duplicated across sibling pull requests.

## 2. Pre-Push Verification and Identity

Before pushing any branch to the remote forge:

- Verify Git author and committer identity match the repository's configured
  push identity (`git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT`).
- Review the full branch diff (`git diff <base>...HEAD`) even when individual
  commits passed pre-commit hooks.
- Run the project's local verification suite and confirm a clean pass.

## 3. Signoff and Head Pinning

Merges into trunk require a passing signoff status attached to the exact pushed
head SHA. Pushing a new commit or restacking invalidates prior signoffs on
every moved layer; re-sign each layer bottom-to-top before requesting merge.

## 4. Closing Keywords and Hold Rule

Inspect every linked issue closure (`closingIssuesReferences`) before executing
an authorized merge.

Strict stop rule: hold immediately on any unexplained mismatch between intended
issue closures and GitHub's detected closing references, or on any incomplete
metadata read. Never proceed with a merge when issue closure side effects are
uncertain.

## 5. Ceiling Stop Rule for Stacked Merges

When landing a pull request stack, evaluate eligibility strictly bottom-to-top:

- Stop at the first layer outside the user's request, still marked draft, or
  missing required signoff or approval.
- The last consecutive eligible layer is the landing ceiling.
- Never bypass a failed layer to merge a higher layer out of order.

## 6. Post-Merge Verification

Verify every intended pull request reports state `MERGED` and record the merge
commit SHA and deployment status. If a merge fails or times out in an uncertain
state, check actual pull request state before considering any retry; never
replay a merge blindly.

## 7. Write Ownership and Delegation Boundaries

Default delivery mode is `full stop`: open and sign off pull requests, then
stop before merging unless explicit merge authorization is present.

When a workflow assigns merge and external write ownership exclusively to one
role (such as a brigade Cook), tool-call delegates must never push, comment on
pull requests, or execute merges—even if a routine merge would otherwise be
eligible for mechanical delegation.

## 8. Restack Hygiene

After fixing a review finding on a lower stack layer:

- Commit the fix on the owning layer.
- Rebase upper layers onto the updated lower layer without modifying trunk.
- Verify ancestor chains (`git merge-base --is-ancestor <lower> <upper>`)
  before pushing any rewritten branch.

## 9. Conflict Resolution

If a rebase stops on conflict, resolve conflicts cleanly, stage resolved paths
explicitly, continue the rebase, and re-run both repository checks and signoff
on every affected layer. Abort and report if resolution would alter scope.

## 10. Delivery Summary Format

Report every opened or updated pull request with its full URL, base branch,
pushed head SHA, signoff status, and any explicit follow-up gaps.
