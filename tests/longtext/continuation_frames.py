"""Local continuation prices. Reuse the audited planner and full-resend control."""

import json
from pathlib import Path
from time import perf_counter_ns

from .adaptive_table import require
from .batch_frames import guided
from .brief_meter import charge, tokens
from .continuation import LIMIT, Receiver, Window, addition
from .demand import wire
from .inline_capture import LABEL


def length(text):
    return tokens(LABEL, text)


def size(text):
    return len(text.encode())


def sequence(values):
    return " ".join(map(str, values))


def measure(row, raw, body, ids, owner):
    before = perf_counter_ns()
    baseline = size(wire(raw))
    row.update(
        raw_bytes=baseline,
        old_bytes=baseline,
        one_bytes=baseline,
        two_bytes=baseline,
        ask_bytes="",
        start_bytes=baseline,
        opening=0,
        new_guide=0,
        reset=0,
        reset_bytes=0,
        costs="",
        controls=0,
        steps_bytes="",
        verified=0,
        append_us=0,
    )
    if not ids:
        return
    old = guided(body, 2)
    instruction = (
        "For missing historical originals request one call ID at a time, "
        "up to six per stage. Appended text belongs only to that historical call."
    )
    initial = dict(body, instructions=body["instructions"] + "\n" + instruction)
    if (
        row.get("q") == 26
        and row.get("stage") == 2
        and row["series"] == "listed"
        and row["arm"] == "source_clear"
    ):
        sample = Path("audit") / f"{row['case']}-{row['trial']}-stream.json"
        sample.write_text(wire([raw, initial, ids]))
    window = Window(owner, raw, ids)
    ticket = owner.lease()
    out = []
    window.start(ticket, initial, out.append)
    reader = Receiver(out.pop())
    require(reader.remaining == set(ids) and reader.packet == initial)
    ack = reader.ack()
    envelope = wire({"frame": window.ident, "packet": None})
    # Count the envelope separately, conservatively including the null placeholder.
    row.update(
        opening=length(envelope) + length(ack),
        new_guide=charge(initial, LABEL) - charge(body, LABEL),
        start_bytes=size(wire({"frame": window.ident, "packet": initial})) + size(ack),
        old_bytes=size(wire(old)),
    )
    lost = wire({"frame": window.ident, "status": "restart"})
    # Charge the longest possible failed notice and the restart reply.
    missing = window.request(max(ids, key=len))
    row.update(
        controls=length(missing) + length(ack) + 1,
        reset=length(missing) + length(lost) + 1,
        reset_bytes=size(missing) + size(lost) + 2,
    )
    slots = {
        x["call_id"]: i
        for i, x in enumerate(raw["input"])
        if x["type"] == "function_call_output"
    }
    # Use the same IDs as the cumulative repair control. Admission separately
    # reserves the most expensive six complete exchanges, whatever their IDs.
    deltas = list(map(int, row["deltas"].split()))
    order = sorted(range(len(ids)), key=deltas.__getitem__, reverse=True)
    costs = []
    sizes = []
    asks = []
    cumulative = old["input"].copy()
    for n, j in enumerate(order, 1):
        tag = ids[j]
        notice = window.request(tag)
        require(length(notice) == length(missing) and size(notice) <= size(missing) + 1)
        record = addition(
            window.ident, window.step, tag, raw["input"][slots[tag]]["output"]
        )
        fee = length(notice) + length(record) + length(ack) + 1
        costs.append(fee)
        if n > LIMIT:
            continue
        asks.append(size(wire({"restore": [tag]})))
        if n <= 2:
            cumulative[slots[tag]] = raw["input"][slots[tag]]
            key = "one" if n == 1 else "two"
            if row.get(key, row["f"]) < row["f"]:
                row[key + "_bytes"] = size(wire(dict(old, input=cumulative)))
        window.append(ticket, notice, out.append)
        actual = out.pop()
        require(actual == record)
        receipt = reader.accept(actual)
        require(reader.originals[tag] == raw["input"][slots[tag]]["output"])
        require(length(receipt) == length(ack))
        sizes.append(size(notice) + size(record) + size(receipt) + 2)
    if len(ids) > LIMIT:
        # Even a valid outstanding ID must not escape the six-record cap.
        try:
            window.append(ticket, window.request(ids[order[LIMIT]]), out.append)
        except PermissionError:
            require(not out)
        else:
            raise AssertionError("unexpected seventh append")
    window.restart(ticket, out.append)
    require(json.loads(out.pop()) == raw)
    row.update(
        costs=sequence(costs),
        steps_bytes=sequence(sizes),
        ask_bytes=sequence(asks),
        verified=len(reader.originals),
        append_us=(perf_counter_ns() - before) // 1000,
    )


def capture(case):
    from .delivery import Authority, BoundOwner, GrantSource
    from .dependency_frames import collect

    def observe(row, raw, body, ids, grant):
        issuer = Authority([grant])
        owner = BoundOwner(issuer, GrantSource(issuer))
        try:
            measure(row, raw, body, ids, owner)
        finally:
            owner.revoke()

    collect(case, observe)


if __name__ == "__main__":
    import sys

    from .inline_capture import CASES

    require(len(sys.argv) == 2 and sys.argv[1] in CASES)
    capture(sys.argv[1])
