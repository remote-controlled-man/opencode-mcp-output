"""Independent matched audit of the in-host policy. CSV export needs only stdlib."""

import json
import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .delta_table import frames, total
from .variants import verify

ARMS = {
    "mixed": ("web_clock", "json_shift"),
    "hot": ("web_clock", "json_shift"),
    "blocked": ("auth",),
    "clean": ("web_clock", "json_shift", "web_notice"),
    "storm": ("web_clock", "json_shift"),
}
COUNT = {"mixed": 16, "blocked": 9}
LABEL = "o200k_base"


def replay(rows, policy):
    require(policy in ("reserve", "pause", "always", "tight"))
    out = []
    credit = wait = strikes = 0
    recent = []
    for row in rows:
        first, second, end, full = (
            int(row[k]) for k in ("first", "second", "end", "full")
        )
        limit = end + 33
        if policy == "tight":
            limit = int(row["ceiling"])
            require(int(row["retry"]) <= limit <= end + 33)
        mode = "probe" if strikes else "share"
        if not second:
            mode = "plain"
        elif wait:
            mode = "cool"
        elif policy in ("reserve", "tight") and credit + first + second < limit:
            mode = "cover"
        if policy == "pause" and wait:
            first = 0
        exposed = mode in ("share", "probe")
        if not exposed:
            second = 0
        extra = int(row["retry"]) if exposed and int(row["demand"]) else 0
        cost = full - first - second + extra
        credit += full - cost
        if policy in ("reserve", "tight"):
            require(credit >= 0)
        if exposed and policy != "always":
            recent = (recent + [extra])[-4:]
            if mode == "probe" and not extra:
                recent = [0]
            if sum(recent) > len(recent) * second:
                strikes = min(strikes + 1, 3)
                wait = 2**strikes
            else:
                wait = strikes = 0
        else:
            wait = max(0, wait - 1)
        out.append(
            {
                "mode": mode,
                "cost": cost,
                "extra": extra,
                "credit": credit,
                "wait": wait,
                "reads": sum(x > 0 for x in recent),
            }
        )
    return out


