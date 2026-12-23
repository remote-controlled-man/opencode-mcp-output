"""Study 16. Independent choices on current and edited documents."""

import argparse

from tests.driver import parse
from .choice import metrics
from .history import blocks
from . import stability, versions
from .demand import wire
from .versions import QUESTIONS
from .records import read_records
from .measure import check

LIMIT, BUDGET = 864, 18
ARMS = ("refresh","plain","version","fill")


def schedule():
    names = list(QUESTIONS)
    for r in range(3):
        for j in range(4):
            name = names[(j+r)%4]
            for k in range(2):
                case = (j+k+r)%2
                for offset in (0,1,3,2):
                    yield r+1, name, ("steady","edit")[case], ARMS[(j+case+2*r+offset)%4]


def audit(name, case, arm, turns, *, docs=None, baseline=None, allow_missing_hint=False, local_catalogs=None, append=False, scripted=False):
    docs = versions.controls() if docs is None else docs
    baseline = read_records("stability") if baseline is None else baseline
    catalog = baseline["1."+name+".stable"]["steps"][0]["catalog"]
    offered = {}
    delivered = []
    previous = None
    for i,t in enumerate(turns):
        hints = {"none"} if arm in ("refresh","plain") else {"same","reopen"}
        if allow_missing_hint:
            hints.add("none")
        check(t["hint"] in hints,"Wrong hint for arm")
        if t["added"] is not None:
            check(arm=="fill" and t["hint"]==("none" if append else "same") and name=="pdf-depot" and previous is not None
                  and previous["fileHash"]==t["fileHash"], "Unexpected expansion")
            if t["sourceHash"] is not None:
                # Model declined a filled view. Validate it separately from the fresh delivery.
                offered[i] = t["added"]
                page = (6,10,6)[i]
                doc = docs[name+(".new" if case=="edit" and i else ".old")]
                view = parse(previous["initial"])
                check(previous["sourceHash"]==versions.digest(doc) and "preview" in view
                      and all(p["path"]!=f"/pages/{page}" for p in view["preview"])
                      and t["added"]=={"path":f"/pages/{page}","value":doc["pages"][page]},
                      "Incorrect declined expansion")
        if t["sourceHash"] is not None:
            previous = t
        delivered.append(dict(t,added=None) if i in offered else t)
    rows = versions.observations(name, case, arm, delivered, docs, local_catalogs or catalog,
                                 autonomous=True, local=local_catalogs is not None, append=append, scripted=scripted)
    # The initially visible page can disappear after an additional API call.
    # Recoveries count only if the actual current page reaches the answer request.
    seen = {}
    prior = None
    for i,t in enumerate(rows):
        t["prior_current"] = prior is not None and prior["fresh"] and prior["fileHash"]==t["fileHash"]
        if t["sourceHash"] is not None:
            prior = t
        visible = t["fresh"]
        if name=="pdf-depot" and t["fresh"]:
            revision = ".new" if case=="edit" and i else ".old"
            target = docs[name+revision]["pages"][(6,10,6)[i]]["text"]
            pages = seen.setdefault(t["fileHash"],[])
            if t["sourceHash"] is not None:
                pages.append(wire(parse(t["initial"])))
            contains = lambda: any(wire(target)[1:-1] in text for text in pages)
            t["covered"] = contains() or t["added"] is not None
            reads = [s["result"] for s in t["steps"] if "read" in s]
            pages.extend(wire(parse(result)) for result in reads)
            visible = contains() or (not reads and t["added"] is not None)
        if i in offered:
            t["added"] = offered[i]
        t["visible"] = visible
        t["supported"] = visible and t["exact"]
    return rows


