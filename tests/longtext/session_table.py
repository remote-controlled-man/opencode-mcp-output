"""Offline re-pricing from anonymous measurements. No endpoint or tokenizer."""

from collections import Counter, defaultdict
from pathlib import Path

from .adaptive_table import read, require, save
from .dependency_table import challenges
from .recovery_cases import COUNT


def net(r, hit, warm):
    """Standard input-token equivalents. Output costs 6x, cached input 0.1x."""
    require(0 <= hit <= 100)
    saving = r["full"] - r["initial"] - r["inputs"] - 6 * r["extra"]
    eligible = r["prefix"]
    if warm:
        eligible += r["initial_match"] - r["baseline_match"]
    return saving + eligible * (9 * hit) / 1000


def replay(row, depth, lost):
    active = row["reads"][:depth]
    r = {
        k: row[k]
        for k in (
            "full",
            "initial",
            "baseline_match",
            "initial_match",
            "base_bytes",
            "output",
            "title",
        )
    }
    prior = r["initial"]
    r.update(
        inputs=0,
        extra=0,
        prefix=0,
        upload=row["first_bytes"],
        resend=row["first_bytes"],
        down=0,
        steps=len(active),
        resets=0,
        shared=int(bool(row["reads"])),
    )
    for n, (now, out, send, full, reply) in enumerate(active, 1):
        r["inputs"] += now
        r["extra"] += out
        r["upload"] += send
        r["down"] += reply
        r["resend"] += full
        if lost and n == 2:
            # One failed delta, the observed error body, then one cold full replay.
            r["upload"] += full
            r["down"] += 148
            r["steps"] += 1
            r["resets"] += 1
        else:
            r["prefix"] += prior
        prior = now
    r["tokens"] = r["full"] - r["initial"] - r["inputs"] - r["extra"]
    r["losses"] = int(r["tokens"] < 0)
    return r


def export(folder):
    groups = defaultdict(list)
    for data in read(folder / "ledger.csv"):
        key = tuple(data[k] for k in ("series", "case", "arm", "trial"))
        reads = [tuple(map(int, v.split(","))) for v in data["reads"].split()]
        row = {
            k: int(data[k])
            for k in (
                "q",
                "stage",
                "full",
                "output",
                "title",
                "initial",
                "baseline_match",
                "initial_match",
                "base_bytes",
                "first_bytes",
                "links",
                "reserve",
            )
        }
        require(0 <= row["initial_match"] <= row["initial"] <= row["full"])
        require(0 <= row["baseline_match"] <= row["full"])
        if reads:
            require(
                len(reads) == min(row["links"], 6)
                and row["initial"] + row["reserve"] <= row["full"]
            )
            require(
                all(
                    len(item) == 5 and min(item) > 0 and item[2] < item[3]
                    for item in reads
                )
            )
            require(reads[-1][0] + sum(x[1] for x in reads) <= row["full"])
        else:
            require(
                row["initial"] == row["full"]
                and row["first_bytes"] == row["base_bytes"]
            )
        groups[key].append(dict(row, reads=reads))
    require(len(groups) == 36)
    summary = defaultdict(Counter)
    trials = []
    for (series, case, arm, trial), rows in sorted(groups.items()):
        require(
            [(r["q"], r["stage"]) for r in rows]
            == [(i, j) for i in range(1, COUNT + 1) for j in (1, 2)]
        )
        need = challenges(rows, series, int(trial))
        for depth in range(7):
            for lost in [False, True] if depth == 6 else [False]:
                result = Counter()
                for row in rows:
                    d = depth if (row["q"], row["stage"]) in need else 0
                    result.update(replay(row, d, lost))
                result["losers"] = int(result["tokens"] < 0)
                summary[series, depth, int(lost)].update(result)
                trials.append(
                    dict(
                        series=series,
                        case=case,
                        arm=arm,
                        trial=trial,
                        depth=depth,
                        lost=int(lost),
                        **result,
                    )
                )
    save(folder / "trials.csv", trials)
    totals = []
    prices = []
    for (series, depth, lost), r in summary.items():
        key = {"series": series, "depth": depth, "lost": lost}
        totals.append(dict(**key, **r))
        for warm in (False, True):
            for hit in (0, 50, 90, 100):
                base = (
                    r["full"]
                    + 6 * r["output"]
                    - warm * hit * 0.009 * r["baseline_match"]
                )
                saved = net(r, hit, warm)
                prices.append(
                    dict(
                        **key,
                        warm=int(warm),
                        hit=hit,
                        base_usd=f"{base * 5e-6:.5f}",
                        scenario_usd=f"{(base - saved) * 5e-6:.5f}",
                        saved_pct=f"{100 * saved / base:.3f}",
                    )
                )
    save(folder / "summary.csv", totals)
    save(folder / "prices.csv", prices)


if __name__ == "__main__":
    export(Path("."))
