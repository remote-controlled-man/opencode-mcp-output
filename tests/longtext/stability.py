"""Study 13. Fixed tasks, order and scoring for repeated cache-aware previews."""

import argparse
import base64
import hashlib
import math
import re

from tests.driver import parse
from . import picks
from .cache_cost import charge
from .choice import correct, metrics
from .demand import READER, wire
from .feedback import TASKS as ORIGINAL, digest, hit_fraction
from .measure import check
from .records import read_records

ARMS = ("eager", "auto", "stable", "aware")
SHEETS = {"pdf-depot": (12, 7, 1280), "pdf-tide": (32, 23, 3410), "pdf-audit": (16, 4, 7890)}
PAGE = {"pdf-open": 1, "pdf-late": 47, **{k: v[1] for k, v in SHEETS.items()}}
TASKS = {
    **ORIGINAL,
    "pdf-depot": dict(tool="reader.read_pdf_as_text", mode="direct",
                      question="On page 7 of the depot log, what is the verified lot number (lot)? "
                               "Include the total page count (total). Give integers.",
                      gold={"lot": 1329, "total": 12}),
    "pdf-tide": dict(tool="reader.read_pdf_as_text", mode="code",
                     question="Find the confirmed tide station reading on page 23 (reading) and its "
                              "sensor tag (tag). Return both as integers.",
                     gold={"reading": 3571, "tag": 223}),
    "pdf-audit": dict(tool="reader.read_pdf_as_text", mode="direct",
                      question="Return the clearance code on page 4 (local) and the clearance code on "
                               "the final page (last). Use integers for both.",
                      gold={"local": 7918, "last": 8002}),
    "word-stock": dict(tool="mark.convert_to_markdown", mode="code",
                       question="Give the integer accepted quantities for cedar (cedar) and pine (pine), "
                                "their sum (sum) and the final manifest code (manifest).",
                       gold={"cedar": 438, "pine": 271, "sum": 709, "manifest": 5621}),
}


def schedule():
    # Four balanced orders. Rotate a task through three of them and vary task order too.
    tasks = list(TASKS)
    for r in range(3):
        for j in range(len(tasks)):
            i = (j + 5 * r) % len(tasks)
            for offset in (0, 1, 3, 2):
                yield r + 1, tasks[i], ARMS[(i + r + offset) % 4]


def preview(arm, name, size, shown, hit):
    if arm == "eager" or name not in PAGE or size < 16384 or 4*shown > size:
        return False
    return arm != "aware" or (size - shown) * (1 - 0.9*hit) >= 12288


def pack(raw):
    # Avoid repeating large PDF blocks. Preserve key order, whitespace and checksums exactly.
    seen, packed = {}, {}
    for k, row in raw.items():
        text = row["initial"]
        first = seen.setdefault(text, k)
        packed[k] = dict(row, initial=text if k == first else {"sameAs": first})
    return packed


def expand(data):
    result = {}
    for k, row in data.items():
        text = row["initial"]
        if isinstance(text, dict):
            check(set(text) == {"sameAs"} and text["sameAs"] in result, "Unknown inline block")
            text = result[text["sameAs"]]["initial"]
        result[k] = dict(row, initial=text)
    return result


def check_catalog(arm, steps, shown):
    seen = {}
    for i, step in enumerate(steps):
        visible = arm in ("stable", "aware") or (arm == "auto" and i > 0 and shown)
        value = step["catalog"]
        check(step["reader"] is visible and re.fullmatch("[0-9a-f]{64}", value)
              and seen.setdefault(visible, value) == value, "Unexpected catalog or reader")
    check(len(set(seen.values())) == len(seen), "Catalog unchanged after reader switch")


def restored(text):
    view = parse(text)
    if "$mcpOutput" not in view:
        return view
    check(view["$mcpOutput"] == "full_text/v1" and view["from"] == "pages", "Expected compact PDF")
    doc = view["data"]
    gaps = view["gaps"]
    check(len(gaps) == len(doc["pages"]) + 1 and doc["full_text"] is None, "Invalid reconstruction")
    doc["full_text"] = "".join(gaps[i] + page["text"] for i, page in enumerate(doc["pages"])) + gaps[-1]
    encoded = base64.urlsafe_b64encode(hashlib.sha256(wire(doc).encode()).digest())
    check(encoded.decode().rstrip("=") == view["sha256"], "Wrong PDF checksum")
    return doc


