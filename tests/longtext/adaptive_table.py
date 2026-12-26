"""Recompute all totals from the released CSV files with the standard library."""

import csv
import itertools
from collections import defaultdict
from pathlib import Path

COSTS = ["basic", "output", "definition", "carry", "correct", "wrong", "invalid"]
NAMES = ["mode", "encoder", "pattern", "policy"]
MEASURES = [*COSTS, "steps", "active", "blocked", "full", "total"]


def require(ok):
    if not ok:
        raise ValueError("Inconsistent experiment inputs")


def read(path):
    with Path(path).open() as stream:
        return list(csv.DictReader(stream))


def save(path, rows):
    with Path(path).open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summary(rows, *, retry=False, guard=False):
    keys = ["source", *NAMES] if retry else NAMES
    groups = defaultdict(list)
    matched = {}
    for row in rows:
        key = tuple(row[k] for k in keys)
        values = {k: int(row[k]) for k in [*MEASURES, "q", "balance"]}
        require(values["total"] == sum(values[k] for k in COSTS))
        refs = row["reads"].split()
        require(
            values["steps"] == 2 + len(refs) and not (refs and not values["active"])
        )
        require(not (values["active"] and values["blocked"]))
        require(all(int(t) == -1 or 0 < int(t) < values["q"] for t in refs))
        if retry:
            probe = int(row["probe"])
            require(0 <= probe <= values["active"] <= 1)
            require(not probe or row["policy"].endswith("retry"))
            values["probe"] = probe
        if row.get("source", "replay") == "replay" and row["policy"] != "live":
            require(
                values["full"]
                == matched.setdefault(
                    (row["mode"], row["encoder"], values["q"]), values["full"]
                )
            )
        groups[key].append(values)
    require(
        len(groups) == (959 if guard else 726 if retry else 404) and len(matched) == 480
    )
    for key, path in groups.items():
        live = retry and not guard and key[0] != "replay"
        require([x["q"] for x in path] == list(range(1, 91 if live else 61)))
        balance = 0
        for x in path:
            balance += x["full"] - x["total"]
            require(x["balance"] == balance)
        totals = {k: sum(x[k] for x in path) for k in MEASURES}
        tail = path[-10:]
        yield {
            **dict(zip(keys, key, strict=True)),
            **(retry_metrics(path) if retry else {}),
            **totals,
            "saved": balance,
            "pct": f"{100 * balance / totals['full']:.5f}",
            "losses": sum(x["total"] > x["full"] for x in path),
            "switches": sum(
                a["active"] and not b["active"] for a, b in itertools.pairwise(path)
            ),
            "fallback_carry": sum(x["carry"] for x in path if not x["active"]),
            "correct_count": sum(x["correct"] > 0 for x in path),
            "wrong_count": sum(x["wrong"] > 0 for x in path),
            "invalid_count": sum(x["invalid"] > 0 for x in path),
            "tail_pct": f"{100 * (1 - sum(x['total'] for x in tail) / sum(x['full'] for x in tail)):.5f}",
        }


def retry_metrics(path):
    probes = [x for x in path if x["probe"]]
    return {
        "probes": len(probes),
        "probe_extra": sum(x["correct"] + x["wrong"] + x["invalid"] for x in probes),
        "probe_saved": sum(x["full"] - x["total"] for x in probes),
        "min_balance": min(x["balance"] for x in path),
        "negative_prefixes": sum(x["balance"] < 0 for x in path),
        "balance60": path[59]["balance"],
        "reentries": sum(
            not a["active"] and b["active"] for a, b in itertools.pairwise(path)
        )
        - int(any(x["active"] for x in path)),
    }


def collect():
    if Path("cost-zh.csv").is_file():
        modes = ("zh", "pdf", "mixed", "every1")
        save(
            "ledger.csv",
            [r for m in modes for r in read(f"cost-{m}.csv")]
            + [
                r
                for m in ("zh", "pdf", "mixed", "zh3")
                for r in read(f"final-{m}/cost.csv")
            ],
        )
        save(
            "checks.csv", [r for n in (4, 5, 6) for r in read(f"attempt{n}/checks.csv")]
        )
    checked = read("checks.csv")
    require(len(checked) == 78)
    for label in ("o200k_base", "cl100k_base"):
        rows = [r for r in checked if r["encoder"] == label and r["save"] == "1"]
        require(
            len(rows) == 30
            and sum(int(x["exact"]) for x in rows) == 15
            and sum(int(x["refused"]) for x in rows) == 15
        )
        require(
            all(
                int(x["requests"]) == 2 + int(x["exact"]) + int(x["refused"])
                for x in checked
            )
        )
    save("summary.csv", list(summary(read("ledger.csv"))))


if __name__ == "__main__":
    collect()
