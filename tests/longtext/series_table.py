"""Sequential late-read trial. Offline tables depend only on the standard library."""

import json
import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .delta_table import frames
from .variants import verify


def simulate(rows, policy, limit=6):
    require(1 <= limit <= 6)
    require(policy in CONTROLS)
    results = []
    credit = wait = strikes = 0
    recent = []
    for row in rows:
        full, a, b, end, fee, demand = (
            int(row[k]) for k in ("full", "a", "b", "end", "fee", "demand")
        )
        protected = policy in ("rapid", "slow", "budget", "ramp")
        if not b or policy == "first":
            mode = "plain"
        elif wait:
            mode = "cool"
        elif (protected and credit + a + b < end + 33) or (
            policy == "half" and 2 * (credit + a + b) < end + 33
        ):
            mode = "cover"
        else:
            mode = "probe" if strikes else "share"
        use = mode in ("share", "probe")
        payments = []
        if use and demand:
            if policy == "serial":
                payments = row["costs"][: min(limit, demand)]
            else:
                payments = [end + fee + 1]
        cost = full - a - use * b + sum(payments)
        credit += full - cost
        require(not protected or credit >= 0)
        if use and policy in ("rapid", "slow", "ramp", "half"):
            recent = (recent + [sum(payments)])[-4:]
            if mode == "probe" and not payments:
                recent = [0]
            if sum(recent) > len(recent) * b:
                strikes = min(strikes + 1, 3)
                wait = (
                    1
                    if policy in ("rapid", "half")
                    else 2 ** (strikes - int(policy == "ramp"))
                )
            else:
                strikes = wait = 0
        else:
            wait = max(0, wait - 1)
        results.append(
            {
                "cost": cost,
                "repeats": len(payments),
                "mode": mode,
                "credit": credit,
                "wait": wait,
            }
        )
    return results


ARMS = {
    "chain": "serial",
    "first": "first",
    "steady": "rapid",
    "reach": "rapid",
    "bounce": "rapid",
    "lock": "serial",
}
LABEL = "o200k_base"
CONTROLS = ("serial", "first", "all", "slow", "budget", "rapid", "ramp", "half")


def cases(arm):
    if arm == "lock":
        return ("auth",)
    return (
        ("web_clock", "json_shift", "web_notice")
        if arm == "steady"
        else ("web_clock", "json_shift")
    )


