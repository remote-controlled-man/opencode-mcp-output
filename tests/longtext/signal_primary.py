"""Local-only cancellation probe. A blocked primary must not reach the loopback provider."""

import json
import re
import sys
from pathlib import Path
from unittest.mock import patch

from .adaptive_table import require
from .delta_table import frames
from .native_share import driver, run


def probe(trial, arm="revoke"):
    require(
        arm
        in (
            "revoke",
            "guard",
            "rights",
            "access",
            "split_access",
            "scope_access",
            "source_access",
        )
    )
    folder = Path(f"{arm}-primary-{trial}")
    original = driver.run

    def race(commands, calls, program, opts, **kwargs):
        if kwargs["dialogue"][1] == 2:
            a, b = (json.loads(x["args"])["path"] for x in opts["grants"])
            opts["native"]["race"] = {"first": a, "second": b, "primary": True}
        return original(commands, calls, program, opts, **kwargs)

    with patch.object(driver, "run", race):
        try:
            list(run(folder, "auth", trial, 3, delta=True))
        except AssertionError as exc:
            require(
                re.fullmatch(
                    r"exit=[1-9]\d*, requests=0, steps left=1, receipt=False, output=False",
                    str(exc),
                )
            )
        else:
            raise AssertionError("Interleaved primary was not stopped")
    (original_frame,) = frames(folder, "trace", 3)
    require(
        sum(x.get("type") == "function_call_output" for x in original_frame["input"])
        == 2
    )
    events = frames(folder, "events", 3)
    require(
        events.count(["revoke-during-check", 1]) == 1
        and not (folder / "stats3").exists()
    )
    print("blocked before dispatch", trial)


if __name__ == "__main__":
    probe(int(sys.argv[1]), *sys.argv[2:])
