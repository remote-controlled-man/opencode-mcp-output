"""Replay without a model, offline from ledger.csv. Only --collect needs live captures."""

import json
import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .delta_table import total
from .intent_table import classify, collect, measure, replay
from .owner_cases import ARMS, task

POLICIES = ("owned", "two", "previous", "prior_plus", "oracle", "tool")


def groups():
    for a in ARMS:
        for k in ["auth"] if a == "rights" else ["web_clock", "json_shift"]:
            for t in range(1, 4):
                yield a, k, t


def relay_cost(root, q, r):
    from .brief_meter import charge

    extra = json.loads((root / f"aux{q}").read_text())
    sends = json.loads((root / f"relay{q}").read_text())
    require(len(sends) == 2 + r["replays"])
    require(
        all(
            kind == "title"
            and all(x["type"] == "message" for x in pkt["input"])
            and "tools" not in pkt
            for kind, _, pkt in extra
        )
    )
    return {
        "requests": len(sends),
        "raw_bytes": sum(x for x, _ in sends),
        "send_ns": sum(x for _, x in sends),
        "titles": len(extra),
        "title_bytes": sum(x for _, x, _ in extra),
        "title_proxy": sum(
            charge(dict(pkt, tools=[]), "o200k_base") for _, _, pkt in extra
        ),
    }


def prior(rows):
    return [dict(x, cue1=x["prior1"], cue2=x["prior2"]) for x in rows]


def steps(rows, p):
    require(p in POLICIES)
    if p in ("previous", "prior_plus"):
        rows = prior(rows)
    return replay(
        rows,
        p if p in ("oracle", "tool") else "auto",
        extended=p not in ("two", "previous"),
    )


def evaluate(rows, p):
    trace = steps(rows, p)
    probes = [x["q"] for x in trace if x["reason1"] == "probe"]
    return dict(
        **measure(rows, p, trace=trace),
        probes=" ".join(map(str, probes)),
        last=probes[-1] if probes else 0,
    )


def export(dest):
    data = read(dest / "ledger.csv")
    require(len(data) == 507)
    trials, controls, windows, counts = [], [], [], []
    for a, k, t in groups():
        rows = [r for r in data if (r["arm"], r["case"], int(r["trial"])) == (a, k, t)]
        require(
            [int(r["q"]) for r in rows] == list(range(1, 10 if a == "rights" else 17))
        )
        for r in rows:
            require(
                (r["prompt"], int(r["need1"]), int(r["need2"]), r["group"])
                == task(a, t, int(r["q"]))
            )
            require(
                int(r["full"])
                == int(r["f1"]) + int(r["f2"]) + int(r["output"]) - int(r["replays"])
            )
            saved = sum(int(r[f"g{i}"]) * int(r["pair"][i - 1]) for i in (1, 2))
            require(
                int(r["actual"])
                == int(r["full"]) - saved + int(r["extra"]) + int(r["blocked"])
            )
            require(
                int(r["extra"])
                == sum(int(r[f"r{i}"]) * int(r[f"paid{i}"]) for i in (1, 2))
            )
            require(int(r["requests"]) == 2 + int(r["replays"]))
        if a == "rights":
            controls.extend(rows)
            continue
        for r, s in zip(rows, steps(rows, "owned"), strict=True):
            require(s["net"] == int(r["full"]) - int(r["actual"]))
            for key in ("pair", "reason1", "reason2", "extra", "replays"):
                require(str(s[key]) == r[key])
        if a in ("zh", "en"):
            for group in "NRC":
                subset = [x for x in rows if x["group"] == group]
                for policy, sample in (("owned", subset), ("previous", prior(subset))):
                    counts.append(
                        dict(
                            arm=a,
                            case=k,
                            trial=t,
                            group=group,
                            policy=policy,
                            **classify(sample),
                        )
                    )
        for p in POLICIES:
            trials.append(
                dict(
                    arm=a,
                    case=k,
                    trial=t,
                    policy=p,
                    live=int(p == "owned"),
                    **evaluate(rows, p),
                )
            )
        if a == "light":
            first = next(int(x["q"]) for x in rows if int(x["g1"]))
            for end in range(first, 17):
                changed = [
                    dict(r, need1=int(first <= int(r["q"]) <= end)) for r in rows
                ]
                for p in ("owned", "two"):
                    windows.append(
                        dict(
                            case=k,
                            trial=t,
                            first=first,
                            end=end,
                            policy=p,
                            **evaluate(changed, p),
                        )
                    )
    summary = []
    for a in (*ARMS[:-1], "bilingual", "holdout", "all"):
        for k in ("all", "web_clock", "json_shift"):
            for p in POLICIES:
                g = [
                    r
                    for r in trials
                    if (
                        a == "all"
                        or a == r["arm"]
                        or r["arm"] in ("zh", "en")
                        and (a == "bilingual" or a == "holdout" and r["trial"] == 3)
                    )
                    and r["policy"] == p
                    and k in ("all", r["case"])
                ]
                s = {
                    b: total(g, b)
                    for b in (
                        "full",
                        "actual",
                        "net",
                        "extra",
                        "replays",
                        "lost",
                        "negative",
                    )
                }
                summary.append(
                    dict(
                        arm=a,
                        case=k,
                        policy=p,
                        live=int(p == "owned"),
                        **s,
                        pct=round(100 * s["net"] / s["full"], 6),
                        losing=sum(x["net"] < 0 for x in g),
                    )
                )
    for name, table in (
        ("permissions", controls),
        ("summary", summary),
        ("trials", trials),
        ("windows", windows),
        ("classification", counts),
    ):
        save(dest / (name + ".csv"), table)


if __name__ == "__main__":
    dest = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        dest = Path(sys.argv[2])
        dest.mkdir(exist_ok=True, parents=True)
        collect(dest, sessions=groups, task=task)
    export(dest)
