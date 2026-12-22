"""Study 18. Plugin-controlled local refresh with historical comparisons."""

import argparse

from . import decisions, hybrid, versions
from .cache_cost import charge
from .choice import metrics
from .history import blocks
from .demand import wire
from .records import read_records
from .measure import check
from .versions import schedule as prior

LIMIT, BUDGET = 144, 1.50


def schedule():
    for r,name,case,arm in prior():
        if arm=="refresh":
            yield r,name,case,"native"


# Observed with a local scripted responder before paid inference.
code = "fda5833cd3a980e9aeaee23650867db244a9990cf5eb6330a81ee3044b591cd1"
catalogs = {
    ("ocr-en",True): code,
    ("word-stock",True): code,
    ("pdf-depot",False): "a7695161a166e775280e1eaed8d7ad1fb07d0e2687a0c2b8e633c522cc417fe0",
    ("pdf-depot",True): "a53da7c1ee58f198999de2303983b6c33a15434608bd08d4c4738c8627a56d50",
    ("read-zh",True): "7c8ca792f48372bee3232d1561c2cf506751fd649f33160c6b3142742779d2bb",
}


def audit(name, case, arm, turns, **references):
    check(arm=="native","Wrong policy")
    expected = []
    for t in turns:
        opened = t["sourceHash"] is not None
        check(t["hint"]==("none" if opened else "same"),"Wrong local receipt")
        reader = name!="pdf-depot" or opened
        check(t["reader"] is reader and (reader or len(t["steps"])==1),"Unexpected reader exposure")
        expected.append(catalogs[name,reader])
    rows = decisions.audit(name,case,"fill",turns,allow_missing_hint=True,local_catalogs=expected,**references)
    check(all(t["used"] is not None for t in rows),"Missing local source")
    return rows


def verified(data, *, partial=False):
    return decisions.verified(data,partial=partial,order=schedule,score=audit,limit=LIMIT,budget=BUDGET)


def comparisons(new):
    old = hybrid.verified(blocks(read_records("hybrid")))
    matched = {k:v for k,v in old.items() if k.startswith(("1.","2.")) and k.endswith((".refresh",".hybrid"))}
    data = {**matched,**new}
    check(versions.subset(data,"native").keys()==versions.subset(data,"refresh").keys(),
          "Matched historical dialogues required")
    check({s["model"] for v in data.values() for t in v["turns"] for s in t["steps"]}==
          {"gpt-5.5-2026-04-23"},"Cannot compare different model snapshots")
    return data


def break_even(m, target):
    """Input hit share needed to reach the target USD at fixed token counts."""
    cold = charge(m["inputs"],m["output"],0)
    hot = charge(m["inputs"],m["output"],m["inputs"])
    return (cold-target)/(cold-hot)


