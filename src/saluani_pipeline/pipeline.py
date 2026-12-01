"""Atomic batch publication, semantic deduplication and run evidence."""
from datetime import date
import json
from pathlib import Path
import time
import uuid

import duckdb

from .contract import fingerprint, normalize, reporting_date
from .marts import rebuild_daily
from .quality import check_quality
from .storage import parse_batch, preserve_raw, write_report
from .warehouse import dimensions, initialize, stage


class BatchRejected(ValueError):
    def __init__(self, report):
        self.report = report
        super().__init__(f"Batch rejected; see run {report['run_id']}")


def run(source, state):
    started = time.perf_counter()
    state = Path(state)
    state.mkdir(parents=True, exist_ok=True)
    content, digest = preserve_raw(source, state)
    report = dict(run_id=uuid.uuid4().hex, source_sha256=digest, status="rejected", input_rows=0,
                  inserted_rows=0, duplicate_rows=0, rejected_rows=0)
    rows, errors = parse_batch(content)
    report["input_rows"] = len(content.splitlines())
    normalized = []
    for number, row in rows:
        try:
            normalized.append((number, normalize(row)))
        except ValueError as error:
            errors.append(dict(row=number, reason=str(error)))
    batches = {event["source_batch_id"] for _, event in normalized}
    if len(batches) != 1:
        errors.append(dict(row=None, reason="Expected one source_batch_id per nonempty batch"))
    connection = duckdb.connect(str(state / "warehouse.duckdb"))
    try:
        initialize(connection)
        connection.execute("BEGIN TRANSACTION")
        try:
            batch_id = next(iter(batches)) if len(batches) == 1 else None
            previous = connection.execute("SELECT source_sha256 FROM loaded_batches WHERE batch_id=?", [batch_id]).fetchall()
            if previous and previous[0][0] != digest:
                errors.append(dict(row=None, reason="Batch ID already belongs to different source bytes"))
            if errors:
                raise BatchRejected(report)
            changed_days = []
            for number, event in normalized:
                signature = fingerprint(event)
                existing = connection.execute("SELECT fingerprint FROM raw_events WHERE event_id=?", [event["event_id"]]).fetchall()
                if existing:
                    if existing[0][0] != signature:
                        errors.append(dict(row=number, reason="Conflicting duplicate event_id"))
                    else:
                        report["duplicate_rows"] += 1
                else:
                    connection.execute("INSERT INTO raw_events VALUES (?,?,?)", [event["event_id"], signature, json.dumps(event, sort_keys=True)])
                    report["inserted_rows"] += 1
                    changed_days.append(reporting_date(event))
            if errors:
                raise BatchRejected(report)
            stage(connection)
            dimensions(connection)
            rebuild_daily(connection, min(changed_days) if changed_days else None)
            report.update(check_quality(connection))
            if not previous:
                connection.execute("INSERT INTO loaded_batches VALUES (?,?,?)", [batch_id, digest, report["run_id"]])
            connection.execute("COMMIT")
            report["status"] = "committed"
            report["rebuild_from"] = str(min(changed_days)) if changed_days else None
            report["daily_rows"] = connection.execute("SELECT count(*) FROM daily_stock").fetchall()[0][0]
        except Exception:
            connection.execute("ROLLBACK")
            report["inserted_rows"] = 0
            if not errors:
                errors.append(dict(row=None, reason="Warehouse transaction failed; no batch changes published"))
            raise
        # Per-run Parquet snapshots avoid modifying the previous successful export.
        target = state / "exports" / report["run_id"]
        target.mkdir(parents=True)
        for table in ("fct_stock_movement", "daily_stock"):
            connection.table(table).write_parquet(str(target / f"{table}.parquet"))
        report["export_directory"] = str(target.resolve())
    except Exception as error:
        if report["status"] == "committed":
            report["status"] = "committed_export_failed"
            errors.append(dict(row=None, reason="Warehouse committed; retry the batch to regenerate exports"))
        report["rejected_rows"] = len({e["row"] for e in errors if e["row"] is not None})
        report["error_count"] = len(errors)
        report["elapsed_seconds"] = round(time.perf_counter() - started, 6)
        write_report(state, report, errors)
        if isinstance(error, BatchRejected):
            raise BatchRejected(report) from None
        raise
    finally:
        connection.close()
    report["elapsed_seconds"] = round(time.perf_counter() - started, 6)
    write_report(state, report, [])
    return report


def backfill(state, start, end):
    state = Path(state)
    if not (state / "warehouse.duckdb").is_file():
        raise ValueError("Ingest a batch before rebuilding a date range")
    start, end = date.fromisoformat(start), date.fromisoformat(end)
    with duckdb.connect(str(state / "warehouse.duckdb")) as connection:
        connection.execute("BEGIN TRANSACTION")
        try:
            rebuild_daily(connection, start, end)
            check_quality(connection)
            connection.execute("COMMIT")
        except Exception:
            connection.execute("ROLLBACK")
            raise
    return dict(status="rebuilt", start=str(start), end=str(end))
