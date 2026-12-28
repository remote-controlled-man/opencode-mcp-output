"""Offline session replay. Count input, scripted output and protocol traffic separately."""

from .adaptive_table import require

LIMIT = 6
STAGE_ONLY = ("stage", "partial", "full_guard", "stage_lost", "stage_reread")
POLICIES = ("resend", "matched", "append", "reread", "lost", "insured", *STAGE_ONLY)


def charges(first, costs, policy):
    """Prefix prices are a sensitivity, never added to the retained text itself."""
    prefix = first
    repeated = surcharge = 0
    for cost in costs:
        repeated += prefix
        if policy == "partial":
            surcharge += (prefix + 9) // 10
        elif policy in ("full_guard", "reread", "stage_reread"):
            surcharge += prefix
        prefix += cost
    return prefix - first, repeated, surcharge


def resend(r, n):
    """Old one-slot then cumulative two-slot response, then authorized full."""
    fee = traffic = 0
    for j, size in enumerate((r["one"], r["two"], r["f"])[:n]):
        fee += size + r["ask"] + 1
        payload = r["raw_bytes"] if j == 2 else r[("one_bytes", "two_bytes")[j]]
        traffic += payload + r["ask_bytes"][j] + 2
        if size == r["f"]:
            return fee, traffic, j + 1, 1
    return fee, traffic, min(n, 3), 0


def replay(rows, policy, depth, demand):
    require(policy in POLICIES and 0 <= depth <= LIMIT + 1)
    full = net = shared = losses = extra = low = traffic = gross = 0
    repeats = steps = resets = hits = fees = title = raw_bytes = 0
    retry_bytes = control = 0
    # Matched follows the legacy balance. Reread holds the admitted packets
    # fixed to isolate prefix accounting. Neither uses future demand.
    credit = 0
    old_gate = policy in ("resend", "matched")
    for r in rows:
        f = r["f"]
        full += f + r["output"]
        title += r["title"]
        raw_bytes += r["raw_bytes"]
        first = r["first"] - r["guide"] + r["new_guide"] + r["opening"]
        # Largest exchanges first maximize both the additions and the
        # prefix at every step. No future demand is used for admission.
        additions, _, surcharge = charges(
            first, sorted(r["costs"], reverse=True)[:LIMIT], policy
        )
        reserve = additions + (surcharge if policy in ("partial", "full_guard") else 0)
        if policy == "insured":
            reserve += r["reset"] + f
        admission = r["first"] if old_gate else first
        bound = r["two"] + 65 if old_gate else reserve
        available = 0 if policy in STAGE_ONLY else credit
        if not r["links"] or admission >= f or available + f - admission < bound:
            traffic += r["raw_bytes"]
            continue
        shared += 1
        n = min(depth, r["links"]) if (r["q"], r["stage"]) in demand else 0
        hits += int(n > 0)
        if old_gate:
            old_fee, old_bytes, old_steps, old_full = resend(r, n)
            credit += f - r["first"] - old_fee
        stage_prefix = surcharge = 0
        if policy == "resend":
            first = r["first"]
            fee = old_fee
            traffic += r["old_bytes"] + old_bytes
            retry_bytes += old_bytes
            control += old_steps * (r["ask"] + 1)
            steps += old_steps
            resets += old_full
        else:
            traffic += r["start_bytes"]
            fees += r["opening"] + r["new_guide"]
            used = min(n, 1 if policy in ("lost", "stage_lost") else LIMIT)
            fee, stage_prefix, surcharge = charges(first, r["costs"][:used], policy)
            delta_bytes = sum(r["steps_bytes"][:used])
            control += r["controls"] * used
            steps += used
            if used < n:
                fee += r["reset"] + f
                delta_bytes += r["raw_bytes"] + r["reset_bytes"]
                control += r["reset"]
                resets += 1
            retry_bytes += delta_bytes
            traffic += delta_bytes
            if not old_gate:
                credit += f - first - fee
        repeats += stage_prefix
        fee += surcharge
        if policy in ("stage", "partial", "full_guard") and depth <= LIMIT:
            require(first + fee <= f)
        gross += f - first
        extra += fee
        net = gross - extra
        losses += int(first + fee > f)
        low = min(low, net)
        if policy == "append" and depth <= LIMIT:
            require(net >= 0)
    return {
        "full": full,
        "actual": full - net,
        "net": net,
        "gross": gross,
        "extra": extra,
        "low": low,
        "shared": shared,
        "losses": losses,
        "bytes": traffic,
        "raw_bytes": raw_bytes,
        "retry_bytes": retry_bytes,
        "control": control,
        "prefix": repeats,
        "steps": steps,
        "resets": resets,
        "hits": hits,
        "opening": fees,
        "title": title,
    }


