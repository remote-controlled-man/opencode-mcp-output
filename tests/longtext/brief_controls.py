"""Read and revoke across independent real OpenCode sessions. No model endpoint."""

import csv
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tests.longtext.brief_cli import NAME, PDF, TEXT, install, s, turn, update

from .measure import check


def run(dest):
    dest.mkdir()
    root = (dest / "fixture").resolve()
    s.prepare(root)
    plugin = (dest / "plugin").resolve()
    install(plugin)
    with patch.dict(os.environ, PLUGIN_DIR=str(plugin)):
        for trial in range(1, 4):
            reference = None
            for mode, steps in [
                (
                    "same",
                    [
                        (PDF, [], [], 2),
                        (TEXT, [0], [], 3),
                        (TEXT, ["revoked"], [PDF], None),
                        (PDF, [0], [], 3),
                        (TEXT, [], [NAME], None),
                    ],
                ),
                ("other", [(PDF, [], [], None), (TEXT, ["foreign", 0], [], None)]),
            ]:
                with TemporaryDirectory() as home:
                    previous = []
                    for index, (tool, read, deny, cap) in enumerate(steps):
                        code = 207 if index == 0 else 603
                        update(root, code)
                        if read and isinstance(read[0], str):
                            check(reference is not None, "Missing test snapshot")
                            read = [reference, *read[1:]]
                        row, refs = turn(
                            home, root, index, tool, code, previous, read, deny, cap
                        )
                        if mode == "same" and index == 1:
                            reference = refs[0]
                        if mode == "other" and index == 1:
                            check(refs[0] != reference, "Sessions shared an identifier")
                        _, sent = row["steps"][0]
                        old = [
                            x["output"]
                            for x in sent["input"]
                            if x.get("type") == "function_call_output"
                        ]
                        if PDF in deny:
                            check(
                                all("Sensor 207" not in str(v) for v in old),
                                "Revoked data survived",
                            )
                        if cap:
                            check(
                                row["steps"][-1][0]["input"][-1].get("role")
                                == "assistant",
                                "Not the final step",
                            )
                        yield {
                            "trial": trial,
                            "session": mode,
                            "turn": index + 1,
                            "tool": tool,
                            "version": code,
                            "cap": cap or 0,
                            "reads": len(read),
                            "unavailable": sum(isinstance(v, str) for v in read),
                            "deny": ",".join(deny),
                            "requests": len(row["steps"]),
                        }
                        print(trial, mode, index + 1, "passed", flush=True)


if __name__ == "__main__":
    rows = list(run(Path("checks")))
    with open("checks.csv", "x") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
