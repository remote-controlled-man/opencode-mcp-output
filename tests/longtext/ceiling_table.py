"""Price a bounded first attempt against the same unmarked full-text baseline."""

from pathlib import Path

from .adaptive_table import read, require, save
from .confidence_table import groups as sessions
from .independent_table import capture, evaluate, totals
from .recovery_cases import CAPPED, COUNT, capped_task, release
from .recovery_table import lag, validate


def groups():
    return sessions((*CAPPED, "source_access"))


def replay(rows, multiple=3, *, limit=32768, single=True):
    anchor = int(rows[0]["f1"]) - int(rows[0]["bare1"]) + 33
    cap = min(limit, multiple * anchor)
    credit = misses = 0
    trace = []
    for r in rows:
        full = int(r["full"]) - int(r["bare1"]) - int(r["bare2"])
        step = {
            "q": int(r["q"]),
            "pair": "",
            "net": 0,
            "tags": 0,
            "lost": 0,
            "extra": 0,
            "replays": 0,
            "full": full,
        }
        for i in "12":
            gain = int(r["g" + i])
            toll = int(r["bare" + i])
            eligible = (
                r["history" + i] == "none"
                and r["level" + i] == "high"
                and not int(r["blocked" + i])
                and not int(r["held" + i])
                and int(r["argsOK" + i])
                and (int(r["simple" + i]) or int(r["format" + i]))
                and r["source" + i] != "mismatch"
                and (i == "2" or r["source1"] == "named")
            )
            worst = int(r["f" + i]) + 33 + toll - gain
            available = credit
            if not misses and not (single and step["pair"] == "1"):
                available = max(credit, cap + min(0, credit))
            if not gain:
                reason = "plain"
            elif not eligible:
                reason = "uncertain"
            elif worst > available:
                reason = "cover"
            else:
                reason = "eligible"
            share = reason == "eligible"
            # Only the settlement sees demand.
            need = int(r["need" + i])
            fee = int(r["r" + i]) if share and need else 0
            if share and need:
                require(0 < fee <= int(r["f" + i]) + 33)
            delta = share * gain - toll - fee
            if fee:
                require(credit + delta >= (0 if misses or worst <= credit else -cap))
                misses += 1
            credit += delta
            step["net"] += delta
            step["tags"] += toll
            step["extra"] += fee
            step["replays"] += int(fee > 0)
            step["lost"] += gain if not share and not need else 0
            step["pair"] += str(int(share))
            step["reason" + i] = reason
            step["credit" + i] = credit
            step["cap" + i] = cap
            step["seed" + i] = anchor
            step["toll" + i] = toll
        step["actual"] = full - step["net"]
        trace.append(step)
    return trace


POLICIES = ("previous", "zero", "cap1", "cap2", "cap3", "cap4", "cap5", "both")


