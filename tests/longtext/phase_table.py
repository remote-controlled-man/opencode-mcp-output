"""OpenCode stage choice and same-frame controls. CSV-only replay is offline."""

import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .delta_table import frames, total
from .variants import verify

POLICIES = ("phase", "strict", "first", "forced", "history", "plus1", "plus3", "second")
ARMS = ("calm", "front", "back", "double", "shift", "stress", "race")


def cases(arm):
    if arm == "race":
        return ("auth",)
    if arm == "calm":
        return ("web_clock", "json_shift", "web_notice")
    return ("web_clock", "json_shift")


def simulate(rows, policy):
    require(policy in POLICIES)
    state = [{"wait": 0, "recent": [], "strikes": 0} for _ in range(2)]
    credit = base = seen = 0
    raised = False
    early_paid = 0
    rate = {"plus1": 1, "plus3": 3}.get(policy, 0)
    out = []
    for row in rows:
        r = {"actual": int(row["full"]), "pair": "", "extra": 0, "replays": 0}
        allow = True
        for i in (1, 2):
            full, gain = int(row[f"f{i}"]), int(row[f"g{i}"])
            s = state[i - 1]
            if i == 1 and gain and not base and (policy in ("phase", "second") or rate):
                base = full + 33
            if (
                policy == "second"
                and i == 1
                and gain
                and early_paid == 1
                and not raised
                and not s["wait"]
                and credit + gain + base < full + 33
            ):
                raised = True
            limit = base * (2 if raised else 1) + rate * seen // 100
            if not gain:
                mode = "plain"
            elif policy == "forced" or policy == "first" and i == 1:
                mode = "share"
            elif not allow or policy == "first":
                mode = "skip"
            elif s["wait"]:
                mode = "cool"
            elif (
                policy != "history"
                and credit + gain + (limit if i == 1 else 0) < full + 33
            ):
                mode = "cover"
            else:
                mode = "probe" if s["strikes"] else "share"
            share = mode in ("probe", "share")
            # Read the trigger only after the on-wire choice.
            fee = int(row[f"r{i}"]) if share and int(row[f"need{i}"]) else 0
            if i == 1 and fee:
                early_paid += 1
            allow = share and not fee
            credit += share * gain - fee
            r["pair"] += str(int(share))
            r["actual"] += fee - share * gain
            r["extra"] += fee
            r["replays"] += int(bool(fee))
            if share and policy not in ("forced", "first"):
                recent = (s["recent"] + [fee])[-4:]
                if mode == "probe" and fee == 0:
                    recent = [0]
                s["recent"] = recent
                if sum(recent) > len(recent) * gain:
                    s["strikes"] = min(3, s["strikes"] + 1)
                    s["wait"] = 2 ** s["strikes"]
                else:
                    s["strikes"] = s["wait"] = 0
            else:
                s["wait"] = max(0, s["wait"] - 1)
            if policy in ("strict", "phase", "second") or rate:
                require(credit >= -limit)
            r[f"mode{i}"] = mode
            r[f"wait{i}"] = s["wait"]
            r[f"credit{i}"] = credit
        seen += int(row["f1"]) + int(row["f2"])
        r["limit"] = limit
        out.append(r)
    return out


def demands(arm, q):
    return int(
        arm in ("front", "double", "stress") or arm == "shift" and 9 <= q <= 11
    ), int(arm in ("back", "double", "stress") or arm == "shift" and 6 <= q <= 10)


