"""Recompute input, generated calls and conditional GPT-5.5 text charges."""

import argparse

from tests.driver import parse
from .cache_run import ARMS, targets
from .demand import ENCODERS, READER, count, wire
from .measure import check, normalized
from .records import read_records


def prefix(previous, current):
    total = 0
    for left, right in zip(previous, current):
        if left != right:
            break
        total += right[1]
    return total


def charge(inputs, generated, cached):
    if not 0 <= cached <= inputs or generated < 0:
        raise ValueError("Invalid cached or generated token count")
    return ((inputs - cached) * 5 + cached * 0.50 + generated * 30) / 1_000_000


def measure(trial, tokens):
    sizes = dict(enumerate(trial["lengths"]))
    if trial["reader"]:
        sizes["reader"] = tokens(wire(trial["reader"]))
    calls = trial["calls"]
    history = [(f"call{i}", tokens(wire(p))) for i, p in enumerate(calls)]
    generated = sum(tokens(p["name"]) + tokens(p.get("input", p.get("arguments"))) for p in calls[::2])
    inputs = shared = 0
    previous = []
    for step, (tools, messages) in enumerate(trial["layouts"]):
        current = [(slot, sizes[slot]) for slot in tools + messages] + history[:2*step]
        inputs += sum(n for _, n in current)
        shared += prefix(previous, current)
        previous = current
    return inputs, generated, shared, len(trial["layouts"])


def validate(row, arm, source, name):
    raw = parse(source["baseline"])
    ocr = source["case"].startswith("ocr")
    expected = [raw["width"], raw["lines"][:3]] if ocr else [raw["total_pages"], raw["pages"][:1]]
    eligible = arm != "eager" and source["case"] != "pdf-short"
    if "preview" in arm and source["case"] == "pdf-one":
        eligible = False  # The first page already covers nearly the entire result.
    picks = targets(source)
    reads = []
    if eligible and "serial" in arm:
        reads = list(zip(picks, expected))
    if eligible and "batch" in arm:
        reads = [({"path": picks}, expected)]
        if arm.endswith("-full"):
            reads.append(({"path": ""}, raw))

    calls = row["calls"]
    check(len(calls) == 2 + 2*len(reads) and len(row["layouts"]) == 2 + len(reads), name)
    check(row["has_key"] and all(type(n) is int and n > 0 for n in row["lengths"]), name)
    for step, (tool_ids, initial) in enumerate(row["layouts"]):
        visible = arm.startswith("stable-") or (eligible and step > 0)
        check(tool_ids.count("reader") == int(visible), name)
        if visible:
            check((row["reader"] or {}).get("name") == READER, name)
        check(all(type(i) is int and 0 <= i < len(row["lengths"])
                  for i in tool_ids + initial if i != "reader"), name)
    for call, reply in zip(calls[::2], calls[1::2]):
        check(call["call_id"] == reply["call_id"] and reply["type"] == call["type"] + "_output", name)
    first = calls[1]["output"]
    if not eligible:
        check(first == source["live"], name)
        return
    view = parse(first)
    check(view.get("$mcpOutput") == READER and set(view["fields"]) == set(raw), name)
    check(view.get("warning") == raw.get("warning"), name)
    if "preview" in arm:
        preview = [{**p, "value": v} for p, v in zip(picks, expected)]
        check(normalized(view.get("preview")) == normalized(preview), name)
    else:
        check("preview" not in view, name)
    for i, (query, result) in enumerate(reads):
        call, reply = calls[2+2*i:4+2*i]
        check(call["name"] == READER and parse(call["arguments"]) == {"ref": view["ref"], **query}, name)
        check(normalized(parse(reply["output"])) == normalized(result), name)


def verify(rows):
    samples = read_records("internal")
    check(len(samples) == 12, "Wrong source count")
    for key, item in samples.items():
        case = key.removesuffix(".json")
        original = rows[f"{case}.eager.json"]["calls"][0]
        for arm in ARMS:
            name = f"{case}.{arm}.json"
            check(name in rows and rows[name]["calls"][0] == original, name)
            validate(rows[name], arm, item, name)
    check(len(rows) == len(samples)*len(ARMS), "Unexpected records")


def render(rows):
    verify(rows)
    print("# Prefix and cost sensitivity\n")
    print("See [method and definitions](cache.md). Local counts use o200k_base. "
          "USD scenarios vary the fraction of repeated prefix tokens charged at the cached rate.\n")
    print("| Plan | Requests | Input | Generated | Total | Matched prefix | USD 0% | USD 50% | USD 100% |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    counts = {k: measure(v, lambda text: count(ENCODERS["o200k_base"], text)) for k, v in rows.items()}
    for arm in ARMS:
        group = [v for k, v in counts.items() if k.endswith(f".{arm}.json")]
        inputs, output, shared, steps = map(sum, zip(*group))
        cols = [arm, steps, inputs, output, inputs + output, shared]
        cols.extend(f"{charge(inputs, output, shared*r):.6f}" for r in (0, 0.5, 1))
        print("| " + " | ".join(map(str, cols)) + " |")
    print("\n## By case\n")
    print("| Case | Plan | Requests | Input | Generated | Matched prefix |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    for key, (inputs, output, shared, steps) in sorted(counts.items()):
        case, arm, _ = key.rsplit(".", 2)
        print(f"| {case} | {arm} | {steps} | {inputs} | {output} | {shared} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="?")
    render(read_records("cache", path=parser.parse_args().records))