def roundtrip(arm, case, trial, times):
    from .brief_meter import ENCODERS, charge, length, output, tokens
    from .delta_check import inspect
    from .demand import wire
    from .point import present

    auth = case == "auth"
    folder = Path(f"{arm}-{case}-{trial}")
    old = read(folder / "share.csv")
    count = COUNT.get(arm, 10)
    require(len(old) == count * 2)
    prev = None
    rows = []
    for q in range(1, count + 1):
        raw, pairs, sent, events, stats = [
            frames(folder, s, q) for s in ("trace", "pairs", "sent", "events", "stats")
        ]
        require(len(raw) == len(pairs) == 2 and len(stats) == 3)
        event = stats[-1]
        retried = int(event["repeat"] is not None)
        require(len(sent) == 2 + retried)
        if not auth and prev is not None:
            require(prev == event["state"])
        prev = event["next"]
        denied = sum(isinstance(e, list) and e[0] == "denied" for e in events)
        require(denied + events.count("granted") == 4)
        packets = []
        metrics = []

        def audit(a, b, c):
            applied = [
                x["call_id"]
                for x in c["input"]
                if x.get("type") == "function_call_output"
                and x["call_id"] in b["ids"]
                and x["output"].startswith('{"from":')
            ]
            return inspect(a, {**b, "ids": applied}, c, [])

        for i, (a, b, c) in enumerate(zip(raw, pairs, sent[:2], strict=True)):
            legacy = b["legacy"]
            approved = {
                **a,
                "input": [
                    now if now.get("output") == "Snapshot unavailable" else before
                    for before, now in zip(a["input"], legacy["input"], strict=True)
                ],
            }
            packet = [approved, legacy, b["delta"]]
            packets.append(packet)
            for v in packet:
                audit(a, b, v)
            costs = [charge(v, LABEL) for v in packet]
            require(costs == stats[i]["costs"])
            require(c == packet[stats[i]["index"]])
            metrics.append(audit(a, b, c))
            times.append(
                {
                    "arm": arm,
                    "case": case,
                    "trial": trial,
                    "q": q,
                    "step": i + 1,
                    "ms": stats[i]["ms"],
                }
            )
        for v in sent:
            require(length(v, ENCODERS[LABEL]) == charge(v, LABEL))
        h1, h2 = [x["costs"] for x in stats[:2]]
        first, second = h1[0] - min(h1), h2[0] - min(h2)
        end = h2[0]
        tail = output(sent[1]["input"][-2], LABEL) + tokens(LABEL, "OK")
        full = h1[0] + end + tail
        record = next(x for x in old if x["encoder"] == LABEL and int(x["q"]) == q)
        require(int(record["total"]) == h1[1] + h2[1] + tail)
        if not auth:
            require(full == int(record["full"]))
            value = sent[1]["input"][-1]["output"]
            verify(case, q, json.loads(value) if case.startswith("json_") else value)
        elif q in (5, 7):
            require(sent[1]["input"][-1]["output"] == "Snapshot unavailable")
        retry = ctl = ceiling = targets = 0
        if second and not auth:
            selected = packets[1][h2.index(min(h2))]
            target = next(
                b["call_id"]
                for a, b in zip(packets[1][0]["input"], selected["input"], strict=True)
                if a != b
            )
            options = [present(packets[1], j, target) for j in range(3)]
            cost, chosen = min((charge(v, LABEL), i) for i, v in enumerate(options))
            audit(raw[1], pairs[1], options[chosen])
            ctl = tokens(LABEL, wire({"restore": target}))
            retry = cost + ctl + tokens(LABEL, "OK")
            ceiling = retry
            targets = 1
            for full_item, part in zip(
                packets[1][0]["input"], selected["input"], strict=True
            ):
                if full_item == part or part["call_id"] == target:
                    continue
                tag = part["call_id"]
                variants = [present(packets[1], j, tag) for j in range(3)]
                best = min(variants, key=lambda v: charge(v, LABEL))
                audit(raw[1], pairs[1], best)
                ceiling = max(
                    ceiling,
                    charge(best, LABEL) + tokens(LABEL, wire({"restore": tag})) + 1,
                )
                targets += 1
            require(retry <= ceiling <= end + 33)
            if retried:
                require(
                    target == event["target"]
                    and chosen == event["repeat"]
                    and sent[2] == options[chosen]
                )
                metrics.append(audit(raw[1], pairs[1], sent[2]))
        require(event["extra"] == retried * retry and event["control"] == retried * ctl)
        edits, aliases, hidden, visible = map(sum, zip(*metrics, strict=True))
        require(denied == ({4: 2, 5: 1, 7: 1}.get(q, 0) if auth else 0))
        require(hidden == ({4: 6, 5: 2, 7: 4}.get(q, 0) if auth else 0))
        withheld = auth and q in (4, 5, 7)
        require(event["denied"] == withheld)
        if withheld:
            require(not retried and not prev["credit"] and not prev["recent"])
            require(
                any(
                    x.get("call_id") == event["target"]
                    and x.get("output") == "Snapshot unavailable"
                    for x in sent[1]["input"]
                )
            )
        demand = int(arm in ("hot", "storm") or arm == "mixed" and 6 <= q <= 10)
        actual = sum(charge(v, LABEL) for v in sent) + tail + retried * (1 + ctl)
        rows.append(
            {
                "arm": arm,
                "case": case,
                "trial": trial,
                "q": q,
                "version": record["version"],
                "full": full,
                "first": first,
                "second": second,
                "end": end,
                "retry": retry,
                "ceiling": ceiling,
                "targets": targets,
                "body_bytes": sum(len(wire(v).encode()) for v in sent),
                "demand": demand,
                "actual": actual,
                "step1": stats[0]["index"],
                "step2": stats[1]["index"],
                "extra": event["extra"],
                "control": event["control"],
                "output": tail + retried,
                "retries": retried,
                "credit": prev["credit"],
                "wait": prev["wait"],
                "mode": event["d"]["mode"],
                "reads": sum(x > 0 for x in prev["recent"]),
                "denied": denied,
                "withheld": int(withheld),
                "hidden": hidden,
                "visible": visible,
                "edits": edits,
                "aliases": aliases,
                "candidate_bytes": sum(len(wire(p).encode()) for p in packets),
                "retry_bytes": len(wire(sent[2]).encode()) if retried else 0,
            }
        )
    if not auth:
        validate(rows)
    return rows


def validate(rows):
    arm = rows[0]["arm"]
    policy = "always" if arm == "hot" else "reserve"
    for x, y in zip(rows, replay(rows, policy), strict=True):
        require(x["mode"] == y["mode"] and int(x["actual"]) == y["cost"])
        require(all(int(x[k]) == y[k] for k in ("credit", "extra", "wait", "reads")))
        require(int(x["retries"]) == int(y["extra"] > 0))
        require(0 <= int(x["retry"]) <= int(x["end"]) + 33)


def sweep(rows):
    positions = [n for n, r in enumerate(rows) if int(r["second"])]
    outcomes = {name: [] for name in ("reserve", "pause", "always")}
    if "ceiling" in rows[0]:
        outcomes["tight"] = []
    for bits in range(1 << len(positions)):
        sample = [dict(x, demand=0) for x in rows]
        for i, n in enumerate(positions):
            sample[n]["demand"] = (bits >> i) & 1
        for policy, values in outcomes.items():
            values.append(replay(sample, policy)[-1]["credit"])
    result = {"patterns": len(outcomes["reserve"])}
    for name, values in outcomes.items():
        result["negative_" + name] = sum(x < 0 for x in values)
        result["min_" + name] = min(values)
    return result


