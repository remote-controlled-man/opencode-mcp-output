"""Compare paired GPT-5.5 sessions with the frozen local page-range study."""

import argparse
from random import Random
from statistics import median

from tests import driver
from .cache_cost import charge
from .choice import metrics
from .measure import check
from .records import read_records
from .scale import assess, fixture, wins

GRID = {
    1: (5, 10, 11, 12, 30, 100),
    10: (5, 10, 11, 12, 30, 50, 100),
    50: (5, 10, 12, 20, 22, 30, 50, 100),
    90: (10, 22, 30, 50, 100),
    100: (10, 30, 50, 100),
}


def schedule():
    pairs = [(k*1000, f) for f, sizes in GRID.items() for k in sizes]
    Random(29).shuffle(pairs)
    for i, (size, fraction) in enumerate(pairs):
        for plan in (("range", "eager") if i % 2 else ("eager", "range")):
            yield size, fraction, plan


def score(row):
    steps = row["steps"]
    rejected = row.get("rejected", False)
    read = row["plan"] == "range" and not rejected
    check(row["live"] is True and len(steps) == 1 + int(read), "Simulation or incorrect turn count")
    for i, s in enumerate(steps):
        check(s["model"].startswith("gpt-5.5-") and s["tier"] in ("default", None), "Model or tier")
        check(s["status"] in ("completed", "incomplete") and
              all(type(s[k]) is int and s[k] >= 0 for k in ("input", "cached", "output", "ms"))
              and s["cached"] <= s["input"] < 272000 and s["output"] <= 512, "Usage or status")
        check(("read" in s) == (read and i == 0), "Unexpected reader step")
    m = metrics([row])
    check(0 < m["api"] <= m["wall"] + 1, "Inconsistent wall time")
    m.update(cold=charge(m["inputs"], m["output"], 0), exact=False, tags=0)
    if rejected:
        check(row["plan"] == "range" and row["answer"] == "{}", "Invalid rejection")
        return m
    measured = assess(row)
    if read:
        action = row["capture"]["calls"][2]
        check(steps[0]["status"] == "completed" and steps[0]["read"] == driver.parse(action["arguments"]),
              "Unmatched selection")
    m["exact"] = measured["exact"] and steps[-1]["status"] == "completed"
    try:
        answer = driver.parse(row["answer"])
    except ValueError:
        return m
    if isinstance(answer, dict) and isinstance(answer.get("codes"), list):
        _, _, gold = fixture(row["size"], row["share"])
        m["tags"] = sum(type(a) is int and a == b for a, b in zip(answer["codes"], gold["codes"]))
    return m


def select(paired, decisions, plan):
    """Use the whole measured arm selected by the earlier local policy, including errors."""
    return [paired[s, f, decisions[s, f, plan] if plan in ("auto", "hint") else plan]
            for s, f, p in paired if p == "eager"]


def evaluate(records):
    check(list(records) == [f"{s}.{f}.{p}" for s, f, p in schedule()], "Trial coverage or order")
    paired, decisions = {}, {}
    local = read_records("scale")
    for key, row in records.items():
        size, share, plan = row["size"], row["share"], row["plan"]
        check(key == f"{size}.{share}.{plan}", "Trial identity")
        paired[size, share, plan] = score(row)
        if plan == "eager":
            for policy in ("auto", "hint"):
                prior = assess(local[f"{size}.{share}.{policy}"])
                check((prior["size"], prior["share"], prior["plan"]) == (size, share, policy),
                      "Policy identity")
                decisions[size, share, policy] = prior["route"]
    check(len({s["model"] for row in records.values() for s in row["steps"]}) == 1, "Model drift")
    totals = metrics(list(records.values()))
    check(totals["calls"] <= 90 and totals["usd"] <= 15, "Budget exceeded")
    return paired, decisions


def summarize(group):
    totals = {k: sum(r[k] for r in group) for k in
              ("exact", "tags", "calls", "reads", "tokens", "inputs", "cached", "output", "usd", "cold", "api", "wall")}
    return dict(totals, median=median(r["wall"] for r in group))


def render(records):
    paired, decisions = evaluate(records)
    keys = sorted(((s, f) for s, f, p in paired if p == "eager"), key=lambda key: key[::-1])
    tags = sum(f for s, f in keys)
    print("# GPT-5.5 page ranges · paired results\n")
    print("[Study design](live.md) · [Answers and usage in run order](../evidence/live.jsonl)\n")
    print("Eager and range are measured. Auto and hint reuse one of these two sessions per task "
          "according to earlier local decisions. Only the two measured arms contributed to spend. "
          "USD reflects reported cache hits. Cold USD reprices the same usage without discounts.\n")
    print("| Plan | Exact | Tags | Calls | Reads | Input | Cached | Output | Total | USD | Cold USD | "
          "API step s | Wall s | Median s |")
    print("| --- |" + " ---: |"*13)
    for plan in ("eager", "range", "auto", "hint"):
        m = summarize(select(paired, decisions, plan))
        print(f"| {plan} | {m['exact']}/{len(keys)} | {m['tags']}/{tags} | {m['calls']} | {m['reads']} "
              f"| {m['inputs']:,} | {m['cached']:,} | {m['output']:,} | {m['tokens']:,} | {m['usd']:.6f} "
              f"| {m['cold']:.6f} | {m['api']/1000:.3f} | {m['wall']/1000:.3f} | {m['median']/1000:.4f} |")
    total = summarize(paired.values())
    print(f"\nMeasured total across both arms · {total['calls']} requests · {total['tokens']:,} tokens · "
          f"${total['usd']:.6f} · {total['wall']/1000:.3f} s\n")
    print("## Range wins where both answers were exact\n")
    print("Each cell lists every tested size in thousands of tokens that favored a range. "
          "A dash means no qualifying win.\n")
    print("| Pages | Both exact | Fewer tokens | Lower cold USD | Lower USD | Faster |")
    print("| ---: | ---: | --- | --- | --- | --- |")
    for share, sizes in GRID.items():
        arms = {k: (paired[k*1000, share, "eager"], paired[k*1000, share, "range"]) for k in sizes}
        exact = sum(a["exact"] and b["exact"] for a, b in arms.values())
        winners = [", ".join(str(k) for k, (a, b) in arms.items() if wins(a, b, metric)) or "—"
                   for metric in ("tokens", "cold", "usd", "wall")]
        print(f"| {share}% | {exact}/{len(sizes)} | " + " | ".join(winners) + " |")
    print("\n## All pairs, including errors\n")
    print("Cells show eager / range. Tags count correct positions. Policy shows auto / hint "
          "with E for eager and R for range.\n")
    print("| Size | Pages | Exact | Tags | Total tokens | Cached input | USD | Cold USD | Wall s | Policy |")
    print("| ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |")
    for s, f in keys:
        e, r = paired[s, f, "eager"], paired[s, f, "range"]
        label = " / ".join("yes" if a["exact"] else "no" for a in (e, r))
        policy = " / ".join(decisions[s, f, p][0].upper() for p in ("auto", "hint"))
        print(f"| {s//1000}K | {f}% | {label} | {e['tags']} / {r['tags']} "
              f"| {e['tokens']:,} / {r['tokens']:,} | {e['cached']:,} / {r['cached']:,} "
              f"| {e['usd']:.6f} / {r['usd']:.6f} | {e['cold']:.6f} / {r['cold']:.6f} "
              f"| {e['wall']/1000:.3f} / {r['wall']/1000:.3f} | {policy} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="?")
    render(read_records("live", path=parser.parse_args().records))
