"""Offline batch pricing and session replay. No network or model dependencies."""

from .adaptive_table import require

WIDTHS = (2, 4, 6)


def worst(deltas, size):
    """The guide is stable and each changed output has positive marginal cost."""
    require(type(size) is int and 1 <= size <= 6 and size <= len(deltas))
    require(all(x > 0 for x in deltas))
    return sorted(range(len(deltas)), key=deltas.__getitem__, reverse=True)[:size]


def expense(r, size, policy, need):
    """First input, total additional charges, of which controls, extra sends."""
    guide = 0 if policy in ("serial", "local") else r["guide"]
    first = r["compact"] + guide
    if policy == "stress":
        control = r[f"maxask{size}"]
        return first, min(r["f"], r[f"max{size}"] + guide) + control + 1, control, 1
    if not need:
        return first, 0, 0, 0
    if policy == "serial":
        from .inline_table import settle

        first, fee, count = settle(r, "overrun", True)
        return first, fee, r["control"] + r["second"], count
    fixed = min(r["f"], r[f"b{size}"] + guide)
    if policy == "local":
        return fixed, 0, 0, 0
    if policy in SPLIT:
        # Misreported terminal batch. The second packet keeps earlier repairs.
        prefix = r["repaired"] if size == 2 else r[f"b{size - 2}"]
        left = min(r["f"], prefix + guide)
        a = r["more2"] if size == 2 else r[f"ask{size - 2}"]
        if left == r["f"]:
            return first, left + a + 1, a, 1
        b = r["more2"] if size == 2 else r["ask2"]
        return first, left + fixed + a + b + 2, a + b, 2
    control = r[f"ask{size}"]
    fee = fixed + control + 1
    if policy in ("spill", "insured") and fixed < r["f"]:
        extra = r[f"more{size}"]
        return first, fee + r["f"] + extra + 1, control + extra, 2
    return first, fee, control, 1


SPLIT = ("split", "split_guard")
POLICIES = ("serial", "borrow", "batch", "stress", "local", "spill", "insured", *SPLIT)


def replay(rows, size, policy, demand):
    from .inline_table import admit, eligible

    require(size in WIDTHS and policy in POLICIES)
    cap = min(54613, 5 * (rows[0]["f"] + 33))
    credit = full = title = gross = extra = control = shared = 0
    retries = local = expansion = losses = low = 0
    front = False
    guides = 0
    for r in rows:
        f, stage = r["f"], r["stage"]
        full += f + r["output"]
        title += r["title"]
        guide = 0 if policy in ("serial", "local") else r["guide"]
        first_price = r["compact"] + guide
        if policy in ("borrow", "local"):
            loan = 0 if retries or (stage == 2 and front) else cap
            use = admit(dict(r, compact=first_price), "late", credit, loan)
        elif policy == "serial":
            use = admit(r, "reserve", credit, 0)
        else:
            # Same eligibility gates as single restore, followed by the
            # maximum permitted batch price. Charge actual controls later.
            bound = min(f, r[f"max{size}"] + guide) + 32 * size + 1
            if policy == "insured":
                bound += f + 33
            if policy == "split_guard":
                prefix = r["maximum"] if size == 2 else r[f"max{size - 2}"]
                bound += min(f, prefix + guide) + 1
            use = eligible(r) and f > first_price and credit + f - first_price >= bound
        front = stage == 1 and use
        if not use:
            continue
        shared += 1
        need = (r["q"], stage) in demand
        first, fee, c, n = expense(r, size, policy, need)
        if policy == "local" and need:
            local += 1
            expansion += first - r["compact"]
        # A full fallback carries no batch instructions.
        guides += guide
        if n and guide:
            if policy in SPLIT:
                prefix = r["repaired"] if size == 2 else r[f"b{size - 2}"]
                guides += guide * int(prefix + guide < f)
                if n == 2:
                    guides += guide * int(r[f"b{size}"] + guide < f)
            else:
                price = r[f"max{size}"] if policy == "stress" else r[f"b{size}"]
                guides += guide * int(price + guide < f)
        gross += f - first
        extra += fee
        retries += n
        control += c
        credit += f - first - fee
        losses += int(f < first + fee)
        low = min(low, credit)
        if policy in ("batch", "stress", "insured", "local", "split_guard"):
            require(credit >= 0)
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
        "guides": guides,
        "local": local,
        "expansion": expansion,
        "losses": losses,
        "low": low,
        "title": title,
    }


