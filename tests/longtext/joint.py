"""A full-history decision must never discard the only remaining checkpoint."""

import csv
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .adaptive import Gate
from .brief_cli import PDF, TEXT, install, s, turn, update
from .brief_meter import charge, clean, price
from .demand import wire
from .measure import check


def run(dest):
    dest.mkdir()
    root = (dest / "fixture").resolve()
    s.prepare(root)
    plugin = (dest / "plugin").resolve()
    install(plugin)
    past = []
    gate = Gate("auto")
    label = "o200k_base"
    ref = None
    with patch.dict(os.environ, PLUGIN_DIR=str(plugin)), TemporaryDirectory() as home:
        for q in range(1, 13):
            version = 700 + q
            update(root, version)
            tool = TEXT if q in (8, 10, 12) else PDF
            opts = {
                "save": True,
                "simulatedHost": True,
                "compact": q in (8, 11),
                "events": str((dest / "events").resolve()),
            }
            if q == 10:
                opts["deny_path"] = PDF
            read = {9: [0], 10: [ref], 11: [0], 12: [ref, 7]}.get(q, [])
            opts["recover"] = [x for x in read if isinstance(x, int)]
            actions = []

            def decide(views, actions=actions):
                take = gate.choose(*(charge(f, label) for f in views))
                actions.append(take)
                return take

            row, refs = turn(
                home, root, q - 1, tool, version, past, read, trial=opts, decide=decide
            )
            raw, frames = zip(*row["steps"], strict=True)
            total = price(frames, row["read"], label)
            extra = sum(total[k] for k in ("correct", "wrong", "invalid"))
            full = ""
            if q <= 8:
                check(len(actions) == 1, "No gate decision")
                control = [clean(f) for f in raw[:2]]
                full = price(control, [], label)["total"]
                gate.observe(
                    charge(control[1], label) - charge(control[0], label),
                    actions[0],
                    0,
                    0,
                    full - total["total"],
                )
                if q == 8:
                    check(actions[0], "Expected compression before checkpoint")
                    ref = refs[0]
            else:
                check(
                    not actions and "HISTORY_REPLACED" in wire(raw[0]["input"]),
                    "Cannot price missing history as full",
                )
                if q in (9, 11):
                    check(refs[0] == ref, "Wrong version")
                else:
                    check(
                        all("Sensor 701" not in wire(f) for f in frames),
                        "Old payload leaked",
                    )
                    check(ref not in wire(frames[0]["input"][1]), "Invalid index entry")
            yield {
                "trial": dest.name,
                "q": q,
                "version": version,
                "active": int(actions[0]) if actions else "checkpoint",
                "full": full,
                "total": total["total"],
                "requests": len(frames),
                "extra": extra,
                "exact": sum(isinstance(x, int) for x in read),
                "refused": sum(isinstance(x, str) for x in read),
            }
            print(q, "passed", flush=True)


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    records = list(run(dest))
    with (dest / "joint.csv").open("x") as file:
        writer = csv.DictWriter(file, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
