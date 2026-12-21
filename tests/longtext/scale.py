"""Matched page ranges for the crossover study."""

import argparse
from hashlib import sha256
from math import ceil
from random import Random
from statistics import median

from tests import driver
from .cache_cost import charge, measure
from .choice import correct
from .measure import check
from .records import read_records
from .demand import ENCODERS, READER, count, wire


def tokens(text):
    return count(ENCODERS["o200k_base"], text)


def fixture(size, share):
    rng = Random(size * 1000 + share)
    words = "oak red blue road city town cat sand car wind sun sea path lake sky east west park day old new map".split()
    words = [w for w in words if tokens(" " + w) == 1]
    pages = []
    codes = rng.sample(range(100, 1000), 100)
    for index, tag in enumerate(codes):
        header = f"P{index}"
        marker = f"Tag {tag}"
        length = size // 100 - tokens(header + " " + marker) - 1
        body = rng.choices(words, k=length)
        body.insert(rng.randrange(length + 1), marker)
        pages.append(" ".join([header, *body]))
    start = rng.randrange(101 - share)
    return ({"pages": pages}, {"path": "/pages", "start": start, "count": share},
            {"codes": codes[start:start + share]})


def verify(doc, selection, replies):
    if replies == [wire(doc)]:
        return "eager"
    check(len(replies) == 2, "Incomplete result")
    directory = driver.parse(replies[0])
    check(directory == {"$mcpOutput": READER, "ref": directory.get("ref"),
                        "fields": {"pages": len(doc["pages"])}} and directory["ref"], "Wrong directory")
    start = selection["start"]
    check(replies[1] == wire(doc["pages"][start:start + selection["count"]]), "Wrong range")
    return "range"


SIZES = (1000, 2000, 5000, 10000, 11000, 12000, 20000, 22000, 30000, 50000, 100000)
SHARES = (1, 10, 50, 90, 100)
PLANS = ("eager", "range", "auto", "hint")


def schedule():
    pairs = [(s, f) for s in SIZES for f in SHARES]
    Random(17).shuffle(pairs)
    for i, (size, share) in enumerate(pairs):
        n = i % len(PLANS)
        for plan in PLANS[n:] + PLANS[:n]:
            yield size, share, plan


def pack(capture, size, share, plan, ms, read_ms, answer):
    # Keep a digest of the large public payload. Rebuild it from the seed during analysis.
    payload = capture["calls"][-1]
    text = payload.pop("output")
    payload["digest"] = sha256(text.encode()).hexdigest()
    return dict(size=size, share=share, plan=plan, ms=ms, read_ms=read_ms, answer=answer, capture=capture)


