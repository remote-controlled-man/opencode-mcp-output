"""Study 15. Fixed questions and crossover order for file-version checks."""

import argparse
import re

from tests.driver import CALL_ID, parse
from . import history, picks, stability
from .choice import correct, metrics
from .demand import READER, wire
from .feedback import digest
from .history import QUESTIONS
from .measure import check
from .records import read_records

ARMS = ("refresh","version","fill")
CHANGED = {
    "ocr-en": ({"harbour":268,"island":137}, {"archive":853,"sum":405}),
    "pdf-depot": ({"lot":8654}, {"tag":603}),
    "word-stock": ({"pine":367,"total":805}, {"final":6395,"old":7943}),
    "read-zh": ({"duplicates":9,"rain":2}, {"archive":853,"metres":1}),
}


def key(name, case, i):
    return CHANGED[name][i-1] if i and case=="edit" else QUESTIONS[name][i][1]


def schedule():
    names = list(QUESTIONS)
    for r in range(2):
        for j in range(4):
            name = names[(j+r)%4]
            for k in range(2):
                case = ("steady","edit")[(j+k)%2]
                order = [ARMS[(j*2+k+i)%3] for i in range(3)]
                for arm in (reversed(order) if r else order):
                    yield r+1, name, case, arm


NEW = {
    "ocr-en":"cb3aff508a21c6cacd693a5bed957a8385cf9425b45159f20ea0dab790e0a01f",
    "pdf-depot":"30c3dd2714a5cd4fbb46f3b43719df84976e081dd671b1f2932e8d48d78c84ad",
    "read-zh":"c94808d073f1b5f0a41d5e85a448fac3ee8b8f95621bf62168f9fe29e52467ce",
    "word-stock":"b80578f6c7bed2906c8f89193443d112c4145b0b22b317805e9c7548bc07b69b",
}


def controls():
    docs = read_records("version-sources")
    baseline = read_records("stability")
    for name in QUESTIONS:
        check(digest(docs[name+".old"])==baseline["1."+name+".stable"]["sourceHash"] and
              digest(docs[name+".new"])==NEW[name],"Changed reference document")
    return docs


def observations(name,case,arm,turns,docs,catalog, *, autonomous=False, local=False, append=False, scripted=False):
    check(len(turns)==3,"Missing questions")
    hashes = [t["fileHash"] for t in turns]
    check(all(re.fullmatch("[a-f0-9]{64}",v) for v in hashes) and hashes[1]==hashes[2] and
          (hashes[0]==hashes[1])==(case=="steady"),"File versions do not match scenario")
    sources = {digest(docs[name+"."+k]):docs[name+"."+k] for k in ("old","new")}
    prior, latest = 0, None
    rows, seen = [], {}
    for i,t in enumerate(turns):
        edited = case=="edit" and i>0
        steps = t["steps"]
        fresh_call = t["sourceHash"] is not None
        if fresh_call:
            latest = i
            check(t["sourceHash"] in sources,"Unknown source")
        check(arm!="refresh" or fresh_call,"Skipped a required source")
        if latest is None:
            check(autonomous and t["used"] is None and t["initial"] is None and t["added"] is None
                  and len(steps)==1, "Missing source")
            current = False
        else:
            if local:
                check(t["used"]==turns[latest]["used"] and re.fullmatch("call_mcp_refresh_[0-9a-f]{32}",t["used"])
                      and (not fresh_call or all(p["used"]!=t["used"] for p in turns[:i])),
                      "Wrong local source reference")
            else:
                check(t["used"]==CALL_ID+str(latest),"Missing or misdirected source")
            origin = turns[latest]
            doc = sources[origin["sourceHash"]]
            current = hashes[i]==hashes[latest] and doc==docs[name+(".new" if edited else ".old")]
        read = any(s["action"]=="read" for s in steps)
        check([s["action"] for s in steps]==(["source"] if fresh_call and not local else [])+
              (["read"] if read else [])+["answer"],"Wrong sequence")
        check(all(s["catalog"]==(catalog[i] if local else catalog) and s["prior"]==prior
                  and (s["model"]=="local" if scripted else s["model"].startswith("gpt-5.5-"))
                  and s["tier"] in ("default",None) and (s["action"]=="read")==("read" in s)==("result" in s)
                  and all(type(s[k]) is int and s[k]>=0 for k in ("ms","input","cached","output"))
                  and s["cached"]<=s["input"]<272000 and s["output"]<=512 for s in steps)
              and all(s["status"]=="completed" for s in steps[:-1])
              and steps[-1]["status"] in ("completed","incomplete") and isinstance(t["answer"],str)
              and type(t["ms"]) is int and (0 if scripted else 1)<=sum(s["ms"] for s in steps)<=t["ms"]+2,
              "Inconsistent history, timing or usage")
        prior += len(steps)-1 + int(local and fresh_call) + int(append and t["added"] is not None)
        if latest is not None and not fresh_call:
            expected = parse(origin["initial"])
            if t["added"] is not None:
                check(arm=="fill" and name=="pdf-depot","Unexpected expansion")
                if not read and not append:
                    expected["preview"].append(t["added"])
            check(expected==parse(t["initial"]),"Old result changed")
        else:
            check(t["added"] is None,"Fresh call cannot augment history")
        if not read:
            check(t["afterReadMs"]==0,"Unexpected follow-up")
        route = "absent" if latest is None else validate_delivery(name,arm,i,t,doc,seen)
        complete = steps[-1]["status"]=="completed"
        rows.append(dict(t,route=route,fresh=current,exact=complete and correct(t["answer"],key(name,case,i)),
                         oldAnswer=edited and complete and correct(t["answer"],key(name,"steady",i))))
    for i,row in enumerate(rows):
        row["covered"] = covered(name,rows,i)
    return rows


