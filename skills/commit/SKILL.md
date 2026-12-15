---
name: "commit"
id: "850929"
description: "Use when creating atomic git commits, staging logical changes, splitting commits, or formatting commit messages."
kind: "dev"
---

# Commit

For wording alone, return text in the [message format](#message-format). A commit request ends locally. Push only when separately authorized, such as by a request to publish a PR. Otherwise finish without prompting.

## Group the changes

Read `git status`, `git diff`, `git diff --cached` and relevant untracked files. Identify the requested changes. Preserve everything else, including unrelated staging.

Group changes that should revert together. Split distinct purposes or types, even in one file. Commit an empty-list fix separately from a new `maximum()` function. Keep a skill and its generated copy together.

For staging alone, treat the request as one group. Run steps 2 and 3 on that selection and stop.

**Work staged outside the request** — Leave it staged. If that would require isolating partial files or you cannot safely separate the work, stop before staging and report the overlap. Otherwise stage the requested whole files, including new ones, and limit step 3 to their paths. In step 4 verify `git diff --quiet -- <paths>` succeeds, then use `git commit --only -- <paths>` because it commits working copies.

## For each group

1. Run checks sized to the change. Reuse passing results that still cover it. Run the full suite when requested, required or warranted by broad changes or shared validation. Report unrelated pre-existing failures separately. Resolve relevant failures and unmet gates before committing
2. If several requested groups are staged, unstage later groups with `git restore --staged -- <paths>` only when fully preserved in the working tree. Stage whole files by name with `git add -- <paths>` or selected hunks with `git apply --cached`. Never use `git add .` or `git add -A`
3. Run `git diff --cached --check` and inspect `git diff --cached`. Proceed only if the check passes and the selection contains exactly this group
4. Commit using the format below. Run hooks unless the user explicitly authorizes `--no-verify`. On failure, inspect the result, fix the cause and repeat affected checks and staging. Verify `git show HEAD` contains exactly the intended group

Check `git status` for omissions and preserved work. Return each new hash and subject exactly as `git log -n <count> --oneline` prints them.

## Message format

Use `Refs #N` for issue references. Leave automatic closure to the PR description so a commit about future work cannot close the issue.

Use the repository’s format if its instructions or recent history specify another one. Otherwise use `<emoji> <type>: <scope>: <imperative summary>` under 72 characters. Name the concrete change, as in `🧰 skill: commit: preserve unrelated staging`.

- `🧰 skill` for skill behavior and package files, `♻️ refactor` for structural moves, `📚 docs` for documentation outside skill packages, such as READMEs and guides
- `✨ feat`, `🚑 fix`, `🧪 test`, `🎨 style`, `⚡️ perf`, `🧑‍💻 chore`, `🧹 remove`, `🔒 security`, `🚧 wip`

For non-trivial commits, add `- Purpose:` and `- Impact:` lines explaining why the change matters and what it affects. Add `File(s) changed:` or `Nature of changes:` when useful. Omit final periods. Keep `#` inside a line so Git preserves issue numbers.
