# Running, replaying and recovering

Install from the README first. Commands below use `saluani` from the activated virtual environment, or substitute its full executable path.

```powershell
saluani fixtures data/input/stock.jsonl
saluani run data/input/stock.jsonl --state data/local
saluani run data/input/stock.jsonl --state data/local
saluani report --state data/local
saluani backfill --state data/local --start 2026-11-02 --end 2026-11-03
```

`fixtures` refuses to overwrite an existing source. `run` retains its bytes under `raw/<sha256>.jsonl`, then prints a JSON report. Run evidence is under `runs/<run_id>.json`; bad batches have a matching `quarantine/<run_id>.json` with row numbers and reasons. Generated state is local and ignored by Git.

For rejected data, inspect the referenced raw file and quarantine report. Correct the source and submit it under a new batch ID. A rejected batch has no accepted ledger entry and can be corrected and retried under its unused ID, but using a new ID keeps the operator's intent clearer. Never edit an already archived raw file or an accepted event in place. Correct a physical count with a new signed adjustment event; transfer receipts need their own explicit destination event.

A failed transformation rolls back the entire warehouse transaction. Fix the code/input and retry the same original batch. The tests inject a transform failure and prove that no new raw rows or half-built stock data survive. Conflicting duplicate IDs are rejected even if another row in that batch was valid.

A new late event automatically rebuilds stock from its occurrence date through the ledger's latest date. The bounded `backfill` command rebuilds only the requested inclusive range using full-history opening balances; it does not reingest source files or rewrite unrelated dates. It runs the quality gate before commit. Backfill repairs derived tables and does not create a new Parquet snapshot or ingestion run report; replay an accepted source afterward to generate a new export/run record.

The success path exports `fct_stock_movement.parquet` and `daily_stock.parquet` under `exports/<run_id>/`. `committed_export_failed` means the warehouse committed but export did not finish: retry the same batch to regenerate a complete snapshot with zero additional facts. Consumers should select a run with status `committed` and both export files, not simply the newest directory. There is no automatic retention policy. Keep the raw files and successful run evidence you need; prune obsolete exports deliberately while no writer is running.

This version supports one writer at a time. Stop the writer before copying its DuckDB state. Do not point tests at a valuable database: tests create their own temporary state. Negative stock and restock flags describe simulated conditions and do not reject a valid batch.
