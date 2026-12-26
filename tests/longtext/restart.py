"""Host compaction fixtures. Only synthetic read-only sources on loopback."""

import csv
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .brief_cli import NAME, PDF, TEXT, install, s, turn, update
from .brief_meter import charge, output
from .demand import ENCODERS, wire
from .measure import check


def run(dest, trial, save, prior):
    dest.mkdir()
    root = (dest / "fixture").resolve()
    s.prepare(root)
    plugin = (dest / "plugin").resolve()
    install(plugin)
    events = (dest / "events").resolve()
    first, other = (PDF, TEXT) if trial % 2 else (TEXT, PDF)
    past = []
    ref = None
    pids = set()
    with patch.dict(os.environ, PLUGIN_DIR=str(plugin)), TemporaryDirectory() as home:
        for q in range(1, 11 if save else 4):
            update(root, 400 + q)
            target = first if q in (1, 3, 7, 9) else other
            deny = [first] if q == 5 else [NAME] if q == 8 else []
            opts = {
                "simulatedHost": True,
                "events": str(events),
                "compact": q in (2, 6),
                "save": save,
            }
            if q == 4:
                opts["deny_path"] = first
            if q == 9:
                opts["epoch"] = "replaced"
                opts["retired"] = {"epoch": "test-grant"}
            reads = []
            if q == 2:
                reads = [0]
            elif q == 3 and save:
                reads = [prior[0], 0, 1]
            elif q in (4, 5, 9, 10):
                reads = [ref]
            elif q in (6, 7):
                reads = [0]
            if q in (3, 6, 7) and save:
                opts["recover"] = [i for i in reads if isinstance(i, int)]
            row, refs = turn(
                home, root, q - 1, target, 400 + q, past, reads, deny, trial=opts
            )
            if q == 2:
                ref = refs[0]
                if not save:
                    prior.append(ref)
                else:
                    check(ref != prior[0], "Cross-session reference alias")
            raw, sent = row["steps"][0]
            if q >= 3:
                check(
                    "HISTORY_REPLACED" in wire(raw["input"]), "Missing host compaction"
                )
                check(
                    not any(
                        x.get("call_id") == "call_mcp_output_probe0"
                        for x in raw["input"]
                    ),
                    "Call retained",
                )
                check(
                    "Sensor 401" not in wire(raw["input"][:2]),
                    "Raw text in compaction summary",
                )
                if q in (3, 6, 7) and save:
                    check(refs[0] == ref, "Unstable reference")
                if q in (4, 5, 8, 9, 10) or not save:
                    check(
                        ref not in wire(sent["input"][1]),
                        "Unauthorized checkpoint index",
                    )
                    for a, b in row["steps"]:
                        check("Sensor 401" not in wire(b), "Original or copy leaked")
                if not save:
                    check(
                        NAME not in [t["name"] for t in sent["tools"]],
                        "Unexpected access",
                    )
            logs = [json.loads(x) for x in events.read_text().splitlines()]
            pids.update(
                x[0] for x in logs if isinstance(x, list) and isinstance(x[0], int)
            )
            check(len(pids) == q, "CLI did not restart")
            for label in ENCODERS:
                frames = [f for _, f in row["steps"]]
                total = (
                    sum(charge(f, label) for f in frames)
                    + sum(output(f["input"][-2], label) for f in frames[1:])
                    + 1
                )
                extra = sum(
                    charge(f, label) + output(f["input"][-2], label) for f in frames[2:]
                )
                yield {
                    "trial": trial,
                    "save": int(save),
                    "q": q,
                    "encoder": label,
                    "tool": target,
                    "version": 400 + q,
                    "scenario": [
                        "start",
                        "restart",
                        "after_compaction",
                        "deny_path",
                        "deny_tool",
                        "regrant",
                        "second_compaction",
                        "deny_reader",
                        "rotate",
                        "old_epoch",
                    ][q - 1],
                    "exact": sum(isinstance(x, int) for x in reads),
                    "refused": sum(isinstance(x, str) for x in reads),
                    "requests": len(frames),
                    "total": total,
                    "extra": extra,
                }
            print(trial, save, q, "passed", flush=True)
        check(
            sum(isinstance(x, list) and x[0] == "compact" for x in logs)
            == (2 if save else 1),
            "Compaction count",
        )


if __name__ == "__main__":
    trial = int(sys.argv[1])
    dest = Path("attempt" + str(trial))
    dest.mkdir()
    prior = []
    rows = [
        row
        for save in (False, True)
        for row in run(dest / str(save), trial, save, prior)
    ]
    with (dest / "checks.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