def audit(arm, case, t, times, *, needs=demands, count=16):
    import json

    from .brief_meter import ENCODERS, charge, length, output, tokens
    from .delta_check import inspect
    from .demand import wire

    root = Path(f"{arm}-{case}-{t}")
    old = read(root / "share.csv")
    auth = arm in (
        "race",
        "revoke",
        "guard",
        "rights",
        "access",
        "split_access",
        "scope_access",
        "source_access",
    )
    label = "o200k_base"
    rows = []
    last = None
    for q in range(1, 10 if auth else count + 1):
        raw, pairs, sent, events, stats = [
            frames(root, x, q) for x in ("trace", "pairs", "sent", "events", "stats")
        ]
        # Ignore field inventories when checking the order of permission effects.
        events = [v for v in events if v[0] != "permission-fields"]
        require(len(raw) == len(pairs) == len(stats) == 2)
        tail = output(raw[1]["input"][-2], label) + tokens(label, "OK")
        row = {
            "arm": arm,
            "case": case,
            "trial": t,
            "q": q,
            "actual": tail,
            "full": tail,
            "pair": "",
            "extra": 0,
            "control": 0,
            "blocked": 0,
            "replays": 0,
            "output": tail,
            "limit": stats[1]["state"]["limit"],
        }
        metrics = []
        pos = 0
        for i, (a, b, s, need) in enumerate(
            zip(raw, pairs, stats, needs(arm, q), strict=True), 1
        ):
            legacy = b["legacy"]
            guarded = {
                **a,
                "input": [
                    y if y.get("output") == "Snapshot unavailable" else x
                    for x, y in zip(a["input"], legacy["input"], strict=True)
                ],
            }
            packet = [guarded, legacy, b["delta"]]
            costs = [charge(v, label) for v in packet]
            require(costs == s["costs"] and s["d"]["i"] == i - 1)
            for v in packet:
                inspect(a, {**b, "ids": b["ids"] if v is b["delta"] else []}, v, [])
            best = costs.index(min(costs))
            top = costs[0]
            tag = next(
                (
                    x["call_id"]
                    for x, y in zip(
                        guarded["input"], packet[best]["input"], strict=True
                    )
                    if x != y
                ),
                None,
            )
            fee = tokens(label, wire({"restore": tag})) if tag else 0
            require(0 <= fee <= 32)
            require(bool(tag) == (best != 0))
            index = s["index"]
            require(index in (0, best) and sent[pos] == packet[index])
            metrics.append(
                inspect(a, {**b, "ids": b["ids"] if index == 2 else []}, sent[pos], [])
            )
            require(length(sent[pos], ENCODERS[label]) == costs[index])
            pos += 1
            paid = int(s["extra"] > 0)
            control = tokens(label, wire({"restore": s["id"]})) if s["id"] else 0
            require(s["control"] == control and s["extra"] == paid * (top + fee + 1))
            if not auth:
                require(paid == int(bool(index and need)) and not s["denied"])
                require(s["id"] == (tag if paid else None))
            else:
                require(not paid and s["denied"] == (i == 2 and q in (4, 5, 7, 9)))
                require(bool(s["id"]) == s["denied"])
                if s["denied"]:
                    if "cap" in s["d"]:
                        require(s["state"]["seed"] == s["d"]["seed"])
                        require(s["state"]["credit"] <= -control - s["d"]["toll"])
                    else:
                        require(not s["state"]["credit"])
                    require(not any(v["recent"] for v in s["state"]["steps"]))
                    if q == 9:
                        require(
                            s["id"] == tag
                            and index > 0
                            and ["revoke-during-check", 1] in events
                        )
                        change = events.index(["revoke-during-check", 1])
                        require(
                            events[change - 2][1][0].endswith("/one.txt")
                            and events[change - 2][2] == "allow"
                        )
                        require(
                            events[change + 1][1][0].endswith("/two.txt")
                            and events[change + 1][2] == "allow"
                        )
                    else:
                        require(
                            any(
                                x.get("call_id") == s["id"]
                                and x.get("output") == "Snapshot unavailable"
                                for x in guarded["input"]
                            )
                        )
            if paid:
                require(
                    sent[pos] == guarded
                    and length(sent[pos], ENCODERS[label]) == top
                    and control == fee
                )
                metrics.append(inspect(a, {**b, "ids": []}, sent[pos], []))
                pos += 1
            row["actual"] += costs[index] + paid * (top + 1) + control
            row["control"] += control * paid
            row["blocked"] += control * (1 - paid)
            row["full"] += top
            row["extra"] += s["extra"]
            row["replays"] += paid
            row["output"] += paid
            row["pair"] += str(int(bool(index)))
            row.update(
                {
                    f"f{i}": top,
                    f"g{i}": top - min(costs),
                    f"r{i}": top + fee + 1 if tag else 0,
                    f"need{i}": need,
                    f"paid{i}": paid,
                    f"mode{i}": s["d"]["mode"],
                    f"credit{i}": s["state"]["credit"],
                    f"wait{i}": s["state"]["steps"][i - 1]["wait"],
                }
            )
            times.append(
                {
                    "arm": arm,
                    "case": case,
                    "trial": t,
                    "q": q,
                    "stage": i,
                    "ms": s["ms"],
                }
            )
        require(pos == len(sent))
        edits, aliases, hidden, visible = map(sum, zip(*metrics, strict=True))
        denied = sum(isinstance(x, list) and x[0] == "denied" for x in events)
        require(denied + events.count("granted") == 4)
        require(denied == ({4: 2, 5: 1, 7: 1}.get(q, 0) if auth else 0))
        require(hidden == ({4: 6, 5: 2, 7: 4}.get(q, 0) if auth else 0))
        require(events.count(["revoke-during-check", 1]) == int(auth and q == 9))
        record = next(x for x in old if int(x["q"]) == q and x["encoder"] == label)
        require(tail == int(record["output"]))
        value = sent[-1]["input"][-1]["output"]
        moved = changed = 0
        if not auth:
            require(row["full"] == int(record["full"]))
            item = json.loads(value) if case == "json_shift" else value
            verify(case, q, item)
            if case == "json_shift" and last is not None:
                moved = int(
                    [x["bbox"] for x in item["lines"]]
                    != [x["bbox"] for x in last["lines"]]
                )
                changed = int(item["full_text"] != last["full_text"])
                require(moved)
            last = item
        elif q in (5, 7):
            require(value == "Snapshot unavailable")
        row.update(
            version=record["version"],
            bytes=sum(len(wire(x).encode()) for x in sent),
            edits=edits,
            aliases=aliases,
            hidden=hidden,
            visible=visible,
            moved=moved,
            changed=changed,
            denied=denied,
        )
        rows.append(row)
    return rows


