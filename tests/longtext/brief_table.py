"""Regenerate summary.csv with only the Python standard library."""

import csv
from collections import defaultdict
from pathlib import Path

COLUMNS = ["basic", "output", "definition", "carry", "correct", "wrong", "invalid"]
KEYS = ["full", *COLUMNS, "total", "steps", "fallback"]
MAIN = ("zh", "pdf", "mixed")
EXTRA = ("every4", "every2", "every1")


def require(test):
    if not test:
        raise ValueError("Inconsistent ledger")


def table():
    groups = defaultdict(list)
    refs = {}
    with Path("ledger.csv").open() as stream:
        for raw in csv.DictReader(stream):
            row = {
                k: int(v) if k in [*KEYS, "q", "version"] else v for k, v in raw.items()
            }
            mode, enc, policy = row["mode"], row["encoder"], row["policy"]
            require(row["total"] == sum(row[k] for k in COLUMNS))
            require(row["steps"] == 2 + len(row["reads"].split()))
            require(row["full"] == refs.setdefault((mode, enc, row["q"]), row["full"]))
            groups[enc, policy, mode].append(row)
            if mode in MAIN and policy != "available":
                groups[enc, policy, "main"].append(row)
    require(len(refs) == 720 and len(groups) == 78)
    for (enc, policy, mode), rows in groups.items():
        if policy == "available":
            require(len(rows) == 1 and rows[0]["q"] == 35)
            continue
        n = 3 if mode == "main" else 1
        require([r["q"] for r in rows] == list(range(1, 61)) * n)
        totals = {k: sum(r[k] for r in rows) for k in KEYS}
        alt = []
        if policy == "cli":
            for r in rows:
                if r["fallback"]:
                    alt.append(
                        r["total"] - groups[enc, "available", r["mode"]][0]["total"]
                    )
        stats = {}
        for start, end in [(1, 10), (51, 60)]:
            segment = [r for r in rows if start <= r["q"] <= end]
            for k in ("full", "total"):
                stats[f"{k}_{start}"] = (
                    f"{sum(r[k] for r in segment) / len(segment):.2f}"
                )
        yield {
            "encoder": enc,
            "policy": policy,
            "mode": mode,
            **totals,
            "fallback_delta": sum(alt) if policy == "cli" else "",
            "saved": totals["full"] - totals["total"],
            "pct": f"{100 * (1 - totals['total'] / totals['full']):.4f}",
            "losses": sum(r["total"] > r["full"] for r in rows),
            **stats,
        }


def controls():
    with Path("short.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    require(
        len(rows) == 36
        and all(
            r["full"] == r["total"]
            and int(r["max_chars"]) < 1024
            and r["questions"] == "60"
            for r in rows
        )
    )
    print("short", sum(int(r["full"]) for r in rows))
    with Path("checks.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == 21 and sum(int(r["unavailable"]) for r in rows) == 6)
    print("controls", sum(int(r["requests"]) for r in rows))


if __name__ == "__main__":
    controls()
    rows = list(table())
    with open("summary.csv", "w") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
