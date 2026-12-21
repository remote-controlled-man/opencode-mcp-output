"""Export public usage fields and recompute the two-case paid replay offline."""

import argparse
from pathlib import Path

from tests.driver import parse
from .cache_cost import charge
from .demand import ENCODERS, count, wire
from .measure import check
from .records import read_records
from .usage import CASES, PLANS, steps, validate


def export(requests, log):
    rows = [parse(line) for line in requests.read_text().splitlines()]
    validate(rows)
    receipts = [r for r in map(parse, log.read_text().splitlines()) if "usage" in r]
    check(len(rows) == len(receipts), "Incomplete usage")
    data = {}
    for i, (case, plan, step, _) in enumerate(rows):
        entry = receipts[i]
        check([entry[x] for x in ("case", "plan", "step")] == [case, plan, step], "Wrong receipt")
        record = {k: entry["usage"][k] for k in ("model", "status", "input", "cached", "output")}
        if step + 1 < steps(plan):
            call = rows[i + 1][3]["input"][-2]
            record["script"] = {k: call[k] for k in ("name", "arguments", "input") if k in call}
        data[f"{case}.{plan}.{step}"] = record
    totals(data)
    for item in data.items():
        print(wire(item))


def totals(data):
    trials = read_records("cache")
    expected = {f"{c}.{p}.{i}" for c in CASES for p in PLANS for i in range(steps(p))}
    check(set(data) == expected, "Wrong replay steps")
    check(len({v["model"] for v in data.values()}) == 1, "Model changed")
    enc = ENCODERS["o200k_base"]
    result = {}
    for plan in PLANS:
        for case in CASES:
            calls = trials[f"{case}.{plan}.json"]["calls"]
            inputs = cached = output = adjusted = 0
            for i in range(steps(plan)):
                key = f"{case}.{plan}.{i}"
                row = data[key]
                check(row["status"] == "completed" and row["model"].startswith("gpt-5.5-"), key)
                check(all(type(row[k]) is int for k in ("input", "cached", "output")), key)
                check(0 <= row["cached"] <= row["input"] and 0 <= row["output"] <= 32, key)
                inputs += row["input"]
                cached += row["cached"]
                output += row["output"]
                if i == steps(plan) - 1:
                    check("script" not in row, key)
                    adjusted += row["output"]
                    continue
                script = row["script"]
                check(isinstance(script, dict), key)
                call = calls[2*i]
                payload = "input" if "input" in call else "arguments"
                value = call[payload]
                if i:
                    # Different OpenCode sessions have different references.
                    args = parse(value)
                    args["ref"] = parse(script[payload])["ref"]
                    value = wire(args)
                check(script == {"name": call["name"], payload: value}, key)
                adjusted += count(enc, call["name"]) + count(enc, value)
            result[f"{case}.{plan}"] = (steps(plan), inputs, cached, output, adjusted)
        result[plan] = tuple(map(sum, zip(*(result[f"{case}.{plan}"] for case in CASES))))
    result["all"] = tuple(map(sum, zip(*(result[p] for p in PLANS))))
    return result


def render(data):
    results = totals(data)
    model = next(iter(data.values()))["model"]
    print("# Responses API replay\n")
    print(f"Snapshot `{model}`. [Method](cache.md) · [Usage records](../evidence/usage.jsonl)\n")
    print("Cached tokens are part of input. Cold USD reprices the replay without hits. "
          "Adjusted output replaces intermediate replies with estimated scripted calls.\n")
    print("| Case and plan | Requests | Input | Cached | Output | Total | Cold USD | Replay USD "
          "| Adjusted output | Adjusted USD |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in [*PLANS, "all", *(f"{c}.{p}" for c in CASES for p in PLANS)]:
        n, inputs, cached, output, adjusted = results[name]
        print(f"| {name} | {n} | {inputs} | {cached} | {output} | {inputs+output} | "
              f"{charge(inputs, output, 0):.6f} | {charge(inputs, output, cached):.6f} | "
              f"{adjusted} | {charge(inputs, adjusted, cached):.6f} |")
    print("\n## Reprice first requests without any cache benefit\n")
    print("All later steps retain their observed hits. This changes only the price assumption.\n")
    print("| Plan | First-step cached tokens | Replay USD with first steps cold |")
    print("| --- | ---: | ---: |")
    for plan in PLANS:
        hits = sum(data[f"{c}.{plan}.0"]["cached"] for c in CASES)
        _, inputs, cached, output, _ = results[plan]
        print(f"| {plan} | {hits} | {charge(inputs, output, cached - hits):.6f} |")
    print("\n## Individual requests in replay order\n")
    print("| Case, plan and step | Input | Cached | Output | Replay USD |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for key, row in data.items():
        i, c, o = row["input"], row["cached"], row["output"]
        print(f"| {key} | {i} | {c} | {o} | {charge(i, o, c):.6f} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", nargs=2, metavar=("REQUESTS", "LOG"), type=Path)
    parser.add_argument("--records")
    args = parser.parse_args()
    if args.export:
        export(*args.export)
    else:
        render(read_records("usage", path=args.records))
