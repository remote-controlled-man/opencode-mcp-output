"""Check first-call field delivery against the eight public tasks and count local requests."""

import argparse
import re
from itertools import permutations

from tests import driver
from . import choice
from .cache_cost import charge, measure
from .demand import READER, wire
from .feedback import TASKS, digest
from .measure import check
from .records import read_records
from .scale import tokens


PLANS = ("eager", "deferred", "first")
ARMS = (*PLANS, "stable")


def schedule(plans=PLANS):
    orders = [*permutations(plans), plans, tuple(reversed(plans))]
    for name, order in zip(TASKS, orders, strict=True):
        for plan in order:
            yield name, plan


def sessions():
    order = list(schedule())
    for label, jobs in (("forward", order), ("reverse", reversed(order))):
        for name, plan in jobs:
            yield label, name, plan
    for label, tasks in (("forward", TASKS), ("reverse", reversed(TASKS))):
        for name in tasks:
            yield label, name, "stable"


def targets(name):
    paths = {
        "ocr-en": ["/width", "/lines/0/text"],
        "pdf-three": ["/total_pages", "/pages/1/text", "/pages/2/text"],
        "word-en": ["/result"],
        "ocr-zh": ["/height", "/line_count", "/full_text"],
        "pdf-limited": ["/total_pages", "/extracted_pages", "/warning"],
        "read-zh": ["/content"],
        "pdf-open": ["/total_pages", "/pages/0/text"],
        "pdf-late": ["/total_pages", "/pages/46/text"],
    }
    return [{"path": path} for path in paths[name]]


def answer(name, values):
    """Fixture-specific extraction from the delivered fields only. No model or gold lookup."""
    def number(text, label):
        return int(re.search(label + r"\s*(\d+)", text, re.I)[1])

    if name == "ocr-en":
        width, text = values
        return dict(width=width, notes=number(text, "notes"), month=re.search(r"opened in ([A-Za-z]+)", text)[1])
    if name == "ocr-zh":
        height, count, text = values
        return dict(height=height, count=count, last=text.splitlines()[-1])
    if name == "word-en":
        text, = values
        a, b = [number(text, desk + " desk received") for desk in ("harbour", "island")]
        return dict(harbour=a, island=b, sum=a+b, archive=number(text, "archive note"))
    if name == "read-zh":
        text, = values
        digit = re.search(r"(.)个书袋被重复登记", text)[1]
        return dict(record=number(text, "观测记录"), duplicates="零一二三四五六七八九".index(digit),
                    archive=number(text, "归档说明"))
    if name == "pdf-limited":
        total, pages, warning = values
        return dict(total=total, returned=len(pages), cap=number(warning, "达到"), truncated="截断" in warning)
    if name == "pdf-three":
        total, second, third = values
        return dict(total=total, second=number(second, "Dispatch"), third=number(third, "Dispatch"))
    total, page = values
    return dict(total=total, dispatch=number(page, "Dispatch"))


def fields(name, replies):
    view = driver.parse(replies[0])
    picks = targets(name)
    if view.get("$mcpOutput") == READER:
        if len(replies) == 2:
            return driver.parse(replies[1])
        preview = view.get("preview", [])
        check(len(picks) == len(preview) and
              all(item == {**q, "value": item["value"]} for q, item in zip(picks, preview)), "Wrong preview")
        return [item["value"] for item in preview]
    if view.get("$mcpOutput") == "full_text/v1":
        doc = view["data"]
        if view["from"] == "lines":
            doc["full_text"] = view["join"].join(line["text"] for line in doc["lines"])
        view = doc
    return [choice.selection(view, q) for q in picks]


def verify_view(name, plan, replies, doc):
    view = driver.parse(replies[0])
    directory = view.get("$mcpOutput") == READER
    check(len(replies) == 1 + int(directory and plan == "deferred"), "Unexpected reader turn")
    if directory:
        schema = {key: len(v) if isinstance(v, list) else "string" if isinstance(v, str) else "number"
                  for key, v in doc.items()}
        check(plan != "eager" and view.get("ref") and view.get("fields") == schema and
              view.get("warning") == doc.get("warning"), "Directory changed")
        check(("preview" in view) == (plan in ("first", "stable")), "Unexpected preview")
    elif view.get("$mcpOutput") == "full_text/v1":
        check(view["data"] == dict(doc, full_text=None), "Incorrect compact result")
        if view["from"] == "pages":
            gaps = view["gaps"]
            text = "".join(gaps[i] + page["text"] for i, page in enumerate(doc["pages"])) + gaps[-1]
        else:
            text = view["join"].join(line["text"] for line in doc["lines"])
        check(doc["full_text"] == text, "Irreversible result")
    else:
        check(view == doc, "Incorrect inline result")
    check(fields(name, replies) == [choice.selection(doc, q) for q in targets(name)], "Wrong selected data")
    return directory


def usage(row, counter=tokens):
    inputs, generated, shared, steps = measure(row["capture"], counter)
    return inputs, generated + counter(row["answer"]), shared, steps


def call_args(name, call):
    task = TASKS[name]
    if task["mode"] == "code":
        prefix = f"return await tools.{task['tool']}("
        code = call["input"]
        check(call["name"] == "execute" and code.startswith(prefix) and code.endswith(")"), "Source program")
        return driver.parse(code[len(prefix):-1])
    check(call["name"] == task["tool"].replace(".", "_"), "Direct source")
    return driver.parse(call["arguments"])


