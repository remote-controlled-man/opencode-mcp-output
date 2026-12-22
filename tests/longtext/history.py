"""Study 14. A fresh dialogue for each document, policy and round."""

import argparse
import math
import re

from tests.driver import CALL_ID, parse
from . import picks, stability
from .cache_cost import charge
from .choice import correct, metrics
from .demand import READER, wire
from .measure import check
from .records import read_records

ARMS = ("eager", "stable", "reuse", "snapshot")
QUESTIONS = {
    "ocr-en": [
        ("Give the field notes number (notes) and image width in pixels (width).", {"notes":713, "width":1786}),
        ("Give the harbour (harbour) and island (island) desk book counts.", {"harbour":184, "island":137}),
        ("Give the archive note number (archive) and the sum of both desk counts (sum).", {"archive":924, "sum":321}),
    ],
    "pdf-depot": [
        ("Give the verified lot on page 7 (lot) and total page count (total).", {"lot":1329, "total":12}),
        ("Give the verified lot on page 11 (lot).", {"lot":1357}),
        ("Revisit page 7 and give its sensor tag (tag).", {"tag":207}),
    ],
    "word-stock": [
        ("What was the accepted cedar quantity (cedar)?", {"cedar":438}),
        ("Give the accepted pine quantity (pine) and combined accepted quantity (total).", {"pine":271, "total":709}),
        ("Give the final manifest code (final) and superseded code (old).", {"final":5621, "old":7943}),
    ],
    "read-zh": [
        ("Return the observation record number (record) and number of mornings (mornings).", {"record":713, "mornings":12}),
        ("How many bags were counted twice (duplicates) and how many days were rainy (rain)?", {"duplicates":7, "rain":2}),
        ("Return the archive note number (archive) and distance the sign moved in metres (metres).", {"archive":924, "metres":1}),
    ],
}


def schedule():
    names = list(QUESTIONS)
    for r in range(3):
        for j in range(4):
            i = (j+r) % 4
            for offset in (0,1,3,2):
                yield r+1, names[i], ARMS[(i+r+offset) % 4]


