"""Validate live first-call choices and regenerate the tables offline."""

import argparse
import re

from tests.driver import parse
from .cache_cost import charge
from .choice import correct, metrics, rejected
from .demand import READER
from .feedback import TASKS, digest, invalid_root_range
from .first import PLANS, schedule
from .records import read_records
from .measure import check, normalized


GUARDED = ("eager", "first", "guarded")
AUTO = ("eager", "guarded", "auto")


def tail_cost(rows):
    """Gross usage on requests after a reader decision, including the eventual answer."""
    steps = [s for row in rows for s in row["steps"][2:]]
    return metrics([{"steps": steps, "ms": sum(row["afterReadMs"] for row in rows)}])


def check_args(plan, args):
    check(isinstance(args, dict) and (not args or plan in ("first", "guarded") and set(args) == {"_mcpOutput"}),
          "Unexpected source arguments")
    if not args:
        return
    picks = args["_mcpOutput"]
    check(isinstance(picks, list) and 1 <= len(picks) <= 16, "Invalid selection count")
    for q in picks:
        check(isinstance(q, dict) and isinstance(q.get("path"), str) and set(q) <= {"path", "start", "count"}
              and all(type(q[k]) is int and q[k] >= lower for k, lower in (("start", 0), ("count", 1)) if k in q),
              "Invalid selection")


def spelling(key):
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", key):
        return key.lower().replace("-", "").replace("_", "")


def selected(doc, q, guarded=False):
    path = q["path"]
    if path and (not path.startswith("/") or re.search("~(?![01])", path)):
        raise ValueError("Invalid JSON Pointer")
    parts = path.split("/")
    for i, token in enumerate(parts[1:], 1):
        key = token.replace("~1", "/").replace("~0", "~")
        if guarded and isinstance(doc, list) and doc and key == "-1":
            parts[i] = key = str(len(doc) - 1)
        if guarded and isinstance(doc, dict) and key not in doc and spelling(key):
            matches = [name for name in doc if spelling(name) == spelling(key)]
            if len(matches) == 1:
                parts[i] = key = matches[0]
        if isinstance(doc, list) and re.fullmatch("0|[1-9][0-9]*", key) and int(key) < len(doc):
            doc = doc[int(key)]
        elif isinstance(doc, dict) and key in doc:
            doc = doc[key]
        else:
            raise ValueError("JSON Pointer not found")
    if "start" in q or "count" in q:
        start, count = q.get("start"), q.get("count")
        check(isinstance(doc, list) and type(start) is int and 0 <= start < 2**53
              and type(count) is int and 0 < count < 2**53, "Invalid array range")
        doc = doc[start:start+count]
    resolved = "/".join(parts)
    return {"value": doc} if path == resolved else {"resolvedPath": resolved, "value": doc}


def field_type(value):
    if isinstance(value, list):
        return len(value)
    return {str: "string", int: "number", float: "number", bool: "boolean",
            dict: "object", type(None): "null"}[type(value)]


def route(text, args, original, guarded=False):
    view = parse(text)
    directory = view.get("$mcpOutput") == READER
    try:
        preview = [dict(q, **selected(original, q, guarded)) for q in args.get("_mcpOutput", [])]
    except ValueError:
        check(not directory, "Invalid picks must stay inline")
        return "invalid"
    if not directory:
        return "inline"
    fields = {k: field_type(v) for k, v in original.items()}
    expected = {"$mcpOutput": READER, "ref": view.get("ref"), "fields": fields}
    if "warning" in original:
        expected["warning"] = original["warning"]
    if guarded:
        check(preview, "Guarded omission must stay inline")
        keys = {"width", "height", "line_count", "lineCount", "total_pages", "totalPages", "page_count", "pageCount",
                "max_chars", "maxChars", "truncated", "is_truncated", "isTruncated", "has_more", "hasMore"}
        visible = {q.get("resolvedPath", q["path"]) for q in preview}
        meta = {k: v for k, v in original.items() if k in keys and "/" + k not in visible
                and type(v) in (int, float, bool)}
        if meta:
            expected["metadata"] = meta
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


def read_value(original, query, guarded):
    if not isinstance(query["path"], list):
        return selected(original, query, guarded)["value"]
    items = []
    for q in query["path"]:
        try:
            items.append(selected(original, q, guarded))
        except ValueError as error:
            if not guarded:
                raise
            items.append({"error": str(error)})
    if any("error" in item for item in items):
        return {"$mcpOutput": "partial", "items": items}
    return [item["value"] for item in items]


def read_failed(step, original, guarded=False):
    query = step["read"]
    result = parse(step["result"])
    if isinstance(query.get("path"), list):
        check(set(query) == {"ref", "path"} and 1 <= len(query["path"]) <= 16, "Invalid batch shape")
    else:
        check(isinstance(query.get("path"), str) and set(query) <= {"ref", "path", "start", "count"},
              "Unexpected read shape")
    if result == {"error": {"type": "unknown", "message": "JSON Pointer not found"}, "content": []}:
        check(not guarded or not isinstance(query["path"], list), "Guarded batch must preserve valid items")
        paths = query["path"] if isinstance(query["path"], list) else [query]
        for item in paths:
            try:
                selected(original, item, guarded)
            except ValueError as error:
                if str(error) == "JSON Pointer not found":
                    return True
                raise
        raise ValueError("Rejected valid pointers")
    if invalid_root_range(step, query["ref"]) or rejected(step):
        return True
    if isinstance(query["path"], list):
        check_args("first", {"_mcpOutput": query["path"]})
    return False


