"""Validate live first-call choices and regenerate the tables offline."""

import argparse
import re

from tests.driver import parse
from .choice import correct, metrics, rejected
from .demand import READER
from .feedback import TASKS, digest, invalid_root_range
from .first import PLANS, schedule
from .records import read_records
from .measure import check, normalized


def tail_cost(rows):
    """Gross usage on requests after a reader decision, including the eventual answer."""
    steps = [s for row in rows for s in row["steps"][2:]]
    return metrics([{"steps": steps, "ms": sum(row["afterReadMs"] for row in rows)}])


def check_args(plan, args):
    check(isinstance(args, dict) and (not args or plan == "first" and set(args) == {"_mcpOutput"}),
          "Unexpected source arguments")
    if not args:
        return
    picks = args["_mcpOutput"]
    check(isinstance(picks, list) and 1 <= len(picks) <= 16, "Invalid selection count")
    for q in picks:
        check(isinstance(q, dict) and isinstance(q.get("path"), str) and set(q) <= {"path", "start", "count"}
              and all(type(q[k]) is int and q[k] >= lower for k, lower in (("start", 0), ("count", 1)) if k in q),
              "Invalid selection")


def pick(doc, q):
    path = q["path"]
    if path and (not path.startswith("/") or re.search("~(?![01])", path)):
        raise ValueError("Invalid pointer")
    for token in path.split("/")[1:]:
        key = token.replace("~1", "/").replace("~0", "~")
        if isinstance(doc, list) and re.fullmatch("0|[1-9][0-9]*", key) and int(key) < len(doc):
            doc = doc[int(key)]
        elif isinstance(doc, dict) and key in doc:
            doc = doc[key]
        else:
            raise ValueError("Missing field")
    if "start" in q or "count" in q:
        start, count = q.get("start"), q.get("count")
        check(isinstance(doc, list) and type(start) is int and 0 <= start < 2**53
              and type(count) is int and 0 < count < 2**53, "Invalid array range")
        doc = doc[start:start+count]
    return doc


def route(text, args, original):
    view = parse(text)
    directory = view.get("$mcpOutput") == READER
    try:
        preview = [dict(q, value=pick(original, q)) for q in args.get("_mcpOutput", [])]
    except ValueError:
        check(not directory, "Invalid picks must stay inline")
        return "invalid"
    if not directory:
        return "inline"
    fields = {k: len(v) if isinstance(v, list) else "string" if isinstance(v, str) else "number"
              for k, v in original.items()}
    expected = {"$mcpOutput": READER, "ref": view.get("ref"), "fields": fields}
    if "warning" in original:
        expected["warning"] = original["warning"]
    if preview:
        expected["preview"] = preview
    check(view.get("ref") and normalized(view) == normalized(expected), "Directory or preview mismatch")
    return "preview" if preview else "directory"


def same_inline(text, baseline):
    current, expected = parse(text), parse(baseline)
    # OCR hashes include the private fixture path before /tmp/bench normalization.
    if expected.get("$mcpOutput") == "full_text/v1" and expected.get("from") == "lines" and \
            expected["data"].get("path", "").startswith("/tmp/bench/fixtures/"):
        for view in (current, expected):
            if not re.fullmatch(r"[A-Za-z0-9_-]{43}", view.pop("sha256", "")):
                return False
    return normalized(current) == normalized(expected)


def read_failed(step, original):
    query = step["read"]
    result = parse(step["result"])
    if isinstance(query.get("path"), list):
        check(set(query) == {"ref", "path"} and 1 <= len(query["path"]) <= 16, "Invalid batch shape")
    else:
        check(isinstance(query.get("path"), str) and set(query) <= {"ref", "path", "start", "count"},
              "Unexpected read shape")
    if result == {"error": {"type": "unknown", "message": "JSON Pointer not found"}, "content": []}:
        paths = query["path"] if isinstance(query["path"], list) else [query]
        for item in paths:
            try:
                pick(original, item)
            except ValueError as error:
                if str(error) == "Missing field":
                    return True
                raise
        raise ValueError("Rejected valid pointers")
    if invalid_root_range(step, query["ref"]) or rejected(step):
        return True
    if isinstance(query["path"], list):
        check_args("first", {"_mcpOutput": query["path"]})
    return False


def audit(plan, row, original, inline):
    steps = row["steps"]
    check(row["live"] is True and row["sourceHash"] == digest(original) and len(steps) in (2, 3),
          "Wrong source or trial")
    for s in steps:
        check(s["model"].startswith("gpt-5.5-") and s["tier"] in (None, "default") and
              all(type(s[k]) is int and s[k] >= 0 for k in ("input", "cached", "output", "ms")) and
              s["cached"] <= s["input"] < 272000 and s["output"] <= 512, "Invalid usage")
    check(all(s["status"] == "completed" for s in steps[:-1]) and isinstance(row["answer"], str)
          and 0 < sum(s["ms"] for s in steps) <= row["ms"] + 2, "Invalid timing or status")
    args = steps[0]["args"]
    check_args(plan, args)
    delivery = route(row["initial"], args, original)
    if delivery in ("inline", "invalid"):
        check(same_inline(row["initial"], inline), "Changed inline result")
    else:
        check(plan != "eager", "Unexpected directory")
    for i, step in enumerate(steps):
        check(("read" in step) == ("result" in step) == (i == 1 and len(steps) == 3)
              and ("args" in step) == (i == 0), "Unexpected action")
    if len(steps) == 3:
        read = steps[1]
        q = read["read"]
        ref = parse(row["initial"]).get("ref")
        check(ref and ref == q.get("ref") and delivery in ("preview", "directory"), "Wrong reference")
        check(steps[-1]["ms"] - 1 <= row["afterReadMs"] <= row["ms"] - sum(s["ms"] for s in steps[:2]) + 2,
              "Invalid follow-up time")
        if not read_failed(read, original):
            path = q["path"]
            value = [pick(original, item) for item in path] if isinstance(path, list) else pick(original, q)
            check(normalized(parse(read["result"])) == normalized(value), "Changed read result")
    else:
        check(row["afterReadMs"] == 0, "Unexplained follow-up time")
    return delivery


