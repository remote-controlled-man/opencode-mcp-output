"""Verify real loopback frames. Recompute policy comparisons from only ledger.csv."""

import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .delta_table import frames, total
from .phase_table import audit, simulate

MIXED = ("stock", "right", "wrong", "gaps")
ARMS = (*MIXED, "stuck", "easy", "revoke")


def demand(arm, q):
    return (
        int(arm == "stuck" or (arm in MIXED and q in (3, 4, 5, 11))),
        int(arm == "stuck" or (arm in MIXED and 8 <= q <= 11)),
    )


def replay(rows, policy, *, until=0):
    """Independent work-order timeline. Never infer a permission from the response."""
    if policy in ("phase", "first", "forced"):
        return simulate(rows, policy)
    require(policy in (*ARMS, "constant", "rotate", "upper", "return"))
    veto = set()
    out = []
    for r in rows:
        q = int(r["q"])
        unavailable = policy == "stock" or (
            policy == "gaps" and q in (4, 5, 6, 7, 9, 10, 12, 13, 16)
        )
        before = after = False
        job = "lookup"
        if policy in ("right", "wrong", "gaps"):
            if q <= 5:
                job, before = "bind", policy != "wrong"
            elif q in (8, 9, 10):
                job, after = "quote", True
            elif q == 11:
                job, before, after = "compare", True, True
            if policy == "gaps" and q == 14:
                before = after = True
        if policy == "return" and q <= until:
            job = "previous"
        if policy == "rotate":
            job = str(q)
        if policy == "upper":
            before, after = int(r["need1"]), int(r["need2"])
        item = {"actual": int(r["full"]), "extra": 0, "replays": 0, "pair": ""}
        for i, original in enumerate([before, after], 1):
            reason = (
                "unavailable"
                if unavailable
                else "original"
                if original
                else "veto"
                if job in veto
                else "eligible"
            )
            item[f"reason{i}"] = reason
            share = bool(reason == "eligible" and int(r[f"g{i}"]))
            item["pair"] += str(int(share))
            if share:
                item["actual"] -= int(r[f"g{i}"])
                if int(r[f"need{i}"]):
                    cost = int(r[f"r{i}"])
                    require(cost > 0)
                    item["actual"] += cost
                    item["extra"] += cost
                    item["replays"] += 1
                    veto.add(job)
        out.append(item)
    return out


def switches(rows):
    """Both stages need originals until a known boundary. Later requests do not."""
    full = total(rows, "full")
    start = next(int(x["q"]) for x in rows if int(x["g1"]))
    out = []
    for end in range(start, 17):
        scenario = [
            dict(r, need1=int(int(r["q"]) <= end), need2=int(int(r["q"]) <= end))
            for r in rows
        ]
        result = {"first": start, "q": end, "full": full}
        for name, p in (
            ("correct", "upper"),
            ("wrong", "return"),
            ("same", "constant"),
            ("phase", "phase"),
        ):
            path = replay(scenario, p, until=end)
            result[name] = full - total(path, "actual")
            result[name + "_resume"] = next(
                (i for i, x in enumerate(path, 1) if i > end and x["pair"] != "00"), 0
            )
        out.append(result)
    return out


def collect(dest):
    import json

    ledger, timing, hooks = [], [], {}
    for arm, case, t in groups():
        root = Path(f"{arm}-{case}-{t}")
        print(root, flush=True)
        times = []
        rows = audit(arm, case, t, times, needs=demand)
        for row in rows:
            q = row["q"]
            events = frames(root, "events", q)
            stats = frames(root, "stats", q)

            def values(tag, events=events):
                return [x for x in events if x[0] == tag]

            for event in ("http-fields", "prompt", "step", "permission-fields"):
                for obj in values(event):
                    shape = json.dumps(obj, separators=(",", ":"))
                    key = ("stock" if arm == "stock" else "fixture", shape)
                    hooks[key] = hooks.get(key, 0) + 1
            require(len(values("prompt")) == 1)
            require([x[2] for x in values("step")] == [0, 1])
            require([x[3:5] for x in values("http-fields")] == [[True, 0], [True, 1]])
            require(
                len(values("primary-ms")) == 2 and len(values("permission-fields")) > 0
            )
            for i, (stat, ms) in enumerate(
                zip(stats, values("primary-ms"), strict=True), 1
            ):
                row[f"reason{i}"] = stat["d"]["reason"]
                require(stat["d"]["share"] == bool(stat["index"]))
                require(stat["d"]["gain"] == row[f"g{i}"] * int(row["pair"][i - 1]))
                record = times[2 * (q - 1) + i - 1]
                require(0 <= record["ms"] <= ms[1] and record["q"] == q)
                record["hook_ms"] = ms[1]
        timing.extend(times)
        ledger.extend(rows)
    save(dest / "ledger.csv", ledger)
    save(dest / "timing.csv", timing)
    save(
        dest / "fields.csv",
        [{"group": k[0], "shape": k[1], "count": v} for k, v in sorted(hooks.items())],
    )


