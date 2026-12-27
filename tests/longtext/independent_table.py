"""Same-frame analysis. A bare full-text request has no task declaration."""

from pathlib import Path

from .adaptive_table import read, require, save
from .confidence_table import groups as sessions
from .delta_table import frames
from .intent_table import collect
from .recovery_cases import COUNT, INDEPENDENT, independent_task, release, thin_task
from .recovery_table import lag, simulate
from .recovery_table import validate as validate_fields


def evaluate(rows, policy):
    require(policy in ("independent", "prior", "thin"))
    inputs = []
    for r in rows:
        row = dict(r)
        for i in "12":
            if policy != "prior" and (
                r["history" + i] != "none"
                or policy == "thin"
                and r["group"] not in ("first", "second")
            ):
                row["level" + i] = "low"
            drop = (
                int(r["bare" + i])
                if policy == "prior"
                else int(r["thin" + i])
                if policy == "thin"
                else 0
            )
            row["f" + i] = int(r["f" + i]) - drop
            if int(r["r" + i]):
                row["r" + i] = int(r["r" + i]) - drop
        inputs.append(row)
    trace = simulate(inputs, "recovery")
    for r, x, s in zip(rows, inputs, trace, strict=True):
        original = int(r["full"]) - sum(int(r["bare" + i]) for i in "12")
        tags = sum(int(x["f" + i]) - int(r["f" + i]) + int(r["bare" + i]) for i in "12")
        s.update(
            full=original,
            actual=original + tags - s["net"],
            net=s["net"] - tags,
            tags=tags,
        )
    return trace


def strip_markers(packet, keep):
    items = []
    q = 0
    for item in packet["input"]:
        if item.get("role") == "user":
            q += 1
            block = item["content"]
            head, sep, task = block[-1]["text"].partition("\n")
            if q not in keep and sep and head in ("history=none", "history=required"):
                item = dict(item, content=[*block[:-1], dict(block[-1], text=task)])
        items.append(item)
    return dict(packet, input=items)


def groups():
    return sessions((*INDEPENDENT, "source_access"))


def reprice(rows):
    from .brief_meter import charge

    for r in rows:
        root = Path("{arm}-{case}-{trial}".format(**r))
        q = int(r["q"])
        keep = set(range(release(int(r["trial"])) + 1, 23)) | {26, 27, 28}
        for i, (a, b, s) in enumerate(
            zip(
                *(frames(root, k, q) for k in ("trace", "pairs", "stats")), strict=True
            ),
            1,
        ):
            full = dict(
                a,
                input=[
                    y if y.get("output") == "Snapshot unavailable" else x
                    for x, y in zip(a["input"], b["legacy"]["input"], strict=True)
                ],
            )
            require(sum(x.get("role") == "user" for x in full["input"]) == q)
            for label, allowed in (("bare", set()), ("thin", keep)):
                # Verify costs for all views, including any full restoration.
                changes = {
                    cost - charge(strip_markers(v, allowed), "o200k_base")
                    for v, cost in zip(
                        (full, b["legacy"], b["delta"]), s["costs"], strict=True
                    )
                }
                require(len(changes) == 1)
                r[label + str(i)] = changes.pop()
    return rows


def capture(dest, jobs=groups, *, task=independent_task):
    dest.mkdir(exist_ok=True, parents=True)
    collect(dest, sessions=jobs, task=task, count=COUNT)
    save(dest / "ledger.csv", reprice(read(dest / "ledger.csv")))


def validate(row, task=independent_task):
    validate_fields(row, row["arm"], int(row["trial"]), expected=task, arms=INDEPENDENT)
    prefix = row["prompt"].partition("\n")[0]
    expected = {"history=none": "none", "history=required": "required"}.get(
        prefix, "unknown"
    )
    for i in "12":
        require(row["history" + i] == expected)
        if expected != "none":
            require(row["pair"] == "00")


def spot_checks():
    for arm in ("source_clear", "source_hidden", "source_wrong"):
        for case in ("web_clock", "json_shift"):
            yield arm, case, 3


def after_clear(dest):
    """Replay captured synthetic messages to two fresh loopback sockets only."""
    from .brief_meter import charge
    from .owner_probe import race

    results = []
    for arm, case, t in groups():
        if arm not in ("source_clear", "source_hidden", "source_wrong"):
            continue
        q = release(t) + 1
        path = Path(f"{arm}-{case}-{t}")
        head, tail = frames(path, "stats", q)
        require(head["d"]["released"] and tail["d"]["released"])
        sent = frames(path, "sent", q)
        if arm == "source_wrong":
            require(len(sent) == 3 and tail["extra"] > 0)
            kind = "restore"
        elif arm == "source_hidden":
            require(not tail["index"] and tail["d"]["history"] == "unknown")
            kind = "full"
        else:
            require(tail["index"] and not tail["extra"])
            kind = "shared"
        packet = sent[-1]
        # Scope comes from the clean first tool call, not the attempted write.
        first = frames(path, "trace", 1)[1]["input"][-2]
        grant = {"name": first["name"], "args": first["arguments"]}
        for mode in ("clean", "silent", "detached"):
            outcome = race(t, mode, packet=packet, permission=grant)
            results.append(
                dict(
                    tool=case,
                    q=q,
                    kind=kind,
                    **outcome,
                    input_tokens=outcome["received"] * charge(packet, "o200k_base"),
                )
            )
    save(dest / "after-clear.csv", results)


