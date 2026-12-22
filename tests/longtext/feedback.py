"""Audit the paired routing study and regenerate its tables without an API key."""

import argparse
import hashlib
import json
from itertools import cycle, permutations
from math import ceil
from random import Random

from tests import driver
from . import choice
from .cache_cost import charge
from .demand import READER, wire
from .measure import check
from .records import read_records

PLANS = ("eager", "directory", "feedback")
POLICY = {"expectedFraction": 0.1, "maxStepMs": 4000}
PAGES = {"pdf-open": 18, "pdf-late": 48}


def stamps(pages):
    return Random(pages).sample(range(1000, 10000), pages)


TASKS = dict(choice.TASKS)
for case, pages in PAGES.items():
    index = 0 if case == "pdf-open" else pages - 2
    TASKS[case] = dict(tool="reader.read_pdf_as_text", mode="direct",
                       question=f"Give the original page count (total) and the Dispatch number printed "
                                f"at the foot of page {index+1} (dispatch). Use integers.",
                       gold={"total": pages, "dispatch": stamps(pages)[index]})


def schedule():
    for name, plans in zip(TASKS, cycle(permutations(PLANS))):
        for plan in plans:
            yield name, plan


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def hit_fraction(row):
    source = row["steps"][0]
    signal = row["signal"]
    check(signal["input"] == source["input"] - source["cached"] and
          signal["cache"] == {"read": source["cached"], "write": 0} and
          type(signal["ms"]) is int and signal["ms"] > 0 and source["input"] > 0,
          "Host usage disagrees with the source step")
    return source["cached"] / source["input"]


def use_directory(saving, hit, ms, limit=POLICY["maxStepMs"]):
    return ms <= limit and saving > 49152 * (1 - .8 * hit)


def invalid_root_range(step, ref):
    q = step.get("read", {})
    return (bool(ref) and q.get("ref") == ref and q.get("path") == "" and set(q) == {"ref", "path", "start", "count"}
            and type(q["start"]) is int and q["start"] >= 0 and type(q["count"]) is int and q["count"] > 0
            and driver.parse(step["result"]) ==
            {"error": {"type": "unknown", "message": "Invalid array range"}, "content": []})


def audit(name, row, original, directory):
    steps = row["steps"]
    check(digest(original) == row["sourceHash"] and len(steps) in (2, 3), "Source or turn count")
    first = steps[0]
    check(first["status"] == "completed" and first["tier"] in (None, "default") and
          "read" not in first and "result" not in first and
          all(type(s[k]) is int and s[k] >= 0 for s in steps for k in ("ms", "input", "cached", "output"))
          and all(s["cached"] <= s["input"] < 272000 and s["output"] <= 512 for s in steps),
          "Usage or calibration")
    hit_fraction(row)
    check(0 < sum(s["ms"] for s in steps) <= row["ms"] + 2, "Invalid time")
    # Reuse the original six-task checks for contents, previews and read replies.
    view = driver.parse(row["initial"])
    rejected = len(steps) == 3 and invalid_root_range(steps[1], view.get("ref"))
    if rejected:
        check(directory and isinstance(original, dict) and steps[1]["status"] == "completed"
              and steps[1]["tier"] in (None, "default"), "Unexplained failed range")
    choice.audit(dict(row, source=original, steps=steps[2 if rejected else 1:]), name,
                 "adaptive" if directory else "eager")
    if view.get("$mcpOutput") == "full_text/v1":
        if view["from"] == "lines":
            text = view["join"].join(line["text"] for line in original["lines"])
        else:
            gaps = view["gaps"]
            check(len(gaps) == len(original["pages"]) + 1, name)
            text = "".join(gaps[i] + page["text"] for i, page in enumerate(original["pages"])) + gaps[-1]
        check(text == original["full_text"], "Reconstruction failed")


