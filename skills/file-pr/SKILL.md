---
name: "file-pr"
description: "Use when asked to file, open, create or update a pull request, or write its title or description."
kind: "dev"
---

# File a pull request

For text alone, use [Write the PR](#write-the-pr) and return the requested text without changing Git or GitHub. For a metadata-only update, confirm the target PR, use the same writing checks, change only the requested fields and verify them. Stop there.

## Publish a change

1. Look for an open PR matching the target repository and base branch plus the head repository and branch. Resolve any conflicting target before proceeding
2. Use `$commit` for remaining in-scope changes. Follow `$oem`’s `references/pull-requests.md` for identity and base preparation. Review the complete local diff against the intended base (`git diff <base>...HEAD`), even when individual commits passed checks. Resolve scope or privacy issues before pushing
3. Push only if the remote head needs updating. Use [Write the PR](#write-the-pr). Update the matching PR, preserving unrelated edits, or open one if absent
4. If creation is uncertain, check again for the matching PR before retrying. If `gh pr create` exhausted GraphQL and no PR exists, use REST with `gh api repos/<owner>/<repo>/pulls -f title=... -f head=... -f base=... -F body=@<file>`

Run any required signoff at the step the repository specifies. Verify the PR URL, base, head SHA and requested edits. Return them with any blockers. Continue with `$babysit-pr` only when requested. Filing alone ends before merge. Use `$leaving-pr-comments` only for a follow-up the request needs.

## Write the PR

Use `$oem`’s `references/pull-requests.md` for title and body, and its Signature rule. Use recent merged PRs if conventions are unclear. Name the effect in the title. Quantify it only with evidence. Check the text, quotes and attachments for secrets and private details before sharing.
