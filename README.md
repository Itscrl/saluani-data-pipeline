# SaluAni inventory pipeline

A small batch pipeline built to practice data engineering: ingest a stock ledger, make its units and grain explicit, model it in SQL, and prove that replays and late events produce the right balances.

The domain comes from a college business concept. **Every included business and stock movement is synthetic.** This repository is a local learning project, not the SaluAni business platform.

## Run it

Use Python 3.12. From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\saluani.exe demo --state data/demo
.\.venv\Scripts\saluani.exe report --state data/demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On Linux/macOS the equivalents are `.venv/bin/python` and `.venv/bin/saluani`. `python -m saluani_pipeline` also exposes the CLI after installation.

Run `demo` a second time: the report should show zero inserted rows and ten duplicates. The warehouse still has ten facts and six daily balances. The first fixture's tomato closing quantities are 70, 50 and 48 kg; cabbage closes at 8, 5 and 10 crates. These are separate stock keys, never one combined quantity.

## What it does

- Preserves source bytes by SHA-256 and validates JSONL rows against an explicit contract.
- Rejects the whole batch on malformed rows, unknown relationships or conflicting event IDs; writes row-level reasons to quarantine.
- Builds typed staging, business/market/product dimensions, physical movement facts and daily stock in DuckDB.
- Normalizes timestamp offsets to UTC and derives reporting dates in Asia/Manila.
- Replays identical events without changing stock. New late events rebuild affected dates through the latest event date using earlier history for opening balances.
- Checks row preservation, fact/daily uniqueness and balance reconciliation before committing the database transaction.
- Exports per-run Parquet snapshots and records real counts, elapsed seconds, source hash and a run ID.

Use the [event contract](docs/data-contract.md), [architecture](docs/architecture.md), [recovery commands](docs/runbook.md) and [measured example](docs/example-run.md) to follow the data through the system. The checked-in fixture is tiny enough to reconcile by hand.

## Deliberate limits

This is a single-writer local process. Typed staging and dimensions are rebuilt from the accepted raw ledger on each load; only daily-stock replacement is bounded by affected dates. Per-run exports are complete snapshots, not a distributed lakehouse. The project does not demonstrate production throughput, forecasting or concurrent ingestion.

Source files, DuckDB databases, generated Parquet and local logs are ignored. Small synthetic fixtures and source code belong in Git. Raw retention and export pruning are manual; see the runbook before using a larger input.

Maintained by Carl James Poopalaretnam as part of learning Python, SQL and reliable data pipelines.
