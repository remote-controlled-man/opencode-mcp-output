"""Replay measured follow-up shares and separate cache shifts on frozen Fetch costs."""

from contextlib import chdir

from .adaptive_table import require, save
from .prefill_calibration import ROOT, TEST, dialogues, score, trained
from .prefill_guard import eligible, prefer_compact
from .prefill_guard_table import load, total


def route(rows, shares, prior, policy, *, rounded=False):
    """Only adjacent full sends reveal the discount for a full archive."""
    require(policy in ("fixed", "online", "adaptive"))
    estimate = prior
    previous = None
    planned = []
    for r, share in zip(rows, [0, *shares], strict=True):
        require(0 <= share <= 1)
        full = r["full_prefix"]
        compact = r["new_prefix"] if r["new_prefix"] >= 2048 else 0
        limit = estimate.limit(full)
        if rounded:
            full, compact = eligible(full), eligible(compact)
        if policy != "adaptive" and limit is not None:
            limit = estimate.mean
        use = bool(
            not r["unresolved"]
            and limit is not None
            and prefer_compact(
                r["full_in"], r["new_in"], full, compact, limit, previous
            )
        )
        # Reuse the existing adjacent-prefix accountant. Its rate is 100%
        # because these block sizes are already discounted by observed share.
        planned.append(
            dict(
                r,
                choose0=int(use),
                full_block=full * share,
                new_block=compact * share,
                new_repair_block=0,
            )
        )
        if not use and previous == "full" and policy != "fixed" and limit is not None:
            estimate = estimate.observe(share)
        previous = "compact" if use else "full"
    return planned


def schedules(trial):
    shares = [
        min(1, c / n)
        for name in TEST
        for i, pairs, _ in dialogues(name)
        if i == trial
        for n, c in pairs
    ]
    history = [shares[i : i + 29] for i in range(0, len(shares), 29)]
    yield "transfer", history
    yield "rounded", history
    yield "cold", [[0] * 29]
    yield "quarter", [[0.25] * 29]
    yield "rise", [[0] * 16 + [1] * 13]
    yield "fall", [[1] * 16 + [0] * 13]


def best_cost(rows):
    """Hindsight only. Cheapest feasible path if future shares were known."""
    costs = {None: 0}
    for r in rows:
        if r["q"] == 1:
            costs = {None: min(costs.values())}
        arms = ("full",) if r["unresolved"] else ("full", "new")
        costs = {
            arm: 5 * r[arm + "_in"]
            + 30 * r["answer"]
            + min(
                spent - (4.5 * r[arm + "_block"] if last == arm else 0)
                for last, spent in costs.items()
            )
            for arm in arms
        }
    return round(min(costs.values()) / 1e6, 7)


def report():
    with chdir(ROOT / "docs/guarded-prefill"):
        ledger = load()
    prior = trained()
    for trial in (1, 2, 3):
        for scenario, windows in schedules(trial):
            for kind in ("short", "long", "extended"):
                inputs = [
                    r for r in ledger if r["trial"] == trial and r["kind"] == kind
                ]
                for policy in ("retain", "fixed", "online", "adaptive"):
                    rows = []
                    losses = 0
                    for shares in windows:
                        plan = route(
                            inputs[: len(shares) + 1],
                            shares,
                            prior,
                            "fixed" if policy == "retain" else policy,
                            rounded=scenario == "rounded",
                        )
                        arm = "retain" if policy == "retain" else "guard"
                        losses += (
                            total(plan, arm, 0, 100)["usd"]
                            > total(plan, "full", 0, 100)["usd"]
                        )
                        rows.extend(plan)
                    full = total(rows, "full", 0, 100)
                    base = total(rows, arm, 0, 100)
                    stress = total(rows, arm, 0, 100, 0.1)
                    best = best_cost(rows)
                    require(not base["misses"] and best <= base["usd"] + 1e-7)
                    yield {
                        "mode": scenario,
                        "trial": trial,
                        "kind": kind,
                        "policy": policy,
                        "windows": len(windows),
                        "losses": losses,
                        "requests": len(rows),
                        "compact": base["compact"],
                        "switches": base["switches"],
                        "full_tokens": full["tokens"],
                        "tokens": base["tokens"],
                        "stress_tokens": stress["tokens"],
                        "full_usd": full["usd"],
                        "usd": base["usd"],
                        "best_usd": best,
                        "stress_usd": stress["usd"],
                        "saving": round(100 * (1 - base["usd"] / full["usd"]), 3),
                        "stress_saving": round(
                            100 * (1 - stress["usd"] / full["usd"]), 3
                        ),
                    }


if __name__ == "__main__":
    save("forecast.csv", list(score(trained())))
    save("replay.csv", list(report()))
