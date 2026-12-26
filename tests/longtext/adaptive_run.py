"""Price matched complete frames. An oracle chooses tasks, never the gate's actions."""

import csv
import json
import sys
from pathlib import Path
from random import Random

from .adaptive import Gate
from .brief_cli import snapshot
from .brief_meter import ENCODERS, charge, clean, inspect, length, plan, price
from .measure import check

WORK = (
    "script",
    "each",
    "wrong",
    "rise",
    "fall",
    "switch",
    "triple",
    "7021",
    "7022",
    "7023",
    "recovery",
    "cycles",
    "17231",
    "17232",
    "17233",
    "late",
    "burst",
)
POLICY = (
    "always",
    "retry",
    "three_retry",
    "budget_retry",
    "inline",
    "inline_retry",
    "six_retry",
)


def share(frame, eligible):
    # Only previously inspected, trusted and still permitted source pairs.
    first = {}
    items = list(frame["input"])
    for i, result in enumerate(items):
        if (
            i == 0
            or result.get("type") != "function_call_output"
            or result.get("call_id") not in eligible
        ):
            continue
        call = items[i - 1]
        text = result["output"]
        if (
            call.get("type") != "function_call"
            or call["call_id"] != result["call_id"]
            or not isinstance(text, str)
            or not 1024 <= len(text)
            or len(text.encode()) > 64000
        ):
            continue
        k = (call["name"], call["arguments"], text)
        if k in first:
            items[i] = {
                **result,
                "output": json.dumps(
                    {"identical_text_from": first[k]}, separators=(",", ":")
                ),
            }
        else:
            first[k] = call["call_id"]
    return {**frame, "input": items}


def markers(frames):
    return sum(
        1
        for f in frames[:1]
        for x in f["input"]
        if x.get("type") == "function_call_output"
        and str(x.get("output")).startswith('{"identical_text_from":')
    )


def workload(row, pattern):
    q = row["turn"]
    if pattern == "script":
        return row["read"]
    if q == 1 or row["deny"]:
        return []
    target = max(1, q - 10)
    if pattern == "burst":
        return [-1, q - 1, -1, q - 2, -1, target] if q >= 4 else []
    if pattern == "late":
        return [-1, q - 1, target] if q >= 45 else []
    if pattern in ("recovery", "cycles"):
        high = q <= 20 if pattern == "recovery" else (q - 1) // 15 % 2 == 0
        if high and q >= 3:
            return [-1, q - 1, target]
        return [target] if high or not q % 10 else []
    if pattern.isdigit():
        seed = int(pattern)
        high = Random(seed * 100 + ((q - 1) // 10)).choice([False, True])
        weights = (5, 15, 50, 30) if high else (70, 20, 8, 2)
        count = Random(seed * 1000 + q).choices(range(4), weights)[0]
        if not count:
            return []
        return [-1, q - 1, target][-min(count, 1 if q == 2 else 3) :]
    if pattern == "each":
        return [target]
    high = (
        pattern in ("wrong", "triple")
        or (pattern == "rise" and q > 30)
        or (pattern == "fall" and q <= 30)
        or (pattern == "switch" and ((q - 1) // 10) % 2)
    )
    if not high:
        return [target] if not q % 10 else []
    if q == 2:
        return [1]
    return ([-1] if pattern == "triple" else []) + [q - 1, target]


def route(
    row, pattern, gate, previous, source, short, label, compressed, control, full
):
    q = row["turn"]

    # Construct only first requests before asking the gate. No demand for a full step is sampled.
    def first(f, denied):
        frames, _ = plan([f], q, 0, previous, source, short, denied, wanted=[])
        return charge(frames[0], label)

    offer = first(compressed[0], False)
    shared = gate.policy in ("inline", "inline_retry", "six_retry") and not row["deny"]
    fallback = (
        [share(f, {x["call_id"] for x in source[:-1]}) for f in control]
        if shared
        else control
    )
    whole = first(fallback[0], True)
    chosen = gate.choose(whole, offer) and q > 1 and not row["deny"]
    wanted = workload(row, pattern) if chosen else []
    frames, reads = plan(
        compressed if chosen else fallback,
        q,
        0,
        previous,
        source,
        short,
        not chosen,
        wanted=wanted,
    )
    check(reads == wanted, "Lost read")
    if gate.policy == "always" and pattern == "script":
        check(frames == [y for _, y in row["steps"]], "Actual CLI trajectory mismatch")
    if not chosen:
        check(
            clean(frames[0]) == fallback[0] and clean(frames[1]) == fallback[1],
            "Incomplete fallback",
        )
    for request, target in zip(frames[2:], reads, strict=True):
        pair = request["input"][-2:]
        if target > 0:
            src = source[target - 1]
            check(
                pair[1]["output"] == src["output"]
                and json.loads(pair[0]["arguments"])["ref"]
                == snapshot(short[src["call_id"]]),
                "Wrong source",
            )
        else:
            check(pair[1]["output"] == "Snapshot unavailable", "Invalid reference")
    if (
        q in (7, 35, 60)
        and gate.policy in ("three_retry", "inline_retry")
        and pattern in ("wrong", "script")
    ):
        for frame in frames:
            check(
                charge(frame, label) == length(frame, ENCODERS[label]), "Count mismatch"
            )
    total = price(frames, reads, label)
    extra = sum(total[k] for k in ("correct", "wrong", "invalid"))
    gate.observe(
        charge(control[1], label) - charge(control[0], label),
        chosen,
        len(reads),
        extra,
        full - total["total"],
    )
    return {
        "encoder": label,
        "pattern": pattern,
        "policy": gate.policy,
        "q": q,
        "active": int(bool(chosen)),
        "probe": int(bool(chosen and gate.probe)),
        "blocked": int(bool(row["deny"])),
        "reserve": gate.reserve,
        "markers": markers(frames) if shared and not chosen else 0,
        "unit": gate.unit,
        "benefit": gate.benefit,
        "risk": round(gate.risk, 5),
        "steps": len(frames),
        "reads": " ".join(map(str, reads)),
        "full": full,
        **total,
        "balance": gate.balance,
    }


def ledger(mode):
    known, summaries = {}, {}
    sources = []
    paths = {
        (label, pattern, policy): (Gate(policy), {})
        for label in ENCODERS
        for pattern in WORK
        for policy in POLICY
    }
    for q in range(1, 61):
        row = json.loads(Path(f"run-{mode}/{q}.json").read_text())
        inspect(row, known, summaries)
        check(row["cap"] is None and q == row["turn"], "Changed session")
        raw, after = zip(*row["steps"], strict=True)
        sources.append(raw[1]["input"][-1])
        short = dict(summaries.values())
        control = [clean(f) for f in raw[:2]]
        compressed = [clean(f, True) for f in after[:2]]
        full = {l: price(control, [], l)["total"] for l in ENCODERS}
        for (label, pattern, _), (gate, state) in paths.items():
            yield {
                "mode": mode,
                **route(
                    row,
                    pattern,
                    gate,
                    state,
                    sources,
                    short,
                    label,
                    compressed,
                    control,
                    full[label],
                ),
            }
        if not q % 10:
            print(mode, q, flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]
    with open(f"cost-{mode}.csv", "x") as stream:
        for row in ledger(mode):
            if not stream.tell():
                writer = csv.DictWriter(stream, fieldnames=row, lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