def audit(plan, row, original, inline, name=None, *, page=None):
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
    guarded = plan in ("guarded", "auto")
    # The two explicit page numbers are independent expectations for the public tasks.
    # They are never sent to OpenCode or to the model as paths.
    if plan == "auto" and page is None:
        page = {"pdf-open": 0, "pdf-late": 46}.get(name)
    expected = {"_mcpOutput": [{"path": f"/pages/{page}"}]} if page is not None else args
    delivery = route(row["initial"], expected, original, guarded)
    if plan == "auto":
        check(delivery == ("preview" if page is not None else "inline"), "Unexpected automatic delivery")
        if page is not None:
            size = len(inline.encode())
            check(size >= 16384 and len(row["initial"].encode()) * 4 <= size, "Preview too large")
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
        if not read_failed(read, original, guarded):
            value = read_value(original, q, guarded)
            check(normalized(parse(read["result"])) == normalized(value), "Changed read result")
    else:
        check(row["afterReadMs"] == 0, "Unexplained follow-up time")
    return delivery


def verify(data, plans=PLANS):
    check(list(data) == [n + "." + p for n, p in schedule(plans)], "Trial coverage or order")
    originals = read_records("feedback")
    inline = read_records("first")
    routes = {}
    for name, plan in schedule(plans):
        key = name + "." + plan
        original = originals[name + ".eager"]["source"]
        baseline = inline["forward." + name + ".eager"]["capture"]["calls"][1]["output"]
        routes[key] = audit(plan, data[key], original, baseline, name)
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
    if key.endswith(".auto") and route_name == "preview":
        path = "local " + describe(parse(row["initial"])["preview"])
    read = describe(row["steps"][1].get("read"))
    result = parse(row["steps"][1].get("result", "null"))
    if isinstance(result, dict) and "error" in result:
        read += " (failed)"
    elif isinstance(result, dict) and result.get("$mcpOutput") == "partial":
        read += " (partial)"
    return (f"| {key} | {path} | {route_name} | {read} | {'yes' if passed(key, row) else 'no'} | "
            f"{s['tokens']:,} | {s['cached']:,} | {s['usd']:.7f} | {s['wall']/1000:.3f} | "
            f"{tail['tokens']:,} | {tail['usd']:.7f} | {tail['wall']/1000:.3f} |")


def common(data, plans=PLANS):
    return [n for n in TASKS if all(n + "." + p in data and passed(n, data[n + "." + p]) for p in plans)]


def comparison(name, inline, auto):
    base, new = metrics([inline]), metrics([auto])
    first, second = inline["steps"][0], auto["steps"][0]
    source = second["input"] - first["input"]
    other = new["inputs"] - base["inputs"] - source
    hit = second["cached"] - first["cached"]
    later = new["cached"] - base["cached"] - hit
    cold = charge(new["inputs"], new["output"], 0) - charge(base["inputs"], base["output"], 0)
    return (f"| {name} | {source:+,} | {other:+,} | {new['output']-base['output']:+,} | "
            f"{hit:+,} | {later:+,} | {cold:+.7f} | {new['usd']-base['usd']:+.7f} | "
            f"{(new['wall']-base['wall'])/1000:+.3f} |")


def render(data, plans=PLANS):
    routes = verify(data, plans)
    study, title = {
        PLANS: ("picks", "Autonomous first-call choices"),
        GUARDED: ("guarded", "Guarded first reads"),
        AUTO: ("auto", "Automatic previews"),
    }[plans]
    print(f"# {title} · measured results\n")
    print(f"[Protocol]({study}.md) · [Sanitized records](../evidence/{study}.jsonl)\n")
    print("Hit rate is cached input divided by all input. USD uses reported token counts and standard "
          "prices. Seconds are sums except the median. Overall figures include failures. The exploratory "
          "shared subset includes only tasks solved by all three arms.\n")
    if plans == AUTO:
        print("Local paths come from the plugin after the source returns. Calls count recorded responses. "
              "The [accounting notes](auto.md#accounting) cover interruptions and retry costs.\n")
    if plans == GUARDED:
        print("Calls count recorded responses. Transport attempts without usage are excluded from token "
              "and cost totals. See the [interruption log](guarded.md#interrupted-requests) for the published run.\n")
    print("| Sample | Arm | Exact | Calls | Reads | Input | Cached | Hit | Output | Tokens | USD | API s | "
          "Wall s | Median s |")
    print("| --- | --- |" + " ---: |"*12)
    for label, names in (("All", TASKS), ("Original six", list(TASKS)[:6]),
                         ("Large PDFs", list(TASKS)[6:]), ("Shared", common(data, plans))):
        if not names:
            continue
        for plan in plans:
            keys = [n + "." + plan for n in names]
            print(f"| {label} | {plan} " + summary({k: data[k] for k in keys}))
    if plans == AUTO:
        print("\n## Automatic minus inline\n")
        print("Source is the first request. Later includes all following requests. Cold USD removes "
              "the cache discount. USD includes reported cached input. Negative costs indicate savings.\n")
        print("| Task | Source input | Later input | Output | Source cached | Later cached | Cold USD | USD | Wall s |")
        print("| --- |" + " ---: |"*8)
        for name in TASKS:
            print(comparison(name, data[name + ".eager"], data[name + ".auto"]))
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
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--guarded", action="store_true")
    group.add_argument("--auto", action="store_true")
    args = parser.parse_args()
    study, plans = ("auto", AUTO) if args.auto else ("guarded", GUARDED) if args.guarded else ("picks", PLANS)
    render(read_records(study, path=args.records), plans)