def cost(rows, policy):
    require(policy in POLICIES)
    if policy == "previous":
        return evaluate(rows, "independent")
    if policy == "both":
        return replay(rows, single=False)
    n = 0 if policy == "zero" else int(policy[-1])
    return replay(rows, n, limit=32768 * n // 3)


def loss_on_restore(rows, trace):
    # The restore itself includes an additional copy of the marker.
    return [
        int(r["r" + i]) + int(r["bare" + i]) - int(r["g" + i])
        for r, step in zip(rows, trace, strict=True)
        for i, used in zip("12", step["pair"], strict=True)
        if used == "1" and int(r["need" + i])
    ]


def export(dest):
    from .independent_table import summarize

    data = read(dest / "ledger.csv")
    require(len(data) == len(CAPPED) * 6 * COUNT + 27)
    trials, windows, periods, access = [], [], [], []
    for a, k, t in groups():
        rows = [x for x in data if (x["arm"], x["case"], int(x["trial"])) == (a, k, t)]
        require(
            [int(x["q"]) for x in rows]
            == list(range(1, 10 if k == "auth" else COUNT + 1))
        )
        for x in rows:
            validate(x, a, t, expected=capped_task, arms=CAPPED)
            for i in "12":
                require(
                    int(x["thin" + i]) == (int(x["bare" + i]) if k == "auth" else 0)
                    and int(x["toll" + i]) == int(x["bare" + i])
                )
                require(
                    x["history" + i]
                    == (
                        "none"
                        if x["prompt"].startswith("history=none\n")
                        else "unknown"
                    )
                )
        if k == "auth":
            access.extend(rows)
            continue
        for policy in POLICIES:
            meta = {"arm": a, "case": k, "trial": t, "policy": policy}
            trace = cost(rows, policy)
            if policy == "cap3":
                for x, y in zip(rows, trace, strict=True):
                    for f in (
                        "pair",
                        "actual",
                        "extra",
                        "replays",
                        "credit1",
                        "credit2",
                        "cap1",
                        "cap2",
                        "seed1",
                        "seed2",
                        "reason1",
                        "reason2",
                    ):
                        require(x[f] == str(y[f]))
            losses = loss_on_restore(rows, trace)
            require(len(losses) == sum(y["replays"] for y in trace))
            trials.append(
                dict(
                    **meta,
                    **totals(trace),
                    first=lag(rows, trace, "first"),
                    second=lag(rows, trace, "second"),
                    first_loss=losses[0] if losses else 0,
                    peak_loss=max(losses, default=0),
                )
            )
            for group in ("first", "second"):
                sample = [
                    s for s, r in zip(trace, rows, strict=True) if r["group"] == group
                ]
                periods.append(
                    dict(**meta, group=group, n=len(sample), **totals(sample))
                )
            if a not in ("source_clear", "source_anon", "source_missing"):
                continue
            for start in range(release(t) + 1, 23):
                for end in range(start, 23):
                    for stage in ("1", "2", "12"):
                        changed = [
                            dict(x, **{"need" + i: 1 for i in stage})
                            if start <= int(x["q"]) <= end
                            else x
                            for x in rows
                        ]
                        steps = cost(changed, policy)
                        loss = loss_on_restore(changed, steps)
                        windows.append(
                            dict(
                                **meta,
                                start=start,
                                end=end,
                                stage=stage,
                                first_loss=loss[0] if loss else 0,
                                **totals(steps),
                            )
                        )
    for name, records in (
        ("trials", trials),
        ("summary", summarize(trials, CAPPED)),
        ("windows", windows),
        ("periods", periods),
        ("permissions", access),
    ):
        save(dest / (name + ".csv"), records)


def select_packet(stats, sent, arm):
    first, second = stats
    require(len(sent) == 2 + sum(bool(x["extra"]) for x in stats))
    if arm == "source_hidden":
        require(not second["index"] and not second["extra"])
        return "full", sent[-1]
    if arm == "source_front" and first["extra"]:
        return "restore", sent[1]
    return ("shared" if first["index"] else "full"), sent[0]


def verify_delivery(dest):
    from .brief_meter import charge
    from .delta_table import frames
    from .owner_probe import race

    outcomes = []
    for arm, case, t in groups():
        if arm not in ("source_clear", "source_hidden", "source_front"):
            continue
        q = release(t) + 1
        folder = Path(f"{arm}-{case}-{t}")
        first = frames(folder, "trace", 1)[1]["input"][-2]
        grant = {"name": first["name"], "args": first["arguments"]}
        stats = frames(folder, "stats", q)
        require(all(r["d"]["released"] and "cap" in r["d"] for r in stats))
        kind, packet = select_packet(stats, frames(folder, "sent", q), arm)
        size = charge(packet, "o200k_base")
        for mode in (
            "clean",
            "missing",
            "mismatch",
            "disconnect",
            "replace",
            "silent",
            "detached",
        ):
            row = race(t, mode, packet=packet, permission=grant, bound=True)
            outcomes.append(
                dict(
                    arm=arm,
                    tool=case,
                    q=q,
                    kind=kind,
                    **row,
                    input_tokens=row["received"] * size,
                )
            )
    save(dest / "delivery.csv", outcomes)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    parser.add_argument("--verify-delivery", type=Path)
    args = parser.parse_args()
    if args.verify_delivery:
        require(not args.collect)
        verify_delivery(args.verify_delivery)
        raise SystemExit
    dest = args.collect or Path(".")
    if args.collect:
        from .recovery_check import check

        capture(dest, groups, task=capped_task)
        check(dest, groups)
    export(dest)
