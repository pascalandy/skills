---
name: "json-config-schema"
description: "Use when designing, reviewing, or changing JSON file formats for graphs, databases, configs, or other data, or when writing, versioning, or validating JSON Schema."
kind: "dev"
---

# Design JSON files

Start with what people and programs need to read, change, and preserve. Inspect existing files, schemas, readers, and writers. Let expected size and update frequency guide the design. Follow the project's conventions and any external contract. Use these defaults where the design is open.

## Choose the result

- **Design** — Propose the smallest model that supports the main operations. Show representative JSON, walk through a read and a change, and explain the tradeoff that matters most. Name a bad input and where to catch it. For design advice alone, return the proposal without editing files
- **Review** — Trace representative data through any existing readers and writers. For each defect, give the file and field, a failing case, a fix, and its compatibility impact. Separate preferences from defects. Leave files unchanged unless asked to fix them
- **Implement or change** — Update the affected files, readers, writers, and checks together. Identify any consumers outside your control and explain how to keep them working
- **Validate** — Run the applicable checks below and report failures and coverage gaps

## Model the data

Identify what one record represents, what makes it unique, and which facts can change independently. Try the design with zero, one, and several related records.

| Need | Choose |
|---|---|
| Fields belonging to one record | An object. Embed a child when it belongs to that record and changes with it |
| Lookup by stable, unique string key | A map keyed by that value. Keep the ID in one place |
| Order, repetitions, or replay | An array. Use stable IDs for references that must survive reordering |
| Shared or independently updated records | Store each once and reference it by ID. Decide what happens on deletion |
| Several variants | Give each a discriminator such as `kind` when the reader needs to tell them apart |

Use the simplest root value the reader accepts. Wrap a collection in an object when it needs metadata, a version, or related collections. Never rely on object key order.

- **Graphs** — Define edge direction and whether cycles, self-links, and parallel edges make sense. A list of neighbor IDs per node suits simple traversal. A separate edge list suits relationships with their own data. Derive reverse links unless a checked index is needed
- **File-based databases** — Keep records that must change together in one file when practical. Validate a new snapshot before replacing the old file atomically. Concurrent writers also need coordination to prevent lost updates. If independent updates require transactions across files, consider a transactional store with JSON import and export
- **History** — Decide whether a consumer needs the current state, past events, or both. For append-only records, consider JSON Lines when readers support it and define the replay order

## Give fields precise meanings

- Use the project's vocabulary. Prefer `snake_case` when no convention exists. Use stable domain IDs where available. Generate opaque IDs once when names can change
- Define units and precision. For exact quantities, choose a representation every reader preserves, such as integer minor units with a currency code. Keep identifiers with leading zeros as strings
- Distinguish a calendar date, a local time with an explicit interpretation, and an instant with a UTC offset. Use RFC 3339 `date-time` for instants and `date` for calendar dates
- Decide what absence, `null`, and an empty collection mean. For configs, specify which source wins and who applies defaults
- Keep one source per fact, including enum values. Derive totals and indexes or check them against their source

### Example — a small order database

```json
{
  "products": {"p1": {"name": "Tea", "price_cents": 550}},
  "orders": {
    "o1": {
      "lines": [{"product_id": "p1", "quantity": 2, "unit_price_cents": 450}]
    }
  }
}
```

Prices are in Canadian cents. The catalog now lists tea at 550. Order `o1` still totals 900 because each line records the price paid at purchase. Keep the product ID stable and archive discontinued products while orders reference them. Reject a line that names an unknown product.

## Put each check where it works

1. **Parsing** — Reject duplicate object keys before a parser silently discards a value
2. **Structure** — Use JSON Schema when requested or useful for shared validation, generated types, or editor support. Reuse a schema generated from authoritative types when available. For new schemas, prefer Draft 2020-12 when the tools support it
3. **Meaning** — Check reference targets, uniqueness by a field, comparisons of arbitrary values, and graph rules in code. Report the offending record and path

For a schema, declare the dialect with `$schema`. Give the root a title and explain non-obvious fields, units, and enum meanings. Allow an editor's `$schema` property in the data only if the file format supports it.

- Declare types and required fields explicitly. Close fixed records with `additionalProperties: false` when unknown keys are errors. For maps, validate values with a schema in `additionalProperties` and constrain keys with `propertyNames` as needed
- Use `$defs` and `$ref` for shared shapes. When branches introduce properties, keep them open and apply `unevaluatedProperties: false` at the composed boundary if it must be closed
- Express dependencies with `dependentRequired` or `if` and `then`. Require the tested key in `if` when its absence should skip the rule
- Treat `default` as an annotation. Test that the actual validator enforces each required `format`. For example, `uuid` alone accepts multiple versions and letter cases. Add a pattern if lowercase v4 is required

### Example — a directed transit graph

A rider needs direct destinations from a stop. Each route runs one way. Staff can rename a stop without changing its routes.

```json
{
  "stops": {"s1": "Market", "s2": "Park"},
  "routes": [{"from": "s1", "to": "s2", "minutes": 8}]
}
```

Find routes whose `from` is `s1`, then look up each `to` in `stops`. Renaming Park changes only `stops.s2`. Scanning the routes is cheap for a small network. For frequent lookups on a large one, build an outgoing index when loading it.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "Transit network",
  "type": "object",
  "required": ["stops", "routes"],
  "additionalProperties": false,
  "properties": {
    "stops": {
      "type": "object",
      "propertyNames": {"minLength": 1},
      "additionalProperties": {"type": "string", "minLength": 1}
    },
    "routes": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["from", "to", "minutes"],
        "additionalProperties": false,
        "properties": {
          "from": {"type": "string", "minLength": 1},
          "to": {"type": "string", "minLength": 1},
          "minutes": {"type": "integer", "minimum": 1}
        }
      }
    }
  }
}
```

The schema rejects a trip lasting zero minutes. Changing `to` to `s3` passes the schema. The reader must check both endpoints and report that `routes[0].to` names an unknown stop.

## Evolve and verify

- Check old files with new readers and, where required, new files with old readers. Check meaning as well as shape. Changing seconds to milliseconds breaks readers even if every number still validates
- When incompatible versions must be distinguished, follow the existing version convention or use `schema_version` with `const`. Migrate together when you control all copies, migrate on read for distributed files, or keep a frozen schema per historical version for immutable records. Reject unsupported versions before writing
- Run the project's checks. For JSON Schema, validate the schema itself, then all available files for each supported version. If no validator is provided, confirm [uv](https://docs.astral.sh/uv/getting-started/installation/) with `uv --version` and run `uvx check-jsonschema --check-metaschema <schema>` and `uvx check-jsonschema --schemafile <schema> <files...>`
- Exercise a valid round trip through the reader and writer when available. Test migrations on copies and verify the facts they must preserve. Change one fact at a time to show each important invalid case fails for the intended reason. After a fix, rerun affected checks and report any unverified behavior
