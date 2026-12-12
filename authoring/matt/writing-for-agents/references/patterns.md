# Patterns

Patterns for documents with steps, examples, templates, or a validation step.

## BP_07 No dated text

A line such as `If you're doing this before August 2025, use the old API` goes wrong once the date passes. Write the current method, and move a deprecated one into a collapsed section that records when it was deprecated:

```markdown
## Current method

Use the v2 API endpoint: `api.example.com/v2/messages`

## Old patterns

<details>
<summary>Legacy v1 API (deprecated 2025-08)</summary>

The v1 API used `api.example.com/v1/messages`. This endpoint is no longer supported.
</details>
```

## BP_08 Concrete examples

When output quality depends on seeing examples, give input/output pairs, then state the style in one line. One pair per distinct pattern; a second pair of the same pattern adds load, not signal:

````markdown
Input: Added user authentication with JWT tokens
Output:
```
feat(auth): implement JWT-based authentication

Add login endpoint and token validation middleware
```

Follow this style: type(scope): brief description, then the detailed explanation.
````

Match a template's strictness to the output:

- **Strict**, for API responses or data formats: "ALWAYS use this exact template structure", followed by the exact skeleton
- **Flexible**, when adapting helps: "Here is a sensible default format, but use your best judgment", followed by a skeleton whose sections say what to adapt

## BP_22 Workflows

Number steps when order matters. A checklist helps an agent resume interrupted work or track independent items. A simple decision needs only the conditions and actions.

For example, a request to review an existing document leaves the file unchanged. A request to fix the findings permits edits within the requested scope.

## BP_23 Completion criteria

Give the agent an observable stopping condition. Add an intermediate check where an incorrect assumption would change the next action.

For example, before reporting a pull request as signed off, verify that the passing status belongs to the current commit. Reading a short file needs no separate completion statement.

## BP_11 Feedback loops

Run the check that can detect the failure. After a fix, repeat that check and any others the fix affects. For example, if a validator reports a broken link, check the corrected link and confirm that the destination answers the question.

When reviewing without edit permission, report the finding and stop. When editing, stop once the checks pass or a specific blocker prevents further work.
