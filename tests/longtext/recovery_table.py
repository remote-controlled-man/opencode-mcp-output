"""Price one trace without revealing restoration demand until after the decision."""

import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .confidence_table import audit_row
from .intent_table import collect, measure
from .recovery_cases import COUNT, LONG, release, task
from .split_table import simulate as split
from .terms_table import simulate as original

POLICIES = ("recovery", "fixed", "terms", "strict", "oracle")


def simulate(rows, policy):
    require(policy in POLICIES)
    if policy not in ("fixed", "recovery"):
        return original(rows, policy)
    inputs = []
    for r in rows:
        row = dict(r)
        for k in ("1", "2"):
            if (
                not int(r["argsOK" + k])
                or int(r["held" + k])
                or int(r["blocked" + k])
                or not (int(r["simple" + k]) or int(r["format" + k]))
                or r["source" + k] == "mismatch"
                or (k == "1" and r["source1"] != "named")
            ):
                row["level" + k] = "low"
        inputs.append(row)
    return split(inputs, "split", dynamic=policy == "recovery")


def groups():
    for arm in (*LONG, "source_access"):
        for case in (
            ("auth",) if arm == "source_access" else ("web_clock", "json_shift")
        ):
            for trial in (1, 2, 3):
                yield arm, case, trial


def lag(rows, steps, period):
    skipped = 0
    for r, s in zip(rows, steps, strict=True):
        if r["group"] == period:
            if s["pair"] != "00" and not s.get("replays"):
                return skipped
            skipped += 1
    return -1


def validate(r, arm, t, *, expected=task, arms=LONG):
    q = int(r["q"])
    audit_row(r, arm, t, expected)
    # State immediately before this request, independently of its demand label.
    rev = (
        sum(q > k for k in (4, 7, 10, release(t), 23, 25))
        if arm in arms and arm != "source_words"
        else 0
    )
    fields = ("", "site", "site,units", "units", "", "site", "")[rev]
    for stage in "12":
        require(int(r["revision" + stage]) == rev and r["fields" + stage] == fields)
        require(bool(int(r["blocked" + stage])) == bool(fields))
        require(bool(int(r["released" + stage])) == (rev in (4, 6)))
        if fields:
            require(r["pair"] == "00")
    require(r["pair"][0] == "0" or r["source1"] == "named")


def export(dest):
    data = read(dest / "ledger.csv")
    trials, checks, windows, periods = [], [], [], []
    require(len(data) == len(LONG) * 6 * COUNT + 27)
    for arm, case, t in groups():
        rows = [
            r for r in data if (r["arm"], r["case"], int(r["trial"])) == (arm, case, t)
        ]
        require(
            [int(x["q"]) for x in rows]
            == list(range(1, 10 if case == "auth" else COUNT + 1))
        )
        for r in rows:
            validate(r, arm, t)
        if case == "auth":
            checks.extend(rows)
            continue
        for policy in POLICIES:
            trace = simulate(rows, policy)
            meta = {"arm": arm, "case": case, "trial": t, "policy": policy}
            if policy == "recovery":
                for x, y in zip(rows, trace, strict=True):
                    require(int(x["full"]) - int(x["actual"]) == y["net"])
                    for k in (
                        "pair",
                        "reason1",
                        "reason2",
                        "credit1",
                        "credit2",
                        "reserve1",
                        "reserve2",
                        "seed1",
                        "seed2",
                        "advance1",
                        "advance2",
                        "extra",
                        "replays",
                    ):
                        require(x[k] == str(y[k]))
            trials.append(
                dict(
                    **meta,
                    **measure(rows, policy, trace=trace),
                    first=lag(rows, trace, "first"),
                    second=lag(rows, trace, "second"),
                )
            )
            for group in ("early", "active", "change", "first", "second"):
                sample = [
                    (x, y)
                    for x, y in zip(rows, trace, strict=True)
                    if x["group"] == group
                ]
                full = sum(int(x["full"]) for x, _ in sample)
                net = sum(y["net"] for _, y in sample)
                periods.append(
                    dict(
                        **meta,
                        group=group,
                        n=len(sample),
                        full=full,
                        actual=full - net,
                        net=net,
                        shared=sum(y["pair"] != "00" for _, y in sample),
                        replays=sum(y["replays"] for _, y in sample),
                        extra=sum(y["extra"] for _, y in sample),
                    )
                )
            if arm in ("source_clear", "source_anon") and policy in (
                "fixed",
                "recovery",
            ):
                for start in range(release(t) + 1, 23):
                    for end in range(start, 23):
                        perturbed = [
                            dict(
                                x,
                                need2=int(x["need2"])
                                or int(start <= int(x["q"]) <= end),
                            )
                            for x in rows
                        ]
                        alt = simulate(perturbed, policy)
                        windows.append(
                            dict(
                                **meta,
                                start=start,
                                end=end,
                                **measure(perturbed, policy, trace=alt),
                            )
                        )
    summary = []
    for policy in POLICIES:
        for arm in ("all", "clear", "anon", "hidden", "words", "normal"):
            group = [
                x
                for x in trials
                if x["policy"] == policy
                and (
                    arm == "all"
                    or arm == "normal"
                    and x["arm"] in ("source_clear", "source_anon")
                    or x["arm"] == "source_" + arm
                )
            ]
            totals = {
                k: sum(v[k] for v in group)
                for k in (
                    "full",
                    "actual",
                    "net",
                    "extra",
                    "replays",
                    "lost",
                    "negative",
                )
            }
            summary.append(
                dict(
                    policy=policy,
                    arm=arm,
                    sessions=len(group),
                    **totals,
                    pct=round(100 * totals["net"] / totals["full"], 6),
                    losing=sum(v["net"] < 0 for v in group),
                    immediate=sum(
                        v[k] == 0 for v in group for k in ("first", "second")
                    ),
                    never=sum(v[k] < 0 for v in group for k in ("first", "second")),
                )
            )
    for name, table in (
        ("summary", summary),
        ("trials", trials),
        ("periods", periods),
        ("permissions", checks),
        ("windows", windows),
    ):
        save(dest / (name + ".csv"), table)


if __name__ == "__main__":
    dest = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        dest = Path(sys.argv[2])
        dest.mkdir(exist_ok=True, parents=True)
        collect(dest, sessions=groups, task=task, count=COUNT)
    export(dest)
