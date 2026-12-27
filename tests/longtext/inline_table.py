"""Standard-library replay of the local history repair captures."""

from .adaptive_table import require

POLICIES = (
    "legacy",
    "full",
    "early",
    "pin",
    "late",
    "reserve",
    "wrong",
    "twice",
    "overrun",
)


def settle(r, policy, need):
    """Primary input, additional tokens including controls and OKs, re-sends."""
    require(policy in POLICIES)
    f = r["f"]
    if policy == "legacy":
        return f - r["g"], r["r"] if need else 0, int(bool(need))
    first = r["compact"]
    if policy == "pin" or (policy == "wrong" and not need):
        return r["repaired"], 0, 0
    if not need:
        return first, 0, 0
    fixed = r["repaired"]
    fallback = f + r["second"] + 1 if r["second"] else 0
    if policy == "early":
        return fixed, 0, 0
    if policy == "wrong":
        return fixed, fallback, int(bool(fallback))
    fee = (f if policy == "full" else fixed) + r["control"] + 1
    if policy in ("twice", "overrun") and fallback:
        return first, fee + fallback, 2
    return first, fee, 1


def eligible(r):
    return not (
        r["history"] != "none"
        or r["level"] != "high"
        or r["blocked"]
        or r["held"]
        or not r["argsOK"]
        or not (r["simple"] or r["format"])
        or r["source"] == "mismatch"
        or (r["stage"] == 1 and r["source"] != "named")
    )


def admit(r, policy, credit, cap):
    if not eligible(r):
        return False
    gain = r["g"] if policy == "legacy" else r["f"] - r["compact"]
    if gain <= 0:
        return False
    if policy in ("reserve", "overrun"):
        return credit + gain >= r["maximum"] + 33
    return max(credit, cap + min(credit, 0)) + gain >= r["f"] + 33


def simulate(rows, policy, demand, *, check=False):
    cap = min(54613, 5 * (rows[0]["f"] + 33))
    credit = full = gross = extra = retries = control = 0
    shared = local = penalty = losses = title = 0
    front = False
    worst = 0
    for r in rows:
        stage = r["stage"]
        f = r["f"]
        full += f + r["output"]
        title += r["title"]
        borrow = 0 if retries or (stage == 2 and front) else cap
        share = admit(r, policy, credit, borrow)
        front = stage == 1 and share
        if check:
            require(int(share) == r["sent"])
        if not share:
            continue
        shared += 1
        need = (r["q"], stage) in demand
        first, fee, count = settle(r, policy, need)
        if policy in ("pin", "wrong") or (policy == "early" and need):
            local += 1
            penalty += first - r["compact"]
        if count:
            if policy == "legacy":
                control += fee - f - 1
            elif policy == "wrong":
                control += r["second"]
            else:
                control += r["control"] + (r["second"] if count == 2 else 0)
        retries += count
        gross += f - first
        extra += fee
        credit += f - first - fee
        worst = min(worst, credit)
        losses += int(f < first + fee)
        if policy == "reserve":
            require(credit >= 0)
        elif policy not in ("wrong", "twice", "overrun"):
            require(credit >= -cap)
    require(credit == gross - extra)
    return {
        "full": full,
        "actual": full - credit,
        "net": credit,
        "gross": gross,
        "extra": extra,
        "control": control,
        "retries": retries,
        "shared": shared,
        "local": local,
        "expansion": penalty,
        "losing_stages": losses,
        "min_balance": worst,
        "title": title,
    }


def export(dest):
    from itertools import groupby

    from .adaptive_table import read, save
    from .recovery_cases import COUNT, host_order, host_task

    rows = read(dest / "ledger.csv")
    jobs = []
    for (arm, case, trial), group in groupby(
        rows, lambda r: (r["arm"], r["case"], int(r["trial"]))
    ):
        session = []
        for j, row in enumerate(group):
            item = {k: int(v) if v.isdecimal() else v for k, v in row.items()}
            require((item["q"], item["stage"]) == (1 + j // 2, 1 + j % 2))
            require(item["history"] == host_order(arm, trial, item["q"])["history"])
            require(0 < item["repaired"] <= item["maximum"] <= item["f"])
            require(0 <= item["control"] <= 32 and 0 <= item["second"] <= 32)
            require(0 <= item["mixed"] <= item["patches"] <= item["links"])
            session.append(item)
        require(len(session) == COUNT * 2)
        scenarios = [arm]
        if arm == "source_clear":
            scenarios += ["source_front", "source_wrong"]
        for scenario in scenarios:
            demand = set()
            for q in range(1, COUNT + 1):
                require(host_order(arm, trial, q) == host_order(scenario, trial, q))
                for stage, need in enumerate(host_task(scenario, trial, q)[1:3], 1):
                    if need:
                        demand.add((q, stage))
            for policy in POLICIES:
                result = simulate(
                    session,
                    policy,
                    demand,
                    check=policy == "legacy" and scenario == arm,
                )
                jobs.append(
                    {
                        "case": case,
                        "trial": trial,
                        "arm": scenario,
                        "policy": policy,
                        **result,
                    }
                )
    require(len(jobs) == 36 * len(POLICIES))
    require(
        len({(r["case"], r["trial"], r["arm"], r["policy"]) for r in jobs}) == len(jobs)
    )
    save(dest / "trials.csv", jobs)
    summary = []
    for policy in POLICIES:
        data = [r for r in jobs if r["policy"] == policy]
        normal = [r for r in data if r["arm"] in ("source_clear", "source_anon")]
        for name, group in [
            ("normal", normal),
            ("front", [r for r in data if r["arm"] == "source_front"]),
            ("back", [r for r in data if r["arm"] == "source_wrong"]),
            ("all", data),
            *(
                (case, [r for r in normal if r["case"] == case])
                for case in ("web_long", "json_long", "json_spaced")
            ),
        ]:
            totals = {
                k: sum(r[k] for r in group)
                for k in (
                    "full",
                    "actual",
                    "net",
                    "gross",
                    "extra",
                    "control",
                    "retries",
                    "shared",
                    "local",
                    "expansion",
                    "losing_stages",
                    "title",
                )
            }
            summary.append(
                {
                    "policy": policy,
                    "scenario": name,
                    "sessions": len(group),
                    "losers": sum(r["net"] < 0 for r in group),
                    "worst": min(r["net"] for r in group),
                    "low": min(r["min_balance"] for r in group),
                    **totals,
                }
            )
    save(dest / "summary.csv", summary)


if __name__ == "__main__":
    from pathlib import Path

    export(Path.cwd())
