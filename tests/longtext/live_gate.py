"""Apply the causal gate before the loopback endpoint sees the first input."""

import csv
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .adaptive import Gate
from .adaptive_run import markers, share, workload
from .brief_cli import (
    NAME,
    PDF,
    TEXT,
    changes,
    install,
    partition_reads,
    s,
    turn,
    update,
)
from .brief_meter import ENCODERS, charge, clean, length, price
from .measure import check


def run(dest, mode, n, treatment=None, scenario=None, width=0):
    width = int(width)
    check(
        0 <= width <= 6 or (width in (2211, 21111) and scenario == "burst"),
        "Invalid width",
    )
    dest.mkdir()
    root = (dest / "fixture").resolve()
    s.prepare(root)
    plugin = (dest / "plugin").resolve()
    install(plugin)
    gate = Gate(treatment or ("three" if mode == "zh3" else "auto"))
    past = []
    pattern = {
        "zh": "wrong",
        "pdf": "script",
        "mixed": "7023",
        "zh3": "triple",
        "stable": "script",
        "repeat": "script",
        "rotating": "script",
        "unique": "script",
    }[mode]
    inline = gate.policy in ("inline", "inline_retry", "six_retry")
    pattern = scenario or pattern
    label = "o200k_base"
    with patch.dict(os.environ, PLUGIN_DIR=str(plugin)), TemporaryDirectory() as home:
        for q in range(1, n + 1):
            version = (
                (207 if q <= n // 2 else 603)
                if mode in ("stable", "repeat", "rotating")
                else (400 if mode == "unique" else 500) + q
            )
            update(root, version)
            name = (
                TEXT
                if mode in ("zh", "zh3", "stable")
                or (mode in ("mixed", "rotating", "unique") and q % 2)
                else PDF
            )
            deny = [NAME] if q == 35 and mode in ("mixed", "rotating", "unique") else []
            decisions = []
            reads = []

            def choose(views, decisions=decisions, q=q, deny=deny, reads=reads):
                check(not decisions, "Second decision")
                full, compact = views
                check(
                    [t for t in compact["tools"] if t["name"] != NAME] == full["tools"],
                    "Changed tools",
                )
                a, b = charge(full, label), charge(compact, label)
                take = gate.choose(a, b) and q > 1 and not deny
                decisions.append((take, b if take else a))
                if take:
                    sample = {
                        "turn": q,
                        "deny": deny,
                        "read": [max(1, q - 10)] if not q % 10 else [],
                    }
                    if mode == "unique":
                        samples, _ = changes(q, 1)
                        sample["read"] = [
                            v + 1 if isinstance(v, int) else -1 for v in samples
                        ]
                    if mode == "rotating" and q in (20, 30, 40, 50, 60):
                        sample["read"].insert(0, q - 2 if q % 20 == 0 else -1)
                    reads.extend(
                        x - 1 if x > 0 else "invalid-snapshot"
                        for x in workload(sample, pattern)
                    )
                return take

            record, _ = turn(
                home,
                root,
                q - 1,
                name,
                version,
                past,
                reads,
                deny,
                decide=choose,
                inline=inline,
                width=width,
            )
            check(len(decisions) == 1, "Missing live decision")
            take, amount = decisions[0]
            raw, actual = zip(*record["steps"], strict=True)
            check(amount == charge(actual[0], label), "Unexpected request")
            ctrl = [clean(r) for r in raw[:2]]
            if not take:
                expected = ctrl
                if inline and not deny:
                    ids = {
                        p["call_id"]
                        for p in ctrl[0]["input"]
                        if p.get("type") == "function_call_output"
                    }
                    expected = [share(f, ids) for f in ctrl]
                check([clean(f) for f in actual] == expected, "Partial full fallback")
            for frame in [*actual, *ctrl]:
                check(
                    charge(frame, label) == length(frame, ENCODERS[label]),
                    "Count mismatch",
                )
            targets = record["read"]
            # Classify complete trips by the last item. Only the sum is used for mixed batches.
            ends = [batch[-1] for batch in partition_reads(targets, width)]
            cost = price(actual, ends, label)
            full = price(ctrl, [], label)["total"]
            extra = sum(cost[k] for k in ("correct", "wrong", "invalid"))
            gate.observe(
                charge(ctrl[1], label) - charge(ctrl[0], label),
                take,
                len(ends),
                extra,
                full - cost["total"],
            )
            print(mode, q, take, len(reads), flush=True)
            yield {
                "mode": mode,
                "width": width,
                "encoder": label,
                "pattern": pattern,
                "policy": gate.policy,
                "probe": int(take and gate.probe),
                "q": q,
                "active": int(take),
                "blocked": int(bool(deny)),
                "reserve": gate.reserve,
                "markers": markers(actual) if inline and not take else 0,
                "unit": gate.unit,
                "benefit": gate.benefit,
                "risk": round(gate.risk, 5),
                "steps": len(actual),
                "reads": " ".join(map(str, record["read"])),
                "full": full,
                **cost,
                "balance": gate.balance,
            }


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    rows = list(run(dest, sys.argv[2], int(sys.argv[3]), *sys.argv[4:]))
    with (dest / "cost.csv").open("x") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