def run(arm, kind, t, times):
    from .brief_meter import ENCODERS, charge, length, output, tokens
    from .delta_check import inspect
    from .demand import wire
    from .point import present

    folder = Path(f"{arm}-{kind}-{t}")
    legacy = read(folder / "share.csv")
    auth = arm == "lock"
    previous = None
    old = None
    result = []
    for q in range(1, 10 if auth else 17):
        raw, pairs, sent, events, stats = [
            frames(folder, x, q) for x in ("trace", "pairs", "sent", "events", "stats")
        ]
        event = stats[-1]
        hops = event["hops"]
        require(
            len(sent) == 2 + len(hops)
            and len(stats) == 3
            and len(pairs) == len(raw) == 2
        )
        if not auth and previous is not None:
            require(previous == event["state"])
        previous = event["next"]
        packets = []
        metrics = []

        def audit(i, body, pairs=pairs, raw=raw):
            b = pairs[i]
            used = [
                x["call_id"]
                for x in body["input"]
                if x.get("type") == "function_call_output"
                and x["call_id"] in b["ids"]
                and x["output"].startswith('{"from":')
            ]
            return inspect(raw[i], {**b, "ids": used}, body, [])

        for i, (a, b) in enumerate(zip(raw, pairs, strict=True)):
            guarded = {
                **a,
                "input": [
                    y if y.get("output") == "Snapshot unavailable" else x
                    for x, y in zip(a["input"], b["legacy"]["input"], strict=True)
                ],
            }
            packet = [guarded, b["legacy"], b["delta"]]
            packets.append(packet)
            for v in packet:
                audit(i, v)
            require(stats[i]["costs"] == [charge(v, LABEL) for v in packet])
            require(sent[i] == packet[stats[i]["index"]])
        for i, body in enumerate(sent):
            metrics.append(audit(min(i, 1), body))
            require(charge(body, LABEL) == length(body, ENCODERS[LABEL]))
            ms = stats[i]["ms"] if i < 2 else hops[i - 2]["ms"]
            times.append(
                {"arm": arm, "case": kind, "trial": t, "q": q, "step": i + 1, "ms": ms}
            )
        h, k = [s["costs"] for s in stats[:2]]
        a = h[0] - min(h)
        b = k[0] - min(k)
        end = k[0]
        value = sent[1]["input"][-1]["output"]
        tail = output(sent[1]["input"][-2], LABEL) + tokens(LABEL, "OK")
        full = h[0] + end + tail
        record = next(r for r in legacy if int(r["q"]) == q and r["encoder"] == LABEL)
        require(h[1] + k[1] + tail == int(record["total"]))
        shift = text_change = 0
        if not auth:
            require(int(record["full"]) == full)
            item = json.loads(value) if kind == "json_shift" else value
            verify(kind, q, item)
            if kind == "json_shift" and old is not None:
                shift = int(
                    [x["bbox"] for x in item["lines"]]
                    != [x["bbox"] for x in old["lines"]]
                )
                text_change = int(item["full_text"] != old["full_text"])
                require(shift == 1)
            old = item
        elif q in (5, 7):
            require(value == "Snapshot unavailable")
        demand = (
            6
            if arm in ("chain", "reach", "first") or arm == "bounce" and 6 <= q <= 10
            else 0
        )
        # Construct cumulative repairs from the approved input, without consulting real hops.
        fee = 0
        costs = []
        tags = []
        options = packets[1]
        active = options[k.index(min(k))]
        for _ in range(6):
            tag = next(
                (
                    x["call_id"]
                    for x, y in zip(options[0]["input"], active["input"], strict=True)
                    if x != y
                ),
                None,
            )
            if tag is None:
                break
            require(tag not in tags)
            tags.append(tag)
            control = tokens(LABEL, wire({"restore": tag}))
            require(0 < control <= 32)
            if not costs:
                fee = control
            options = [present(options, j, tag) for j in range(3)]
            active = min(options, key=lambda v: charge(v, LABEL))
            audit(1, active)
            require(
                all(
                    x == y
                    for x, y in zip(active["input"], options[0]["input"], strict=True)
                    if x.get("type") == "function_call_output" and x["call_id"] in tags
                )
            )
            costs.append(charge(active, LABEL) + control + 1)
            if len(tags) <= len(hops):
                hop = hops[len(tags) - 1]
                expected = packets[1][0] if ARMS[arm] == "rapid" else active
                require(hop["target"] == tag and sent[len(tags) + 1] == expected)
                require(hop["cost"] == charge(expected, LABEL) + control + 1)
        require(len(hops) <= len(costs) and bool(costs) == bool(b))
        require(sum(x["cost"] for x in hops) == event["extra"])
        require(
            event["control"]
            == sum(tokens(LABEL, wire({"restore": x["target"]})) for x in hops)
        )
        edits, aliases, hidden, visible = map(sum, zip(*metrics, strict=True))
        withheld = auth and q in (4, 5, 7, 9)
        denied = sum(isinstance(x, list) and x[0] == "denied" for x in events)
        require(denied + events.count("granted") == 4)
        require(denied == ({4: 2, 5: 1, 7: 1}.get(q, 0) if auth else 0))
        require(hidden == ({4: 6, 5: 2, 7: 4}.get(q, 0) if auth else 0))
        require(event["denied"] == withheld)
        if withheld:
            require(not previous["recent"] and not previous["credit"])
            require(
                event["blockedControl"]
                == tokens(LABEL, wire({"restore": event["target"]}))
            )
            if q == 9:
                require(
                    len(hops) == 1 and len(tags) >= 2 and tags[1] == event["target"]
                )
                require(events[-1][2] == "deny" and events[-1][3])
            else:
                require(
                    not hops
                    and any(
                        x.get("call_id") == event["target"]
                        and x.get("output") == "Snapshot unavailable"
                        for x in sent[1]["input"]
                    )
                )
        else:
            require(event["blockedControl"] == 0)
        actual = (
            sum(charge(v, LABEL) for v in sent)
            + tail
            + len(hops)
            + event["control"]
            + event["blockedControl"]
        )
        require(
            actual
            == charge(sent[0], LABEL)
            + charge(sent[1], LABEL)
            + tail
            + event["extra"]
            + event["blockedControl"]
        )
        early = 0
        if not auth and a:
            entry = packets[0][h.index(min(h))]
            tag = next(
                x["call_id"]
                for x, y in zip(packets[0][0]["input"], entry["input"], strict=True)
                if x != y
            )
            early = h[0] + tokens(LABEL, wire({"restore": tag})) + 1
        result.append(
            {
                "arm": arm,
                "case": kind,
                "trial": t,
                "q": q,
                "version": record["version"],
                "full": full,
                "a": a,
                "b": b,
                "end": end,
                "early": early,
                "fee": fee,
                "demand": demand,
                "costs": json.dumps(costs),
                "actual": actual,
                "extra": event["extra"],
                "output": tail + len(hops),
                "control": event["control"],
                "blocked": event["blockedControl"],
                "repeats": len(hops),
                "mode": event["d"]["mode"],
                "credit": previous["credit"],
                "wait": previous["wait"],
                "step1": stats[0]["index"],
                "step2": stats[1]["index"],
                "body_bytes": sum(len(wire(v).encode()) for v in sent),
                "retry_bytes": sum(len(wire(v).encode()) for v in sent[2:]),
                "edits": edits,
                "aliases": aliases,
                "hidden": hidden,
                "visible": visible,
                "denied": denied,
                "withheld": int(withheld),
                "shift": shift,
                "text_change": text_change,
            }
        )
    return result


