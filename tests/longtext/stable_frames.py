"""Meter whole HTTP inputs on fresh local captures, without contacting a provider."""

import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from time import perf_counter_ns

from tests import driver

from .adaptive_table import require
from .brief_meter import charge, output, tokens
from .delivery import Authority, BoundOwner, GrantSource
from .demand import wire
from .dependency_frames import collect, exchange
from .dependency_table import challenges
from .inline_capture import CASES, LABEL, verify_frame
from .session_frames import match
from .stable_batch import Archive, Stage, attach, fixed


def size(packet):
    return len(wire(packet).encode())


def cost(packet, prior):
    call = packet["input"][-2]
    data = driver.response_events(
        packet["model"], 1, call["name"], call["arguments"], call["call_id"]
    )
    return (
        charge(packet, LABEL),
        prior - 2,
        output(call, LABEL),
        size(packet),
        len(data),
    )


def prices(first, tags, values, actual):
    """Additional input, possible prefix, generated call, full upload, scripted SSE."""
    require(actual == attach(first, tags, values, "late"))
    prior = charge(first, LABEL)
    batch = cost(actual, prior)
    sums = [0] * 5
    step = first
    for i, tag in enumerate(tags):
        step = attach(step, [tag], values, f"step{i}")
        row = cost(step, prior)
        prior = row[0]
        sums = [x + y for x, y in zip(sums, row, strict=True)]
    return {"batch": batch, "serial": tuple(sums)}


def sequence(data):
    return " ".join(map(str, data))


def measure(proc, row, raw, body, ids, grant, previous, archives):
    arm, case, t, q, stage, series = (
        row[k] for k in ("arm", "case", "trial", "q", "stage", "series")
    )
    key = arm, t, series
    start = perf_counter_ns()
    tags = verify_frame(raw, grant, q + stage - 2)
    message = {
        "raw": raw,
        "grant": grant,
        "tags": tags,
        "session": f"{arm}-{case}-{t}",
        "delta": "splice" if case == "web_long" else "ocr",
    }
    (reply,) = exchange(proc, row, message, 1)
    require(reply["ids"] == reply["changed"] and not set(ids) - set(reply["ids"]))
    compact = reply["compact"]
    early = [k for k in reply["ids"] if k not in ids]
    issuer = Authority([grant])
    owner = BoundOwner(issuer, GrantSource(issuer))
    try:
        host = Stage(owner, raw, compact, reply["ids"])
        frames = []
        ticket = host.send(
            early, frames.append, archive=archives.setdefault(key, Archive())
        )
        head = frames.pop()
        originals = host.window.outputs
        require(host.remaining == set(ids))
        if early:
            require(
                [x["text"] for x in head["input"][-1]["output"]]
                == [originals[k] for k in early]
            )
        require(head["input"][: len(raw["input"])] == compact["input"])
        # Freeze the first packet before introducing any hypothetical late need.
        elapsed = (perf_counter_ns() - start) // 1000
        costs = list(map(int, row["deltas"].split()))
        order = sorted(range(len(ids)), key=costs.__getitem__, reverse=True)
        chosen = [ids[i] for i in order[:6]]
        tail = restart = None
        if chosen:
            host.repair(ticket, chosen, frames.append)
            tail = frames.pop()
            require(
                [x["text"] for x in tail["input"][-1]["output"]]
                == [originals[k] for k in chosen]
            )
            host.restart(frames.append)
            restart = frames.pop()
            require(restart == fixed(raw))
    finally:
        owner.revoke()

    challenge = bool(challenges([row], series, t))
    row.update(
        early=len(early),
        delta_count=len(reply["ids"]),
        width=len(chosen),
        eligible=int(challenge and bool(chosen)),
        host_us=elapsed,
    )
    # In-place controls use the very same IDs and schedule as the tail variant.
    inplace = fixed(body)
    packets = {
        "full": raw,
        "dynamic": inplace if ids else raw,
        "fixed": inplace,
        "sealed": head,
        # Explicit reset for unknown or fully supplied frames. Neither policy
        # consults hidden demand when choosing the initial representation.
        "switch": head if ids else fixed(raw),
    }
    row["inplace_batch"] = ""
    if chosen and challenge:
        row["inplace_batch"] = sequence(
            cost(attach(inplace, chosen, originals, "late"), charge(inplace, LABEL))
        )
    for name, packet in packets.items():
        old, after = previous.get((key, name), (None, None))
        initial = charge(packet, LABEL)
        prefix = match(old, packet)
        row[name] = sequence(
            (initial, prefix, size(packet), match(after, packet) if after else prefix)
        )
        reset = None
        if name == "full":
            require(initial == row["f"])
        elif name == "sealed":
            for mode in ("one", "batch", "serial", "restart"):
                row[mode] = ""
            if chosen and challenge:
                measured = prices(head, chosen, originals, tail)
                row["serial"] = sequence(measured["serial"])
                row["batch"] = sequence(measured["batch"])
                row["one"] = sequence(
                    cost(attach(head, chosen[:1], originals, "late"), initial)
                )
                # Stress a wrong batch. The host observes an explicit failure reply,
                # then checks authority before replaying originals once.
                failure = "Incomplete selection. Need full history."
                event = driver.response_events(raw["model"], 2, None, failure, None)
                reset = restart
                row["restart"] = sequence(
                    (
                        charge(reset, LABEL),
                        match(tail, reset),
                        tokens(LABEL, failure),
                        size(reset),
                        len(event),
                    )
                )
        # The next captured primary cannot start with an ephemeral late repair.
        previous[key, name] = deepcopy((packet, reset))
    row["catalog_bytes"] = size(head["tools"])
    row["archive_bytes"] = len(archives[key].prefix.encode())
    row["measure_us"] = (perf_counter_ns() - start) // 1000


def capture(case):
    previous = {}
    archives = {}
    with subprocess.Popen(
        ["node", str(Path(__file__).with_name("inline.mjs"))],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:

        def observe(*args):
            measure(proc, *args, previous, archives)

        collect(case, observe)
        proc.stdin.close()
        require(proc.wait() == 0 and len(archives) == 12)


if __name__ == "__main__":
    require(len(sys.argv) == 2 and sys.argv[1] in CASES)
    capture(sys.argv[1])
