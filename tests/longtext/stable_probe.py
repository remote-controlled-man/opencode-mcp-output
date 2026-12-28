"""Exercise the one-batch sender on real changed documents with local grant faults."""

import subprocess
from pathlib import Path

from .adaptive_table import require, save
from .delivery import Authority, BoundOwner, GrantSource
from .delta_table import frames
from .dependency_frames import exchange
from .inline_capture import CASES, fixture, verify_frame
from .stable_batch import Stage


def check(raw, compressed, grant, mode):
    external = Authority([grant])
    issuer = Authority([grant]) if mode == "detached" else external
    binding = GrantSource(issuer)
    owner = BoundOwner(issuer, binding)
    stage = Stage(owner, raw, compressed["compact"], compressed["ids"])
    sent = []
    ticket = stage.send([], sent.append)
    sent.clear()
    ids = compressed["ids"][:6]
    require(len(ids) == 6)
    if mode == "foreign":
        ticket = "other"
    if mode == "live":
        ids[-1] = raw["input"][-1]["call_id"]
    if mode == "repeat":
        ids[-1] = ids[0]
    if mode == "replace":
        binding.replace(Authority([grant]))
    if mode == "disconnect":
        binding.replace(None)
    if mode in ("silent", "detached"):
        # A detached sender cannot see revocation of the original grant.
        external.revoke()
    if mode == "local":
        owner.revoke()

    try:
        stage.repair(ticket, ids, sent.append)
    except PermissionError:
        require(not sent)
    delivered = len(sent)
    require(delivered == int(mode in ("clean", "detached")))
    if sent:
        expected = {
            x["call_id"]: x["output"]
            for x in raw["input"]
            if x["type"] == "function_call_output"
        }
        require(
            [x["text"] for x in sent[0]["input"][-1]["output"]]
            == [expected[k] for k in ids]
        )
    if mode in ("replace", "disconnect", "silent", "local"):
        try:
            stage.restart(sent.append)
        except PermissionError:
            require(not sent)
        else:
            raise AssertionError("stale restart")
    return delivered


def run():
    rows = []
    with subprocess.Popen(
        ["node", str(Path(__file__).with_name("inline.mjs"))],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:
        for case in CASES:
            for trial in (1, 2, 3):
                root = Path(f"source_clear-{case}-{trial}")
                web = case == "web_long"
                grant = fixture(root, web)
                raw = frames(root, "trace", 26)[1]
                tags = verify_frame(raw, grant, 26)
                (packet,) = exchange(
                    proc,
                    {"bytes": 0},
                    {
                        "raw": raw,
                        "grant": grant,
                        "tags": tags,
                        "session": str(root),
                        "delta": "splice" if web else "ocr",
                    },
                    1,
                )
                for mode in (
                    "clean",
                    "foreign",
                    "live",
                    "repeat",
                    "replace",
                    "disconnect",
                    "silent",
                    "local",
                    "detached",
                ):
                    rows.append(
                        {
                            "case": case,
                            "trial": trial,
                            "mode": mode,
                            "delivered": check(raw, packet, grant, mode),
                            "restart_denied": int(
                                mode in ("replace", "disconnect", "silent", "local")
                            ),
                        }
                    )
        proc.stdin.close()
        require(proc.wait() == 0)
    save("batch-grants.csv", rows)


if __name__ == "__main__":
    run()