def verify(data):
    check(list(data) == [n + "." + p for n, p in schedule()], "Trial coverage or order")
    originals = read_records("feedback")
    inline = read_records("first")
    routes = {}
    for name, plan in schedule():
        key = name + "." + plan
        original = originals[name + ".eager"]["source"]
        baseline = inline["forward." + name + ".eager"]["capture"]["calls"][1]["output"]
        routes[key] = audit(plan, data[key], original, baseline)
    check(len({s["model"] for r in data.values() for s in r["steps"]}) == 1, "Different models")
    total = metrics(list(data.values()))
    check(total["calls"] <= 72 and total["usd"] <= 8, "Budget exceeded")
    return routes


def passed(key, row):
    name = key.split(".")[0]
    return row["steps"][-1]["status"] == "completed" and correct(row["answer"], TASKS[name]["gold"])


def summary(rows):
    stats = metrics(list(rows.values()))
    hits = stats["cached"] / stats["inputs"]
    exact = sum(passed(k, r) for k, r in rows.items())
    return (f"| {exact}/{len(rows)} | {stats['calls']} | {stats['reads']} | {stats['inputs']:,} | "
            f"{stats['cached']:,} | {hits:.2%} | {stats['output']:,} | {stats['tokens']:,} | "
            f"{stats['usd']:.7f} | {stats['api']/1000:.3f} | {stats['wall']/1000:.3f} | "
            f"{stats['median']/1000:.4f} |")


def describe(q):
    if not q:
        return "—"
    if isinstance(q, list):
        return ", ".join(describe(item) for item in q)
    if isinstance(q["path"], list):
        return describe(q["path"])
    path = q["path"] or "(root)"
    if "start" in q and "count" in q:
        path += f"[{q['start']}:{q['start'] + q['count']}]"
    return f"`{path}`"


def detail(key, row, route_name):
    s = metrics([row])
    tail = tail_cost([row])
    path = describe(row["steps"][0]["args"].get("_mcpOutput"))
    read = describe(row["steps"][1].get("read"))
    result = parse(row["steps"][1].get("result", "null"))
    if isinstance(result, dict) and "error" in result:
        read += " (failed)"
    return (f"| {key} | {path} | {route_name} | {read} | {'yes' if passed(key, row) else 'no'} | "
            f"{s['tokens']:,} | {s['cached']:,} | {s['usd']:.7f} | {s['wall']/1000:.3f} | "
            f"{tail['tokens']:,} | {tail['usd']:.7f} | {tail['wall']/1000:.3f} |")


def common(data):
    return [n for n in TASKS if all(n + "." + p in data and passed(n, data[n + "." + p]) for p in PLANS)]


def render(data):
    routes = verify(data)
    print("# Autonomous first-call choices · measured results\n")
    print("[Protocol](picks.md) · [Sanitized records](../evidence/picks.jsonl)\n")
    print("Hit rate is cached input divided by all input. USD uses reported token counts and standard "
          "prices. Seconds are sums except the median. Overall figures include failures. The exploratory "
          "shared subset includes only tasks solved by all three arms.\n")
    print("| Sample | Arm | Exact | Calls | Reads | Input | Cached | Hit | Output | Tokens | USD | API s | "
          "Wall s | Median s |")
    print("| --- | --- |" + " ---: |"*12)
    for label, names in (("All", TASKS), ("Original six", list(TASKS)[:6]),
                         ("Large PDFs", list(TASKS)[6:]), ("Shared", common(data))):
        if not names:
            continue
        for plan in PLANS:
            keys = [n + "." + plan for n in names]
            print(f"| {label} | {plan} " + summary({k: data[k] for k in keys}))
    print("\n## Selections and follow-ups\n")
    print("Ranges are zero-based with an exclusive end. Tail columns are included in totals. They count the "
          "last request after a read, including the answer. Tail time starts when the read decision is ready.\n")
    print("| Trial | Selected | Delivery | Follow-up | Exact | Tokens | Cached | USD | Wall s | Tail tokens | "
          "Tail USD | Tail s |")
    print("| --- | --- | --- | --- | --- |" + " ---: |"*7)
    for key, row in data.items():
        print(detail(key, row, routes[key]))
    print("\n## Per-request usage\n")
    print("| Trial | Step | Input | Cached | Output | API ms | Status |")
    print("| --- | --- | ---: | ---: | ---: | ---: | --- |")
    for key, row in data.items():
        for i, s in enumerate(row["steps"]):
            action = "source" if not i else "read" if "read" in s else "answer"
            print(f"| {key} | {action} | {s['input']} | {s['cached']} | {s['output']} | {s['ms']} | {s['status']} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="?")
    render(read_records("picks", path=parser.parse_args().records))
