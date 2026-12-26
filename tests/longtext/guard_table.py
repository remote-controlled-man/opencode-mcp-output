"""Rebuild all guard study summaries without the tokenizer or host."""

from pathlib import Path

from .adaptive_table import read, require, save, summary
from .retry_table import check_decisions


def assemble():
    rows = [
        dict(source="replay", **r)
        for m in ("zh", "pdf", "mixed", "every1")
        for r in read(f"cost-{m}.csv")
    ]
    for tag in ("stable", "repeat", "rotating", "unique", "zh", "mixed", "six"):
        rows.extend(dict(source=tag, **r) for r in read(f"live-{tag}/cost.csv"))
    save("ledger.csv", rows)
    for file, stem, start in (
        ("checks", "attempt", 4),
        ("joint", "joint", 1),
        ("faults", "faults", 1),
    ):
        save(
            f"{file}.csv",
            [r for i in range(start, start + 3) for r in read(f"{stem}{i}/{file}.csv")],
        )


def repairs(rows):
    for enc in ("o200k_base", "cl100k_base"):
        a = [
            r
            for r in rows
            if r["encoder"] == enc
            and r["source"] == "replay"
            and r["policy"] == "inline_retry"
            and r["pattern"] == "script"
        ]
        require(len(a) == 240)
        for every in (0, 100, 50, 20, 10):
            # Treat every kth shared question as needing one additional full equivalent.
            # Pool all k possible starting offsets instead of choosing a convenient one.
            full = sum(int(r["full"]) for r in a)
            cost = sum(int(r["total"]) for r in a)
            marked = [r for r in a if int(r["markers"])]
            offsets = [
                sum(int(r["full"]) for r in marked[i::every]) for i in range(every)
            ] or [0]
            yield {
                "encoder": enc,
                "every": every,
                "marked": len(marked),
                "full": full,
                "cost": cost,
                "mean_extra": round(sum(offsets) / len(offsets), 2),
                "mean_pct": round(
                    100 * (1 - (cost + sum(offsets) / len(offsets)) / full), 5
                ),
                "worst_pct": round(100 * (1 - (cost + max(offsets)) / full), 5),
            }


def verify():
    rows = read("ledger.csv")
    require(len(rows) == 57540)
    check_decisions(rows)
    result = list(summary(rows, retry=True, guard=True))
    require(sum(r["source"] == "replay" for r in result) == 952)
    for row in rows:
        require(
            not int(row["markers"])
            or (not int(row["active"]) and not int(row["blocked"]))
        )
    checked = read("checks.csv")
    joint = read("joint.csv")
    faults = read("faults.csv")
    require(len(checked) == 78 and len(joint) == 36 and len(faults) == 72)
    for group in (joint, checked):
        require(
            all(
                int(r["requests"]) == 2 + int(r["exact"]) + int(r["refused"])
                for r in group
            )
        )
    for group, n, m in ((joint, 9, 6), (checked, 36, 30)):
        require(
            sum(int(r["exact"]) for r in group) == n
            and sum(int(r["refused"]) for r in group) == m
        )
    for fault in ("withdraw", "unsupported", "rollback", "purge", "write", "read"):
        for i in range(1, 4):
            a = [
                r
                for r in faults
                if r["fault"] == fault and r["trial"] == "faults" + str(i)
            ]
            require([int(r["q"]) for r in a] == [1, 2, 3, 4])
            require(
                a[-1]["result"]
                == ("restored" if fault in ("read", "unsupported") else "unavailable")
            )
            if fault in ("purge", "rollback"):
                require(
                    a[2]["symptom"] == "cleanup-failed" and a[3]["symptom"] == "cleared"
                )
            if fault == "withdraw":
                require(
                    all(
                        r["result"] == "unavailable" and r["symptom"] == "withdrawn"
                        for r in a[2:]
                    )
                )
            if fault == "unsupported":
                require(a[2]["symptom"] == "no-host")
    save("summary.csv", result)
    save("sensitivity.csv", list(repairs(rows)))


if __name__ == "__main__":
    if Path("cost-zh.csv").is_file():
        assemble()
    verify()