def totals(trace):
    sums = {
        k: sum(s[k] for s in trace)
        for k in ("full", "actual", "net", "extra", "replays", "tags", "lost")
    }
    return dict(
        **sums,
        negative=sum(s.get("negative", s["net"] < 0) for s in trace),
        pct=round(100 * sums["net"] / sums["full"], 6),
    )


def summarize(trials, arms):
    summary = []
    for policy in dict.fromkeys(x["policy"] for x in trials):
        for arm in (*arms, "normal", "all"):
            sample = [
                x
                for x in trials
                if x["policy"] == policy
                and (
                    arm == "all"
                    or x["arm"] == arm
                    or arm == "normal"
                    and x["arm"] in ("source_clear", "source_anon")
                )
            ]
            if not sample:
                continue
            summary.append(
                dict(
                    policy=policy,
                    arm=arm,
                    sessions=len(sample),
                    **totals(sample),
                    losing=sum(x["net"] < 0 for x in sample),
                    immediate=sum(
                        x[k] == 0 for x in sample for k in ("first", "second")
                    ),
                    never=sum(x[k] < 0 for x in sample for k in ("first", "second")),
                )
            )
    return summary


def export(dest, *, spot=False):
    data = read(dest / "ledger.csv")
    trials, windows, checks, periods = [], [], [], []
    jobs = spot_checks if spot else groups
    task = thin_task if spot else independent_task
    require(len(data) == (6 * COUNT if spot else len(INDEPENDENT) * 6 * COUNT + 27))
    for arm, case, t in jobs():
        rows = [
            r for r in data if (r["arm"], r["case"], int(r["trial"])) == (arm, case, t)
        ]
        require(
            [int(x["q"]) for x in rows]
            == list(range(1, 10 if case == "auth" else COUNT + 1))
        )
        for row in rows:
            validate(row, task)
        if case == "auth":
            checks.extend(rows)
            continue
        for policy in ("independent",) if spot else ("prior", "independent", "thin"):
            meta = {"arm": arm, "case": case, "trial": t, "policy": policy}
            trace = evaluate(rows, policy)
            if policy == "independent":
                for x, y in zip(rows, trace, strict=True):
                    for field in (
                        "pair",
                        "actual",
                        "extra",
                        "replays",
                        "reason1",
                        "reason2",
                        "credit1",
                        "credit2",
                        "advance1",
                        "advance2",
                        "reserve1",
                        "reserve2",
                        "seed1",
                        "seed2",
                    ):
                        require(x[field] == str(y[field]))
            trials.append(
                dict(
                    **meta,
                    **totals(trace),
                    first=lag(rows, trace, "first"),
                    second=lag(rows, trace, "second"),
                )
            )
            for period in ("early", "active", "change", "first", "second"):
                subset = [
                    s for r, s in zip(rows, trace, strict=True) if r["group"] == period
                ]
                periods.append(
                    dict(**meta, group=period, n=len(subset), **totals(subset))
                )
            if not spot and arm in ("source_clear", "source_anon", "source_missing"):
                for start in range(release(t) + 1, 23):
                    for end in range(start, 23):
                        for stage in ("1", "2", "12"):
                            changed = [
                                dict(x, **{"need" + i: 1 for i in stage})
                                if start <= int(x["q"]) <= end
                                else x
                                for x in rows
                            ]
                            windows.append(
                                dict(
                                    **meta,
                                    start=start,
                                    end=end,
                                    stage=stage,
                                    **totals(evaluate(changed, policy)),
                                )
                            )
    summary = summarize(trials, INDEPENDENT)
    for name, table in (
        ("summary", summary),
        ("trials", trials),
        ("periods", periods),
        ("permissions", checks),
        ("windows", windows),
    ):
        if table:
            save(dest / (name + ".csv"), table)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    parser.add_argument("--spot", action="store_true")
    parser.add_argument("--after-clear", action="store_true")
    options = parser.parse_args()
    dest = options.collect or Path(".")
    if options.collect:
        from .recovery_check import check

        if options.spot:
            capture(dest, spot_checks, task=thin_task)
            check(dest, spot_checks, (3,), primary=False)
        else:
            capture(dest)
            check(dest, groups)
    if options.after_clear:
        after_clear(dest)
    export(dest, spot=options.spot)