def audit(name, arm, turns, baseline):
    """Compare to the independently recorded controls in Study 13."""
    check(len(turns) == 3, "Incomplete dialogue")
    prefix = "1." + name + "."
    inline = baseline[prefix+"eager"]
    full = inline["initial"]
    expected_catalog = baseline[prefix+("eager" if arm=="eager" else "stable")]["steps"][0]["catalog"]
    original = (read_records("feedback")[name+".eager"]["source"] if name=="ocr-en"
                else stability.restored(full))
    seen = {}
    prior = 0
    refs = set()
    routes = []
    for i, row in enumerate(turns):
        steps = row["steps"]
        snapshot = arm == "snapshot" and i > 0
        check(row["sourceHash"] == (None if snapshot else inline["sourceHash"]), "Changed document")
        check(steps and all(s["catalog"] == expected_catalog and s["prior"] == prior for s in steps),
              "Changed catalog or missing history")
        actions = [s["action"] for s in steps]
        check(actions == ([] if snapshot else ["source"]) + (["read"] if "read" in actions else []) + ["answer"],
              "Unexpected actions")
        prior += len(steps)-1
        check(all(s["model"].startswith("gpt-5.5-") and s["tier"] in ("default",None)
                  and all(type(s[k]) is int and s[k]>=0 for k in ("ms","input","cached","output"))
                  and s["cached"]<=s["input"]<272000 and s["output"]<=512
                  and (s["action"]=="read") == ("read" in s) == ("result" in s) for s in steps)
              and all(s["status"]=="completed" for s in steps[:-1])
              and steps[-1]["status"] in ("completed","incomplete") and isinstance(row["answer"],str),
              "Invalid step or usage")
        check(type(row["ms"]) is int and 0 < sum(s["ms"] for s in steps) <= row["ms"]+2, "Invalid time")
        text = row["initial"]
        view = parse(text)
        ref = view.get("ref")
        if snapshot:
            check(text == turns[0]["initial"], "Changed snapshot")
            route = "snapshot"
        elif name=="pdf-depot" and arm!="eager":
            page = (6,10,6)[i]
            path = f"/pages/{page}"
            match = seen.get("") or seen.get(path)
            if match and arm=="reuse":
                expected = parse(baseline[prefix+"stable"]["initial"])
                del expected["preview"]
                expected.update(ref=ref, paths=[path], sameAsCall=match)
                check(view == expected, "Wrong page reference")
                route = "repeat"
            else:
                route = picks.route(text, {"_mcpOutput":[{"path":path}]}, original, guarded=True)
                check(route=="preview", "Expected page preview")
                seen.setdefault(path, CALL_ID+str(i))
        elif arm=="reuse" and i and name in ("word-stock","ocr-en"):
            check(view == {"$mcpOutput":READER, "ref":ref, "sameAsCall":CALL_ID+"0"}, "Wrong earlier call")
            route = "repeat"
        else:
            check(picks.same_inline(text,full), "Changed inline result")
            route = "inline"
        if ref is not None and not snapshot:
            check(re.fullmatch("[A-Za-z0-9_-]{16}",ref) and ref not in refs, "Invalid or repeated reference")
            refs.add(ref)
        if route=="repeat":
            check(ref, "Missing recovery reference")
        if "read" in actions:
            step = steps[-2]
            q = step["read"]
            check(ref and q.get("ref")==ref, "Wrong document reference")
            check(steps[-1]["ms"]-1 <= row["afterReadMs"] <= row["ms"]-sum(s["ms"] for s in steps[:-1])+2,
                  "Invalid recovery timing")
            if not picks.read_failed(step,original,True):
                result = picks.read_value(original,q,True)
                check(picks.normalized(parse(step["result"]))==picks.normalized(result), "Changed read")
                if set(q)=={"ref","path"} and isinstance(q["path"],str):
                    p = picks.selected(original,q,True).get("resolvedPath",q["path"])
                    # Only the first launch has a title request before source and read.
                    # A snapshot never supplies a new source for a later match.
                    if arm == "reuse":
                        seen.setdefault(p, f"read_{2 if i else 3}_{i}")
        else:
            check(row["afterReadMs"]==0, "Unexpected follow-up")
        routes.append(route)
    return routes


def exact(name, i, row):
    return row["steps"][-1]["status"]=="completed" and correct(row["answer"], QUESTIONS[name][i][1])


def failed(step):
    if "result" not in step:
        return False
    result = parse(step["result"])
    return isinstance(result,dict) and ("error" in result or result.get("$mcpOutput")=="partial")


def summarize(data, arm, indices=(0,1,2)):
    selected = stability.by_arm(data,arm)
    turns, score = [], 0
    for key, dialogue in selected.items():
        name = key.split(".")[1]
        for i in indices:
            turn = dialogue["turns"][i]
            turns.append(turn)
            score += exact(name,i,turn)
    m = metrics(turns)
    # Snapshot follow-ups can read on the first step. Both routes finish with one answer.
    tail = metrics([dict(steps=[r["steps"][-1] for r in turns if any("read" in s for s in r["steps"])],
                         ms=sum(r["afterReadMs"] for r in turns))])
    m.update(n=len(turns), exact=score, hit=m["cached"]/m["inputs"],
             cold=charge(m["inputs"],m["output"],0), tail=tail["tokens"], tail_usd=tail["usd"],
             tail_ms=tail["wall"], failures=sum(failed(s) for r in turns for s in r["steps"]),
             sources=sum(r["sourceHash"] is not None for r in turns),
             repeats=sum("sameAsCall" in parse(r["initial"]) and r["sourceHash"] is not None for r in turns),
             p90=sorted(r["ms"] for r in turns)[math.ceil(.9*len(turns))-1],
             elapsed=sum(v["elapsed"] for v in selected.values()) if len(indices)==3 else None)
    return m