def validate(row):
    from .recovery_cases import host_order

    r = {k: int(v) if v.isdecimal() else v for k, v in row.items()}
    require(r["history"] == host_order(r["arm"], r["trial"], r["q"])["history"])
    require(0 < r["compact"] <= r["f"] and 0 < r["repaired"] <= r["maximum"] <= r["f"])
    if r["history"] != "none":
        require(r["compact"] == r["f"] and not r["links"])
        return r
    require(0 < r["control"] <= 32 and 0 < r["second"] <= 32 and r["guide"] > 0)
    deltas = [int(x) for x in r["deltas"].split("-")]
    require(len(deltas) == r["links"] > max(WIDTHS))
    require(r["maximum"] == min(r["f"], r["compact"] + max(deltas)))
    prefix = []
    for k in WIDTHS:
        require(r["compact"] < r[f"b{k}"] <= r[f"max{k}"])
        require(0 < r[f"ask{k}"] <= 32 * k and 0 < r[f"maxask{k}"] <= 32 * k)
        require(0 < r[f"more{k}"] <= 32)
        for name in ("positions", "largest"):
            positions = [int(x) for x in r[f"{name}{k}"].split("-")]
            require(
                len(set(positions)) == len(positions) == k
                and all(0 <= x < r["links"] for x in positions)
            )
            cost = r["compact"] + sum(deltas[x] for x in positions)
            if name == "largest":
                require(positions == worst(deltas, k) and cost == r[f"max{k}"])
            else:
                require(cost == r[f"b{k}"] and positions[: len(prefix)] == prefix)
                prefix = positions
                require(
                    r["repaired"] == min(r["f"], r["compact"] + deltas[positions[0]])
                )
    return r


def export(dest):
    from itertools import groupby

    from .adaptive_table import read, save
    from .recovery_cases import COUNT, host_order, host_task

    trials = []
    rows = read(dest / "ledger.csv")
    for (arm, case, t), group in groupby(
        rows, lambda r: (r["arm"], r["case"], int(r["trial"]))
    ):
        session = [validate(r) for r in group]
        require(
            [(r["q"], r["stage"]) for r in session]
            == [(q, i) for q in range(1, COUNT + 1) for i in (1, 2)]
        )
        scenarios = (
            (arm, "source_front", "source_wrong") if arm == "source_clear" else (arm,)
        )
        for scenario in scenarios:
            demand = set()
            for q in range(1, COUNT + 1):
                require(host_order(arm, t, q) == host_order(scenario, t, q))
                for i, need in enumerate(host_task(scenario, t, q)[1:3], 1):
                    if need:
                        demand.add((q, i))
            for size in WIDTHS:
                for policy in POLICIES:
                    result = replay(session, size, policy, demand)
                    trials.append(
                        {
                            "case": case,
                            "trial": t,
                            "arm": scenario,
                            "size": size,
                            "policy": policy,
                            **result,
                        }
                    )
    require(len(trials) == 36 * len(WIDTHS) * len(POLICIES))
    require(
        len({(r["case"], r["trial"], r["arm"], r["size"], r["policy"]) for r in trials})
        == len(trials)
    )
    save(dest / "trials.csv", trials)
    summary = []
    for k in WIDTHS:
        for policy in POLICIES:
            data = [r for r in trials if r["size"] == k and r["policy"] == policy]
            normal = [r for r in data if r["arm"] in ("source_clear", "source_anon")]
            groups = {
                "all": data,
                "normal": normal,
                "front": [r for r in data if r["arm"] == "source_front"],
                "back": [r for r in data if r["arm"] == "source_wrong"],
            }
            for case in ("web_long", "json_long", "json_spaced"):
                groups[case] = [r for r in normal if r["case"] == case]
            for label, group in groups.items():
                totals = {
                    key: sum(r[key] for r in group)
                    for key in (
                        "full",
                        "actual",
                        "net",
                        "gross",
                        "extra",
                        "control",
                        "retries",
                        "shared",
                        "guides",
                        "local",
                        "expansion",
                        "losses",
                        "title",
                    )
                }
                summary.append(
                    {
                        "size": k,
                        "policy": policy,
                        "scenario": label,
                        "sessions": len(group),
                        "losers": sum(r["net"] < 0 for r in group),
                        "worst": min(r["net"] for r in group),
                        "low": min(r["low"] for r in group),
                        **totals,
                    }
                )
    save(dest / "summary.csv", summary)


if __name__ == "__main__":
    from pathlib import Path

    export(Path.cwd())
