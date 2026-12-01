# Tables and lineage

```mermaid
flowchart LR
  A[Synthetic JSONL] --> B[Content-addressed raw archive]
  B --> C[Python contract validation]
  C -->|invalid batch| Q[Quarantine and failed run report]
  C -->|valid batch| D[raw_events and batch ledger]
  D --> E[stg_movements]
  E --> F[fct_stock_movement]
  P[Bundled synthetic dimensions] --> F
  F --> G[daily_stock]
  G --> H[SQL analysis and Parquet snapshots]
```

`raw_events` has one row per globally unique event ID, a semantic fingerprint and its normalized source JSON. The immutable byte archive retains exact source representation, while the normalized ledger makes equivalent timestamp/unit forms comparable. `loaded_batches` binds each accepted batch ID to one exact byte hash.

`stg_movements` has the same event grain, decimal quantity, UTC timestamps and Manila movement date. `dim_business` represents the synthetic supplier/business; `dim_market` and `dim_product` provide descriptive attributes. Product unit and simulated restock threshold are static catalog attributes in version one. This does not implement slowly changing dimensions.

`fct_stock_movement` has one row per event, with dimension joins and signed physical quantity. `daily_stock` has one row per business, market, product, unit and reporting date, starting on that key's first event through the ledger's latest event date. Dates without events carry the previous closing balance.

Opening quantity + signed daily movement = closing quantity. A window sum starts from full accepted history even when only a later date range is replaced. Receiving an earlier event can change every later closing quantity, so automatic late-event rebuilds extend through the latest date. Explicit backfill supports an inclusive date range for repairing derived data without changing raw events.

All warehouse mutations and data quality checks share one DuckDB transaction. Raw archives and run/quarantine reports are outside that transaction so a failed attempt remains inspectable. Exports happen after commit: a failed export cannot undo a committed warehouse, and its run status says so explicitly.

Implementation references: [DuckDB transactions](https://duckdb.org/docs/stable/sql/statements/transactions), [Python client](https://duckdb.org/docs/stable/clients/python/overview), [Parquet export](https://duckdb.org/docs/stable/guides/file_formats/parquet_export). The architecture and stock policies here are this project's choices.
