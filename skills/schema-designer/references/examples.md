# Examples

## A small order database (SCHEMA_06, SCHEMA_12, SCHEMA_31)

```json
{
  "currency": "CAD",
  "products": {"p1": {"name": "Tea", "price_cents": 550}},
  "orders": {
    "o1": {
      "lines": [{"product_id": "p1", "quantity": 2, "unit_price_cents": 450}]
    }
  }
}
```

Prices are in Canadian cents. Tea now costs 550 cents. Order `o1` still totals 900 cents because each line records the price at purchase.

The product ID stays stable. While orders reference a discontinued product, the database keeps the product record.
The reader rejects a line that names an unknown product.

## A directed transit graph (SCHEMA_16, SCHEMA_31)

```json
{
  "stops": {"s1": "Market", "s2": "Park"},
  "routes": [{"from": "s1", "to": "s2", "minutes": 8}]
}
```

Each route runs one way. The reader selects routes from Market by matching `from` to `s1`.
The reader uses `to` as the key in `stops` to find each destination.
Renaming Park changes only `stops.s2`.

For a small network, the reader can scan all routes. For frequent searches, the reader can index routes by departure stop when it loads a large network.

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

The schema rejects zero minutes. The schema accepts `s3` as a string.
The reader checks both endpoints. If the destination changes to `s3`, the reader reports an unknown stop at `routes[0].to`.

## An API response and CLI output (SCHEMA_21, SCHEMA_22, SCHEMA_24)

An API promises an array of orders. A command promises one object with `ok` and `orders` on success.
Both readers must recognize a successful search that found no orders.

| Case | Expected result |
|---|---|
| The API finds no orders | HTTP status `200` and `[]` |
| The command finds no orders | Exit code `0` and `{"ok":true,"orders":[]}` on standard output |
| The command prints progress before the object on standard output | The reader cannot parse the promised JSON value |

Both successful results represent the same empty collection. Adding an `orders` field to wrap the API result would break the API client.

If the contract permits diagnostics on standard error, send progress there.

## A storyboard in YAML (SCHEMA_12, YAML_01, YAML_04)

A person writes and reviews a five-minute video storyboard. The data nests scenes and shots and holds long text, so YAML suits it.

```yaml
schema_version: 1
title: "Le phare"
target_s: 300
scenes:
  - id: "arrival"
    shots:
      - id: "s01"
        duration_s: 12
        visual: "Wide shot of the lighthouse at dawn, mist on the water"
        narration: |
          Nobody had lit this lighthouse in twenty years.
          That morning, the light was turning.
      - id: "s02"
        duration_s: 8
        visual: "Close-up of the half-open door"
        narration: ""
```

Each shot stores only its duration. The reader derives start times and the total length, then reports the gap from `target_s`. Moving a shot changes no other shot.
An empty `narration` means the shot has no narration.

```yaml
$schema: "https://json-schema.org/draft/2020-12/schema"
title: "Storyboard"
type: object
required: [schema_version, title, target_s, scenes]
additionalProperties: false
properties:
  schema_version: {const: 1}
  title: {type: string, minLength: 1}
  target_s: {type: integer, minimum: 1, description: "Target length in seconds"}
  scenes:
    type: array
    minItems: 1
    items:
      type: object
      required: [id, shots]
      additionalProperties: false
      properties:
        id: {type: string, minLength: 1}
        shots:
          type: array
          minItems: 1
          items:
            type: object
            required: [id, duration_s, visual, narration]
            additionalProperties: false
            properties:
              id: {type: string, minLength: 1}
              duration_s: {type: integer, minimum: 1}
              visual: {type: string, minLength: 1}
              narration: {type: string, description: "Empty when the shot has no narration"}
```

If a writer enters `duration_s: 1:30` in shot `s02`, `check-jsonschema` reports the string `'1:30'` at `$.scenes[0].shots[1].duration_s`. PyYAML follows YAML 1.1 and reads the same value as the integer `90`. Validate with the schema and test with the reader's parser.
