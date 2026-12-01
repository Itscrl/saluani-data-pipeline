"""Command-line entry points; all state paths are explicit and local."""
import argparse
import json
from pathlib import Path

import duckdb

from .fixtures import write_fixture
from .pipeline import BatchRejected, backfill, run
from .warehouse import sql_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    generate = sub.add_parser("fixtures")
    generate.add_argument("output", type=Path)
    ingest = sub.add_parser("run")
    ingest.add_argument("source", type=Path)
    ingest.add_argument("--state", type=Path, default=Path("data/local"))
    demo = sub.add_parser("demo")
    demo.add_argument("--state", type=Path, default=Path("data/demo"))
    rebuild = sub.add_parser("backfill")
    rebuild.add_argument("--state", type=Path, required=True)
    rebuild.add_argument("--start", required=True)
    rebuild.add_argument("--end", required=True)
    report = sub.add_parser("report")
    report.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "fixtures":
            result = dict(source=str(write_fixture(args.output)))
        elif args.command == "run":
            result = run(args.source, args.state)
        elif args.command == "demo":
            fixture = args.state / "synthetic.jsonl"
            if not fixture.exists():
                write_fixture(fixture)
            result = run(fixture, args.state)
        elif args.command == "backfill":
            result = backfill(args.state, args.start, args.end)
        else:
            with duckdb.connect(str(args.state / "warehouse.duckdb"), read_only=True) as connection:
                cursor = connection.execute(sql_file("analysis.sql"))
                names = [x[0] for x in cursor.description]
                result = [dict(zip(names, row)) for row in cursor.fetchall()]
        print(json.dumps(result, default=str, indent=2))
    except BatchRejected as error:
        print(json.dumps(error.report, indent=2))
        raise SystemExit(1) from None
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
