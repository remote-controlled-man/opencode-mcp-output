"""Offline accounting and constrained replay on released per-turn measurements."""

import json
import sys
from itertools import accumulate
from pathlib import Path

from .adaptive import Gate
from .adaptive_table import read, require, save
from .wave_sources import export
from .waves import cheapest, decide, flexible

CASES = ("s4", "s5", "s6", "wide6", "flat", "wideflat", "ordinary", "drift", "opaque")
EXTRA = {
    "flexflat": "flat",
    "flexwide": "wideflat",
    "flexdrift": "drift",
    "force5": "s5",
    "force6": "s6",
    "bestflat": "flat",
    "bestwide": "wideflat",
    "bestdrift": "drift",
}
CASES = (*CASES, *EXTRA, "wallet", "cash")
CONTROLS = {"control2211": 4, "control21111": 5, "control1": 6}
TRIALS = range(1, 4)
COST = ("basic", "output", "definition", "carry", "extra")
METRICS = (
    *COST,
    "full",
    "total",
    "active",
    "steps",
    "targets",
    "wrong",
    "invalid",
    "fallback_cost",
    "splits",
    "losses",
    "over",
    "credit",
    "reduced",
    "under",
    "guarded",
    "expanded",
    "costly",
    "lower",
)


def expected(case, q):
    if case == "ordinary":
        extra = [q - 2] if q % 12 == 0 else [-1] if q % 20 == 0 else []
        return extra + [q - 9]
    return [-1, q - 1, -1, q - 2, -1, q - 10]


