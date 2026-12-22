"""Study 17. Compare unconditional, advisory and enforced refresh policies."""

import argparse

from . import decisions
from .choice import metrics
from .demand import wire
from .history import blocks
from .records import read_records
from .measure import check
from .versions import QUESTIONS, subset

LIMIT, BUDGET = 648, 15
ARMS = ("refresh","fill","hybrid")


def schedule():
    names = list(QUESTIONS)
    for r in range(3):
        for j in range(len(names)):
            index = (j+r)%len(names)
            for k in range(2):
                case = (j+k)%2
                for offset in range(len(ARMS)):
                    arm = ARMS[(index+case+r+offset)%len(ARMS)]
                    yield r+1, names[index], ("steady","edit")[case], arm


def audit(name, case, arm, turns, **references):
    # Recompute constraints separately from the runner. A wrong unchanged
    # signal must remain observable as stale evidence, even on a lucky guess.
    check(arm in ARMS,"Unknown policy")
    opened = False
    for t in turns:
        required = arm=="refresh" or (arm=="hybrid" and (not opened or t["hint"]!="same"))
        check(t.get("forced") is required,"Wrong first action constraint")
        receipt = t["sourceHash"] is not None
        check(not required or receipt,"Required open has no receipt")
        opened |= receipt
    # Both policies use the identical pinned source and automatic page fill.
    return decisions.audit(name,case,"fill" if arm=="hybrid" else arm,turns,
                           allow_missing_hint=arm=="hybrid",**references)


def verified(data, *, partial=False):
    return decisions.verified(data, partial=partial, order=schedule, score=audit,
                              limit=LIMIT, budget=BUDGET)


def at_target(data, arm):
    control, other = subset(data,"refresh"), subset(data,arm)
    check(control and control.keys()==other.keys(),"Unmatched dialogues")
    counts = [0,0,0,0]
    for key,row in other.items():
        a,b = row["turns"],control[key]["turns"]
        x,y = metrics(a),metrics(b)
        # Prices are multiples of half a microdollar. Compare integer units at the boundary.
        def totals(m):
            return m["tokens"],round(m["usd"]*2_000_000),m["wall"]
        hits = [10*p<=7*q for p,q in zip(totals(x),totals(y))]
        for index,hit in enumerate(hits):
            counts[index] += hit
        counts[3] += all(hits) and all(t["supported"] for t in a+b)
    return tuple(counts)


def render(data):
    print("# Study 17 · Required refresh and autonomous reuse\n")
    print("[Report](hybrid.md) · [Session records](../evidence/hybrid.jsonl) · "
          "[Version controls](../evidence/version-sources.jsonl)\n")
    print("## First action constraints and savings against refresh\n")
    print("Forced requires opening. Auto allows the model to decide. Voluntary counts opens under auto. "
          "Savings use aggregate totals for the same sample. Positive numbers favor the alternative. "
          "Elapsed includes setup and teardown and applies only to full dialogues.\n")
    rows, targets = [], []
    for label,group,indices in decisions.groups(data):
        if not group:
            continue
        control = decisions.summary(group,"refresh",indices)
        for arm in ("fill","hybrid"):
            m = decisions.summary(group,arm,indices)
            forced = sum(row["turns"][i]["forced"] for k,row in group.items()
                         if k.endswith("."+arm) for i in indices)
            savings = [f"{1-m[k]/control[k]:.2%}" if control[k] else "—"
                       for k in ("tokens","usd","wall","elapsed")]
            rows.append([label,arm,forced,m["n"]-forced,m["sources"]-forced,*savings])
            if len(indices)==3:
                targets.append([label,arm,len(subset(group,arm)),*at_target(group,arm)])
    decisions.table("Sample Policy Forced Auto Voluntary Tokens USD Time Elapsed".split(),rows)
    print("\n## Pairs saving at least 30%\n")
    print("Tokens, USD and time count pairs meeting each threshold separately. Qualified requires "
          "all three thresholds and six supported answers in that pair. The later wins table uses "
          "any strict improvement.\n")
    decisions.table("Sample Policy Pairs Tokens USD Time Qualified".split(),targets)
    print()
    decisions.render_tables(data,ARMS,constraints=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records",nargs="?")
    parser.add_argument("--pack",action="store_true",help="Share identical blocks after validation")
    args = parser.parse_args()
    data = blocks(read_records("hybrid",path=args.records))
    checked = verified(data)
    if args.pack:
        for item in blocks(data,pack=True).items():
            print(wire(item))
    else:
        render(checked)