def assess(row):
    size, share, plan = row["size"], row["share"], row["plan"]
    doc, selection, gold = fixture(size, share)
    first = selection["start"]
    pages = doc["pages"][first:first + share]
    saved = row["capture"]
    check(saved["has_key"] and all(type(n) is int and n > 0 for n in saved["lengths"]), "Slot length")
    check(len(wire(doc)) < 1048576 and tokens(wire(doc)) == size + 4, "Unexpected fixture size")
    calls = [dict(item) for item in saved["calls"]]
    check(len(calls) in (2, 4) and len(saved["layouts"]) == len(calls)//2 + 1, "Incomplete history")
    reading = len(calls) == 4
    text = wire(pages if reading else doc)
    check(calls[-1].pop("digest") == sha256(text.encode()).hexdigest(), "Payload mismatch")
    calls[-1]["output"] = text
    route = verify(doc, selection, [p["output"] for p in calls[1::2]])
    check(calls[0]["name"] == "docs_extract" and driver.parse(calls[0]["arguments"]) == {}, "Source changed")
    for call, reply in zip(calls[::2], calls[1::2]):
        check(call["call_id"] == reply["call_id"] and reply["type"] == "function_call_output", "Unmatched call")
    if reading:
        view = driver.parse(calls[1]["output"])
        check(calls[2]["name"] == READER and driver.parse(calls[2]["arguments"]) == {
            "ref": view["ref"], **selection}, "Selector changed")
        check(saved["reader"]["name"] == READER, "Missing reader")
    for step, (tools, messages) in enumerate(saved["layouts"]):
        check(all(type(i) is int and 0 <= i < len(saved["lengths"])
                  for i in tools + messages if i != "reader"), "Unrecognized slot")
        check(tools.count("reader") == int(reading and step > 0), "Reader visibility")
    if plan in ("eager", "range"):
        check(plan == route, "Unexpected route")
    else:
        expected = 0.5 if plan == "auto" else share / 100
        # All directories in this study have the same serialized length.
        directory = wire({"$mcpOutput": READER, "ref": "x"*16, "fields": {"pages": 100}})
        length = len(wire(doc).encode())
        check(reading == (length - 2*len(directory) - 49152 > ceil(length * expected)),
              "Unexpected auto decision")
    check(0 <= row["read_ms"] < row["ms"] and (reading or row["read_ms"] == 0), "Timing")
    answer = row["answer"]
    inputs, generated, shared, _ = measure({**saved, "calls": calls}, tokens)
    output = generated + tokens(answer)
    return dict(size=size, share=share, plan=plan, route=route, exact=correct(answer, gold),
                tokens=inputs + output, usd=charge(inputs, output, 0), warm=charge(inputs, output, shared),
                ms=row["ms"], read_ms=row["read_ms"])


def wins(eager, read, metric):
    return read["exact"] and eager["exact"] and read[metric] < eager[metric]


def evaluate(records):
    check(list(records) == [f"{s}.{f}.{p}" for s, f, p in schedule()], "Order or coverage changed")
    rows = {}
    for name, row in records.items():
        key = row["size"], row["share"], row["plan"]
        check(name == ".".join(map(str, key)), "Mislabeled case")
        rows[key] = assess(row)
    return rows


def report(rows):
    keys = [(s, f) for s in SIZES for f in SHARES]
    print("# Page-range study · local OpenCode requests\n")
    print("See [methods and limits](scale.md). Charges are scenarios. Exact scores use a parser. "
          "Local times include the CLI exit and driver shutdown.\n")
    print("| Plan | Exact | Reads | Tokens | Cold USD | Prefix USD | Total s | Median ms | Cheaper route¹ |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for p in PLANS:
        group = [rows[s, f, p] for s, f in keys]
        hits = sum((rows[s, f, p]["route"] == "range") == wins(rows[s, f, "eager"], rows[s, f, "range"], "usd")
                   for s, f in keys)
        print(f"| {p} | {sum(r['exact'] for r in group)}/{len(group)} "
              f"| {sum(r['route'] == 'range' for r in group)} | {sum(r['tokens'] for r in group):,} "
              f"| {sum(r['usd'] for r in group):.6f} | {sum(r['warm'] for r in group):.6f} "
              f"| {sum(r['ms'] for r in group)/1000:.3f} | {median(r['ms'] for r in group)} | {hits} |")
    print("\n¹ Count of decisions matching the cheaper fixed route at cold prices. Ties favor eager.\n")
    print("## First tested size where a range wins\n")
    print("| Pages | Tokens | Cold USD | Prefix USD |\n| ---: | ---: | ---: | ---: |")
    for f in SHARES:
        first = [next((f"{s//1000}K" for s in SIZES if wins(rows[s, f, "eager"], rows[s, f, "range"], m)),
                      "None") for m in ("tokens", "usd", "warm")]
        print(f"| {f}% | " + " | ".join(first) + " |")
    print("\n## Paired observations\n")
    print("Pairs show eager / range. The final column shows auto / hint, E for eager and R for range. "
          "The Chunks column estimates reader calls with a 16,000-byte limit and a host that retains the document.\n")
    print("| Size | Pages | Tokens | Cold USD | Local ms | Chunks | Decisions |")
    print("| ---: | ---: | ---: | ---: | ---: | ---: | --- |")
    for s, f in keys:
        e, r, a, h = [rows[s, f, p] for p in PLANS]
        doc, query, _ = fixture(s, f)
        start = query["start"]
        payload = wire(doc["pages"][start:start + f])
        chunks = 1 if len(payload.encode()) <= 16000 else ceil(len(payload)/2048)
        print(f"| {s//1000}K | {f}% | {e['tokens']:,} / {r['tokens']:,} | {e['usd']:.6f} / {r['usd']:.6f} "
              f"| {e['ms']} / {r['ms']} | {chunks} | {a['route'][0].upper()} / {h['route'][0].upper()} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source")
    report(evaluate(read_records("scale", path=parser.parse_args().source)))