def covered(name,rows,i):
    """Evidence available before the model decides on a possible reader call."""
    t = rows[i]
    if not t["fresh"]:
        return False
    if name!="pdf-depot" or t["route"]=="repeat" or t["added"] is not None:
        return True
    path = "/pages/" + str((6,10,6)[i])
    v = parse(t["initial"])
    if any(x["path"]==path for x in v.get("preview",[])):
        return True
    for row in rows[:i]:
        for step in row["steps"]:
            q = step.get("read")
            if q and not history.failed(step) and q=={"ref":v["ref"],"path":q["path"]} and q["path"] in ("",path):
                return True
    return False


def validate_delivery(name,arm,i,t,doc,seen):
    """Keep document identity, per-path coverage and reader output separate."""
    view = parse(t["initial"])
    skipped = t["sourceHash"] is None
    ref = view.get("ref")
    added = t["added"]
    path = "/pages/" + str((6,10,6)[i])
    coverage = seen.setdefault(digest(doc),{})
    latest = t["used"]
    route = "skip"
    read = next((s for s in t["steps"] if "read" in s),None)
    if ref is not None:
        check(re.fullmatch("[A-Za-z0-9_-]{16}",ref),"Invalid reference")
        if not skipped:
            check(ref not in seen,"Repeated reference")
            seen[ref] = latest
        check(seen.get(ref)==latest,"Reference outside current source")
    if added is not None:
        check(skipped and arm=="fill" and name=="pdf-depot" and path not in coverage and "" not in coverage
              and added=={"path":path,"value":doc["pages"][(6,10,6)[i]]},"Incorrect automatic field")
        route = "fill"
    if not skipped:
        earlier = coverage.get("") or (coverage.get(path) if name=="pdf-depot" else None)
        if "sameAsCall" in view:
            check(ref and earlier and view["sameAsCall"]==earlier,"Uncovered reference")
            expected = {"$mcpOutput":READER,"ref":ref,"sameAsCall":earlier}
            if name=="pdf-depot":
                expected.update(paths=[path],metadata={"total_pages":12},
                                fields={k:picks.field_type(v) for k,v in doc.items()})
            check(expected==view,"Wrong reference shape")
            route = "repeat"
        elif name=="pdf-depot":
            args = {"_mcpOutput":[{"path":path}]}
            check(picks.route(t["initial"],args,doc,guarded=True)=="preview","Missing page")
            coverage.setdefault(path,latest)
            route = "preview"
        else:
            if name=="ocr-en":
                check(view.get("$mcpOutput")=="full_text/v1" and view.get("from")=="lines"
                      and view.get("join")=="\n" and re.fullmatch("[A-Za-z0-9_-]{43}",view["sha256"])
                      and view["data"]==dict(doc,full_text=None)
                      and "\n".join(x["text"] for x in doc["lines"])==doc["full_text"],"Changed OCR")
            else:
                check(view==doc,"Wrong inline content")
            coverage.setdefault("",latest)
            route = "inline"
    if read:
        q = read["read"]
        check(ref and q.get("ref")==ref,"Wrong read reference")
        steps = t["steps"]
        check(steps[-1]["ms"]-1 <= t["afterReadMs"] <= t["ms"]-sum(s["ms"] for s in steps[:-1])+2,
              "Invalid read timing")
        if not picks.read_failed(read,doc,True):
            check(parse(read["result"])==picks.read_value(doc,q,True),"Changed read result")
            if set(q)=={"ref","path"} and isinstance(q["path"],str):
                p = picks.selected(doc,q,True).get("resolvedPath",q["path"])
                coverage.setdefault(p,f"read_{1 if skipped else 2 if i else 3}_{i}")
    return route


