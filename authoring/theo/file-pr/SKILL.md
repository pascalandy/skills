---
name: "file-pr"
id: "379986"
description: "Use to plan the PR split before branching or delegating implementation, to file, open, create or update a PR, write its title or description, or check identity before a GitHub push."
kind: "dev"
---

# File a pull request

- **Identity check only** — Apply [GitHub push identity](#github-push-identity) only. Return to the authorized push
- **Text only** — [Write the PR](#write-the-pr) and return the requested text without changing Git or GitHub
- **Metadata only** — Confirm the target PR, apply the [writing rules](#write-the-pr), update only the requested fields and verify them
- **Plan only** — Run steps 1 and 2 of [Publish a change](#publish-a-change), then return to the work
- **Publish a change** — Follow the steps below. Filing alone ends before merge

## Publish a change

1. **Decide how to split the work.** Inspect the requested deliverables, committed and pending changes in scope and any related open PRs. Follow any split the user or workflow specifies. Otherwise split into one PR per logical change a reviewer can assess and revert on its own.
   - Update an open PR only for the same logical change. Put other work in separate PRs
   - Give each requested deliverable, such as a project, feature or routine, its own PR. Combine changes in one PR only when each needs the other, so no stack order lets each PR pass checks on its own base
   - If one reviewable change depends on another, stack their PRs. A shared schema, helper, convention or test setup is such a dependency, not a reason to combine: put it in the base PR and stack the deliverables on top in request order. Give unrelated dependency chains separate stacks
   - Keep bulky reports and logs that belong in the repository in separate PRs from functional changes
2. Before creating branches or delegating implementation, tell the user each planned PR and its stack order in one short line, even for a single PR. Put that split in every implementation brief. Proceed without waiting for approval of the plan
3. For each stack, invoke `$gh-stack` before branch setup unless the user or workflow specifies another stacking procedure. Skip only operations the stack procedure handles. Keep the per-PR checks and writing rules

### For each PR

1. Use the requested or workflow base, such as the preceding stack layer. Otherwise use the repository’s default branch. Look for an open PR matching both repositories and both branches. Resolve conflicting targets before proceeding
2. Use `$commit` for remaining in-scope changes. Before opening a new PR, rebase onto the latest target base. Review `git diff <base>...HEAD` even when individual commits passed checks. If `git diff --stat <base>...HEAD` spans several deliverables, or the title must list them (`A, B and C`), return to step 1 of [Publish a change](#publish-a-change) and split before pushing, unless the user or workflow set this PR's scope. Resolve scope and privacy issues before pushing
3. If the remote head needs updating, check [GitHub push identity](#github-push-identity) and push. Run any required signoff at the step the repository specifies
4. [Write the PR](#write-the-pr). Update the matching PR, preserving unrelated edits, or open a regular PR so review bots run. After an uncertain result, check for the PR before retrying. If `gh pr create` exhausted GraphQL and no PR exists, use REST with `gh api repos/<owner>/<repo>/pulls -f title=... -f head=... -f base=... -F body=@<file>`
5. Verify and return the PR URL, base, head SHA and requested edits with any blockers. Continue with `$babysit-pr` only when requested. Use `$leaving-pr-comments` only for a follow-up the request needs

## Write the PR

Follow repository title conventions, including Conventional Commits where used. Check recent merged PRs if unclear. Name the effect in the title. Quantify it only with evidence.

Describe the problem first, then the solution. Apply the standing signature, if any. Check text, quotes and attachments for secrets and private details before sharing.

Keep closing keywords (`close`, `fix`, `resolve` and their variants) away from issue references in prose and quotes. Use `Refs #N` for context or future work. Reserve a separate `Closes #N` line for an issue this PR delivers.

## Check intended closures

Before an authorized merge, compare GitHub’s `closingIssuesReferences` (e.g. `gh pr view <PR> --json closingIssuesReferences`) with the intended closures by repository and number. Expect none for plans, triage and records unless explicitly intended. Inspect the body and commits too. For a non-default base, GitHub may omit links: check intent in the text and follow the stack’s landing rules. Hold on any unexplained mismatch or incomplete read. Recheck after corrections or changes to head, base or description.

## GitHub push identity

Check `git config --get user.email` in the repository. Use the account’s GitHub noreply address for both author and committer. Get it from GitHub email settings if needed. Verify `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT` before pushing.
