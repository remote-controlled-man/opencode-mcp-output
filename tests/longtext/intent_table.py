"""Reconcile the two stages and compare policies on exactly the same input frames."""

import json
import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .delta_table import frames, total
from .intent_cases import ARMS, demand, detailed, instruction
from .phase_table import audit

POLICIES = (
    "auto",
    "lock",
    "rapid",
    "slow",
    "three",
    "tool",
    "words",
    "params",
    "oracle",
)


def replay(rows, policy, *, extended=False):
    require(policy in POLICIES)
    cap = {"lock": 1, "three": 3}.get(policy, 2)
    if extended:
        cap = 3
    cooldown = {"rapid": 0, "slow": 4}.get(policy, 2)
    misses = resume = 0
    out = []
    for row in rows:
        q = int(row["q"])
        result = {"q": q, "pair": "", "net": 0, "extra": 0, "replays": 0, "lost": 0}
        for i in (1, 2):
            cue = row[f"cue{i}"]
            full, gain = int(row[f"f{i}"]), int(row[f"g{i}"])
            if policy in ("tool", "params") and cue != "unsupported":
                cue = (
                    "parameter"
                    if policy == "params" and i == 2 and int(row["detail"])
                    else "eligible"
                )
            if policy == "words" and cue == "parameter":
                cue = "eligible"
            if policy == "oracle":
                cue = "original" if int(row[f"need{i}"]) else "eligible"
            if misses >= cap:
                reason = "stop"
            elif resume and (i == 2 or q < resume):
                reason = "pause"
            elif cue != "eligible":
                reason = cue
            elif not gain:
                reason = "plain"
            elif (
                resume
                and policy != "rapid"
                and (8 if extended and misses == 2 else 12) * gain < full
            ):
                reason = "price"
            else:
                reason = "probe" if resume else "eligible"
            share = reason in ("eligible", "probe")
            need = int(row[f"need{i}"])
            cost = int(row[f"r{i}"]) if share and need else 0
            require(not (share and need) or cost > 0)
            result["pair"] += str(int(share))
            result["net"] += share * gain - cost
            result["extra"] += cost
            result["replays"] += int(cost > 0)
            result["lost"] += gain if not need and not share else 0
            result[f"reason{i}"] = reason
            if cost:
                misses += 1
                resume = q + 1 + (4 if extended and misses == 2 else cooldown)
            elif share:
                resume = 0
        out.append(result)
    return out


def classify(rows):
    result = {"tp": 0, "fn": 0, "fp": 0, "tn": 0}
    for r in rows:
        for i in (1, 2):
            if int(r[f"g{i}"]):
                predicted = r[f"cue{i}"] != "eligible"
                correct = predicted == bool(int(r[f"need{i}"]))
                result[("t" if correct else "f") + ("p" if predicted else "n")] += 1
    return result


def groups():
    for a in ARMS:
        for k in ["auth"] if a == "guard" else ["web_clock", "json_shift"]:
            for t in (1, 2, 3):
                yield a, k, t


def collect(dest, *, sessions=groups, task=None, count=16):
    data, times = [], []
    for arm, case, t in sessions():
        root = Path(f"{arm}-{case}-{t}")
        print(root, flush=True)
        timing = []

        def needs(a, q, trial=t):
            return task(a, trial, q)[1:3] if task else demand(a, q)

        rows = audit(arm, case, t, timing, needs=needs, count=count)
        for r in rows:
            q = r["q"]
            raw = frames(root, "trace", q)
            events = frames(root, "events", q)
            stats = frames(root, "stats", q)
            if task:
                r["prompt"], _, _, r["group"] = task(arm, t, q)
                from .owner_table import relay_cost

                r.update(relay_cost(root, q, r))
            else:
                r["prompt"] = instruction(arm, t, q)
            r["detail"] = 0 if task else int(detailed(arm, q))
            for f in raw:
                user = next(x for x in reversed(f["input"]) if x.get("role") == "user")
                require(user["content"][-1]["text"] == r["prompt"])
            if arm.startswith(("scope_", "source_")):
                from .scope_cases import detail as option

                r["detail"] = int(option(arm, q))
            call = raw[-1]["input"][-2]
            args = json.loads(call["arguments"])
            detail = args.get("raw") is True or args.get("language_correction") is False
            require(detail == bool(r["detail"]))
            if arm.startswith(("scope_", "source_")):
                target = args.get("url", args.get("path"))
                r["alternate"] = int(Path(target).stem == "two")
                from .source_cases import switch_at

                start = switch_at(arm, t)
                if start:
                    require(r["alternate"] == int(q >= start and (q - start) % 2 == 0))
                elif arm not in ("scope_access", "source_access"):
                    require(not r["alternate"])
            r["tool"] = call["name"]
            checks = [e for e in events if e[0] == r["tool"]]
            r["checks"] = len(checks)
            if arm not in (
                "guard",
                "rights",
                "access",
                "split_access",
                "scope_access",
                "source_access",
            ):
                require(len(checks) == 17 + 8 * r["replays"])
            elif q == 9:
                require(
                    checks[-1][1][0].endswith("/one.txt") and checks[-1][2] == "deny"
                )
            for i, (s, ms) in enumerate(
                zip(stats, [x for x in events if x[0] == "primary-ms"], strict=True), 1
            ):
                if task:
                    r[f"prior{i}"] = s["d"]["prior"]
                if "level" in s["d"]:
                    r[f"level{i}"] = s["d"]["level"]
                if arm.startswith(("scope_", "source_")):
                    for field in ("taskOK", "standing", "argsOK"):
                        require(type(s["d"][field]) is bool)
                        r[f"{field}{i}"] = int(s["d"][field])
                if arm.startswith("source_"):
                    r[f"source{i}"] = s["d"]["source"]
                    if "cap" in s["d"]:
                        for field in ("cap", "toll"):
                            r[f"{field}{i}"] = s["d"][field]
                    if "history" in s["d"]:
                        r[f"history{i}"] = s["d"]["history"]
                    if "revision" in s["d"]:
                        for field in ("revision", "released", "blocked", "advance"):
                            r[f"{field}{i}"] = int(s["d"][field])
                        r[f"fields{i}"] = ",".join(s["d"]["fields"])
                    if "held" in s["d"]:
                        for field in ("held", "ever"):
                            require(type(s["d"][field]) is bool)
                            r[f"{field}{i}"] = int(s["d"][field])
                    for field in ("simple", "format", "contract"):
                        require(type(s["d"][field]) is bool)
                        r[f"{field}{i}"] = int(s["d"][field])
                if arm.startswith(("split_", "scope_", "source_")):
                    for field in ("seed", "reserve"):
                        r[f"{field}{i}"] = s["state"].get(field, 0)
                r[f"cue{i}"] = s["d"]["cue"]
                r[f"reason{i}"] = s["d"]["reason"]
                record = timing[2 * q - 3 + i]
                require(record["q"] == q and 0 <= record["ms"] <= ms[1])
                record["hook_ms"] = ms[1]
        data.extend(rows)
        times.extend(timing)
    save(dest / "ledger.csv", data)
    save(dest / "timing.csv", times)


