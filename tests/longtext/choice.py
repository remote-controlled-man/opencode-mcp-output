"""Score answers against the predetermined keys and recompute the autonomous reading study."""

import argparse
import json
from statistics import median
from itertools import permutations

from tests.driver import parse
from .cache_cost import charge
from .cache_run import targets
from .measure import check
from .records import read_records


PLANS = ("eager", "single", "adaptive")
TASKS = {
    "ocr-en": dict(
        tool="vision.ocr_image", mode="code",
        question="Give the image width in pixels (width), field notes number (notes), "
                 "and opening month in English (month). Use integers for both numbers.",
        gold={"width": 1786, "notes": 713, "month": "January"}),
    "pdf-three": dict(
        tool="reader.read_pdf_as_text", mode="direct",
        question="Return the document page count (total) and the Dispatch numbers printed at "
                 "the bottom of the second (second) and third (third) pages. Use integers.",
        gold={"total": 3, "second": 5826, "third": 4079}),
    "word-en": dict(
        tool="mark.convert_to_markdown", mode="code",
        question="How many books did each desk receive? Return integer counts for harbour "
                 "and island, their sum (sum), and the archive note number (archive).",
        gold={"harbour": 184, "island": 137, "sum": 321, "archive": 924}),
    "ocr-zh": dict(
        tool="vision.ocr_image", mode="direct",
        question="Return the image height in pixels (height), number of detected lines (count) "
                 "as integers, and exact text of the last OCR line (last) including punctuation.",
        gold={"height": 1500, "count": 12, "last": "原始表格、修订页和当月航班表放在一起，保留所有缺失值的标记。"}),
    "pdf-limited": dict(
        tool="reader.read_pdf_as_text", mode="code",
        question="Return the original total page count (total), number of page records actually "
                 "returned (returned), character cap stated in the warning (cap) as integers, "
                 "and a boolean (truncated) indicating whether text was cut short.",
        gold={"total": 3, "returned": 2, "cap": 3200, "truncated": True}),
    "read-zh": dict(
        tool="files.read_text_file", mode="direct",
        question="Return the observation record number (record), number of duplicate bags "
                 "(duplicates), and archive note number (archive) as integers.",
        gold={"record": 713, "duplicates": 7, "archive": 924}),
}


def schedule():
    for name, order in zip(TASKS, permutations(PLANS), strict=True):
        for plan in order:
            yield name, plan


def correct(answer, gold):
    try:
        actual = parse(answer)
    except (TypeError, ValueError):
        return False
    return json.dumps(actual, sort_keys=True) == json.dumps(gold, sort_keys=True)


def metrics(rows):
    steps = [step for row in rows for step in row["steps"]]
    inputs, cached, output, api = [sum(step[k] for step in steps) for k in ("input", "cached", "output", "ms")]
    return dict(tokens=inputs + output, inputs=inputs, cached=cached, output=output, calls=len(steps),
                reads=sum("read" in s for s in steps), usd=charge(inputs, output, cached), api=api,
                wall=sum(row["ms"] for row in rows), median=median(row["ms"] for row in rows))


def selection(original, query):
    path = query["path"]
    if isinstance(path, list):
        check(1 <= len(path) <= 16, "Wrong batch size")
        return [selection(original, q) for q in path]
    check(path == "" or path.startswith("/"), "Invalid pointer")
    value = original
    for part in path.split("/")[1:]:
        value = value[int(part)] if isinstance(value, list) else value[part.replace("~1", "/").replace("~0", "~")]
    if "start" in query:
        start = query["start"]
        return value[start:start + query["count"]]
    return value


def rejected(step):
    """Recognize the observed OpenCode schema error and verify its echoed arguments."""
    result = parse(step["result"]) if "result" in step else None
    if not isinstance(result, dict) or "error" not in result:
        return False
    check(result.get("content") == [] and result["error"]["type"] == "tool.execution", "Unexpected error")
    query = step["read"]
    check(isinstance(query["path"], list), "Unexpected non-batch error")
    invalid = [i for i, item in enumerate(query["path"]) if not isinstance(item, dict)]
    detail, _, tail = result["error"]["message"].partition("\n\nArguments provided:\n")
    expected = 'Invalid arguments for tool "mcp_output_read":'
    expected += "".join(f"\n- path[{i}]: Expected object" for i in invalid)
    check(invalid and detail == expected and parse(tail.split("\n\n")[0]) == query, "Unverified rejection")
    return True