def summarize(group, policy, limit=6):
    full = sum(int(r["full"]) for r in group)
    simulated = simulate(group, policy, limit)
    total = sum(r["cost"] for r in simulated)
    return {
        "full": full,
        "cost": total,
        "net": full - total,
        "repeats": sum(r["repeats"] for r in simulated),
        "losses": sum(
            r["cost"] > int(x["full"]) for r, x in zip(simulated, group, strict=True)
        ),
        "pct": round(100 * (full - total) / full, 5),
        "resumed": next(
            (
                q
                for q, y in enumerate(simulated, 1)
                if q > 10 and y["mode"] in ("probe", "share")
            ),
            0,
        ),
        "minimum": min(r["credit"] for r in simulated),
    }


def sweep(group):
    positions = [i for i, x in enumerate(group) if int(x["b"])]
    count = 1 << len(positions)
    data = {"patterns": count}
    for policy in ("rapid", "slow", "half", "ramp"):
        minimum = None
        losses = 0
        sample = [dict(x, demand=0) for x in group]
        for bits in range(count):
            for j, i in enumerate(positions):
                sample[i]["demand"] = 6 if (bits >> j) & 1 else 0
            end = simulate(sample, policy)[-1]["credit"]
            minimum = end if minimum is None else min(minimum, end)
            losses += end < 0
        data[policy + "_losses"] = losses
        data[policy + "_minimum"] = minimum
    return data


def windows(group):
    outcomes = []
    for start in range(3, len(group) + 1):
        for stop in range(start, len(group) + 1):
            sample = [
                dict(r, demand=6 if start <= q <= stop else 0)
                for q, r in enumerate(group, 1)
            ]
            record = {
                "start": start,
                "stop": stop,
                "full": sum(int(x["full"]) for x in group),
            }
            for policy in ("first", "rapid", "slow", "ramp"):
                answers = simulate(sample, policy)
                record[policy] = sum(x["cost"] for x in answers)
                record[policy + "_repeats"] = sum(x["repeats"] for x in answers)
            outcomes.append(record)
    return outcomes


