"""Offline replay. Only the auditor sees unexpected demand after admission."""

from collections import defaultdict
from pathlib import Path

from .adaptive_table import read, require, save
from .recovery_cases import COUNT, host_order, host_task, release

NORMAL = ("source_clear", "source_anon")
PATTERNS = ("together", "split", "overflow")


def replay(rows, policy, demand, pattern):
    require(
        policy in ("pair", "insured", "open", "hold", "declared", "prior")
        and pattern in PATTERNS
    )
    full = title = balance = low = gross = extra = 0
    control = retries = misses = losses = 0
    shared = guides = prefills = expansion = unknown = budget = fallthrough = 0
    for r in rows:
        f, first = r["f"], r["first"]
        full += f + r["output"]
        title += r["title"]
        if r["why"] not in ("known", "edit") or (
            r["why"] == "edit" and policy == "prior"
        ):
            unknown += 1
            continue
        if not r["links"] or first >= f:
            continue
        if policy == "hold" and r["added"]:
            continue
        if (
            policy == "declared"
            and host_order(r["arm"], r["trial"], r["q"])["history"] != "none"
        ):
            continue
        bound = r["two"] + 65
        if policy == "insured":
            bound += f + 33
        gain = f - first
        if policy != "open" and balance + gain < bound:
            budget += 1
            continue

        shared += 1
        prefills += r["added"]
        expansion += r["expansion"]
        guides += r["guide"]
        gross += gain
        charges = []
        if (r["q"], r["stage"]) in demand:
            misses += 1
            if pattern == "split":
                charges.append((r["one"], r["ask"]))
                if r["one"] < f:
                    charges.append((r["two"], r["ask"]))
            else:
                charges.append((r["two"], r["pair"]))
                if pattern == "overflow" and r["two"] < f:
                    charges.append((f, r["next"]))
        fee = 0
        for size, ask in charges:
            require(ask > 0)
            retries += 1
            fee += size + ask + 1
            control += ask
            guides += r["guide"] if size < f else 0
            fallthrough += int(size == f)
        extra += fee
        losses += int(gain < fee)
        balance += gain - fee
        low = min(low, balance)
        if policy == "insured" or (policy != "open" and pattern == "together"):
            require(balance >= 0)
    require(balance == gross - extra)
    return {
        "full": full,
        "actual": full - balance,
        "net": balance,
        "gross": gross,
        "extra": extra,
        "control": control,
        "retries": retries,
        "misses": misses,
        "shared": shared,
        "prefills": prefills,
        "expansion": expansion,
        "guides": guides,
        "unknown": unknown,
        "budget": budget,
        "fallthrough": fallthrough,
        "losses": losses,
        "title": title,
        "low": low,
    }


def challenges(rows, series, t):
    # In the listed variant, deliberately make every explicit list incomplete.
    listed = {8, 12, release(t) + 1, release(t) + 2, 21, 24, 26}
    return {(r["q"], r["stage"]) for r in rows if series == "base" or r["q"] in listed}


def ceilings(full, first, added, costs):
    """Audit the late packets using the exported per-slot increases."""
    require(all(cost > 0 for cost in costs) and 0 <= added <= 6)
    order = sorted(costs, reverse=True)
    # Exhausting the links drops both guides. An oversized union returns
    # the authorized original as well. Never charge a dearer alternative.
    return tuple(
        full if len(order) <= k or added + k > 6 else min(full, first + sum(order[:k]))
        for k in (1, 2)
    )


def export(dest):
    sessions = defaultdict(list)
    for raw in read(dest / "ledger.csv"):
        r = {
            k: v if k in ("case", "arm", "series", "why", "deltas") else int(v)
            for k, v in raw.items()
        }
        require(0 < r["f"] and r["arm"] in NORMAL and r["series"] in ("base", "listed"))
        costs = list(map(int, r["deltas"].split()))
        require(len(costs) == r["links"])
        require(ceilings(r["f"], r["first"], r["added"], costs) == (r["one"], r["two"]))
        if r["links"]:
            require(r["why"] in ("known", "edit") and 0 < r["guide"] < r["first"])
            require(0 < r["ask"] <= 32 and 0 < r["pair"] <= 64 and 0 <= r["next"] <= 32)
            require(r["one"] <= r["two"] <= r["f"])
        else:
            require(r["first"] == r["f"])
        sessions[r["case"], r["trial"], r["arm"], r["series"]].append(r)
    require(len(sessions) == 36)
    trials = []
    for (case, t, arm, series), rows in sessions.items():
        require(
            [(r["q"], r["stage"]) for r in rows]
            == [(q, i) for q in range(1, COUNT + 1) for i in (1, 2)]
        )
        for scenario in (
            (arm, "source_front", "source_wrong") if arm == "source_clear" else (arm,)
        ):
            demand = set()
            for q in range(1, COUNT + 1):
                require(host_order(arm, t, q) == host_order(scenario, t, q))
                # Active field requirements refer to the unmodified first
                # record. Only the additional, unannounced demand is late.
                for stage in (1, 2):
                    if (
                        host_task(scenario, t, q)[stage]
                        and not host_task(arm, t, q)[stage]
                    ):
                        demand.add((q, stage))
            for policy in ("declared", "open", "hold", "pair", "insured", "prior"):
                if policy == "declared" and series != "base":
                    continue
                for pattern in PATTERNS:
                    result = replay(rows, policy, demand, pattern)
                    trials.append(
                        dict(
                            case=case,
                            trial=t,
                            arm=scenario,
                            series=series,
                            policy=policy,
                            pattern=pattern,
                            **result,
                        )
                    )
        stress = challenges(rows, series, t)
        for pattern in PATTERNS:
            trials.append(
                dict(
                    case=case,
                    trial=t,
                    arm=arm,
                    series="stress" if series == "base" else "misread",
                    policy="pair",
                    pattern=pattern,
                    **replay(rows, "pair", stress, pattern),
                )
            )
    save(dest / "trials.csv", trials)
    groups = defaultdict(list)
    for trial in trials:
        key = (trial["series"], trial["policy"], trial["pattern"])
        groups[key + ("all",)].append(trial)
        if trial["arm"] in NORMAL:
            groups[key + ("normal",)].append(trial)
            groups[key + (trial["case"],)].append(trial)
        else:
            groups[key + ("hidden",)].append(trial)
    summary = []
    for (series, policy, pattern, subset), group in groups.items():
        labels = {"case", "trial", "arm", "series", "policy", "pattern", "low"}
        totals = {k: sum(r[k] for r in group) for k in group[0] if k not in labels}
        summary.append(
            dict(
                series=series,
                policy=policy,
                pattern=pattern,
                subset=subset,
                sessions=len(group),
                losers=sum(r["net"] < 0 for r in group),
                worst=min(r["net"] for r in group),
                low=min(r["low"] for r in group),
                **totals,
            )
        )
    save(dest / "summary.csv", summary)


if __name__ == "__main__":
    export(Path.cwd())