def allowed(case, q):
    sizes = {4: [2, 2, 1, 1], 5: [2, 1, 1, 1, 1], 6: [1] * 6, 1: [6]}
    if case in CONTROLS:
        return sizes[CONTROLS[case]]
    if case == "ordinary":
        return [2]
    if case in ("wallet", "cash"):
        return sizes[6 if q < 41 else 1 if q < 51 else 4]
    if case in ("drift", "opaque"):
        return sizes[[1, 6, 4, 1, 5, 6][(q - 1) // 10]]
    return sizes[
        {"s4": 4, "s5": 5, "s6": 6, "wide6": 6, "flat": 1, "wideflat": 1}[case]
    ]


def verify(rows, case, t):
    budget = 0
    sizes = []
    deltas = []
    old = Gate("inline_retry")
    require(len(rows) == (90 if case == "s6" else 60))
    for q, row in enumerate(rows, 1):
        r = {
            k: int(row[k])
            for k in (
                "q",
                "active",
                "blocked",
                "steps",
                "full",
                "total",
                "balance",
                *COST,
            )
        }
        require(r["q"] == q and r["blocked"] == int(q == 35) and r["active"] in (0, 1))
        require(sum(r[k] for k in COST) == r["total"])
        require(all(r[k] >= 0 for k in COST) and r["full"] > 0 and r["output"] > 0)
        active = bool(r["active"])
        net = r["full"] - r["total"]
        require(budget + net == r["balance"])
        scenario = EXTRA.get(case, case)
        stages = allowed(scenario, q)
        expanded = lower = 0
        over = credit = reduced = under = guarded = 0
        if case in CONTROLS:
            require(case == "control" + row["width"] and int(row["trial"]) == t)
            require(
                row["policy"] == old.policy
                and row["pattern"] == "burst"
                and row["encoder"] == "o200k_base"
            )
            refs = list(map(int, row["reads"].split()))
            groups = stages if active else []
            compact = int(row["unit"]) - 256
            chosen = old.choose(compact + int(row["benefit"]) // 2, compact)
            require(active == (chosen and q not in (1, 35)))
            old.observe(0, active, len(groups), r["extra"], net)
        else:
            require(row["case"] == case and int(row["trial"]) == t)
            limits = [1] * 6 if case == "opaque" else stages
            require(
                json.loads(row["limits"]) == limits
                and json.loads(row["stages"]) == stages
            )
            large = scenario.startswith("wide") or (
                scenario in ("drift", "opaque") and (q - 1) // 10 % 2
            )
            require(int(row["scale"]) == 1 + int(large))
            a, b = int(row["base"]), int(row["compact"])
            require(2 * a + int(row["delta"]) + r["output"] == r["full"])
            require(int(row["size"]) > 0 and int(row["delta"]) > 0)
            item = max(sizes, default=0)
            source = max(deltas[-8:], default=0)
            require(source == int(row["source"]) and item == int(row["item"]))
            if case.startswith(("flex", "best")):
                choose_cap = cheapest if case.startswith("best") else flexible
                plan, cap = choose_cap(a, b, limits, source, item, budget)
                expanded = int(active and cap > 8192)
            else:
                plan = decide(
                    a, b, limits, source, item, 0 if case == "cash" else budget
                )
                cap = 8192
            require(int(row.get("cap", 8192)) == cap)
            require(
                plan.estimate == int(row["estimate"])
                and plan.available == int(row["available"])
            )
            require(list(plan.batches) == json.loads(row["forecast"]))
            require(
                active
                == (
                    q == 60
                    if case.startswith("force")
                    else q >= 11 and q != 35 and plan.take
                )
            )
            refs = json.loads(row["reads"])
            groups = json.loads(row["groups"])
            if active:
                # No subsequent stage may be dispatched with an earlier one.
                cuts = set(accumulate(groups))
                require(set(list(accumulate(stages))[:-1]) <= cuts)
                offset = 0
                for width in groups:
                    require(1 <= width <= 6)
                    chunk = refs[offset : offset + width]
                    require(sum(sizes[i - 1] if i > 0 else item for i in chunk) <= cap)
                    offset += width
                over = int(r["extra"] > plan.estimate)
                under = plan.estimate - r["extra"]
                credit = int(
                    plan.estimate > 2 * (a - b) and not case.startswith("force")
                )
                lower = int((2 + len(groups)) * b > r["full"])
                reduced = int(len(plan.batches) > len(groups))
            elif q >= 11 and q != 35:
                guarded = int(plan.estimate > plan.available)
            deltas.append(int(row["delta"]))
            sizes.append(int(row["size"]))
        require(
            refs == (expected(case, q) if active else [])
            and all(v == -1 or 0 < v < q for v in refs)
        )
        require(sum(groups) == len(refs) and r["steps"] == 2 + len(groups))
        require(active == bool(r["definition"]) == bool(r["extra"]))
        if not active:
            require(net == -r["carry"])
        budget += net
        yield {
            **r,
            "targets": int(active),
            "expanded": expanded,
            "costly": int(active and net < 0),
            "lower": lower,
            "wrong": sum(v > 0 for v in refs[:-1]),
            "invalid": refs.count(-1),
            "fallback_cost": r["carry"] if not active else 0,
            "splits": max(0, len(groups) - len(stages)),
            "losses": int(net < 0),
            "over": over,
            "credit": credit,
            "reduced": reduced,
            "under": under,
            "guarded": guarded,
            "net": net,
        }


def trial_record(rows, case, t, n):
    subset = rows[:n]
    require(len(subset) == n)
    vals = {k: sum(r[k] for r in subset) for k in METRICS}
    net = vals["full"] - vals["total"]
    return {
        "case": case,
        "n": n,
        "trial": t,
        **vals,
        "net": net,
        "pct": round(100 * net / vals["full"], 6),
        "first": next((r["q"] for r in subset if r["active"]), 0),
        "min_balance": min(r["balance"] for r in subset),
        "worst": min(r["net"] for r in subset),
    }


def trials(data, controls):
    for records, cases in ((data, CASES), (controls, CONTROLS)):
        require(len(records) == sum(90 if c == "s6" else 60 for c in cases) * 3)
        for case in cases:
            for t in TRIALS:
                subset = [
                    r for r in records if r["case"] == case and int(r["trial"]) == t
                ]
                checked = list(verify(subset, case, t))
                yield trial_record(checked, case, t, 60)
                if case == "s6":
                    yield trial_record(checked, case, t, 90)


def summary(trials):
    for case, n in dict.fromkeys((r["case"], r["n"]) for r in trials):
        group = [r for r in trials if r["case"] == case and r["n"] == n]
        require(len(group) == 3)
        vals = {k: sum(r[k] for r in group) for k in (*METRICS, "net")}
        yield {
            "case": case,
            "n": n,
            **vals,
            "pct": round(100 * vals["net"] / vals["full"], 5),
            "low": min(r["pct"] for r in group),
            "high": max(r["pct"] for r in group),
            **{k: min(r[k] for r in group) for k in ("first", "min_balance", "worst")},
        }


def gather(dest):
    data = []
    controls = []
    for t in TRIALS:
        for case in CASES:
            for row in read(f"{case}-{t}/cost.csv"):
                row.setdefault("cap", "8192")
                data.append(row)
        for case in CONTROLS:
            for r in read(f"{case}-{t}/cost.csv"):
                extra = sum(int(r.pop(k)) for k in ("correct", "wrong", "invalid"))
                controls.append({"case": case, "trial": t, **r, "extra": extra})
    save(dest / "ledger.csv", data)
    save(dest / "controls.csv", controls)


if __name__ == "__main__":
    path = Path(".")
    assemble = len(sys.argv) > 1
    if assemble:
        require(len(sys.argv) == 3 and sys.argv[1] == "--assemble")
        path = Path(sys.argv[2])
        path.mkdir(parents=True, exist_ok=True)
        gather(path)
    export(path, assemble)
    steps = list(trials(read(path / "ledger.csv"), read(path / "controls.csv")))
    save(path / "trials.csv", steps)
    save(path / "results.csv", list(summary(steps)))
