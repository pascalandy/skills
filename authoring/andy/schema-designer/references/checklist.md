# Structured data best practices

Each practice has a stable ID. If the meaning changes, retire the old ID. Give the new practice a new ID.
Practices `SCHEMA_01` to `SCHEMA_38` were `JSON_01` to `JSON_38`, with the same numbers.

## All formats

- [ ] **SCHEMA_01 Scope** — The data model supports the main operations at the expected size and update frequency
- [ ] **SCHEMA_02 Records** — Each record represents one thing. If a child belongs to one parent and changes with that parent, embed the child in the parent
- [ ] **SCHEMA_03 Collections** — Maps support lookup by unique string keys. Arrays preserve order and repetitions. Readers ignore object key order
- [ ] **SCHEMA_04 Root** — Use the simplest root value the reader accepts. For metadata, a schema version, or related collections, wrap the collection in an object
- [ ] **SCHEMA_05 Identity** — References survive renames and changes in order. Prefer stable domain IDs. If none exist, generate each ID once. A map key can serve as the ID
- [ ] **SCHEMA_06 Relationships** — Store each shared record once. Refer to the record by ID. Define what happens to references after deletion
- [ ] **SCHEMA_07 Names** — Each name has one meaning. Field names follow project conventions. Without a convention, prefer `snake_case`
- [ ] **SCHEMA_08 Values** — Specify types, units, and precision. For money, consider integer minor units and a currency code. For leading zeros or integers outside a reader's safe range, use strings. JavaScript's `Number` rounds `9007199254740993` to `9007199254740992`
- [ ] **SCHEMA_09 Time** — Use `YYYY-MM-DD` for calendar dates and RFC 3339 timestamps with an offset for instants. For local times, state how readers interpret them
- [ ] **SCHEMA_10 Presence** — Define what absence, `null`, and empty collections mean. Specify who applies defaults
- [ ] **SCHEMA_11 Variants** — Each variant has explicit requirements. A field such as `kind` can identify the variant
- [ ] **SCHEMA_12 One source** — Each fact has one source, including enum values. Programs derive totals and indexes or check stored copies against their source
- [ ] **SCHEMA_13 Duplicate keys** — Writers emit each object key once. Where duplicate keys could hide a change, reject them during parsing. Some parsers keep only the last value

## Files, graphs, and databases

- [ ] **SCHEMA_14 Configuration** — For fixed settings, report or reject unknown fields to catch typos. When several sources set one field, define which source wins
- [ ] **SCHEMA_15 Graphs** — The graph defines edge direction and whether it permits cycles, self-links, and parallel edges
- [ ] **SCHEMA_16 Traversal** — Neighbor IDs suit simple traversal. Edge lists can store relationship data. Readers derive reverse links or check the reverse index
- [ ] **SCHEMA_17 Updates** — Where practical, keep records that must change together in one file. Writers validate new snapshots before atomic replacement. Concurrent writers coordinate to prevent lost updates
- [ ] **SCHEMA_18 Transactions** — If updates across files must succeed together, consider a transactional database such as SQLite, with import and export
- [ ] **SCHEMA_19 History** — Preserve the required state or events, or both. Define the replay order. If readers accept one JSON value per line, consider JSON Lines for append-only events

## API messages and CLI output

- [ ] **SCHEMA_20 Boundaries** — Readers know whether to expect one value or a stream. For streams, the contract defines where each record ends
- [ ] **SCHEMA_21 Outcomes** — Programs recognize success, empty results, and failure without parsing human messages. Error codes stay stable when messages are translated
- [ ] **SCHEMA_22 API** — Check requests and responses against the contract for each operation. For HTTP, test the status, content type, and body together. Where the contract requires an empty body, test that case
- [ ] **SCHEMA_23 Pagination** — For paginated results, clients can request the next page and detect the last page
- [ ] **SCHEMA_24 CLI** — Test the exit code, standard output, and standard error together. The reader can parse the promised output without removing progress messages or color codes. Distinguish a report of failed checks from a command that could not produce the report
- [ ] **SCHEMA_36 Published schemas** — If an interface publishes a result schema, validate actual responses against it. Include success and failure for each mode the schema covers
- [ ] **SCHEMA_37 Batches** — For partial results, distinguish the overall outcome from each item's outcome. Readers can match results to inputs and identify completed work
- [ ] **SCHEMA_38 Retries** — A temporary error alone does not make a retry safe. Before recommending a retry, check whether repeating the whole operation could duplicate work. Include completed items and requests whose responses never arrived