def accounting(rows, *, limit=432, budget=20):
    last, spent, extra = 0, 0, 0
    for row in rows:
        n, total = row["attempt"], row["committed"]
        skipped = n - last - len(row["steps"])
        difference = total - spent - metrics([row])["usd"]
        check(type(n) is int and skipped >= 0 and n <= limit and spent <= total <= budget, "Budget exceeded")
        if skipped:
            check(difference > 0, "Unaccounted attempt")
            extra += difference
        else:
            check(math.isclose(difference, 0, abs_tol=1e-9), "Ledger mismatch")
        last, spent = n, total
    return extra


def validate_pair(name, arm, row, source, inline, automatic):
    # A veto hides the candidate. Reconstruct its size from the matching dynamic control.
    # References have a fixed width and the paged fixtures are deterministic.
    hit = hit_fraction(row)
    shown = preview(arm, name, len(inline.encode()), len(automatic.encode()), hit)
    page = PAGE[name] - 1 if shown else None
    route = picks.audit("auto" if arm != "eager" else "eager", row, source, inline, page=page)
    check(shown == (route == "preview"), "Wrong route")
    if shown:
        ref = parse(row["initial"])["ref"]
        check(re.fullmatch("[A-Za-z0-9_-]{16}", ref) and
              len(automatic.encode()) == len(row["initial"].encode()), "Preview size or reference")
    check_catalog(arm, row["steps"], shown)
    return shown


# Normalized tool replies from the local preflight. The live runs must use these same sources.
FRESH = {
    "pdf-depot": "6c59febb8747c1d5084bcd9bd9fe55dfacf62d410a0ecb625f45dad23bd0554e",
    "pdf-tide": "43c9f0a2c9142cb57e1754f353199b5b678bb8c2af9c685ad1764ffdfe0476fb",
    "pdf-audit": "c3448b44888ffc0a31ec7ac347505635fc9a9b9ae3bcb7941b7cb45c30bcb5ae",
    "word-stock": "d8698fed143a6490bdd1f1ee626b5b1183aa4045b28509210c554de57ed83f54",
}


def controls(data, name, old, first):
    if name in ORIGINAL:
        return (old[name+".eager"]["source"],
                first["forward."+name+".eager"]["capture"]["calls"][1]["output"])
    text = data["1."+name+".eager"]["initial"]
    source = restored(text)
    check(digest(source) == FRESH[name], "Changed fresh fixture")
    return source, text


def verify(data):
    expected = [".".join(map(str, entry)) for entry in schedule()]
    check(list(data) == expected, "Unexpected schedule")
    old, first = read_records("feedback"), read_records("first")
    paths = {}
    for name in TASKS:
        source, inline = controls(data, name, old, first)
        for r in range(1, 4):
            prefix = f"{r}.{name}."
            automatic = data[prefix+"auto"]["initial"]
            if name in PAGE:
                check(parse(automatic).get("$mcpOutput") == READER, "Missing automatic page control")
            for arm in ARMS:
                key = prefix+arm
                row = data[key]
                paths[key] = validate_pair(name, arm, row, source, inline, automatic)
                check(row["steps"][-1]["status"] in ("completed","incomplete"), "Unexpected status")
                for step in row["steps"]:
                    control = "stable" if step["reader"] else "eager"
                    check(step["catalog"] == data[prefix+control]["steps"][0]["catalog"],
                          "Different catalogs for the same reader visibility")
    check(len({s["model"] for row in data.values() for s in row["steps"]}) == 1, "Model changed")
    accounting(data.values())
    return paths


def exact(key, row):
    name = key.split(".")[1]
    return row["steps"][-1]["status"] == "completed" and correct(row["answer"], TASKS[name]["gold"])


