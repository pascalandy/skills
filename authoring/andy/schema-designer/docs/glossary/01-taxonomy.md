# Taxonomy

## Structured data (data:)

### Data model

- Collection
  - Def: a value that groups other values: a map keyed by unique strings, or an array that keeps order and repetitions
  - Is not: a record, which represents one thing
- Data model
  - Def: the records, collections, references and values that the main operations need, independent of any format
  - Avoid: schema, structure
  - Is not: a format, which only stores the data model; a schema, which validates it
  - Why: "schema" also names a JSON Schema document and the tables of a database
- Field
  - Def: a named value inside a record, such as `duration_s` in a shot
  - Avoid: property, except for the JSON Schema keyword `properties`
  - Is not: a key of a map, which identifies a record in a collection
- Key
  - Def: the name used to look up a value in a map, such as `p1` in `products`
  - Note: when parsing an object, each member name is a key. In `products.p1.price_cents`, `p1` selects the product and `price_cents` names a field of that product
- Main operation
  - Def: a read or a change that readers and writers do often, and that the data model must support first
  - Is not: a rare case, which the data model may serve more slowly
- Record
  - Def: one value that represents one thing, such as an order, a stop or a shot
  - Is not: a collection
  - Note: a child that belongs to one parent and changes with it is embedded in that parent (`SCHEMA_02`)
- Record ID
  - Def: the identifier of a record that survives renames and changes in order; a map key can serve as the record ID
  - Avoid: ID, when a practice ID could be meant
  - Is not: a practice ID
- Reference
  - Def: a field whose value is the record ID of another record
  - Avoid: link, pointer
  - Is not: an embedded child, which lives inside its parent
- Root
  - Def: the outermost value of a file or message, such as an object that wraps a collection
- Variant
  - Def: one of several shapes that a record can take, identified by a field such as `kind`

### Formats

- Format
  - Def: the way a data model is represented for storage or exchange
  - Avoid: file type
  - Is not: the data model; the schema
  - Values:
    - JSON: for a program, such as API messages, CLI output and exchange between tools
    - JSON Lines: one JSON value per line, for an append-only event log
    - YAML: for nested data with long text that a person reads and edits
    - TOML: for shallow settings that a person edits
    - SQLite: for many records, queries or concurrent updates
    - Markdown with YAML frontmatter: for prose with a few fields
- Frontmatter
  - Def: the YAML block between two `---` lines at the top of a Markdown file
  - Note: `check-jsonschema` does not read Markdown; extract the block before validation
- Implicit type
  - Def: a type that a YAML parser gives to an unquoted value, such as `false` for `no`, or `90` for `1:30` in YAML 1.1
  - Is not: a type that the schema declares
- Stream
  - Def: a sequence of values in one output, where the contract defines where each record ends, such as JSON Lines
  - Is not: a single value

### Contract and validation

- Compatibility
  - Def: old data still works with a new reader, and, where required, new data with an old reader
- Contract
  - Def: what writers must produce and what readers can expect from one file, message or output
  - Is not: a schema, which encodes only part of the contract
  - Note: for a script or a CLI, the `coding-standard` skill owns the output contract, and this skill the data inside it
- Dialect
  - Def: the JSON Schema draft that a schema declares in `$schema`, such as Draft 2020-12
  - Avoid: version
  - Is not: a schema version; the YAML version that a parser follows
- Meaning check
  - Def: code that checks what a schema cannot: references, uniqueness by field, comparisons between values and graph rules
  - Is not: schema validation
- Migration
  - Def: a change that rewrites existing data from one schema version to another
- Round trip
  - Def: data that a writer writes and a reader reads back, to show that nothing is lost or changed
- Schema
  - Def: a JSON Schema document, written in JSON or YAML, that validates data in JSON, YAML or TOML
  - Avoid: data model
  - Is not: the tables of a SQLite database, which this skill does not design
  - Note: the skill name uses schema in a broad sense: the data model, its format and its schema
- Schema validation
  - Def: a validator checks a schema against its metaschema, or checks data against a schema
  - Is not: a meaning check; a test with the reader's own parser
- Schema version
  - Def: a marker in the data, such as `schema_version`, which tells a reader which incompatible version it reads
  - Avoid: version
  - Is not: a dialect

### Checklist

- Defect
  - Def: a finding where data, a reader or a writer breaks the contract or a practice
  - Is not: a preference; a proposed contract change
- Practice
  - Def: one item of the checklist, with a practice ID, a name and a rule
- Practice ID
  - Def: the stable identifier of a practice: `SCHEMA_NN` for all formats, `YAML_NN` and `TOML_NN` for one format
  - Avoid: `JSON_NN`, the former prefix with the same numbers
  - Is not: a record ID
  - Why: a practice whose meaning changes gets a new practice ID, so old reviews keep their sense
- Preference
  - Def: a choice that the contract leaves open, where the reviewer would choose differently
  - Is not: a defect
- Proposed contract change
  - Def: a change to the contract itself, which readers and writers would have to follow
  - Is not: a defect, which breaks the current contract
- Request kind
  - Def: what the requester asks the skill for, which sets the result
  - Values:
    - Design: the simplest data model for the main operations, with one read, one change and the main tradeoff
    - Review: a trace of a sample through the reader and the writer, with each defect
    - Implement or change: data, readers, writers and checks updated together
    - Validate: the applicable checks, their failures and the gaps in coverage