## YAML

- [ ] **YAML_01 Implicit types** — Quote strings that a parser could read as another type, such as `no`, `on`, `1:30`, `0123`, and `null`. Store durations as integer seconds or quoted timecodes. YAML 1.1 parsers such as PyYAML read `1:30` as `90` and `no` as `false`
- [ ] **YAML_02 Parser** — Test the data with the reader's own parser. A validator that follows YAML 1.2 can accept a value that the reader parses differently
- [ ] **YAML_03 Safe loading** — Readers use a safe loader, such as `yaml.safe_load`. Writers use tags, anchors, and aliases only when the contract permits them
- [ ] **YAML_04 Text** — Use `|` for long text that keeps line breaks and `>` for text that folds into one paragraph. Indent with spaces

## TOML

- [ ] **TOML_01 Depth** — Keep nesting shallow. If arrays of tables nest, such as `[[scenes.shots]]`, prefer YAML
- [ ] **TOML_02 Dates** — Use native TOML dates and times only when every reader supports them. Conversion to JSON turns them into strings

## JSON Schema

For shared validation, generated types, editor support, or an explicit request, use JSON Schema. It validates JSON, YAML, and TOML data.

- [ ] **SCHEMA_25 Dialect** — If types define the contract, reuse the schema they generate. Where tools support Draft 2020-12, prefer that draft for new schemas. Declare the dialect in `$schema`
- [ ] **SCHEMA_26 Documentation** — Give the root a title. Explain unfamiliar fields, units, and enum values. If the contract permits an editor's `$schema` field, include the field in `properties`
- [ ] **SCHEMA_27 Fields** — Specify types and required fields. For fixed records that reject unknown fields, use `additionalProperties: false`. For maps, give `additionalProperties` a schema for the values. To constrain keys, use `propertyNames`
- [ ] **SCHEMA_28 Composition** — Reuse shared shapes with `$defs` and `$ref`. If branches add fields, leave those branches open. To close the combined object, apply `unevaluatedProperties: false` to that object
- [ ] **SCHEMA_29 Conditions** — For dependencies between fields, use `dependentRequired`. For conditional rules, use `if` and `then`. If a missing field should skip the rule, require that field in `if`
- [ ] **SCHEMA_30 Annotations** — Treat `default` as an annotation. Test that the validator enforces each required `format`. The `uuid` format permits several versions and both letter cases. If the contract requires lowercase UUIDs of version 4, add a pattern

## Compatibility and checks

- [ ] **SCHEMA_31 Meaning** — Code checks references, uniqueness by field, comparisons between values, and graph rules. Errors identify the record and field path
- [ ] **SCHEMA_32 Compatibility** — Test old data with new readers. Where required, test new data with old readers. Check unknown fields, new enum values, and changes in meaning. For example, milliseconds and seconds can pass the same numeric check
- [ ] **SCHEMA_33 Schema versions** — If readers must distinguish incompatible schema versions, follow the existing convention or use `schema_version` with `const`. Readers reject unsupported versions. Writers emit only supported versions

**Data loss risk** — Test migrations on copies first. A faulty migration can erase historical values.

- [ ] **SCHEMA_34 Migration** — Verify that migrations preserve the required facts. If you control all copies, migrate them together. For independently distributed files, migrate on read. For immutable records, keep a frozen schema per schema version
- [ ] **SCHEMA_35 Behavior** — Test zero, one, and several related records. Where possible, test a round trip through the writer and reader. For each important failure, test that one change triggers the expected error
