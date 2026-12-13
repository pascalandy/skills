# JSON examples

## A small order database (JSON_06, JSON_12)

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

Prices are in Canadian cents. Tea now costs 550 cents. Order `o1` still totals 900 cents because each line records the price at purchase.

The product ID stays stable. While orders reference a discontinued product, the database keeps the product in its archive.
The reader rejects a line that names an unknown product.

## A directed transit graph (JSON_16, JSON_31)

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

## An API response and CLI output (JSON_21, JSON_22, JSON_24)

An API promises an array of orders. A command promises one object with an `orders` field.
Both readers must recognize a successful search that found no orders.

| Case | Expected result |
|---|---|
| The API finds no orders | HTTP status `200` and `[]` |
| The command finds no orders | Exit code `0` and `{"orders":[]}` on standard output |
| The command prints progress before the object on standard output | The reader cannot parse the promised JSON value |

Both successful results represent the same empty collection. Adding an `orders` field to wrap the API result would break the API client.

**JSON_24** — When progress appears on standard output, the reader rejects the result.
If the contract permits diagnostics on standard error, send progress there. The JSON fields stay unchanged.