def render(new):
    data = comparisons(new)
    print("# Study 18 · Local refresh in OpenCode\n")
    print("[Report](native.md) · [New records](../evidence/native.jsonl) · "
          "[Historical controls](../evidence/hybrid.jsonl)\n")
    print("Only native was run in Study 18. Refresh and hybrid reuse the first two rounds of "
          "Study 17. Each row pools the same documents and questions. Current requires current "
          "source evidence. Supported also requires a visible answer basis and exact JSON. "
          "MCP counts extractions, reads count reader calls and API counts paid model responses. "
          "Hit is cached input divided by input. Time sums question seconds. Elapsed includes "
          "setup and teardown for whole dialogues.\n")
    totals, savings = [], []
    for label,group,indices in decisions.groups(data):
        if not group:
            continue
        stats = {a:decisions.summary(group,a,indices) for a in ("refresh","hybrid","native")}
        for arm,m in stats.items():
            total = f"{m['elapsed']/1000:.3f}" if m["elapsed"] else "—"
            totals.append([label,arm,f"{m['exact']}/{m['n']}",m["fresh"],m["supported"],m["sources"],
                           m["reads"],m["calls"],f"{m['tokens']:,}",f"{m['hit']:.2%}",f"{m['usd']:.6f}",
                           f"{m['wall']/1000:.3f}",total])
            if arm!="native":
                savings.append([label,arm,*[f"{1-stats['native'][k]/m[k]:.2%}" if m[k] else "—"
                                            for k in ("tokens","usd","wall","elapsed")]])
    decisions.table("Sample Policy Exact Current Supported MCP Reads API Tokens Hit USD Time Elapsed".split(),totals)
    print("\n## Native savings against historical controls\n")
    print("Positive values favor native. Cross-run differences include provider cache and latency changes.\n")
    decisions.table("Sample Baseline Tokens USD Time Elapsed".split(),savings)
    print("\n## Usage and matched dialogues\n")
    print("Cold USD removes the cache discount. Median is question time in seconds. "
          "All three requires strictly lower tokens, USD and question time for native. "
          "Qualified also requires six supported answers.\n")
    costs, wins = [], []
    for arm in ("refresh","hybrid","native"):
        m = decisions.summary(data,arm)
        cold = charge(m["inputs"],m["output"],0)
        costs.append([arm,f"{m['inputs']:,}",f"{m['cached']:,}",f"{m['output']:,}",f"{cold:.6f}",
                      f"{m['median']/1000:.4f}",m["offered"],m["failed"]])
        if arm!="native":
            p = versions.paired(data,"native",arm,outcome="supported")
            wins.append([arm,*[p[k] for k in ("n","tokens","usd","wall","triple","both","qualified")]])
    decisions.table(["Policy","Input","Cached","Output","Cold USD","Median","Added","Failed reads"],costs)
    print()
    decisions.table(["Baseline","Pairs","Token wins","USD wins","Time wins","All three","Both complete","Qualified"],wins)
    print("\n## Cache sensitivity\n")
    print("At fixed native token counts, required hit is the input cache fraction needed to match "
          "each historical cost. Equal hit USD applies the historical hit fraction to native tokens. "
          "These calculations require no additional inference.\n")
    native = decisions.summary(data,"native")
    estimates = []
    for arm in ("refresh","hybrid"):
        ref = decisions.summary(data,arm)
        same = charge(native["inputs"],native["output"],native["inputs"]*ref["hit"])
        estimates.append([arm,f"{ref['usd']:.6f}",f"{ref['hit']:.2%}",f"{break_even(native,ref['usd']):.2%}",
                          f"{same:.6f}",f"{1-same/ref['usd']:.2%}"])
    decisions.table(["Baseline","Historical USD","Historical hit","Required hit","Equal hit USD","Equal hit savings"],estimates)
    print("\n## New questions in measured order\n")
    print("Open uses a local tool step. Reuse checks the existing source. Added marks a transient page. "
          "Reader shows whether the tool was listed. Actions cover model responses only.\n")
    rows = []
    for label,row in new.items():
        for i,t in enumerate(row["turns"],1):
            m = metrics([t])
            flags = ["yes" if x else "no" for x in (t["reader"],t["added"],t["fresh"],t["visible"],t["exact"])]
            rows.append([label,i,"open" if t["sourceHash"] else "reuse"," → ".join(s["action"] for s in t["steps"]),
                         *flags,f"{m['inputs']:,}",f"{m['cached']:,}",m["output"],f"{m['usd']:.6f}",f"{m['wall']/1000:.3f}"])
    decisions.table("Dialogue Q Source Actions Reader Added Current Visible Exact Input Cached Output USD Seconds".split(),rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records",nargs="?")
    parser.add_argument("--pack",action="store_true",help="Share identical blocks after validation")
    args = parser.parse_args()
    data = blocks(read_records("native",path=args.records))
    checked = verified(data)
    if args.pack:
        for item in blocks(data,pack=True).items():
            print(wire(item))
    else:
        render(checked)
