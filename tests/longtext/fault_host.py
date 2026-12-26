"""Fault injection only in the temporary copy of the synthetic host fixture."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .adaptive_table import save
from .brief_cli import AUTHORITY, NAME, PDF, TEXT, install, s, turn, update
from .demand import wire
from .measure import check

ADAPTER = """
  const storage=ctx.storage
  const injected=Object.fromEntries(["get","set","remove"].map(op=>[op,async(...args)=>{
    if(trial.errors.includes(op))throw Error("simulated storage outage")
    const result=await storage[op](...args)
    if(op==="remove")note((await storage.get(args[0]))?"retained":"cleared")
    return result
  }]))
  const store=checkpoints(injected,note,()=>clock()+trial.offset,trial.run)
"""


def run(dest, failure):
    dest.mkdir()
    root = (dest / "fixture").resolve()
    s.prepare(root)
    plugin = (dest / "plugin").resolve()
    install(plugin)
    entry = plugin / "index.js"
    marker = "  const store=checkpoints(ctx.storage,note,clock,trial?.run)"
    text = entry.read_text()
    check(text.count(marker) == 1, "Storage seam changed")
    entry.write_text(text.replace(marker, ADAPTER))
    past = []
    ref = None
    with patch.dict(os.environ, PLUGIN_DIR=str(plugin)), TemporaryDirectory() as home:
        for q in range(1, 5):
            update(root, 800 + q)
            errors = []
            if failure == "write" and q == 2:
                errors = ["set"]
            elif failure == "read" and q == 3:
                errors = ["get"]
            elif failure in ("purge", "rollback") and q == 3:
                errors = ["remove", "set"]
            events = (dest / f"events{q}").resolve()
            restore = q == 4 and failure in ("read", "unsupported")
            revoked = failure == "withdraw" and q >= 3
            trial = {
                "compact": q == 2,
                "save": True,
                "simulatedHost": not (failure == "unsupported" and q == 3),
                "revokeAtDelivery": revoked,
                "errors": errors,
                "offset": 1000000
                if (q >= 3 and failure == "purge") or (q == 3 and failure == "rollback")
                else 0,
                "events": str(events),
                "recover": [0] if restore else [],
            }
            if failure == "rollback" and q == 4:
                trial["run"] = "new-controller"
                trial["retired"] = {"run": AUTHORITY}
            reads = [0] if restore else [ref] if q == 4 or revoked else []
            row, refs = turn(
                home,
                root,
                q - 1,
                PDF if q % 2 else TEXT,
                800 + q,
                past,
                reads,
                trial=trial,
            )
            if q == 2:
                ref = refs[0]
            bodies = [b for _, b in row["steps"]]
            log = events.read_text()
            expected = {
                "write": "save-failed",
                "read": "read-failed",
                "purge": "cleanup-failed",
                "rollback": "cleanup-failed",
                "unsupported": "no-host",
                "withdraw": "withdrawn",
            }[failure]
            if errors:
                check(expected in log, "Fault not observed")
            if q >= 3:
                check("HISTORY_REPLACED" in wire(bodies[0]["input"]), "No compaction")
                if not restore:
                    check("Sensor 801" not in wire(bodies), "Old data exposed")
                    if not revoked:
                        check(ref not in wire(bodies[0]["input"][1]), "Stale index")
                if revoked:
                    check(
                        ref in wire(bodies[0]["input"][1]) and '"commit-denied"' in log,
                        "Did not reach commit",
                    )
                if q == 3 and not revoked:
                    check(
                        NAME not in [x["name"] for x in bodies[0]["tools"]],
                        "Reader remained",
                    )
                if failure in ("purge", "rollback") and q == 4:
                    check('"cleared"' in log, "Expired payload still visible")
            yield {
                "trial": dest.parent.name,
                "fault": failure,
                "q": q,
                "requests": len(bodies),
                "symptom": expected
                if errors or revoked or (failure == "unsupported" and q == 3)
                else "cleared"
                if '"cleared"' in log
                else "",
                "result": "restored"
                if restore
                else "unavailable"
                if q == 4 or revoked
                else "current",
            }
            print(failure, q, "passed", flush=True)


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    dest.mkdir()
    save(
        dest / "faults.csv",
        [
            r
            for f in ("read", "write", "purge", "withdraw", "unsupported", "rollback")
            for r in run(dest / f, f)
        ],
    )