def collect(dest):
    dest.mkdir(exist_ok=True, parents=True)
    times = []
    rows = []
    for arm, cases in ARMS.items():
        for case in cases:
            for trial in (1, 2, 3):
                print(arm, case, trial, flush=True)
                rows.extend(roundtrip(arm, case, trial, times))
    save(dest / "ledger.csv", rows)
    save(dest / "timing.csv", times)


def group(items):
    full = total(items, "full")
    data = {
        k: total(items, k)
        for k in (
            "full",
            "actual",
            "extra",
            "control",
            "retries",
            "output",
            "candidate_bytes",
            "retry_bytes",
            "body_bytes",
            "targets",
        )
    }
    data.update(
        {
            k: sum(r["mode"] == k for r in items)
            for k in ("plain", "cool", "cover", "share", "probe")
        }
    )
    data["retry_on_probe"] = sum(
        int(r["retries"]) for r in items if r["mode"] == "probe"
    )
    data["loss_turns"] = sum(int(r["actual"]) > int(r["full"]) for r in items)
    data["questions"] = len(items)
    data["net"] = full - data["actual"]
    data["pct"] = round(100 * data["net"] / full, 5)
    for policy in ("always", "pause", "reserve", "tight"):
        data[policy] = total(items, policy)
        data[policy + "_pct"] = round(100 * (1 - data[policy] / full), 5)
    return data


def export(root):
    rows = read(root / "ledger.csv")
    auth = []
    trials = []
    summary = []
    patterns = []
    paired = []
    for arm, cases in ARMS.items():
        for case in cases:
            matched = []
            for t in (1, 2, 3):
                current = [
                    x
                    for x in rows
                    if x["arm"] == arm and x["case"] == case and int(x["trial"]) == t
                ]
                require(
                    [int(x["q"]) for x in current]
                    == list(range(1, COUNT.get(arm, 10) + 1))
                )
                for i, x in enumerate(current, 1):
                    require(
                        int(x["denied"])
                        == ({4: 2, 5: 1, 7: 1}.get(i, 0) if case == "auth" else 0)
                    )
                    require(
                        int(x["hidden"])
                        == ({4: 6, 5: 2, 7: 4}.get(i, 0) if case == "auth" else 0)
                    )
                    require(
                        int(x["withheld"]) == int(case == "auth" and i in (4, 5, 7))
                    )
                    require(
                        int(x["demand"])
                        == int(
                            arm in ("hot", "storm") or (arm == "mixed" and 6 <= i <= 10)
                        )
                    )
                    require(int(x["edits"]) + int(x["aliases"]) <= int(x["visible"]))
                if case == "auth":
                    auth.extend(current)
                    continue
                validate(current)
                for policy in ("always", "pause", "reserve", "tight"):
                    for item, decision in zip(
                        current, replay(current, policy), strict=True
                    ):
                        item[policy] = decision["cost"]
                if arm == "storm":
                    patterns.append({"case": case, "trial": t, **sweep(current)})
                    # Also replay the previous early-fallback pattern.
                    stress = [
                        {**x, "first": 0, "second": 0, "retry": 0}
                        if int(x["q"]) in (6, 8)
                        else dict(x)
                        for x in current
                    ]
                    for policy in ("always", "pause", "reserve", "tight"):
                        for item, decision in zip(
                            stress, replay(stress, policy), strict=True
                        ):
                            item[policy] = decision["cost"]
                    paired.append(
                        {
                            "case": case,
                            "trial": t,
                            **{
                                k: total(stress, k)
                                for k in ("full", "always", "pause", "reserve", "tight")
                            },
                        }
                    )
                matched.extend(current)
                trials.append({"arm": arm, "case": case, "trial": t, **group(current)})
            if matched:
                subset = [
                    x["pct"] for x in trials if x["arm"] == arm and x["case"] == case
                ]
                summary.append(
                    {
                        "arm": arm,
                        "case": case,
                        **group(matched),
                        "low": min(subset),
                        "high": max(subset),
                    }
                )
    require(len(rows) == sum(r["questions"] for r in summary) + len(auth))
    save(root / "permissions.csv", auth)
    save(root / "summary.csv", summary)
    save(root / "trials.csv", trials)
    save(root / "patterns.csv", patterns)
    save(root / "fallback.csv", paired)


if __name__ == "__main__":
    root = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        root = Path(sys.argv[2])
        collect(root)
    export(root)