def measure(rows, p, *, trace=None):
    if trace is None:
        trace = replay(rows, p)
    net = total(trace, "net")
    balance = resume = breakeven = miss = 0
    for step in trace:
        q = step["q"]
        balance += step["net"]
        if not miss and step["replays"]:
            miss = q
        if miss and q > miss and step["pair"] != "00" and not resume:
            resume = q
        if miss and balance > 0 and not breakeven:
            breakeven = q
    return {
        "full": total(rows, "full"),
        "actual": total(rows, "full") - net,
        "net": net,
        "replays": total(trace, "replays"),
        "extra": total(trace, "extra"),
        "lost": total(trace, "lost"),
        "negative": sum(s["net"] < 0 for s in trace),
        "miss": miss,
        "resume": resume,
        "breakeven": breakeven,
    }


def export(dest):
    data = read(dest / "ledger.csv")
    require(len(data) == 411)
    trials, controls, windows, counts = [], [], [], []
    for arm, k, t in groups():
        rows = [
            r for r in data if (r["arm"], r["case"], r["trial"]) == (arm, k, str(t))
        ]
        require(
            [int(r["q"]) for r in rows] == list(range(1, 10 if arm == "guard" else 17))
        )
        for r in rows:
            q = int(r["q"])
            require(
                r["prompt"] == instruction(arm, t, q)
                and int(r["detail"]) == detailed(arm, q)
            )
            require((int(r["need1"]), int(r["need2"])) == demand(arm, q))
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
        if arm == "guard":
            controls.extend(rows)
            continue
        for r, s in zip(rows, replay(rows, "auto"), strict=True):
            require(s["net"] == int(r["full"]) - int(r["actual"]))
            for key in ("pair", "reason1", "reason2", "extra", "replays"):
                require(str(s[key]) == r[key])
        counts.append(dict(arm=arm, case=k, trial=t, **classify(rows)))
        for p in POLICIES:
            trials.append(
                dict(
                    arm=arm,
                    case=k,
                    trial=t,
                    policy=p,
                    live=int(p == "auto"),
                    **measure(rows, p),
                )
            )
        if arm == "quiet":
            first = next(int(r["q"]) for r in rows if int(r["g1"]))
            for end in range(first, 17):
                changed = [
                    dict(r, need1=int(first <= int(r["q"]) <= end)) for r in rows
                ]
                for p in ("auto", "lock", "rapid", "slow", "three"):
                    windows.append(
                        dict(
                            case=k,
                            trial=t,
                            first=first,
                            end=end,
                            policy=p,
                            **measure(changed, p),
                        )
                    )
    summary = []
    for arm in ARMS[:-1]:
        for k in ("all", "web_clock", "json_shift"):
            for p in POLICIES:
                g = [
                    r
                    for r in trials
                    if r["arm"] == arm and r["policy"] == p and k in ("all", r["case"])
                ]
                s = {
                    a: total(g, a)
                    for a in (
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
                        arm=arm,
                        case=k,
                        policy=p,
                        live=int(p == "auto"),
                        **s,
                        pct=round(s["net"] * 100 / s["full"], 6),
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
        collect(dest)
    export(dest)
