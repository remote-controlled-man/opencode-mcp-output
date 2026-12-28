"""Offline accounting for the independent named-source replay."""

from collections import Counter, defaultdict
from pathlib import Path

from .adaptive_table import read, require, save
from .prefill_capture import TOPICS
from .prefill_cases import schedule
from .prefill_holdout import final_set, held_out
from .stable_table import price


def total(r, wrong):
    require(0 <= wrong <= 100)
    p = wrong / 100
    return {
        "inputs": r["front"] + r["back"] + r["extra_in"] + p * r["reset_in"],
        "prefix": r["front_match"]
        + r["extra_match"]
        + r["back_match"]
        + p * (r["reset_match"] + r["back_match_reset"] - r["back_match"]),
        "outputs": r["output"] + r["extra_out"] + p * r["reset_out"],
        "upload": r["upload"] + r["extra_up"] + p * r["reset_up"],
        "down": r["down"] + r["extra_down"] + p * r["reset_down"],
    }


def opportunities(r):
    remaining = r["changes"] - r["brought"]
    first = int(remaining > 0)
    return first, first + int(remaining > r["missing"])


def metrics(full, test):
    def saved(a, b):
        return f"{100 * (1 - a / b):.5f}"

    def tokens(t):
        return t["inputs"] + t["outputs"]

    def traffic(t):
        return t["upload"] + t["down"]

    return {
        "token_saved": saved(tokens(test), tokens(full)),
        "wire_saved": saved(traffic(test), traffic(full)),
        **{f"cost{h}": saved(price(test, h), price(full, h)) for h in (0, 50, 90, 100)},
    }


def summarize(rows, wrong):
    full = Counter()
    test = Counter()
    counts = Counter()
    for r in rows:
        full.update(
            inputs=r["full_in"],
            prefix=r["full_match"],
            outputs=r["output"],
            upload=r["full_up"],
            down=r["down"],
        )
        test.update(total(r, wrong))
        eligible, stages = opportunities(r)
        require(eligible == r["eligible"] and r["miss"] <= eligible)
        counts.update(
            {
                k: r[k]
                for k in (
                    "eligible",
                    "miss",
                    "fallback",
                    "brought",
                    "waste",
                    "needed",
                    "missing",
                )
            }
        )
        counts["stages"] += stages
    rounded = {k: round(v, 2) for k, v in test.items()}
    return {
        "wrong": wrong,
        **counts,
        **{"full_" + k: v for k, v in full.items()},
        **rounded,
        **metrics(full, test),
    }


def validate_row(r, expected):
    require(r["template"] == expected and r["edition"] == r["q"] + 400)
    require(
        r["miss"]
        == int(r["missing"] > 0)
        == int(r["extra_in"] > 0)
        == int(r["reset_in"] > 0)
    )
    require(r["needed"] + r["waste"] == r["brought"] + r["missing"] <= r["changes"])
    require(0 <= r["waste"] <= r["brought"] and 0 <= r["missing"] <= 6)
    require(r["eligible"] == int(r["changes"] > r["brought"]))
    for prefix, limit in (
        ("front_match", "front"),
        ("back_match", "back"),
        ("back_match_reset", "back"),
        ("extra_match", "extra_in"),
        ("reset_match", "reset_in"),
        ("full_match", "full_in"),
    ):
        require(0 <= r[prefix] <= r[limit])
    if r["miss"]:
        require(r["extra_match"] == r["front"] - 2)


BANKS = {
    "A": (schedule, ("target", "guard", "ideal")),
    "B": (held_out, ("target", "guard", "lookup", "backup", "ideal")),
    "C": (final_set, ("lookup", "backup", "selective", "ideal")),
}


def sessions(folder):
    groups = defaultdict(list)
    for row in read(folder / "ledger.csv"):
        key = tuple(row.pop(k) for k in ("bank", "policy", "case", "trial"))
        groups[key].append({k: int(v) for k, v in row.items()})
    for bank, (source, names) in BANKS.items():
        for case in TOPICS:
            for t in range(1, 4):
                questions = source(3 * list(TOPICS).index(case) + t - 1)
                paired = None
                for name in names:
                    key = bank, name, case, str(t)
                    rows = groups.pop(key)
                    require([r["q"] for r in rows] == list(range(1, 29)))
                    checks = []
                    for r, question in zip(rows, questions, strict=True):
                        validate_row(r, question.template)
                        require(r["needed"] <= len(question.need))
                        if name == "ideal":
                            require(not (r["missing"] or r["waste"]))
                        checks.append(
                            tuple(
                                r[k]
                                for k in (
                                    "full_in",
                                    "full_match",
                                    "full_up",
                                    "output",
                                    "needed",
                                    "changes",
                                )
                            )
                        )
                    require(paired is None or paired == checks)
                    paired = checks
                    yield key, rows
    require(not groups)


def export(folder):
    totals = defaultdict(list)
    details = []
    for (bank, name, case, t), rows in sessions(folder):
        details.append(
            {
                "bank": bank,
                "policy": name,
                "case": case,
                "trial": t,
                **summarize(rows, 10),
            }
        )
        totals[bank, name].extend(rows)
    save(folder / "sessions.csv", details)
    save(
        folder / "summary.csv",
        [
            {"bank": bank, "policy": name, **summarize(rows, wrong)}
            for (bank, name), rows in totals.items()
            for wrong in (0, 10, 100)
        ],
    )


if __name__ == "__main__":
    export(Path("."))