def evaluate(group, policy):
    sim = simulate(group, policy)
    full = total(group, "full")
    net = full - total(sim, "actual")
    return {
        "full": full,
        "actual": full - net,
        "net": net,
        "pct": round(100 * net / full, 6),
        "extra": total(sim, "extra"),
        "replays": total(sim, "replays"),
        "off": sum(y["pair"] == "00" for y in sim),
        "first": sum(y["pair"] == "10" for y in sim),
        "both": sum(y["pair"] == "11" for y in sim),
        "losses": sum(
            y["actual"] > int(x["full"]) for x, y in zip(group, sim, strict=True)
        ),
        "trough": min(min(y["credit1"], y["credit2"]) for y in sim),
        "next": next(
            (i for i, y in enumerate(sim, 1) if i > 3 and y["pair"] != "00"), 0
        ),
    }


def windows(group):
    # An interval of actual need may lie entirely within a skipped period.
    for start in range(3, len(group) + 1):
        for end in range(start, len(group) + 1):
            for stage in ("front", "back", "double"):
                sample = [
                    dict(
                        x,
                        need1=int(stage != "back" and start <= q <= end),
                        need2=int(stage != "front" and start <= q <= end),
                    )
                    for q, x in enumerate(group, 1)
                ]
                result = {
                    "start": start,
                    "end": end,
                    "stage": stage,
                    "full": total(group, "full"),
                }
                for p in POLICIES:
                    info = evaluate(sample, p)
                    result[p] = info["net"]
                    result[p + "_replays"] = info["replays"]
                    result[p + "_resume"] = info["next"] if start == end == 3 else ""
                yield result


