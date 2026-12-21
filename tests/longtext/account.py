"""Validate the published call sequences and compare complete, uncached request paths."""

import argparse

from .demand import ENCODERS, READER, count, plans, wire
from .measure import check, normalized, table
from .records import read_records
from tests.driver import CALL_ID, parse


def cost(sample, encoding, tokens, preview=False):
    frames = sample["context"][:2] if preview else sample["context"]
    calls = sample["calls"][:2] if preview else sample["calls"]
    outputs = sum(tokens(p["output"]) for p in calls[1::2])
    schema = (len(frames) - 1) * sum(tokens(wire(t)) for t in sample["reader"])
    history = sum(tokens(wire(p)) for i in range(len(frames)) for p in calls[:2*i])
    generated = sum(tokens(p["name"]) + tokens(p.get("input", p.get("arguments"))) for p in calls[::2])
    other = sum(frame[encoding] for frame in frames)
    # The plain outputs column is a diagnostic. Serialized history already includes it.
    return outputs, schema, history, generated, other, schema + history + generated + other


def verify(rows):
    trials = {}
    definition = None
    sources = read_records("internal")
    check(len(sources) == 12, "Expected twelve paired cases")
    for key, source in sources.items():
        case, mode, _ = key.split(".")
        raw = parse(source["baseline"])
        check(normalized(raw) == normalized(parse(source["reply"]["content"][0]["text"])), key)
        ocr = case.startswith("ocr")
        field = raw["lines"][0]["confidence"] if ocr else raw["pages"][0]["char_count"]
        page = raw["lines"][:3] if ocr else raw["pages"][:1]
        expected = {"field": [field], "page": [page], "both": [field, page], "full": [raw]}
        group = trials[case, mode] = {}
        for plan, queries in plans(source):
            name = f"{case}.{mode}.{plan}.json"
            check(name in rows, name)
            row = group[plan] = rows.pop(name)
            calls = row["calls"]
            check(len(calls) == 2 + 2*len(queries) and len(row["context"]) == len(queries)+2, name)
            for frame in row["context"]:
                check(set(frame) == set(ENCODERS) and all(type(n) is int and n > 0 for n in frame.values()), name)
            for call, reply in zip(calls[::2], calls[1::2]):
                check(call["call_id"] == reply["call_id"] and reply["type"] == call["type"] + "_output", name)
            check(calls[0]["call_id"] == CALL_ID, name)
            check(len(row["reader"]) == int(bool(queries)), name)
            first = calls[1]["output"]
            if plan.startswith("known-"):
                target = {"value": field if plan == "known-field" else page}
                if "warning" in raw:
                    target["warning"] = raw["warning"]
                check(mode == "code" and normalized(parse(first)) == normalized(target), name)
                continue
            check(calls[0] == group["baseline"]["calls"][0], name)
            if not queries:
                check(first == source["live"], name)
                continue
            schema, = row["reader"]
            if definition is None:
                definition = schema
            check(definition == schema and schema["name"] == READER, name)
            view = parse(first)
            check(view.get("$mcpOutput") == READER and set(view["fields"]) == set(raw), name)
            check(view.get("warning") == raw.get("warning"), name)
            array = "lines" if ocr else "pages"
            check(view["fields"][array] == len(raw[array]), name)
            for i, query in enumerate(queries):
                call, reply = calls[2+2*i:4+2*i]
                check(call["name"] == READER and parse(call["arguments"]) == {"ref": view["ref"], **query}, name)
                check(normalized(parse(reply["output"])) == normalized(expected[plan][i]), name)
    check(not rows, "Unexpected records")
    return trials


def results(trials, encoding, enc):
    def evaluate(row, preview=False):
        return cost(row, encoding, lambda s: count(enc, s), preview)

    totals = {}
    for key, group in trials.items():
        for plan in ("baseline", "preview", "field", "page", "both", "full"):
            row = group.get("short") or group["field" if plan == "preview" else plan]
            if plan == "baseline":
                row = group[plan]
            totals[key, plan] = evaluate(row, plan == "preview")
        if "known-page" in group:
            for plan in ("known-field", "known-page", "field", "page", "baseline"):
                totals[key, "code-" + plan] = evaluate(group[plan])
    return totals


def render(rows):
    headers = ["Plan", "Cases", "Outputs¹", "Reader", "History", "Generated", "Other", "Total"]
    print("\n| " + " | ".join(headers) + " |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for plan in dict.fromkeys(p for k, p in rows):
        items = [v for (k, p), v in rows.items() if p == plan]
        print("| " + " | ".join(map(str, [plan, len(items), *map(sum, zip(*items))])) + " |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="?", help="JSONL from a fresh run")
    trials = verify(read_records("demand", path=parser.parse_args().records))
    print("# On-demand read costs\n")
    print("¹ Outputs count each returned text once. They are already inside History.")
    print("Total adds Reader, History, Generated and Other. See [methods](on-demand.md).")
    print("The code- rows use only the five eligible Code Mode cases.")
    for encoding, enc in ENCODERS.items():
        print("\n## " + encoding)
        rows = results(trials, encoding, enc)
        render(rows)
        paths = ["baseline", "preview", "field", "page", "both", "full"]
        table("Total by case", ["Case", "Route", *paths],
              [(case, mode, *(rows[(case, mode), p][-1] for p in paths)) for case, mode in trials])
        table("Output text by case", ["Case", "Route", *paths],
              [(case, mode, *(rows[(case, mode), p][0] for p in paths)) for case, mode in trials])