def verified(data, *, partial=False, order=schedule, score=audit, limit=LIMIT, budget=BUDGET):
    expected = [".".join(map(str,job)) for job in order()]
    check(data and list(data)==(expected[:len(data)] if partial else expected),"Unexpected schedule")
    docs, baseline = versions.controls(), read_records("stability")
    results, ledger, models = {}, [], set()
    for label,row in data.items():
        check(row["live"] is True,"Cannot score scripted answers")
        _,name,case,arm = label.split(".")
        turns = score(name,case,arm,row["turns"],docs=docs,baseline=baseline)
        steps = [s for r in turns for s in r["steps"]]
        models.update(s["model"] for s in steps)
        check(type(row["elapsed"]) is int and row["elapsed"]>=sum(t["ms"] for t in turns)-2,
              "Elapsed time shorter than questions")
        ledger.append(dict(row,ms=row["elapsed"],steps=steps))
        results[label] = dict(row,turns=turns)
    check(len(models)==1,"Model changed")
    stability.accounting(ledger,limit=limit,budget=budget)
    return results


def summary(data, arm, indices=(0,1,2)):
    m = versions.stats(data,arm,indices)
    sessions = list(versions.subset(data,arm).values())
    ts = [v["turns"][i] for v in sessions for i in indices]
    m.update(
        supported=sum(t["supported"] for t in ts),
        complete=sum(all(v["turns"][i]["supported"] for i in indices) for v in sessions),
        absent=sum(t["used"] is None for t in ts),
        stale=sum(t["used"] is not None and not t["fresh"] for t in ts),
        answers=sum(t["steps"][0]["action"]=="answer" for t in ts),
        direct_reads=sum(t["steps"][0]["action"]=="read" for t in ts),
        same=sum(t["hint"]=="same" for t in ts),
        bad_same=sum(t["hint"]=="same" and not t["prior_current"] for t in ts),
        reopened=sum(t["hint"]=="same" and t["sourceHash"] is not None for t in ts),
        reopen=sum(t["hint"]=="reopen" for t in ts),
        ignored=sum(t["hint"]=="reopen" and t["sourceHash"] is None for t in ts),
        offered=sum(t["added"] is not None for t in ts),
    )
    return m


def paired(data, arm):
    p = versions.paired(data,arm,"refresh",outcome="supported")
    return tuple(p[k] for k in ("n","tokens","usd","wall","triple","both","qualified"))


def groups(data):
    yield from versions.groups(data)
    yield "Round 3", {k:v for k,v in data.items() if k.startswith("3.")}, (0,1,2)
    yield "First question", data, (0,)
    yield "Unchanged follow-ups", {k:v for k,v in data.items() if ".steady." in k}, (1,2)


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("| --- | --- |" + " ---: |"*(len(header)-2))
    for row in rows:
        check(len(row)==len(header),"Inconsistent table")
        print("| " + " | ".join(map(str,row)) + " |")


def render(data):
    print("# Study 16 · Model decisions on repeated file questions\n")
    print("[Report](decisions.md) · [Session records](../evidence/decisions.jsonl) · "
          "[Version controls](../evidence/version-sources.jsonl)\n")
    render_tables(data, ARMS)


