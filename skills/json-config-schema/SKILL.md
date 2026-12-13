---
name: "json-config-schema"
description: "Use to design, review, change, or validate JSON in files, API messages, or CLI output. The skill covers graphs, databases, and JSON Schema."
kind: "dev"
---

# Design JSON files and messages

Start with what readers and writers must do. Inspect existing data, schemas, and code.
The contract defines what writers must produce and what readers can expect.

## Choose the result

| Request | Result |
|---|---|
| Design | Show the simplest JSON that supports the main operations. Explain one read, one change, and the main tradeoff. Identify one invalid input and where to reject it |
| Review | Trace a sample through the reader and writer. For each defect, give the practice ID, location, failing case, fix, and effect on compatibility |
| Implement or change | Update the affected data, readers, writers, and checks together. Explain how external readers can continue to work |
| Validate | Run the applicable checks. Report failures and gaps in coverage |

For advice or review alone, leave files unchanged.

## Apply the best practices

Use the [JSON checklist](references/checklist.md) for the requested task.
For a focused task, select the relevant items. For a full review, check every applicable item.

Follow the contract first. Where the contract leaves a choice, use project conventions and the checklist.
For scripts and CLIs, use `coding-standard` for the output contract. Use this checklist for the JSON inside that contract.
If a practice conflicts with the contract, explain the constraint.
Report preferences and proposed contract changes separately from defects.
On request, include the full checklist.

To compare designs, read the [examples](references/examples.md) for a database, a graph, and different API and CLI contracts.

## Verify the result

Run the project's checks. Where available, test the actual reader and writer.
If the project uses JSON Schema, validate each supported schema and all data available for its version.

If a schema has no project validator, use [uv](https://docs.astral.sh/uv/getting-started/installation/).

1. Confirm that `uv --version` succeeds.
2. Check the schema with `uvx check-jsonschema --check-metaschema <schema>`.
3. For each version, check its files with `uvx check-jsonschema --schemafile <schema> <files...>`.

After a fix, repeat the affected checks. Report any behavior you could not verify.