def savings(data, name):
    eager, directory = [data[name + "." + plan] for plan in PLANS[:2]]
    predicted = ceil(eager["sourceBytes"] * POLICY["expectedFraction"])
    check(predicted <= 524288, "Read would need chunks")
    return eager["visibleBytes"] - 2 * directory["visibleBytes"] - predicted


def verify(data):
    check(list(data) == [n + "." + p for n, p in schedule()], "Missing or reordered sessions")
    check(len({s["model"] for row in data.values() for s in row["steps"]}) == 1, "Model changed")
    for name, plan in schedule():
        row = data[name + "." + plan]
        eager = data[name + ".eager"]
        original = eager["source"]
        if name in PAGES:
            check(original["total_pages"] == len(original["pages"]) == PAGES[name] and
                  all(page["text"].rstrip().endswith(f"Dispatch {stamp}") for page, stamp in
                      zip(original["pages"], stamps(PAGES[name]), strict=True)), "Dispatch fixture")
        check(row["sourceBytes"] == eager["sourceBytes"] and 0 < row["visibleBytes"] <= 1048576, name)
        if not name.startswith("ocr"):
            check(row["sourceBytes"] == len(wire(original).encode()) and
                  row["visibleBytes"] == len(row["initial"].encode()), "Byte counts")
        directory = plan == "directory" and name != "read-zh"
        if plan == "feedback":
            directory = use_directory(savings(data, name), hit_fraction(row), row["signal"]["ms"])
        audit(name, row, original, directory)
    m = choice.metrics(list(data.values()))
    check(m["calls"] <= 72 and m["usd"] <= 8, "Budget exceeded")


def passed(name, row):
    return row["steps"][-1]["status"] == "completed" and choice.correct(row["answer"], TASKS[name]["gold"])


def route(row):
    return "directory" if driver.parse(row["initial"]).get("$mcpOutput") == READER else "eager"


def summary(data, keys, label):
    rows = [data[k] for k in keys]
    m = choice.metrics(rows)
    exact = sum(passed(k.split(".")[0], data[k]) for k in keys)
    cold = charge(m["inputs"], m["output"], 0)
    print(f"| {label} | {exact}/{len(keys)} | {m['calls']} | {m['reads']} | {m['inputs']:,} "
          f"| {m['cached']:,} | {m['output']:,} | {m['tokens']:,} | {m['usd']:.6f} | {cold:.6f} "
          f"| {m['api']/1000:.3f} | {m['wall']/1000:.3f} | {m['median']/1000:.4f} |")


def replay(pairs, observations, limit):
    for hit, ms in observations:
        for saving, eager, selected in pairs:
            take = saving > 49152 if limit is None else use_directory(saving, hit, ms, limit)
            yield selected if take else eager