def verified(data, *, partial=False):
    expected = [".".join(map(str,j)) for j in schedule()]
    check(data and list(data)==(expected[:len(data)] if partial else expected),"Unexpected schedule")
    docs = controls()
    baseline = read_records("stability")
    results, ledger, models = {}, [], set()
    for label,row in data.items():
        check(row.get("live") is True,"Cannot score scripted answers")
        _,name,case,arm = label.split(".")
        catalog = baseline["1."+name+".stable"]["steps"][0]["catalog"]
        turns = observations(name,case,arm,row["turns"],docs,catalog)
        steps = [s for r in turns for s in r["steps"]]
        models.update(s["model"] for s in steps)
        check(type(row["elapsed"]) is int and row["elapsed"]>=sum(t["ms"] for t in turns)-2,
              "Elapsed time shorter than questions")
        check(row["committed"]<=12,"Above budget")
        ledger.append(dict(row,ms=row["elapsed"],steps=steps))
        results[label] = dict(row,turns=turns)
    check(len(models)==1,"Model changed")
    stability.accounting(ledger)
    return results


def subset(data,arm):
    return {k.rsplit(".",1)[0]:row for k,row in data.items() if k.endswith("."+arm)}


def stats(data,arm,indices=(0,1,2)):
    rows = list(subset(data,arm).values())
    turns = [row["turns"][i] for row in rows for i in indices]
    m = metrics(turns)
    tail = metrics([dict(steps=t["steps"][-1:],ms=t["afterReadMs"])
                    for t in turns if any("read" in s for s in t["steps"])] or [dict(steps=[],ms=0)])
    m.update(n=len(turns),sources=sum(t["sourceHash"] is not None for t in turns),
             fills=sum(t["route"]=="fill" for t in turns), hit=m["cached"]/m["inputs"],
             failed=sum(history.failed(s) for t in turns for s in t["steps"]),
             elapsed=sum(d["elapsed"] for d in rows) if len(indices)==3 else None,
             tail=tail["tokens"],tailMs=tail["wall"],tailCost=tail["usd"])
    for field in ("exact","fresh","oldAnswer"):
        m[field] = sum(t[field] for t in turns)
    return m


def paired(data,arm,control, *, outcome="exact"):
    a,b = subset(data,arm),subset(data,control)
    check(a and a.keys()==b.keys(),"Unmatched dialogues")
    wins = dict.fromkeys(("tokens","wall","usd","triple","qualified","both"),0)
    for k in a:
        x,y = metrics(a[k]["turns"]),metrics(b[k]["turns"])
        improved = [f for f in ("tokens","wall","usd") if x[f]<y[f]]
        for f in improved:
            wins[f] += 1
        good = all(t[outcome] and t["fresh"] for row in (a[k],b[k]) for t in row["turns"])
        wins["both"] += good
        if len(improved)==3:
            wins["triple"] += 1
            if good:
                wins["qualified"] += 1
    return dict(n=len(a),**wins)


def groups(data):
    all_questions = (0,1,2)
    edited = {k:v for k,v in data.items() if ".edit." in k}
    yield "All",data,all_questions
    yield "Unchanged",{k:v for k,v in data.items() if ".steady." in k},all_questions
    yield "With edit",edited,all_questions
    yield "After edit",edited,(1,2)
    yield "First changed question",edited,(1,)
    yield "Repeat after edit",edited,(2,)
    yield "All follow-ups",data,(1,2)
    for name in QUESTIONS:
        yield name,{k:v for k,v in data.items() if k.split(".")[1]==name},all_questions
    for r in (1,2):
        yield f"Round {r}",{k:v for k,v in data.items() if k.startswith(str(r)+".")},all_questions