def contrast(data, arm, control):
    def pairs(a):
        return {k.rsplit(".",1)[0]: metrics(row["turns"]) for k,row in stability.by_arm(data,a).items()}

    left, right = pairs(arm), pairs(control)
    check(left and left.keys()==right.keys(),"Incomplete comparison")
    keys = ("tokens","usd","wall")
    wins = {i:{k for k in keys if left[i][k]<right[i][k]} for i in left}
    matched = [i for i in left if all(exact(i.split(".")[1],j,r) for a in (arm,control)
                                      for j,r in enumerate(data[i+"."+a]["turns"]))]
    return dict(n=len(wins), cheaper=sum("usd" in w for w in wins.values()), faster=sum("wall" in w for w in wins.values()),
                both=sum({"usd","wall"}<=w for w in wins.values()), triple=sum(len(w)==3 for w in wins.values()),
                fully_correct=len(matched), qualified=sum(len(wins[i])==3 for i in matched),
                **{k:sum(left[i][k]-right[i][k] for i in left) for k in keys})


def blocks(data, pack=False):
    """Apply Study 13's byte-identical block sharing across questions."""
    flat = {f"{k}.{i}":r for k,d in data.items() for i,r in enumerate(d["turns"],1)}
    rows = stability.pack(flat) if pack else stability.expand(flat)
    return {k:dict(d, turns=[rows[f"{k}.{i}"] for i in range(1,len(d["turns"])+1)])
            for k,d in data.items()}


def verify(data, *, partial=False):
    jobs = [".".join(map(str,job)) for job in schedule()]
    check(data and list(data)==(jobs[:len(data)] if partial else jobs),"Unexpected dialogue schedule")
    controls = stability.expand(read_records("stability"))
    routes, ledger, models = {}, [], set()
    for key, row in data.items():
        check(row.get("live") is True,"Cannot score local responses")
        _, name, arm = key.split(".")
        turns = row["turns"]
        routes[key] = audit(name,arm,turns,controls)
        check(type(row["elapsed"]) is int and row["elapsed"]>=sum(v["ms"] for v in turns)-2,
              "Dialogue duration shorter than its turns")
        steps = [s for v in turns for s in v["steps"]]
        models.update(s["model"] for s in steps)
        ledger.append(dict(row,steps=steps,ms=row["elapsed"]))
    check(len(models)==1,"Model changed")
    stability.accounting(ledger)
    return routes


def table(rows, arm, label, indices=(0,1,2)):
    m = summarize(rows,arm,indices)
    elapsed = "—" if m["elapsed"] is None else f"{m['elapsed']/1000:.3f}"
    return (f"| {label} | {arm} | {m['exact']}/{m['n']} | {m['sources']} | {m['repeats']} | "
            f"{m['reads']} | {m['failures']} | {m['calls']} | {m['tokens']:,} | {m['hit']:.2%} | "
            f"{m['usd']:.6f} | {m['wall']/1000:.3f} | {m['median']/1000:.4f} | {m['p90']/1000:.3f} | {elapsed} |")


def groups(data):
    yield "All", data
    yield "Above marking floor", {k:r for k,r in data.items() if k.split(".")[1]!="read-zh"}
    for name in QUESTIONS:
        yield name, {k:r for k,r in data.items() if k.split(".")[1]==name}
    for i in range(1,4):
        yield f"Round {i}", {k:r for k,r in data.items() if k.startswith(f"{i}.")}


