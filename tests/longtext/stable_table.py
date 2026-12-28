"""Recompute matched cache and token sensitivities from the anonymized ledger."""

from collections import Counter, defaultdict
from pathlib import Path

from .adaptive_table import read, require, save
from .dependency_table import challenges
from .recovery_cases import COUNT


def price(totals, hit):
    """Input-token equivalents at the session study's fixed price ratios."""
    require(0 <= hit <= 100)
    return totals["inputs"] + 6 * totals["outputs"] - totals["prefix"] * hit * 0.009


def mixture(normal, batch, restart, late, wrong):
    """Expected cost when late need is independent of the selected frame."""
    require(0 <= late <= 100 and 0 <= wrong <= 100)
    return normal + late * (batch - normal + wrong * (restart - batch) / 100) / 100


def replay(row, policy, mode):
    inputs, prefix, upload, after = row[policy]
    outputs = row["output"]
    if mode == "miss":
        prefix = after
    steps = down = 0
    if row["eligible"] and mode != "normal":
        if policy in ("fixed", "dynamic"):
            require(mode == "batch")
            extra = ["inplace_batch"]
        else:
            extra = ["batch", "restart"] if mode == "miss" else [mode]
        for key in extra:
            n, shared, reply, body, events = row[key]
            steps += row["width"] if key == "serial" else 1
            inputs += n
            prefix += shared
            outputs += reply
            upload += body
            down += events
    return {
        "inputs": inputs,
        "prefix": prefix,
        "outputs": outputs,
        "upload": upload,
        "down": down,
        "steps": steps,
    }


POLICIES = ("full", "dynamic", "fixed", "switch", "sealed")
EXTRA = ("one", "batch", "serial", "inplace_batch", "restart")


def groups(folder):
    sessions = defaultdict(list)
    for raw in read(folder / "ledger.csv"):
        key = tuple(raw[k] for k in ("series", "case", "arm", "trial"))
        row = {
            k: int(v)
            for k, v in raw.items()
            if k
            in (
                "q",
                "stage",
                "output",
                "title",
                "width",
                "links",
                "eligible",
                "delta_count",
                "early",
            )
        }
        for name in (*POLICIES, *EXTRA):
            parts = tuple(map(int, raw[name].split()))
            if name in POLICIES:
                require(
                    len(parts) == 4
                    and 0 <= max(parts[1], parts[3]) <= parts[0]
                    and min(parts) >= 0
                )
            elif row["eligible"]:
                require(
                    len(parts) == 5 and 0 <= parts[1] <= parts[0] and min(parts) >= 0
                )
            else:
                require(not parts)
            row[name] = parts
        require(row["delta_count"] == row["early"] + row["links"])
        require(row["width"] == min(6, row["links"]))
        if row["links"]:
            require(
                row["switch"][0] == row["sealed"][0]
                and row["dynamic"][0] == row["fixed"][0]
            )
        else:
            require(row["dynamic"][0] == row["full"][0])
        sessions[key].append(row)
    require(len(sessions) == 36)
    for (s, c, a, t), rows in sorted(sessions.items()):
        require(
            [(r["q"], r["stage"]) for r in rows]
            == [(i, j) for i in range(1, COUNT + 1) for j in (1, 2)]
        )
        active = challenges(rows, s, int(t))
        require(
            all(
                bool(r["eligible"])
                == bool(r["links"] and (r["q"], r["stage"]) in active)
                for r in rows
            )
        )
        yield (s, c, a, t), rows


def scenarios():
    for policy in POLICIES:
        yield policy, "normal"
        if policy != "full":
            yield policy, "batch"
        if policy == "sealed":
            for mode in ("one", "serial", "miss"):
                yield policy, mode


def sensitivity(trials):
    """Price sparse late reads from paired observations. Keep both source styles."""
    groups = defaultdict(Counter)
    for r in trials:
        for arm in ("both", r["arm"]):
            key = r["series"], arm, r["policy"], r["mode"]
            groups[key].update({k: r[k] for k in ("inputs", "prefix", "outputs")})
    for (s, arm, p, m), base in groups.items():
        if p != "full":
            continue
        controls = [groups[s, arm, "sealed", k] for k in ("normal", "batch", "miss")]
        tokens = lambda r: r["inputs"] + r["outputs"]
        for hit in (0, 50, 90, 100):
            costs = [price(r, hit) for r in controls]
            for late in (0, 1, 5, 10, 20, 100):
                for wrong in (0, 10):
                    n = mixture(*(tokens(r) for r in controls), late, wrong)
                    amount = mixture(*costs, late, wrong)
                    yield {
                        "series": s,
                        "arm": arm,
                        "hit": hit,
                        "late": late,
                        "wrong": wrong,
                        "token_saving": f"{100 * (1 - n / tokens(base)):.4f}",
                        "full_usd": f"{price(base, hit) * 5e-6:.5f}",
                        "test_usd": f"{amount * 5e-6:.5f}",
                        "saving": f"{100 * (1 - amount / price(base, hit)):.4f}",
                    }


def export(folder):
    totals = defaultdict(Counter)
    trials = []
    for (series, case, arm, t), rows in groups(folder):
        for policy, mode in scenarios():
            session = Counter()
            for row in rows:
                result = replay(row, policy, mode)
                session.update(result)
                session["losses"] += int(
                    result["inputs"] + result["outputs"]
                    > row["full"][0] + row["output"]
                )
            if policy == "full":
                base = session
            session["token_losers"] = int(
                session["inputs"] + session["outputs"]
                > base["inputs"] + base["outputs"]
            )
            session["cash_losers90"] = int(price(session, 90) > price(base, 90))
            # Secondary control: give both paths the same fraction of total input
            # tokens at the cached rate, bounded by each session's available prefix.
            common = min(
                0.9,
                session["prefix"] / session["inputs"],
                base["prefix"] / base["inputs"],
            )
            for name, values in (("control", base), ("test", session)):
                session[name + "_equal"] = round(
                    values["inputs"] * (1 - 0.9 * common) + 6 * values["outputs"], 6
                )
            trials.append(
                dict(
                    series=series,
                    case=case,
                    arm=arm,
                    trial=t,
                    policy=policy,
                    mode=mode,
                    **session,
                )
            )
            totals[series, policy, mode].update(session)
    save(folder / "trials.csv", trials)
    save(folder / "sensitivity.csv", list(sensitivity(trials)))
    summary = []
    prices = []
    for (series, policy, mode), r in totals.items():
        base = totals[series, "full", "normal"]
        key = {"series": series, "policy": policy, "mode": mode}
        percent = lambda a, b: f"{100 * (1 - a / b):.4f}"
        for k in ("control_equal", "test_equal"):
            r[k] = round(r[k], 6)
        summary.append(
            dict(
                **key,
                **r,
                token_saving=percent(
                    r["inputs"] + r["outputs"], base["inputs"] + base["outputs"]
                ),
                upload_saving=percent(r["upload"], base["upload"]),
                equal_saving=percent(r["test_equal"], r["control_equal"]),
            )
        )
        for hit in (0, 50, 90, 100):
            cost = price(r, hit)
            control = price(base, hit)
            prices.append(
                dict(
                    **key,
                    hit=hit,
                    full_usd=f"{control * 5e-6:.5f}",
                    test_usd=f"{cost * 5e-6:.5f}",
                    saving=percent(cost, control),
                )
            )
    save(folder / "summary.csv", summary)
    save(folder / "prices.csv", prices)


if __name__ == "__main__":
    export(Path("."))
