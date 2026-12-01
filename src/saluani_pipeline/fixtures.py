"""Generate a tiny deterministic ledger with hand-calculated balances."""
import json
from pathlib import Path
import random


def events():
    rng = random.Random(7)
    movements = [
        (1, "P001", "kg", "opening", "100"), (1, "P001", "kg", "sale", "30"),
        (2, "P001", "kg", "receipt", "25"), (2, "P001", "kg", "sale", "40"),
        (2, "P001", "kg", "loss", "5"), (3, "P001", "kg", "adjustment", "-2"),
        (1, "P002", "crate", "opening", "10"), (1, "P002", "crate", "sale", "2"),
        (2, "P002", "crate", "sale", "3"), (3, "P002", "crate", "receipt", "5"),
    ]
    return [dict(event_id=f"E{i:03}", business_id="B001", market_id="M001", product_id=product,
                 unit_code=unit, event_type=kind, quantity=quantity,
                 occurred_at=f"2026-11-{day:02}T10:00:00+08:00",
                 received_at=f"2026-11-{day:02}T10:{rng.randrange(1, 59):02}:00+08:00",
                 source_batch_id="synthetic-001")
            for i, (day, product, unit, kind, quantity) in enumerate(movements, 1)]


def write_fixture(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as output:
        for event in events():
            output.write(json.dumps(event, sort_keys=True) + "\n")
    return path