def sensitivity(data):
    from . import live

    paired, decisions = live.evaluate(read_records("live"))
    observations = [(hit_fraction(row), row["signal"]["ms"]) for row in data.values()]
    pairs = []
    for size, share, plan in paired:
        if plan != "eager":
            continue
        doc, _, _ = live.fixture(size, share)
        length = len(wire(doc).encode())
        view = wire({"$mcpOutput": READER, "ref": "x"*16, "fields": {"pages": 100}})
        saving = length - 2*len(view) - ceil(length * (share / 100))
        check((saving > 49152) == (decisions[size, share, "hint"] == "range"), "Size baseline")
        pairs.append((saving, paired[size, share, plan], paired[size, share, "range"]))
    print("\n## Sensitivity on the previous 30 page tasks\n")
    print("Each source signal is applied to the whole [earlier grid](live.md) with known read shares. "
          "Values are **mean totals per grid** over 24 scenarios. Only earlier measured answers, "
          "tokens, charges and times are used. This adds no new model observations.\n")
    print("| Ceiling | Exact / 30 | Reads | Tokens | USD | Wall s |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for limit in (None, 2000, 4000, 6000):
        m = live.summarize(list(replay(pairs, observations, limit)))
        values = [m[k] / len(observations) for k in ("exact", "reads", "tokens", "usd", "wall")]
        print(f"| {str(limit)+' ms' if limit else 'Size only'} | {values[0]:.2f} | {values[1]:.2f} "
              f"| {values[2]:,.0f} | {values[3]:.6f} | {values[4]/1000:.3f} |")


def render(data):
    verify(data)
    print("# Routing with observed feedback · GPT-5.5\n")
    print("[Protocol and interpretation](feedback.md) · [Session evidence](../evidence/feedback.jsonl)\n")
    print("Totals include calibration and follow-ups, including incorrect answers. Cold USD reprices "
          "the same tokens with zero cache credit. Wall time excludes Python server preparation.\n")
    print("| Arm | Exact | Calls | Reads | Input | Cached | Output | Tokens | USD | Cold USD | API s | Wall s | Median s |")
    print("| --- |" + " ---: |"*12)
    for plan in PLANS:
        summary(data, [n+"."+plan for n in TASKS], plan)
    summary(data, list(data), "All measured")
    print("\n## Source signals and route decisions\n")
    print("The byte estimate subtracts two directories and 10% of restored JSON from the inline view. "
          "The short text file never qualified for a directory. Hit and step refer to the source "
          "message in the feedback arm. Later hit pools all subsequent inputs in that session.\n")
    print("| Task | Inline B | Directory B | Saving B | Hit | Step ms | Later hit | Size only | Feedback |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |")
    for name in TASKS:
        eager, directory, row = [data[name+"."+p] for p in PLANS]
        shown = route(directory) == "directory"
        later = choice.metrics([dict(row, steps=row["steps"][1:])])
        saving = savings(data, name)
        print(f"| {name} | {eager['visibleBytes']} | {directory['visibleBytes'] if shown else '—'} "
              f"| {saving if shown else '—'} | {hit_fraction(row):.1%} | {row['signal']['ms']} "
              f"| {later['cached']/later['inputs']:.1%} | {'directory' if saving > 49152 else 'eager'} "
              f"| {route(row)} |")
    print("\n## Matched route replay\n")
    print("These estimates reuse one **entire measured control** per task, including its own cache hits, "
          "answer and time. Both rules use the same control when they agree. No extra requests.\n")
    print("| Rule | Exact | Calls | Reads | Input | Cached | Output | Tokens | USD | Cold USD | API s | Wall s | Median s |")
    print("| --- |" + " ---: |"*12)
    summary(data, [n + (".directory" if savings(data, n) > 49152 else ".eager") for n in TASKS], "Size only")
    summary(data, [n+"."+route(data[n+".feedback"]) for n in TASKS], "Feedback routes")
    print("\n## All sessions in execution order\n")
    print("Read refers to the local reader. Source USD includes just the calibration request. "
          "Total USD and wall time include the entire trial.\n")
    print("| Task | Arm | Delivery | Read | Exact | Source hit | Source ms | Source USD | Input | Cached | "
          "Output | Total USD | Wall s |")
    print("| --- | --- | --- | --- | --- |" + " ---: |"*8)
    for n, p in schedule():
        row = data[n+"."+p]
        m = choice.metrics([row])
        source = choice.metrics([dict(row, steps=row["steps"][:1])])
        action = choice.strategy(dict(row, steps=row["steps"][1:]))
        if invalid_root_range(row["steps"][1], driver.parse(row["initial"]).get("ref")):
            action = "invalid root range"
        print(f"| {n} | {p} | {route(row)} | {action} | {'yes' if passed(n, row) else 'no'} "
              f"| {hit_fraction(row):.1%} | {row['signal']['ms']} | {source['usd']:.6f} "
              f"| {m['inputs']} | {m['cached']} | {m['output']} | {m['usd']:.6f} | {m['wall']/1000:.3f} |")

    sensitivity(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="?")
    render(read_records("feedback", path=parser.parse_args().records))
