"""Recompute each paired outcome without access to future demands."""

import math
import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .confidence_cases import ARMS, LANG, task
from .delta_table import total
from .intent_table import collect, measure, replay

POLICIES = ("risk", "owner", "confidence", "budget", "strict", "oracle")


def groups(arms=ARMS):
    for arm in arms:
        for source in (
            ["auth"]
            if arm in ("access", "split_access", "scope_access", "source_access")
            else ["web_clock", "json_shift"]
        ):
            for t in (1, 2, 3):
                yield arm, source, t


def simulate(rows, policy):
    require(policy in POLICIES)
    if policy == "owner":
        return replay(rows, "auto", extended=True)
    if policy == "confidence":
        conservative = [
            {
                **r,
                **{
                    f"cue{i}": "eligible" if r[f"level{i}"] == "high" else "unknown"
                    for i in (1, 2)
                },
            }
            for r in rows
        ]
        return replay(conservative, "auto", extended=True)
    if policy == "oracle":
        return replay(rows, "oracle", extended=True)
    balance = misses = resume = 0
    trace = []
    for r in rows:
        q = int(r["q"])
        step = {"q": q, "pair": "", "extra": 0, "replays": 0, "lost": 0, "net": 0}
        for i in (1, 2):
            level = r[f"level{i}"]
            if policy == "budget":
                level = "high" if r[f"cue{i}"] == "eligible" else "low"
            gain = int(r[f"g{i}"])
            risk = int(r[f"f{i}"]) + 33 - gain
            if gain == 0:
                reason = "plain"
            elif resume and (i == 2 or q < resume):
                reason = "pause"
            elif level == "low":
                reason = "uncertain"
            elif (
                level == "medium"
                and balance < 2 * risk
                or (misses or policy == "strict")
                and balance < risk
            ):
                reason = "cover"
            else:
                reason = "probe" if resume else "eligible"
            share = reason in ("eligible", "probe")
            need = int(r[f"need{i}"])
            fee = int(r[f"r{i}"]) if need and share else 0
            require(not (need and share) or 0 < fee <= risk + gain)
            delta = gain * share - fee
            if misses or policy == "strict":
                require(balance + delta >= min(0, balance))
            balance += delta
            step["net"] += delta
            step["lost"] += gain if not need and not share else 0
            step["extra"] += fee
            step["replays"] += int(fee > 0)
            step["pair"] += str(int(share))
            step[f"reason{i}"] = reason
            step[f"credit{i}"] = balance
            if fee:
                misses += 1
                resume = q + 1 + min(4, math.ceil(misses * risk / max(1, balance)))
            elif share:
                resume = 0
        trace.append(step)
    return trace


def audit_row(r, a, t, expected=task):
    require(
        (r["prompt"], int(r["need1"]), int(r["need2"]), r["group"])
        == expected(a, t, int(r["q"]))
    )
    for i in (1, 2):
        require(r[f"level{i}"] in ("low", "medium", "high"))
        require(r[f"level{i}"] == "low" or r[f"cue{i}"] == "eligible")
    saved = sum(int(r[f"g{i}"]) * int(r["pair"][i - 1]) for i in (1, 2))
    require(
        int(r["full"])
        == int(r["f1"]) + int(r["f2"]) + int(r["output"]) - int(r["replays"])
    )
    require(
        int(r["actual"]) == int(r["full"]) - saved + int(r["extra"]) + int(r["blocked"])
    )
    require(
        int(r["extra"]) == sum(int(r[f"r{i}"]) * int(r[f"paid{i}"]) for i in (1, 2))
    )
    require(int(r["requests"]) == 2 + int(r["replays"]))