def aggregate(rows):
    m = {k: sum(r[k] for r in rows) for k in ("inputs", "generated", "shared", "steps", "ms", "exact")}
    return dict(m, tokens=m["inputs"] + m["generated"], projected=m["ms"] + 3000*m["steps"],
                cold=charge(m["inputs"], m["generated"], 0),
                warm=charge(m["inputs"], m["generated"], m["shared"]))


def audit(name, plan, row, doc, original_args):
    check(row["sourceHash"] == digest(doc) and type(row["ms"]) is int and row["ms"] > 0, "Source or timing")
    capture = row["capture"]
    calls = capture["calls"]
    check(len(calls) in (2, 4) and len(calls)//2 + 1 == len(capture["layouts"]), "Missing call")
    for call, output in zip(calls[::2], calls[1::2]):
        check(output["type"] == call["type"] + "_output" and call["call_id"] == output["call_id"], "Wrong call")
    args = call_args(name, calls[0])
    expected = dict(original_args, _mcpOutput=targets(name)) if plan in ("first", "stable") else original_args
    check("_mcpOutput" not in original_args and args == expected, "Source arguments")
    replies = [p["output"] for p in calls[1::2]]
    directory = verify_view(name, plan, replies, doc)
    if len(calls) == 4:
        ref = driver.parse(replies[0])["ref"]
        check(calls[2]["name"] == READER and driver.parse(calls[2]["arguments"]) ==
              {"ref": ref, "path": targets(name)}, "Wrong batch or reference")
    lengths = capture["lengths"]
    check(all(type(n) is int and n > 0 for n in lengths), "Token lengths")
    check((capture["reader"] or {}).get("name") == (READER if directory or plan == "stable" else None), "Reader")
    for index, (tools, messages) in enumerate(capture["layouts"]):
        check(tools.count("reader") == int(plan == "stable" or (directory and index > 0)), "Reader visibility")
        check(all(type(i) is int and 0 <= i < len(lengths) for i in tools + messages if i != "reader"),
              "Slot reference")
    check(row["answer"] == wire(answer(name, fields(name, replies))), "Inconsistent fixture output")
    inputs, generated, shared, steps = usage(row)
    return dict(inputs=inputs, generated=generated, shared=shared, steps=steps, ms=row["ms"],
                exact=choice.correct(row["answer"], TASKS[name]["gold"]), directory=directory)


def evaluate(data):
    prior = read_records("feedback")
    check(list(data) == [".".join(key) for key in sessions()], "Trial coverage or order")
    results = {}
    for label, name, plan in sessions():
        doc = prior[name + ".eager"]["source"]
        original = call_args(name, data["forward." + name + ".eager"]["capture"]["calls"][0])
        results[label, name, plan] = audit(name, plan, data[f"{label}.{name}.{plan}"], doc, original)
    return results


def render(data):
    results = evaluate(data)
    print("# First-call field selection · local results\n")
    print("[Protocol and limits](first.md) · [Sanitized captures](../evidence/first.jsonl)\n")
    print("Exact is the fixture parser score. Turns include the source and final answer. "
          "Time measures local execution. USD and +3 s/turn are scenarios. No paid requests.\n")
    print("| Order | Arm | Exact | Turns | Input | Generated | Total | Prefix | Cold USD | Prefix USD | "
          "Local s | +3 s/turn |")
    print("| --- | --- |" + " ---: |"*10)
    for order in ("forward", "reverse", "both"):
        for plan in ARMS:
            group = [v for (label, _, p), v in results.items() if order in ("both", label) and p == plan]
            m = aggregate(group)
            print(f"| {order} | {plan} | {m['exact']}/{len(group)} | {m['steps']} | {m['inputs']:,} "
                  f"| {m['generated']:,} | {m['tokens']:,} | {m['shared']:,} | {m['cold']:.6f} "
                  f"| {m['warm']:.6f} | {m['ms']/1000:.3f} | {m['projected']/1000:.3f} |")
    print("\n## Paired tasks\n")
    print("Each cell sums the forward and reverse trials. Groups give **inline / deferred / first / stable**. "
          "The preview column counts actual previews for first and stable separately.\n")
    print("| Task | Mode | Previews | Turns | Total tokens | Cold USD | Prefix USD | Local s |")
    print("| --- | --- | ---: | --- | --- | --- | --- | --- |")
    for name in TASKS:
        cases = [[results[label, name, p] for label in ("forward", "reverse")] for p in ARMS]
        previews = " / ".join(f'{sum(r["directory"] for r in group)}/2' for group in cases[2:])
        groups = [aggregate(c) for c in cases]
        columns = []
        for k, fmt in (("steps", "d"), ("tokens", ",d"), ("cold", ".5f"), ("warm", ".5f"), ("ms", ".3f")):
            columns.append(" / ".join(format(m[k]/1000 if k == "ms" else m[k], fmt) for m in groups))
        print(f"| {name} | {TASKS[name]['mode']} | {previews} | " + " | ".join(columns) + " |")
    print("\n## Session details\n")
    print("Follow-up includes the reader call and its result. Inline fallback includes the full "
          "reversible or original view. Prefix is the repeated initial sequence of whole items.\n")
    print("| Order | Task | Arm | Delivery | Exact | Turns | Input | Generated | Prefix | Local ms |")
    print("| --- | --- | --- | --- | --- |" + " ---: |"*5)
    for (label, name, plan), row in results.items():
        route = "inline" if not row["directory"] else "follow-up" if plan == "deferred" else "preview"
        print(f"| {label} | {name} | {plan} | {route} | {'yes' if row['exact'] else 'no'} "
              f"| {row['steps']} | {row['inputs']} | {row['generated']} | {row['shared']} | {row['ms']} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="?")
    render(read_records("first", path=parser.parse_args().records))