def render_tables(data, arms, *, constraints=False):
    print("## Outcomes\n")
    print("Current requires a source matching the current file and reference extraction. Supported requires "
          "an exact answer and the current evidence in its final request. Old counts answers matching the "
          "former key after an edit. Absent means no document ever opened through that question. "
          "Stale counts an available but outdated source. Time sums question durations in seconds. "
          "Elapsed also includes preparation and teardown. USD uses measured cached and uncached input and output.\n")
    outcomes, actions, wins = [], [], []
    for label,group,indices in groups(data):
        if not group:
            continue
        for a in arms:
            m = summary(group,a,indices)
            total = f"{m['elapsed']/1000:.3f}" if m["elapsed"] is not None else "—"
            outcomes.append([label,a,f"{m['exact']}/{m['n']}",m["fresh"],m["supported"],m["oldAnswer"],
                             m["absent"],m["stale"],m["sources"],m["reads"],m["calls"],f"{m['tokens']:,}",
                             f"{m['hit']:.2%}",f"{m['usd']:.6f}",f"{m['wall']/1000:.3f}",total])
            actions.append([label,a,m["sources"],m["direct_reads"],m["answers"],m["reads"]-m["direct_reads"],
                            m["failed"],m["same"],m["bad_same"],m["reopened"],m["reopen"],m["ignored"],m["offered"]])
            if len(indices)==3 and a!="refresh":
                wins.append([label,a,*paired(group,a)])
    table("Sample Policy Exact Current Supported Old Absent Stale MCP Reads API Tokens Hit USD Time Elapsed".split(),outcomes)
    print("\n## Actions and hints\n")
    rule = "See the first action constraints above." if constraints else "Only refresh forces the open."
    print(f"Open, read and answer partition first decisions. {rule} Extra counts "
          "reader calls after opening. Failed includes partial results. Same and reopen count hints. "
          "Unsafe counts same hints without a current prior source. Redone counts opens despite same. "
          "Ignored counts reopen hints without an open. "
          "Added counts automatic page insertions before any decision.\n")
    table("Sample Policy Open Read Answer Extra Failed Same Unsafe Redone Reopen Ignored Added".split(),actions)
    print("\n## Usage and recovery\n")
    print("Median is per question. Times are in seconds. Cold removes the cache discount. Tail counts "
          "answers after a reader call, including local reading in tail time. These totals are already "
          "included above. Complete counts dialogues with three supported answers.\n")
    costs = []
    for a in arms:
        m = summary(data,a)
        cold = stability.charge(m["inputs"],m["output"],0)
        costs.append([a,m["complete"],f"{m['inputs']:,}",f"{m['cached']:,}",f"{m['output']:,}",f"{cold:.6f}",
                      f"{m['api']/1000:.3f}",f"{m['median']/1000:.4f}",f"{m['tail']:,}",
                      f"{m['tailCost']:.6f}",f"{m['tailMs']/1000:.3f}"])
    table(["Policy","Complete","Input","Cached","Output","Cold USD","API time","Median","Tail tokens","Tail USD","Tail time"],costs)
    print("\n## Paired dialogues against refresh\n")
    print("Each pair shares a document, scenario and round. Wins require strictly smaller totals. "
          "All three counts simultaneous wins on tokens, USD and question time. Both complete requires "
          "six supported answers. Qualified counts the intersection.\n")
    table(["Sample","Policy","Pairs","Token wins","USD wins","Time wins","All three","Both complete","Qualified"],wins)
    print("\n## Questions in measured order\n")
    print("Source runs the extractor. Read requests the retained result. Answer ends the turn. "
          "Added is a transient preview. Visible checks the current evidence on the final answer request.\n")
    questions = []
    for label,row in data.items():
        for i,t in enumerate(row["turns"],1):
            m = metrics([t])
            flags = ["yes" if x else "no" for x in (t["added"] is not None,t["fresh"],t["visible"],t["exact"],t["oldAnswer"])]
            path = " → ".join(s["action"] for s in t["steps"])
            mode = ["forced" if t["forced"] else "auto"] if constraints else []
            questions.append([label,i,t["hint"],*mode,path,*flags,f"{m['inputs']:,}",f"{m['cached']:,}",
                              m["output"],f"{m['usd']:.6f}",f"{m['wall']/1000:.3f}"])
    columns = "Dialogue Q Hint Actions Added Current Visible Exact Old Input Cached Output USD Seconds".split()
    if constraints:
        columns.insert(3,"Mode")
    table(columns,questions)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records",nargs="?")
    parser.add_argument("--pack",action="store_true",help="Share identical blocks after validation")
    args = parser.parse_args()
    data = blocks(read_records("decisions",path=args.records))
    checked = verified(data)
    if args.pack:
        for item in blocks(data,pack=True).items():
            print(wire(item))
    else:
        render(checked)
