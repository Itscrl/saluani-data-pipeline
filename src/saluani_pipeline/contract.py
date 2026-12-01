"""Validate and normalize source records before any warehouse mutation."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

CATALOG = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))
FIELDS = frozenset("event_id business_id market_id product_id unit_code event_type quantity occurred_at received_at source_batch_id".split())
SIGNS = {"opening": 1, "receipt": 1, "sale": -1, "transfer_out": -1, "loss": -1, "adjustment": 1}
KEYS = {"business_id": {x["business_id"] for x in CATALOG["businesses"]},
        "market_id": {x["market_id"] for x in CATALOG["markets"]},
        "product_id": {x["product_id"] for x in CATALOG["products"]}}
UNITS = {x["product_id"]: x["unit_code"] for x in CATALOG["products"]}


def normalize(row):
    if not isinstance(row, dict) or set(row) != FIELDS:
        raise ValueError("Expected exactly the documented event fields")
    result = dict(row)
    for field in ("event_id", "business_id", "market_id", "product_id", "source_batch_id"):
        value = result[field]
        if not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > 80:
            raise ValueError(f"Invalid required key: {field}")
        if field in KEYS and value not in KEYS[field]:
            raise ValueError(f"Unknown dimension key: {field}")
    unit = result["unit_code"]
    if not isinstance(unit, str):
        raise ValueError("Invalid unit")
    result["unit_code"] = {"KG": "kg", "kilogram": "kg"}.get(unit, unit)
    if result["unit_code"] != UNITS[result["product_id"]]:
        raise ValueError("Product/unit relationship mismatch")
    kind = result["event_type"]
    if not isinstance(kind, str) or kind not in SIGNS:
        raise ValueError("Unknown movement type")
    try:
        quantity = Decimal(str(result["quantity"]))
    except (InvalidOperation, ValueError):
        raise ValueError("Invalid quantity") from None
    if not quantity.is_finite() or not quantity or abs(quantity) >= Decimal("1000000000"):
        raise ValueError("Quantity must be finite, nonzero and within the contract limit")
    if quantity.as_tuple().exponent < -3 or (kind != "adjustment" and quantity < 0):
        raise ValueError("Quantity precision or sign is invalid")
    result["quantity"] = format(quantity.quantize(Decimal("0.001")), "f")
    for field in ("occurred_at", "received_at"):
        try:
            value = datetime.fromisoformat(result[field])
        except (TypeError, ValueError):
            raise ValueError(f"Invalid timestamp: {field}") from None
        if value.utcoffset() is None:
            raise ValueError(f"Timestamp requires an offset: {field}")
        result[field] = value.astimezone(timezone.utc).isoformat()
    if result["received_at"] < result["occurred_at"]:
        raise ValueError("received_at precedes occurred_at")
    return result


def fingerprint(event):
    movement = {k: v for k, v in event.items() if k not in ("received_at", "source_batch_id")}
    return hashlib.sha256(json.dumps(movement, sort_keys=True).encode()).hexdigest()


def reporting_date(event):
    return datetime.fromisoformat(event["occurred_at"]).astimezone(ZoneInfo("Asia/Manila")).date()
