"""Build the retry study. Recalculate totals without model or tokenizer access."""

from pathlib import Path

from .adaptive import Gate
from .adaptive_table import read, require, save, summary


def assemble():
    rows = [
        dict(source="replay", **r)
        for m in ("zh", "pdf", "mixed", "every1")
        for r in read(f"cost-{m}.csv")
    ]
    for tag in ("old", "resume", "stress", "guarded", "oldstress", "protected"):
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


def check_decisions(rows):
    # Unit already includes source growth. Replay decisions with that same budget.
    gates = {}
    for r in rows:
        k = tuple(
            r[field] for field in ("source", "mode", "encoder", "pattern", "policy")
        )
        if k not in gates:
            gates[k] = Gate(r["policy"])
        gate = gates[k]
        q = int(r["q"])
        unit = int(r["unit"])
        benefit = int(r["benefit"])
        require(benefit % 2 == 0 and unit > 256)
        b = unit - 256
        active = gate.choose(b + benefit // 2, b) and q > 1 and r["blocked"] == "0"
        require(
            active == int(r["active"]) and (active and gate.probe) == int(r["probe"])
        )
        require(round(gate.risk, 5) == float(r["risk"]))
        if "reserve" in r:
            require(gate.reserve == int(r["reserve"]))
        extra = sum(int(r[k]) for k in ("correct", "wrong", "invalid"))
        gate.observe(
            0, active, len(r["reads"].split()), extra, int(r["full"]) - int(r["total"])
        )


def verify():
    main = read("ledger.csv")
    require(len(main) == 43740)
    check_decisions(main)
    results = list(summary(main, retry=True))
    require(sum(r["source"] == "replay" for r in results) == 720)
    checked = read("checks.csv")
    require(len(checked) == 78)
    for label in ("o200k_base", "cl100k_base"):
        a = [r for r in checked if r["encoder"] == label and r["save"] == "1"]
        require(
            len(a) == 30
            and sum(int(r["exact"]) for r in a) == 15
            and sum(int(r["refused"]) for r in a) == 15
        )
    joint = read("joint.csv")
    require(
        len(joint) == 36
        and sum(int(r["exact"]) for r in joint) == 9
        and sum(int(r["refused"]) for r in joint) == 6
    )
    require(
        all(
            int(x["requests"]) == 2 + int(x["exact"]) + int(x["refused"])
            for x in checked + joint
        )
    )
    faults = read("faults.csv")
    require(len(faults) == 36)
    for name in ("read-failed", "save-failed", "cleanup-failed"):
        require(sum(r["symptom"] == name for r in faults) == 3)
    for row in faults:
        if row["q"] == "4":
            require(
                row["result"]
                == ("restored" if row["fault"] == "read" else "unavailable")
            )
            if row["fault"] == "purge":
                require(row["symptom"] == "cleared")
    save("summary.csv", results)


if __name__ == "__main__":
    if Path("cost-zh.csv").is_file():
        assemble()
    verify()