def export(
    dest,
    *,
    arms=ARMS,
    lang=LANG,
    expected=task,
    variants=POLICIES,
    run=simulate,
    live="risk",
):
    prefix = live + "_" if live in ("split", "scope", "source") else ""
    if live == "terms":
        prefix = "source_"
    auth = prefix + "access"
    data = read(dest / "ledger.csv")
    require(len(data) == 3 * 9 + 6 * 16 * (len(arms) - 1))
    trials, controls, windows, counts = [], [], [], []
    for a, k, t in groups(arms):
        rows = [x for x in data if (x["arm"], x["case"], x["trial"]) == (a, k, str(t))]
        require([int(x["q"]) for x in rows] == list(range(1, 10 if a == auth else 17)))
        for r in rows:
            audit_row(r, a, t, expected)
        if a == auth:
            controls.extend(rows)
            continue
        for p in variants:
            trace = run(rows, p)
            trials.append(
                dict(
                    arm=a,
                    case=k,
                    trial=t,
                    policy=p,
                    live=int(p == live),
                    **measure(rows, p, trace=trace),
                )
            )
            for r, s in zip(rows, trace, strict=True):
                if p == live:
                    require(s["net"] == int(r["full"]) - int(r["actual"]))
                    for key in (
                        "pair",
                        "reason1",
                        "reason2",
                        "credit1",
                        "credit2",
                        "extra",
                        "replays",
                    ):
                        require(str(s[key]) == r[key])
                    if prefix:
                        for key in ("seed1", "seed2", "reserve1", "reserve2"):
                            require(str(s[key]) == r[key])
                if a in lang and int(r["q"]) >= 3:
                    for i in (1, 2):
                        if not int(r[f"g{i}"]):
                            continue
                        counts.append(
                            {
                                "arm": a,
                                "case": k,
                                "trial": t,
                                "q": r["q"],
                                "group": r["group"],
                                "stage": i,
                                "policy": p,
                                "level": r[f"level{i}"],
                                "need": r[f"need{i}"],
                                "share": s["pair"][i - 1],
                                "reason": s[f"reason{i}"],
                                "gain": r[f"g{i}"],
                                "fee": r[f"r{i}"],
                            }
                        )
        if a == prefix + "steadyid":
            # All contiguous front-stage demand intervals in a sixteen-question session.
            for start in range(3, 17):
                for end in range(start, 17):
                    changed = [
                        dict(r, need1=int(start <= int(r["q"]) <= end)) for r in rows
                    ]
                    for p in (
                        variants
                        if live == "terms"
                        else ("source", "scope", "post", "both", "explicit", "strict")
                        if live == "source"
                        else ("scope", "split", "strict")
                        if live == "scope"
                        else (
                            "split",
                            "confidence",
                            "risk",
                            "strict",
                            "one",
                            "zero",
                            "half_more",
                        )
                        if prefix
                        else ("risk", "owner", "strict")
                    ):
                        trace = run(changed, p)
                        windows.append(
                            dict(
                                case=k,
                                trial=t,
                                start=start,
                                end=end,
                                policy=p,
                                **measure(changed, p, trace=trace),
                            )
                        )
    summary = []
    subsets = {a.removeprefix(prefix): [a] for a in arms[:-1]}
    subsets.update(
        zh=[a for a in lang if a[-2] == "z"],
        en=[a for a in lang if a[-2] == "e"],
        bilingual=lang,
        all=arms[:-1],
    )
    for block in sorted({a[-1] for a in lang}):
        subsets["set" + block.upper()] = [a for a in lang if a.endswith(block)]
    for name, subset in subsets.items():
        for source in ("all", "web_clock", "json_shift"):
            for policy in variants:
                v = [
                    r
                    for r in trials
                    if r["arm"] in subset
                    and source in ("all", r["case"])
                    and policy == r["policy"]
                ]
                s = {
                    b: total(v, b)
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
                        arm=name,
                        case=source,
                        policy=policy,
                        live=int(policy == live),
                        **s,
                        pct=round(100 * s["net"] / s["full"], 6),
                        losing=sum(x["net"] < 0 for x in v),
                        sessions=len(v),
                    )
                )
    for name, table in (
        ("trials", trials),
        ("windows", windows),
        ("classification", counts),
        ("permissions", controls),
        ("summary", summary),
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
