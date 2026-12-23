"""Study 19. Score the scoped catalog and append-only history against Study 18."""

import argparse
import re

from . import decisions, hybrid, native
from .choice import metrics
from .demand import wire
from .history import blocks
from .records import read_records
from .measure import check
from .prefix_run import BUDGET, LIMIT, jobs


def audit(name, case, arm, turns, **references):
    check(arm=="prefix","Wrong policy")
    for i,t in enumerate(turns):
        opened = i==0 or (case=="edit" and i==1)
        fill = name=="pdf-depot" and i==(1 if case=="steady" else 2)
        available = name!="pdf-depot" or opened
        check((t["sourceHash"] is not None)==opened and t["hint"]=="none","Wrong source or notice")
        check(t["reader"] is available and (available or len(t["steps"])==1),"Wrong allowed tools")
        check((t["added"] is not None)==fill,"Missing or redundant page")
    return decisions.audit(name,case,"fill",turns,allow_missing_hint=True,append=True,
                           local_catalogs=[native.catalogs[name,True]]*3,**references)


def check_scopes(data, paid):
    check(list(data)==[f"{r}.{name}.{case}.prefix" for r,name,case in jobs(paid)],"Unexpected sample")
    scopes = {}
    for label,row in data.items():
        name = label.split(".")[1]
        key = row["scope"]
        check(re.fullmatch("[a-f0-9]{64}",key) and scopes.setdefault(name,key)==key, "Unstable key")
        check(row["live"] is paid, "Unexpected run type")
    check(len(set(scopes.values()))==len(scopes),"Shared key across tools")


def verified(data):
    check_scopes(data,True)
    return decisions.verified(data,order=lambda: [(*job,"prefix") for job in jobs(True)],
                              score=audit,limit=LIMIT,budget=BUDGET)


def check_offline(data):
    check_scopes(data,False)
    turns = []
    for label,row in data.items():
        _,name,case,arm = label.split(".")
        turns.extend(audit(name,case,arm,row["turns"],scripted=True))
    check(all(t["fresh"] and t["visible"] for t in turns),"Missing evidence")
    return [len(turns),sum(bool(t["sourceHash"]) for t in turns),sum(bool(t["added"]) for t in turns),
            len({row["scope"] for row in data.values()})]

def compare(new):
    rows = {"Scoped":new}
    for arm,module in (("native",native),("hybrid",hybrid)):
        control = module.verified(blocks(read_records(arm)))
        for r in (1,2):
            rows[f"{arm} R{r}"] = {k:control[f"{r}.{k.split('.',1)[1].rsplit('.',1)[0]}.{arm}"] for k in new}
    check({s["model"] for data in rows.values() for row in data.values()
           for t in row["turns"] for s in t["steps"]}=={"gpt-5.5-2026-04-23"},"Model snapshot mismatch")
    return rows


def render(new, local):
    print("# Study 19 · Matched questions and cache use\n")
    print("[Report](prefix.md) · [Pilot](../evidence/prefix.jsonl) · "
          "[Offline checks](../evidence/prefix-local.jsonl)\n")
    n,opens,pages,keys = check_offline(local)
    print(f"Scripted checks cover {n} questions, {opens} source opens, {pages} appended pages and "
          f"{keys} scope hashes. No simulated token counts, answers or durations enter the comparison.\n")
    print("Only Scoped ran in this pilot. Each control is the corresponding subset of one historical "
          "round. Supported requires an exact answer with current visible evidence. Hit measures cached "
          "input divided by total input. USD uses returned usage. Seconds sums CLI question time. "
          "Elapsed includes session setup and teardown. The subsets overlap.\n")
    data = compare(new)
    groups = [("All",None,(0,1,2)),("First",None,(0,)),("Later",None,(1,2)),
              ("After edit",".edit.",(1,2)),("First after edit",".edit.",(1,)),
              ("Page added","pdf-depot",(2,))]
    groups.extend((label,label,(0,1,2)) for label in ("pdf-depot","read-zh","ocr-en","word-stock"))
    totals, deltas = [], []
    for title,match,indices in groups:
        for policy,rows in data.items():
            chosen = [v for k,v in rows.items() if not match or match in k]
            turns = [v["turns"][i] for v in chosen for i in indices]
            m = metrics(turns)
            hit = m["cached"]/m["inputs"]
            elapsed = f'{sum(v["elapsed"] for v in chosen)/1000:.3f}' if len(indices)==3 else "—"
            totals.append([title,policy,f'{sum(t["supported"] for t in turns)}/{len(turns)}',
                sum(t["fresh"] for t in turns),sum(bool(t["sourceHash"]) for t in turns),m["reads"],
                m["calls"],f'{m["tokens"]:,}',f'{m["inputs"]:,}',f'{m["cached"]:,}',m["output"],
                f'{hit:.2%}',f'{m["usd"]:.6f}',f'{m["wall"]/1000:.3f}',elapsed])
            if policy=="Scoped":
                scoped,share=m,hit
            else:
                deltas.append([title,policy,f"{100*(share-hit):+.2f}",
                               *[f"{1-scoped[k]/m[k]:.2%}"for k in ("tokens","usd","wall")]])
    decisions.table("Sample Policy Supported Current Opens ModelReads API Tokens Input Cached Output Hit USD Seconds Elapsed".split(),totals)
    print("\n## Changes relative to historical rounds\n")
    print("Hit change is in percentage points. Positive savings favor Scoped.\n")
    decisions.table(["Sample","Baseline","Hit change","Tokens saved","USD saved","Time saved"],deltas)
    print("\n## Pilot questions in order\n")
    print("Append is a local reader call. ModelReads counts model-initiated reads. All include time for local work.\n")
    details = []
    for name,row in new.items():
        for i,t in enumerate(row["turns"],1):
            m = metrics([t])
            action = "open" if t["sourceHash"] else "append" if t["added"] else "reuse"
            flags = ["yes" if t[k] else "no" for k in ("exact","fresh","visible")]
            details.append([name,i,action,*flags,m["reads"],m["calls"],m["inputs"],m["cached"],m["output"],
                            f'{m["usd"]:.6f}',f'{m["wall"]/1000:.3f}'])
    decisions.table("Dialogue Q Action Exact Current Visible ModelReads API Input Cached Output USD Seconds".split(),details)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("records",nargs="?")
    cli.add_argument("--local",action="store_true",help="Check the two scripted rounds")
    cli.add_argument("--pack",action="store_true",help="Share identical blocks after verification")
    args = cli.parse_args()
    name = "prefix-local" if args.local else "prefix"
    raw = blocks(read_records(name,path=args.records))
    checked = check_offline(raw) if args.local else verified(raw)
    if args.pack:
        for item in blocks(raw,pack=True).items():
            print(wire(item))
    elif args.local:
        print("Questions, opens, appended pages, scopes",*checked)
    else:
        render(checked,blocks(read_records("prefix-local")))
