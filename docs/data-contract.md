# Inventory event contract

This is a learning project using invented businesses, products and events inspired by a college concept. It does not connect to SaluAni vendors or represent real orders, revenue or forecasts.

One event records one physical movement for one business, market, product and unit. `event_id` is globally unique and immutable. Required fields are `event_id`, `business_id`, `market_id`, `product_id`, `unit_code`, `event_type`, `quantity`, `occurred_at`, `received_at`, `source_batch_id`. Extra fields are rejected to make schema changes explicit.

| Field/rule | Meaning |
| --- | --- |
| IDs | Nonempty strings up to 80 characters; dimension keys must exist in the bundled synthetic catalog. |
| `quantity` | Decimal with at most three fractional digits and magnitude below 1,000,000,000. Positive for opening/receipt/sale/transfer_out/loss; signed nonzero for adjustment. |
| `unit_code` | `kg` or `crate`; `KG` and `kilogram` normalize to `kg`. Each product has one declared unit. No conversion between crates and kilograms. |
| `event_type` | `opening`, `receipt`, `sale`, `transfer_out`, `loss`, `adjustment`. Outflows become negative in the fact. Unknown types are rejected. |
| Timestamps | ISO 8601 with explicit offset; stored in UTC. Received time cannot precede occurrence. Reporting dates use Asia/Manila. |
| Batch | One nonempty JSONL file, one `source_batch_id`. A batch ID cannot be reused for changed bytes. Maximum input size 10 MiB for this local prototype. |

Opening events establish stock explicitly; they are ordinary positive movements, not resets. There is no inferred stock before a key's first event. Reservations and expected deliveries are outside this physical-stock ledger. A transfer_out only accounts for the sending location; a receiving location needs its own receipt event.

An exact replay changes no facts or balances. The same event may appear in another batch: semantic equality ignores its receipt timestamp and batch ID, while all stock-defining fields must agree. Conflicting event IDs reject the whole batch. Corrections use new signed adjustment events; historical IDs cannot be overwritten.

Malformed or inconsistent input quarantines the batch with one-based row references and reasons. No part of a rejected batch is published. Raw bytes are retained by SHA-256 before validation. Negative stock is an alert, not a silently dropped movement. Restock thresholds are invented examples, not purchasing recommendations.