def export(root):
    rows = read(root / "ledger.csv")
    trials = []
    summary = []
    auth = []
    periods = []
    patterns = []
    for arm, policy in ARMS.items():
        for kind in cases(arm):
            start = len(trials)
            for t in range(1, 4):
                subset = [
                    x
                    for x in rows
                    if (x["arm"], x["case"], int(x["trial"])) == (arm, kind, t)
                ]
                require(
                    [int(x["q"]) for x in subset]
                    == list(range(1, 10 if arm == "lock" else 17))
                )
                for i, x in enumerate(subset, 1):
                    x["costs"] = json.loads(x["costs"])
                    require(
                        len(x["costs"]) <= 6
                        and all(0 < n <= int(x["end"]) + 33 for n in x["costs"])
                    )
                    require(
                        int(x["denied"])
                        == ({4: 2, 5: 1, 7: 1}.get(i, 0) if arm == "lock" else 0)
                    )
                    require(
                        int(x["hidden"])
                        == ({4: 6, 5: 2, 7: 4}.get(i, 0) if arm == "lock" else 0)
                    )
                    require(
                        bool(int(x["withheld"]))
                        == (arm == "lock" and i in (4, 5, 7, 9))
                    )
                    require(int(x["edits"]) + int(x["aliases"]) <= int(x["visible"]))
                    require(
                        int(x["demand"])
                        == (
                            6
                            if arm in ("chain", "reach", "first")
                            or arm == "bounce"
                            and 6 <= i <= 10
                            else 0
                        )
                    )
                if arm == "lock":
                    auth.extend(subset)
                    for x in subset:
                        require(int(x["repeats"]) == int(int(x["q"]) == 9))
                        require(bool(int(x["blocked"])) == bool(int(x["withheld"])))
                    continue
                for x, y in zip(subset, simulate(subset, policy), strict=True):
                    require(x["mode"] == y["mode"] and int(x["actual"]) == y["cost"])
                    require(
                        all(int(x[k]) == y[k] for k in ("credit", "wait", "repeats"))
                    )
                    require(bool(int(x["step2"])) == (y["mode"] in ("share", "probe")))
                    require(
                        int(x["actual"])
                        == int(x["full"])
                        - int(x["a"])
                        - int(bool(int(x["step2"]))) * int(x["b"])
                        + int(x["extra"])
                    )
                if arm == "reach":
                    patterns.append(dict(case=kind, trial=t, **sweep(subset)))
                    periods.extend(
                        dict(case=kind, trial=t, **v) for v in windows(subset)
                    )
                for horizon in (10, 16):
                    for name in CONTROLS:
                        for limit in range(1, 7) if name == "serial" else (6,):
                            trials.append(
                                dict(
                                    arm=arm,
                                    case=kind,
                                    trial=t,
                                    questions=horizon,
                                    policy=name,
                                    limit=limit,
                                    live=int(name == policy and limit == 6),
                                    **summarize(subset[:horizon], name, limit),
                                )
                            )
            for record in (r for r in trials[start:] if r["trial"] == 1):
                keys = ("arm", "case", "questions", "policy", "limit", "live")
                matches = [
                    r for r in trials[start:] if all(r[k] == record[k] for k in keys)
                ]
                require(len(matches) == 3)
                totals = {
                    k: sum(r[k] for r in matches)
                    for k in ("full", "cost", "net", "repeats", "losses")
                }
                summary.append(
                    {
                        **{k: record[k] for k in keys},
                        **totals,
                        "pct": round(100 * totals["net"] / totals["full"], 5),
                        "low": min(r["pct"] for r in matches),
                        "high": max(r["pct"] for r in matches),
                        "negative": sum(r["net"] < 0 for r in matches),
                    }
                )
    require(len(rows) == 555 and len(auth) == 27)
    for row in auth:
        row["costs"] = json.dumps(row["costs"])
    for file, group in (
        ("trials", trials),
        ("summary", summary),
        ("permissions", auth),
        ("patterns", patterns),
        ("windows", periods),
    ):
        save(root / (file + ".csv"), group)


def collect(root):
    times = []
    rows = []
    for arm in ARMS:
        for kind in cases(arm):
            for t in range(1, 4):
                print(arm, kind, t, flush=True)
                rows.extend(run(arm, kind, t, times))
    root.mkdir(parents=True, exist_ok=True)
    save(root / "ledger.csv", rows)
    save(root / "timing.csv", times)


if __name__ == "__main__":
    root = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        root = Path(sys.argv[2])
        collect(root)
    export(root)
