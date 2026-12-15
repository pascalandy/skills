---
name: "schema-designer"
id: "907057"
description: "Use to design, review, change, or validate structured data: its data model, its format (JSON, JSON Lines, YAML, TOML, SQLite, Markdown frontmatter), and its schema. Covers files, API messages, CLI output, graphs, and databases."
kind: "dev"
---

# Design structured data

Start with what readers and writers must do. Inspect existing data, schemas, and code.
The contract defines what writers must produce and what readers can expect.
The [glossary](docs/glossary/01-taxonomy.md) defines each term used here, such as data model, format, contract, schema and practice ID. When two terms seem to mean the same thing, read the glossary.

## Choose the format

If the contract, a tool, or the project already sets the format, use that format.
Otherwise, choose for the main reader. State the choice and its reason in one line, without asking.

| Main reader and data | Format |
|---|---|
| A program: API messages, CLI output, exchange between tools | JSON |
| An append-only event log | JSON Lines |
| A person reads and edits nested data with long text, such as a storyboard | YAML |
| A person edits shallow settings | TOML |
| Many records, queries, or concurrent updates | SQLite |
| Mostly prose with a few fields | Markdown with YAML frontmatter |

A person can write in YAML or TOML when a tool needs JSON. Convert the file before the tool reads it, and validate the converted data.

## Choose the result

| Request | Result |
|---|---|
| Design | Show the simplest data that supports the main operations. Explain one read, one change, and the main tradeoff. Identify one invalid input and where to reject it |
| Review | Trace a sample through the reader and writer. For each defect, give the practice ID, location, failing case, fix, and effect on compatibility |
| Implement or change | Update the affected data, readers, writers, and checks together. Explain how external readers can continue to work |
| Validate | Run the applicable checks. Report failures and gaps in coverage |

For advice or review alone, leave files unchanged.

## Apply the best practices

Use the [checklist](references/checklist.md) for the requested task.
For a focused task, select the relevant items. For a full review, check every applicable item, including the items for the chosen format.
The checklist and the schema checks cover document formats. For SQLite, they cover only imported and exported data, not table design.

Follow the contract first. Where the contract leaves a choice, use project conventions and the checklist.
For scripts and CLIs, use `coding-standard` for the output contract. Use this checklist for the data inside that contract.
If a practice conflicts with the contract, explain the constraint.
Report preferences and proposed contract changes separately from defects.
On request, include the full checklist.

To compare designs, read the [examples](references/examples.md) for a database, a graph, API and CLI contracts, and a storyboard in YAML.

## Verify the result

Run the project's checks. Where available, test the actual reader and writer.
When the data needs a schema, use JSON Schema for JSON, YAML, and TOML. For JSON Lines, validate each line. For Markdown frontmatter, extract the YAML block and validate it. Write the schema in JSON or YAML.
Validate each supported schema and all available data for that schema version.

If a schema has no project validator, use [uv](https://docs.astral.sh/uv/getting-started/installation/). `check-jsonschema` reads JSON, YAML, and TOML files.

1. Confirm that `uv --version` succeeds.
2. Check the schema with `uvx check-jsonschema --check-metaschema <schema>`.
3. For each schema version, check its files with `uvx check-jsonschema --schemafile <schema> <files...>`.

For YAML and frontmatter, also parse the data with the parser of the actual reader. Parsers that follow YAML 1.1 and YAML 1.2 can read one value differently.

After a fix, repeat the affected checks. Report any behavior you could not verify.