def render(data):
    routes = verify(data)
    print("# Document reuse · three consecutive questions\n")
    print("[Study 14](history.md) · [Session records](../evidence/history.jsonl)\n")
    print("## End to end\n")
    print("Sources counts fresh MCP calls. Repeats counts new results replaced with a reference. "
          "Reads includes failed reads. Calls counts model responses. Tokens include input and output. "
          "Hit is cached input over all input. USD uses reported usage at standard rates. "
          "Time sums question latencies, including recovery. Median and nearest-rank P90 are per question. "
          "Elapsed also includes local prestart and shutdown and is available for whole dialogues. "
          "All times are seconds. Misses count. Above marking floor excludes the short Filesystem result. "
          "[Accounting and interruptions](history.md#accounting).\n")
    print("| Sample | Arm | Exact | Sources | Repeats | Reads | Failed | Calls | Tokens | Hit | USD | Time | Median | P90 | Elapsed |")
    print("| --- | --- |"+" ---: |"*13)
    for label, rows in groups(data):
        for a in ARMS:
            print(table(rows,a,label))
    for label, indices in [("First",(0,)),("Second",(1,)),("Third",(2,)),("Follow-ups",(1,2))]:
        for a in ARMS:
            print(table(data,a,label,indices))

    print("\n## Input and recovery\n")
    print("Cold USD reprices all tokens with no discount. Tail covers the answer request after a read "
          "including its output. Tail time also includes executing the read. All tails are included in the totals.\n")
    print("| Arm | Input | Cached | Output | Cold USD | API s | Tail tokens | Tail USD | Tail s |")
    print("| --- |"+" ---: |"*8)
    for a in ARMS:
        m = summarize(data,a)
        print(f"| {a} | {m['inputs']:,} | {m['cached']:,} | {m['output']:,} | {m['cold']:.6f} | "
              f"{m['api']/1000:.3f} | {m['tail']:,} | {m['tail_usd']:.6f} | {m['tail_ms']/1000:.3f} |")

    print("\n## Paired dialogues\n")
    print("First arm minus second, matched by document and round. Count strict wins across whole dialogues. "
          "Both means cheaper and faster. Three also requires fewer tokens. Correct pairs have six exact answers. "
          "Qualified counts three-way wins within those correct pairs.\n")
    print("| Sample | Pair | N | Δ exact | Δ tokens | Δ USD | Δ time s | Cheaper | Faster | Both | Three | Correct pairs | Qualified |")
    print("| --- | --- |"+" ---: |"*11)
    for label, rows in groups(data):
        for i,a in enumerate(ARMS):
            for b in ARMS[:i]:
                m = contrast(rows,a,b)
                delta = summarize(rows,a)["exact"] - summarize(rows,b)["exact"]
                print(f"| {label} | {a} − {b} | {m['n']} | {delta:+} | {m['tokens']:+,} | {m['usd']:+.6f} | "
                      f"{m['wall']/1000:+.3f} | {m['cheaper']} | {m['faster']} | {m['both']} | {m['triple']} | {m['fully_correct']} | {m['qualified']} |")

    print("\n## Questions in measured order\n")
    print("Snapshot indicates no new source. Repeat indicates an earlier visible match after a fresh call.\n")
    print("| Dialogue | Q | Delivery | Exact | Reads | Failed | Calls | Input | Cached | Output | USD | Time s |")
    print("| --- | ---: | --- | --- |"+" ---: |"*8)
    for key,row in data.items():
        name = key.split(".")[1]
        for i,v in enumerate(row["turns"]):
            m = metrics([v])
            bad = sum(failed(s) for s in v["steps"])
            print(f"| {key} | {i+1} | {routes[key][i]} | {'yes' if exact(name,i,v) else 'no'} | "
                  f"{m['reads']} | {bad} | {m['calls']} | {m['inputs']:,} | {m['cached']:,} | "
                  f"{m['output']:,} | {m['usd']:.6f} | {m['wall']/1000:.3f} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records",nargs="?")
    parser.add_argument("--pack",action="store_true",help="Check and share identical initial blocks")
    args = parser.parse_args()
    rows = blocks(read_records("history",path=args.records))
    if args.pack:
        verify(rows)
        for item in blocks(rows,pack=True).items():
            print(wire(item))
    else:
        render(rows)