def export(root):
    ledger = read(root / "ledger.csv")
    trials = []
    auth = []
    summary = []
    intervals = []
    for arm in ARMS:
        policy = "forced" if arm == "stress" else "phase"
        for case in cases(arm):
            records = []
            for trial in range(1, 4):
                rows = [
                    x
                    for x in ledger
                    if (x["arm"], x["case"], int(x["trial"])) == (arm, case, trial)
                ]
                require(
                    [int(x["q"]) for x in rows]
                    == list(range(1, 10 if arm == "race" else 17))
                )
                for q, r in enumerate(rows, 1):
                    require((int(r["need1"]), int(r["need2"])) == demands(arm, q))
                    require(int(r["edits"]) + int(r["aliases"]) <= int(r["visible"]))
                    require(int(r["replays"]) == int(r["paid1"]) + int(r["paid2"]))
                    require(
                        int(r["actual"])
                        == int(r["full"])
                        + int(r["extra"])
                        + int(r["blocked"])
                        - sum(
                            int(bit) * int(r["g" + str(i)])
                            for i, bit in enumerate(r["pair"], 1)
                        )
                    )
                    require(
                        int(r["full"])
                        == int(r["f1"])
                        + int(r["f2"])
                        + int(r["output"])
                        - int(r["replays"])
                    )
                    require(
                        int(r["extra"])
                        == int(r["control"])
                        + sum(
                            int(r[f"paid{i}"]) * (int(r[f"f{i}"]) + 1) for i in (1, 2)
                        )
                    )
                    for i in (1, 2):
                        cost = int(r[f"r{i}"])
                        size = int(r[f"f{i}"])
                        gain = int(r[f"g{i}"])
                        require(
                            0 <= gain <= size
                            and (
                                (gain == 0 and cost == 0)
                                or (gain > 0 and size < cost <= size + 33)
                            )
                        )
                    require(
                        int(r["hidden"])
                        == ({4: 6, 5: 2, 7: 4}.get(q, 0) if arm == "race" else 0)
                    )
                    require(
                        bool(int(r["blocked"])) == (arm == "race" and q in (4, 5, 7, 9))
                    )
                if arm == "race":
                    require(not total(rows, "replays"))
                    auth.extend(rows)
                    continue
                for x, y in zip(rows, simulate(rows, policy), strict=True):
                    require(all(str(x[k]) == str(v) for k, v in y.items()))
                if arm == "stress":
                    intervals.extend(
                        {"case": case, "trial": trial, **v} for v in windows(rows)
                    )
                for p in POLICIES:
                    out = evaluate(rows, p)
                    del out["next"]
                    records.append(
                        {
                            "arm": arm,
                            "case": case,
                            "trial": trial,
                            "policy": p,
                            "live": int(policy == p),
                            **out,
                        }
                    )
            if not records:
                continue
            trials.extend(records)
            for p in POLICIES:
                group = [x for x in records if x["policy"] == p]
                fields = (
                    "full",
                    "actual",
                    "net",
                    "extra",
                    "replays",
                    "off",
                    "first",
                    "both",
                    "losses",
                )
                sums = {k: total(group, k) for k in fields}
                summary.append(
                    {
                        "arm": arm,
                        "case": case,
                        "policy": p,
                        "live": int(policy == p),
                        **sums,
                        "pct": round(100 * sums["net"] / sums["full"], 6),
                        "negative": sum(r["net"] < 0 for r in group),
                        "worst": min(r["trough"] for r in group),
                        "low": min(r["pct"] for r in group),
                        "high": max(r["pct"] for r in group),
                    }
                )
    require(len(ledger) == 651 and len(auth) == 27 and len(intervals) == 1890)
    for key, data in (
        ("permissions", auth),
        ("trials", trials),
        ("summary", summary),
        ("windows", intervals),
    ):
        save(root / (key + ".csv"), data)


def collect(root):
    rows = []
    times = []
    for arm in ARMS:
        for case in cases(arm):
            for t in range(1, 4):
                print(arm, case, t, flush=True)
                rows.extend(audit(arm, case, t, times))
    root.mkdir(exist_ok=True, parents=True)
    save(root / "ledger.csv", rows)
    save(root / "timing.csv", times)


if __name__ == "__main__":
    dest = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        dest = Path(sys.argv[2])
        collect(dest)
    export(dest)