def export(folder):
    from collections import defaultdict

    from .adaptive_table import read, save
    from .dependency_table import ceilings, challenges
    from .recovery_cases import COUNT, host_order, host_task

    sessions = defaultdict(list)
    for row in read(folder / "ledger.csv"):
        for k, v in row.items():
            if k in ("costs", "steps_bytes", "ask_bytes", "deltas"):
                row[k] = list(map(int, v.split()))
            elif k not in ("arm", "case", "series", "why"):
                row[k] = int(v)
        count = row["links"]
        require(len(row["costs"]) == len(row["deltas"]) == count)
        require(
            len(row["steps_bytes"])
            == len(row["ask_bytes"])
            == row["verified"]
            == min(LIMIT, count)
        )
        require(
            ceilings(row["f"], row["first"], row["added"], row["deltas"])
            == (row["one"], row["two"])
        )
        if count:
            require(
                row["why"] in ("known", "edit")
                and row["opening"] > 0
                and row["reset"] > 0
            )
            require(all(x > row["controls"] > 0 for x in row["costs"]))
        else:
            require(row["first"] == row["f"] and row["opening"] == 0)
        sessions[row["case"], row["trial"], row["arm"], row["series"]].append(row)
    require(len(sessions) == 36)
    results = []
    for (case, t, arm, series), rows in sessions.items():
        require(
            [(r["q"], r["stage"]) for r in rows]
            == [(q, i) for q in range(1, COUNT + 1) for i in (1, 2)]
        )
        scenarios = {"ordinary": set(), "stress": challenges(rows, series, t)}
        if arm == "source_clear":
            for label in ("source_front", "source_wrong"):
                require(
                    all(
                        host_order(arm, t, q) == host_order(label, t, q)
                        for q in range(1, COUNT + 1)
                    )
                )
                scenarios[label] = {
                    (q, i)
                    for q in range(1, COUNT + 1)
                    for i in (1, 2)
                    if host_task(label, t, q)[i] and not host_task(arm, t, q)[i]
                }
        for scenario, need in scenarios.items():
            depths = (0,) if scenario == "ordinary" else (2, 3, 4, 5, 6, 7)
            for depth in depths:
                for policy in POLICIES:
                    if policy in ("lost", "stage_lost") and depth != 6:
                        continue
                    result = replay(rows, policy, depth, need)
                    results.append(
                        dict(
                            series=series,
                            case=case,
                            trial=t,
                            arm=arm,
                            scenario=scenario,
                            depth=depth,
                            policy=policy,
                            **result,
                        )
                    )
    save(folder / "trials.csv", results)
    groups = defaultdict(list)
    for r in results:
        key = r["series"], r["depth"], r["policy"]
        label = "hidden" if r["scenario"].startswith("source_") else r["scenario"]
        groups[key + (label,)].append(r)
    summary = []
    for (series, depth, policy, label), data in groups.items():
        labels = {
            "series",
            "case",
            "trial",
            "arm",
            "scenario",
            "depth",
            "policy",
            "low",
        }
        totals = {k: sum(r[k] for r in data) for k in data[0] if k not in labels}
        summary.append(
            dict(
                series=series,
                depth=depth,
                policy=policy,
                scenario=label,
                sessions=len(data),
                losers=sum(r["net"] < 0 for r in data),
                worst=min(r["net"] for r in data),
                low=min(r["low"] for r in data),
                **totals,
            )
        )
    save(folder / "summary.csv", summary)


if __name__ == "__main__":
    from pathlib import Path

    export(Path.cwd())
