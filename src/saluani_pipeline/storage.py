"""Raw source preservation and transaction-independent run evidence."""
import hashlib
import json
from pathlib import Path


def preserve_raw(source, state):
    content = Path(source).read_bytes()
    if len(content) > 10 * 1024 * 1024:
        raise ValueError("Batch exceeds 10 MiB limit")
    digest = hashlib.sha256(content).hexdigest()
    target = Path(state) / "raw" / f"{digest}.jsonl"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if target.read_bytes() != content:
            raise ValueError("Raw content hash collision or damaged archive")
    else:
        with target.open("xb") as output:
            output.write(content)
    return content, digest


def parse_batch(content):
    try:
        lines = content.decode("utf-8").splitlines()
    except UnicodeError:
        return [], [{"row": None, "reason": "Source must be UTF-8"}]
    rows, errors = [], []
    for number, line in enumerate(lines, 1):
        try:
            rows.append((number, json.loads(line)))
        except (ValueError, TypeError):
            errors.append({"row": number, "reason": "Malformed or empty JSONL row"})
    if not lines:
        errors.append({"row": None, "reason": "Empty batch"})
    return rows, errors


def write_report(state, report, errors):
    folder = Path(state) / "runs"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / f"{report['run_id']}.json").open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2)
        output.write("\n")
    if errors:
        folder = Path(state) / "quarantine"
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / f"{report['run_id']}.json").open("x", encoding="utf-8") as output:
            json.dump({"source_sha256": report["source_sha256"], "errors": errors}, output, indent=2)
            output.write("\n")
