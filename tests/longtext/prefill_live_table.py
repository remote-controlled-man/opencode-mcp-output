"""Audit complete paired trials without calling an endpoint."""

from pathlib import Path
from statistics import median

from tests.driver import parse

from .adaptive_table import require, save
from .cache_cost import charge
from .prefill_live import BUDGET, LIMIT, TASKS


def aggregate(rows):
    steps = [s for r in rows for s in r["steps"]]
    inputs, cached, outputs = [
        sum(s[k] for s in steps) for k in ("input", "cached", "output")
    ]
    return {
        "answers": len(rows),
        "correct": sum(r["correct"] for r in rows),
        "current": sum(r["current"] for r in rows),
        "attempts": sum(r["attempt"] for r in rows),
        "reads": sum(bool(r["read"]) for r in rows),
        "silent": sum(not r["attempt"] and not r["correct"] for r in rows),
        "calls": len(steps),
        "input": inputs,
        "cached": cached,
        "output": outputs,
        "tokens": inputs + outputs,
        "hit_pct": f"{100 * cached / inputs:.4f}",
        "hit_calls": sum(s["cached"] > 0 for s in steps),
        "usd": f"{charge(inputs, outputs, cached):.7f}",
        "cold_usd": f"{charge(inputs, outputs, 0):.7f}",
        "ms": sum(r["ms"] for r in rows),
        "median_ms": median(r["ms"] for r in rows),
        "request_ms": sum(s["ms"] for s in steps),
    }


def verify(rows):
    require(0 < len(rows) <= 2 * len(TASKS) and len(rows) % 2 == 0)
    for i, row in enumerate(rows):
        task = TASKS[i // 2]
        arm = ("full", "selective")[(i + i // 2) % 2]
        require(row["label"] == task.label and row["arm"] == arm)
        predicted = row["observed"]
        require(not row["correct"] or predicted == [*task.wanted, 6])
        require(row["current"] == bool(predicted and predicted[-1] == 6))
        require(row["attempt"] == bool(row["read"] or row["denied"]))
        require(len(row["steps"]) == 1 + bool(row["read"]))
        tags = row["early"] + row["read"]
        require(len(tags) == len(set(tags)) and set(tags) <= set(range(2, 6)))
        if arm == "full":
            require(not tags and not row["attempt"])
        require(sum(s["ms"] for s in row["steps"]) <= row["ms"] + 1)
        for step in row["steps"]:
            require(
                step["model"].startswith("gpt-5.5")
                and 0 <= step["cached"] <= step["input"]
                and 0 <= step["output"] <= 512
            )
    totals = aggregate(rows)
    require(totals["calls"] <= LIMIT and float(totals["usd"]) <= BUDGET)


def summarize(rows):
    verify(rows)
    result = []
    for scope in ("all", "reversible", "reference"):
        for arm in ("full", "selective"):
            group = [
                r
                for i, r in enumerate(rows)
                if r["arm"] == arm
                and (scope == "all" or TASKS[i // 2].pointer == (scope == "reference"))
            ]
            if group:
                result.append({"scope": scope, "arm": arm, **aggregate(group)})
    return result


def check_journal(steps, journal):
    require(len(journal) == 2 * len(steps))
    spent = 0
    for index, step in enumerate(steps):
        hold, settled = journal[2 * index : 2 * index + 2]
        require(hold["attempt"] == settled["attempt"] == index + 1)
        require(hold["state"] == "reserved" and settled["state"] == "complete")
        require(spent < hold["committed"] <= BUDGET)
        spent += charge(step["input"], step["output"], step["cached"])
        require(spent <= hold["committed"] and abs(settled["committed"] - spent) < 1e-9)


if __name__ == "__main__":
    rows = [parse(line) for line in Path("answers.jsonl").read_text().splitlines()]
    journal = [
        parse(line) for line in Path("reservations.jsonl").read_text().splitlines()
    ]
    check_journal([s for row in rows for s in row["steps"]], journal)
    save("summary.csv", summarize(rows))