def groups():
    for arm in ARMS:
        cases = ["auth"] if arm == "revoke" else ["web_clock", "json_shift"]
        if arm == "easy":
            cases.append("web_notice")
        for case in cases:
            for t in range(1, 4):
                yield arm, case, t


def compare(rows, p):
    path = replay(rows, p)
    full = total(rows, "full")
    actual = total(path, "actual")
    diffs = [int(x["full"]) - y["actual"] for x, y in zip(rows, path, strict=True)]
    first = next(int(x["q"]) for x in rows if int(x["g1"]))
    return {
        "policy": p,
        "full": full,
        "actual": actual,
        "net": full - actual,
        "pct": round(100 * (full - actual) / full, 6),
        "replays": total(path, "replays"),
        "extra": total(path, "extra"),
        "loss": sum(v < 0 for v in diffs),
        "worst": min(diffs),
        "first": first,
        "first_net": diffs[first - 1],
        "after5": next(
            (i for i, v in enumerate(path, 1) if i > 5 and v["pair"] != "00"), 0
        ),
        "after11": next(
            (i for i, v in enumerate(path, 1) if i > 11 and v["pair"] != "00"), 0
        ),
    }


def export(dest):
    data = read(dest / "ledger.csv")
    trials, windows, controls = [], [], []
    require(len(data) == 651)
    for arm, case, t in groups():
        rows = [
            x for x in data if (x["arm"], x["case"], x["trial"]) == (arm, case, str(t))
        ]
        require(
            [int(x["q"]) for x in rows] == list(range(1, 10 if case == "auth" else 17))
        )
        for r, item in zip(rows, replay(rows, arm), strict=True):
            require((int(r["need1"]), int(r["need2"])) == demand(arm, int(r["q"])))
            for k in ("actual", "extra", "replays", "reason1", "reason2", "pair"):
                require(
                    str(item[k] + int(r["blocked"]) if k == "actual" else item[k])
                    == r[k]
                )
            paid = sum(int(r[f"r{i}"]) * int(r[f"paid{i}"]) for i in (1, 2))
            require(paid == int(r["extra"]))
            require(
                int(r["full"])
                == int(r["f1"]) + int(r["f2"]) + int(r["output"]) - int(r["replays"])
            )
            require(
                sum(int(r[f"g{i}"]) * int(r["pair"][i - 1]) for i in (1, 2))
                == int(r["full"]) + paid + int(r["blocked"]) - int(r["actual"])
            )
        if case == "auth":
            controls.extend(rows)
            continue
        policies = (
            (*MIXED, "phase", "first", "upper", "constant", "rotate")
            if arm in MIXED
            else (arm, "phase", "first", "upper", "rotate")
        )
        for p in policies:
            trials.append(
                dict(
                    arm=arm, case=case, trial=t, live=int(p == arm), **compare(rows, p)
                )
            )
        if arm == "stock":
            windows.extend(dict(case=case, trial=t, **x) for x in switches(rows))
    summary = []
    for arm, case, p in sorted(
        {(x["arm"], c, x["policy"]) for x in trials for c in ("all", x["case"])}
    ):
        group = [
            x
            for x in trials
            if x["arm"] == arm
            and (case == "all" or x["case"] == case)
            and x["policy"] == p
        ]
        sums = {
            k: total(group, k)
            for k in ("full", "actual", "net", "replays", "extra", "loss", "first_net")
        }
        summary.append(
            dict(
                arm=arm,
                case=case,
                policy=p,
                live=int(p == arm),
                n=len(group),
                **sums,
                pct=round(100 * sums["net"] / sums["full"], 6),
                negative=sum(x["net"] < 0 for x in group),
                worst=min(x["worst"] for x in group),
                low=min(x["pct"] for x in group),
                high=max(x["pct"] for x in group),
            )
        )
    for name, table in (
        ("permissions", controls),
        ("windows", windows),
        ("trials", trials),
        ("summary", summary),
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
