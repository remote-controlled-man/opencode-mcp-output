"""Offline cost sensitivity from local packet counts, using only the standard library."""

from .adaptive_table import read, require, save
from .prefill_guard import RATES, eligible, prefer_compact


def total(rows, policy, forecast, actual, stress=0):
    """Credit only an adjacent matching archive. A forced restart gets no discount."""
    previous = None
    restart = 0
    calls = inputs = outputs = blocks = octets = 0
    misses = compact = switches = ipc = us = unresolved = 0
    for r in rows:
        if r["q"] == 1:
            previous = None
        if policy == "guard":
            arm = "new" if r[f"choose{forecast}"] else "full"
        elif policy == "retain":
            arm = "full" if r["unresolved"] else "new"
        else:
            arm = policy
        switches += int(previous is not None and previous != arm)
        k = arm + "_"
        calls += 1
        inputs += r[k + "in"]
        outputs += r["answer"]
        octets += r[k + "bytes"] + r["answer_bytes"]
        if previous == arm:
            blocks += (1 - restart) * r[k + "block"]
        restart = 0
        previous = arm
        if policy == "full":
            us += r["full_us"]
            continue
        planner = "old" if policy == "old" else "new"
        us += r["setup_us"] + r[planner + "_us"] + r["decision_us"]
        ipc += r["ipc_bytes"]
        unresolved += int(planner == "new" and r["unresolved"])
        if arm == "full":
            continue
        compact += 1
        missed = bool(r[k + "missed"])
        misses += int(missed)
        # All evidence gaps trigger a repair. Stress also makes some complete
        # queries request another file, then fail and restart.
        correction = 1 if missed else stress
        if not r[k + "repair"]:
            require(not missed)
            continue
        # A full restart also breaks the next compact prefix.
        restart = stress
        calls += correction + stress
        inputs += correction * r[k + "repair"] + stress * r[k + "reset"]
        outputs += correction * r[k + "call"] + stress * r["answer"]
        blocks += correction * r[k + "repair_block"]
        octets += correction * r[k + "repair_bytes"] + stress * (
            r[k + "reset_bytes"] + r["answer_bytes"]
        )
        us += correction * r[k + "repair_us"]
    cached = blocks * actual / 100
    return {
        "compact": compact,
        "unresolved": unresolved,
        "switches": switches,
        "misses": misses,
        "calls": round(calls, 2),
        "inputs": round(inputs, 2),
        "cached": round(cached, 2),
        "outputs": round(outputs, 2),
        "tokens": round(inputs + outputs, 2),
        "usd": round((5 * inputs - 4.5 * cached + 30 * outputs) / 1e6, 7),
        "payload": round(octets),
        "ipc": ipc,
        "local_ms": round(us / 1000, 3),
    }


def audit(rows):
    state = {}
    prefixes = {}
    for i, r in enumerate(rows, 1):
        require(r["q"] == i)
        for arm in ("full", "old", "new"):
            k = arm + "_"
            if arm == "new" and r["unresolved"]:
                require(not r[k + "in"] and not r[k + "missed"])
                continue
            prefix = r[k + "prefix"]
            require(0 < prefix < r[k + "in"] and r[k + "block"] == eligible(prefix))
            require(prefixes.setdefault(arm, prefix) == prefix)
            if arm == "full":
                continue
            early = set(r[k + "early"].split())
            missing = set(r["need"].split()) - {"1"} - early
            require(missing == set(r[k + "missed"].split()))
            require(early | missing <= set("2345"))
            if missing:
                require(r[k + "repair"] > r[k + "in"] and r[k + "call"] > 0)
            require(0 <= r[k + "repair_block"] <= r[k + "in"])
        for rate in RATES:
            choose = not r["unresolved"] and prefer_compact(
                r["full_in"],
                r["new_in"],
                r["full_block"],
                r["new_block"],
                rate / 100,
                state.get(rate),
            )
            require(r[f"choose{rate}"] == choose)
            state[rate] = "compact" if choose else "full"


def load():
    from collections import Counter
    from itertools import groupby

    text = {
        "kind",
        "bank",
        "label",
        "need",
        "old_early",
        "old_missed",
        "new_early",
        "new_missed",
    }
    rows = [
        {k: v if k in text else int(v) for k, v in r.items()}
        for r in read("ledger.csv")
    ]
    kinds = ("short", "long", "extended")
    sessions = []
    for name, group in groupby(rows, lambda r: (r["kind"], r["trial"])):
        batch = list(group)
        require(len(batch) == len({r["label"] for r in batch}) == 30)
        require(Counter(r["bank"] for r in batch) == {"prior": 10, "new": 20})
        audit(batch)
        sessions.append(name)
    require(sessions == [(k, i) for k in kinds for i in (1, 2, 3)])
    require(
        [(x["kind"], int(x["trial"]), int(x["edition"])) for x in read("fetch.csv")]
        == [(k, i, j) for k, i in sessions for j in range(401, 407)]
    )
    return rows


def summarize(rows):
    for kind in ("short", "long", "extended", "pooled"):
        group = [
            r
            for r in rows
            if r["kind"] == kind or kind == "pooled" and r["kind"] != "short"
        ]
        for forecast in RATES:
            for actual in dict.fromkeys((forecast, 50, 90, 100)):
                full = total(group, "full", forecast, actual)
                for policy in ("full", "old", "retain", "guard"):
                    if actual != forecast and policy != "guard":
                        continue
                    metrics = total(group, policy, forecast, actual)
                    worst = total(group, policy, forecast, actual, 0.1)

                    def saving(value, baseline=full["usd"]):
                        return round(100 * (1 - value / baseline), 3)

                    yield dict(
                        kind=kind,
                        forecast=forecast,
                        actual=actual,
                        policy=policy,
                        questions=len(group),
                        **metrics,
                        tokens_saved=saving(metrics["tokens"], full["tokens"]),
                        usd_saved=saving(metrics["usd"]),
                        stress_tokens=worst["tokens"],
                        stress_usd=worst["usd"],
                        stress_saved=saving(worst["usd"]),
                    )


if __name__ == "__main__":
    save("summary.csv", list(summarize(load())))