def render(data):
    print("# File version checks and automatic field selection\n")
    print("[Study 15](versions.md) · [Dialogues](../evidence/versions.jsonl) · "
          "[Source controls](../evidence/version-sources.jsonl)\n")
    print("## Outcomes\n")
    print("Current counts questions with the right document revision. Visible also requires the target "
          "in the context before any optional read. Old counts exact matches to the former key after an edit. "
          "MCP counts source calls. Fill counts automatic additions. Reads include failures. "
          "API counts model responses. Tokens include input and output. Hit is cached input over input. "
          "USD applies standard rates to measured usage. Time sums question latencies through the answer. "
          "Median is per question. Elapsed includes prestart and shutdown for complete dialogues. Times are seconds. "
          "[Protocol and accounting](versions.md#accounting).\n")
    print("| Sample | Policy | Exact | Current | Visible | Old | MCP | Fill | Reads | Failed | API | Tokens | Hit | USD | Time | Median | Elapsed |")
    print("| --- | --- |"+" ---: |"*15)
    for label,group,indices in groups(data):
        if not group:
            continue
        for a in ARMS:
            m = stats(group,a,indices)
            visible = sum(row["turns"][i]["covered"] for row in subset(group,a).values() for i in indices)
            elapsed = "—" if m["elapsed"] is None else f"{m['elapsed']/1000:.3f}"
            print(f"| {label} | {a} | {m['exact']}/{m['n']} | {m['fresh']} | {visible} | {m['oldAnswer']} | "
                  f"{m['sources']} | {m['fills']} | {m['reads']} | {m['failed']} | {m['calls']} | "
                  f"{m['tokens']:,} | {m['hit']:.2%} | {m['usd']:.6f} | {m['wall']/1000:.3f} | "
                  f"{m['median']/1000:.4f} | {elapsed} |")

    print("\n## Cache and recovery\n")
    print("Cold reprices the same tokens without cache discounts. Tail covers the answer after a read, "
          "including the local read in Tail time. All tail values are included above.\n")
    print("| Policy | Input | Cached | Output | Cold USD | API seconds | Tail tokens | Tail USD | Tail seconds |")
    print("| --- |"+" ---: |"*8)
    for a in ARMS:
        m = stats(data,a)
        cold = stability.charge(m["inputs"],m["output"],0)
        print(f"| {a} | {m['inputs']:,} | {m['cached']:,} | {m['output']:,} | {cold:.6f} | {m['api']/1000:.3f} | "
              f"{m['tail']:,} | {m['tailCost']:.6f} | {m['tailMs']/1000:.3f} |")

    print("\n## Paired dialogues\n")
    print("Each comparison matches a document, change condition and round. Wins require strictly smaller totals. "
          "Joint counts simultaneous wins on tokens, cost and question time. Qualified also requires all six "
          "answers correct and all six sources current.\n")
    print("| Sample | First vs second | Pairs | Token wins | Cost wins | Time wins | Joint | Qualified |")
    print("| --- | --- |"+" ---: |"*6)
    for label,group,indices in groups(data):
        if len(indices)!=3 or not group:
            continue
        for i,a in enumerate(ARMS):
            for b in ARMS[:i]:
                p = paired(group,a,b)
                print(f"| {label} | {a} vs {b} | {p['n']} | {p['tokens']} | {p['usd']} | {p['wall']} | "
                      f"{p['triple']} | {p['qualified']} |")

    print("\n## Questions in measured order\n")
    print("Repeat follows a fresh source call. Skip and fill avoid it. Fill adds one selected value "
          "to the earlier tool result.\n")
    print("| Dialogue | Q | Route | Current | Visible | Exact | Old | API | Reads | Input | Cached | Output | USD | Time s |")
    print("| --- | ---: | --- |"+" ---: |"*11)
    for label,row in data.items():
        for i,t in enumerate(row["turns"],1):
            m = metrics([t])
            flags = " | ".join("yes" if t[k] else "no" for k in ("fresh","covered","exact","oldAnswer"))
            print(f"| {label} | {i} | {t['route']} | {flags} | {m['calls']} | {m['reads']} | {m['inputs']:,} | "
                  f"{m['cached']:,} | {m['output']:,} | {m['usd']:.6f} | {m['wall']/1000:.3f} |")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records",nargs="?")
    parser.add_argument("--pack",action="store_true",help="Share identical blocks after validation")
    args = parser.parse_args()
    data = history.blocks(read_records("versions",path=args.records))
    checked = verified(data)
    if args.pack:
        for item in history.blocks(data,pack=True).items():
            print(wire(item))
    else:
        render(checked)