def stats(data):
    rows = list(data.values())
    m = metrics(rows)
    tail = picks.tail_cost(rows)
    source = [row["steps"][0] for row in rows]
    n = sum(s["input"] for s in source)
    k = sum(s["cached"] for s in source)
    m.update(exact=sum(exact(key, row) for key, row in data.items()), n=len(rows),
             hit=m["cached"]/m["inputs"], source_hit=k/n, source_input=n,
             later_hit=(m["cached"]-k)/(m["inputs"]-n),
             tail=tail["tokens"], tail_usd=tail["usd"], tail_ms=tail["wall"],
             cold=charge(m["inputs"], m["output"], 0),
             p90=sorted(r["ms"] for r in rows)[math.ceil(.9*len(rows))-1])
    return m


def by_arm(data, arm):
    return {key: row for key, row in data.items() if key.endswith("."+arm)}


def contrast(data, arm, control):
    a, b = by_arm(data, arm), by_arm(data, control)
    def ids(rows):
        return {k.rsplit(".",1)[0] for k in rows}

    check(ids(a) == ids(b) and a, "Unpaired tasks")
    left, right = stats(a), stats(b)
    wins = faster = both = 0
    for key in ids(a):
        m, n = metrics([a[key+"."+arm]]), metrics([b[key+"."+control]])
        cheaper = m["usd"] < n["usd"]
        quick = m["wall"] < n["wall"]
        wins += cheaper
        faster += quick
        both += cheaper and quick
    return dict(exact=left["exact"]-right["exact"], tokens=left["tokens"]-right["tokens"],
                usd=left["usd"]-right["usd"], ms=left["wall"]-right["wall"], wins=wins, faster=faster,
                both=both, n=len(a))


def vetoed(data):
    # Descriptive subgroup selected by the aware arm. Keep all four measurements together.
    blocks = {k.rsplit(".", 1)[0] for k, row in by_arm(data, "aware").items()
              if k.split(".")[1] in PAGE and parse(row["initial"]).get("$mcpOutput") != READER}
    return {k:v for k,v in data.items() if k.rsplit(".",1)[0] in blocks}


def groups(data):
    yield "All", data
    for label, names in [
        ("Original six", set(ORIGINAL)-set(PAGE)), ("Original large", set(ORIGINAL) & set(PAGE)),
        ("New", set(FRESH)), ("All paged targets", set(PAGE)),
    ]:
        yield label, {k:r for k,r in data.items() if k.split(".")[1] in names}
    switched = vetoed(data)
    if switched:
        yield "Vetoed", switched
    for r in range(1,4):
        yield f"Round {r}", {k:v for k,v in data.items() if k.startswith(str(r)+".")}