def audit(row, name, plan):
    original, first, steps = row["source"], parse(row["initial"]), row["steps"]
    check(row["live"] is True and 1 <= len(steps) <= 4 and isinstance(row["answer"], str), name)
    check(row["ms"] + 2 >= sum(s["ms"] for s in steps), "Inconsistent time")
    if plan == "eager" or name == "read-zh":
        check(len(steps) == 1, "Unexpected follow-up")
        if first.get("$mcpOutput") == "full_text/v1":
            check(first["data"] == dict(original, full_text=None), name)
        else:
            check(first == original, name)
    else:
        check(first.get("$mcpOutput") == "mcp_output_read" and first.get("ref"), name)
        fields = {k: len(v) if isinstance(v, list) else "string" if isinstance(v, str) else "number"
                  for k, v in original.items()}
        check(first["fields"] == fields and first.get("warning") == original.get("warning"), name)
        if plan == "adaptive" and name != "word-en":
            preview = [{**q, "value": selection(original, q)} for q in targets({"case": name})]
            check(first.get("preview") == preview, name)
        else:
            check("preview" not in first, name)
    for i, step in enumerate(steps):
        check(step["model"].startswith("gpt-5.5-") and step["tier"] in (None, "default"), name)
        check(all(type(step[k]) is int and step[k] >= 0 for k in ("ms", "input", "cached", "output"))
              and step["cached"] <= step["input"] and step["output"] <= 512, name)
        if i + 1 == len(steps):
            check("read" not in step and "result" not in step, name)
            continue
        q = step["read"]
        check(step["status"] == "completed" and q["ref"] == first["ref"], name)
        check(plan == "adaptive" or isinstance(q["path"], str), name)
        if not rejected(step):
            check(parse(step["result"]) == selection(original, q), name)


def verify(data):
    check(list(data) == [n + "." + p for n, p in schedule()], "Missing or reordered trials")
    check(len({s["model"] for r in data.values() for s in r["steps"]}) == 1, "Model changed")
    for name, plan in schedule():
        row = data[name + "." + plan]
        check(row["source"] == data[name + ".eager"]["source"], "Source mismatch " + name)
        audit(row, name, plan)
    check(metrics(list(data.values()))["usd"] <= 5, "Budget exceeded")


def strategy(row):
    reads = []
    for step in row["steps"][:-1]:
        query = step["read"]
        path = query["path"]
        if isinstance(path, list):
            reads.append(f"batch({len(path)})" + (" rejected" if rejected(step) else ""))
        elif path == "":
            reads.append("full")
        else:
            reads.append("slice" if "start" in query else "field")
    return " + ".join(reads) or "initial"


def passed(row, name):
    return row["steps"][-1]["status"] == "completed" and correct(row["answer"], TASKS[name]["gold"])


def render(data):
    verify(data)
    print("# Autonomous reading results\n")
    print("[Protocol](choice.md) · [Responses, tool reads and usage](../evidence/choice.jsonl)\n")
    print("USD uses observed usage and standard text rates. Seconds include the source and model "
          "steps after server preparation. Cached input is included once.\n")
    print("| Plan | Exact | API calls | Read attempts | Input | Cached | Output | Tokens | USD "
          "| Model wait s | Total s | Median s |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for plan in (*PLANS, "all"):
        entries = [(n, data[n+"."+p]) for n, p in schedule() if plan in (p, "all")]
        score = sum(passed(row, n) for n, row in entries)
        m = metrics([row for _, row in entries])
        print(f"| {plan} | {score}/{len(entries)} | {m['calls']} | {m['reads']} | {m['inputs']} "
              f"| {m['cached']} | {m['output']} | {m['tokens']} | {m['usd']:.6f} "
              f"| {m['api']/1000:.3f} | {m['wall']/1000:.3f} | {m['median']/1000:.4f} |")
    print("\n## Individual trials in execution order\n")
    print("| Task | Mode | Plan | Reads | Exact | Input | Cached | Output | USD | Model wait s | Total s |")
    print("| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name, plan in schedule():
        row = data[name+"."+plan]
        m = metrics([row])
        print(f"| {name} | {TASKS[name]['mode']} | {plan} | {strategy(row)} "
              f"| {'yes' if passed(row, name) else 'no'} | {m['inputs']} | {m['cached']} | {m['output']} "
              f"| {m['usd']:.6f} | {m['api']/1000:.3f} | {m['wall']/1000:.3f} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="?")
    render(read_records("choice", path=parser.parse_args().records))
