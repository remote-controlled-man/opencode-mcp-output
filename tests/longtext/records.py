"""One JSON line per sample, without any user session, provider headers or logs."""

import json
import sys
from pathlib import Path

from tests.driver import parse

EVIDENCE = Path(__file__).resolve().parents[2] / "evidence"


def read_records(study):
    records = {}
    for line in (EVIDENCE / f"{study}.jsonl").read_text().splitlines():
        name, record = parse(line)
        if name in records:
            raise ValueError(f"Duplicate record {name}")
        records[name] = record
    return records


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for source in sorted(root.glob("*.json")):
        print(
            json.dumps(
                [source.name, parse(source.read_text())], ensure_ascii=False, separators=(",", ":")
            )
        )