def render(data):
    paths = verify(data)
    print("# Stable tools and cache-aware previews · measured results\n")
    print("[Study and accounting](stability.md) · [Records](../evidence/stability.jsonl)\n")
    print("Every completed trial counts, including misses. An exact answer requires the right JSON types. "
          "Tokens include output. Hit is cached input over input. USD uses actual cache usage at standard "
          "rates. Cold USD reprices the same tokens without cache discounts. Times are sums in seconds "
          "except the median and nearest-rank P90. [Interruptions](stability.md#accounting) are separate.\n")
    print("Vetoed is the exploratory subset of eligible page tasks where the aware arm returned the full "
          "block. All arms use those same task-round pairs. New includes three PDFs and one DOCX.\n")
    print("## End to end\n")
    print("| Sample | Arm | Exact | Previews | Reads | Calls | Input | Cached | Hit | Output | Tokens | USD | Cold USD | API s | Wall s | Median s | P90 s |")
    print("| --- | --- |"+" ---: |"*15)
    for label, group in groups(data):
        for arm in ARMS:
            rows = by_arm(group, arm)
            m = stats(rows)
            print(f"| {label} | {arm} | {m['exact']}/{len(rows)} | {sum(paths[k] for k in rows)} | "
                  f"{m['reads']} | {m['calls']} | {m['inputs']:,} | {m['cached']:,} | {m['hit']:.2%} | "
                  f"{m['output']:,} | {m['tokens']:,} | {m['usd']:.7f} | {m['cold']:.7f} | "
                  f"{m['api']/1000:.3f} | {m['wall']/1000:.3f} | {m['median']/1000:.4f} | {m['p90']/1000:.3f} |")

    print("\n## Paired comparisons\n")
    print("Differences subtract the second arm from the first. Matched by task and round. "
          "Cheaper and faster are strict counts. Both requires both in the same pair. Subgroups overlap.\n")
    print("| Sample | Difference | Pairs | Exact | Tokens | USD | Wall s | Cheaper | Faster | Both |")
    print("| --- | --- |"+" ---: |"*8)
    for label, group in groups(data):
        for a,b in [("auto","eager"), ("stable","eager"), ("stable","auto"),
                    ("aware","stable"), ("aware","auto"), ("aware","eager")]:
            m = contrast(group, a, b)
            print(f"| {label} | {a} − {b} | {m['n']} | {m['exact']:+} | {m['tokens']:+,} | "
                  f"{m['usd']:+.7f} | {m['ms']/1000:+.3f} | {m['wins']} | {m['faster']} | {m['both']} |")

    print("\n## Catalogs and follow-ups\n")
    print("Same counts sessions with an identical ordered tool catalog across every step. "
          "Later includes answer and any follow-up inputs. Tail is the entire request after a read decision "
          "plus local read time for tail seconds. Tail is already included above.\n")
    print("| Arm | Same | Source input | Source hit | Later input | Later hit | Reads | Tail tokens | Tail USD | Tail s |")
    print("| --- |"+" ---: |"*9)
    for arm in ARMS:
        rows = by_arm(data, arm)
        m = stats(rows)
        stable = sum(len({s['catalog'] for s in r['steps']}) == 1 for r in rows.values())
        print(f"| {arm} | {stable}/{len(rows)} | {m['source_input']:,} | {m['source_hit']:.2%} | "
              f"{m['inputs']-m['source_input']:,} | {m['later_hit']:.2%} | {m['reads']} | "
              f"{m['tail']:,} | {m['tail_usd']:.7f} | {m['tail_ms']/1000:.3f} |")

    print("\n## Eligible decisions\n")
    print("The aware arm revisits these cases only. Bytes come from the matching control views. "
          "The score is the byte saving times one minus 0.9 times the source hit fraction. "
          "The cutoff is 12,288. Later hit is diagnostic only. Deltas subtract stable.\n")
    print("| Round | Task | Inline B | Preview B | Source hit | Score | Delivery | Later hit | Δ tokens | Δ USD | Δ wall s |")
    print("| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |")
    for key, row in by_arm(data, "aware").items():
        r, task, _ = key.split(".")
        if task not in PAGE:
            continue
        prefix = r+"."+task+"."
        original, shown = [len(data[prefix+a]["initial"].encode()) for a in ("eager","auto")]
        m = stats({key:row})
        diff = contrast({key:row, prefix+"stable":data[prefix+"stable"]}, "aware", "stable")
        score = (original-shown) * (1-0.9*m["source_hit"])
        print(f"| {r} | {task} | {original:,} | {shown:,} | {m['source_hit']:.2%} | {score:,.1f} | "
              f"{'preview' if paths[key] else 'inline'} | {m['later_hit']:.2%} | {diff['tokens']:+,} | "
              f"{diff['usd']:+.7f} | {diff['ms']/1000:+.3f} |")

    print("\n## Sessions in measured order\n")
    print("| Trial | Delivery | Exact | Reads | Source hit | Later hit | Tokens | USD | Wall s |")
    print("| --- | --- | --- |"+" ---: |"*6)
    for key,row in data.items():
        m = stats({key:row})
        print(f"| {key} | {'preview' if paths[key] else 'inline'} | {'yes' if m['exact'] else 'no'} | "
              f"{m['reads']} | {m['source_hit']:.2%} | {m['later_hit']:.2%} | {m['tokens']:,} | "
              f"{m['usd']:.7f} | {m['wall']/1000:.3f} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", nargs="?")
    parser.add_argument("--pack", action="store_true", help="Print validated records with identical blocks shared")
    args = parser.parse_args()
    data = expand(read_records("stability",path=args.records))
    if args.pack:
        verify(data)
        for entry in pack(data).items():
            print(wire(entry))
    else:
        render(data)
