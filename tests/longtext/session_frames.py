"""Scripted Responses-shaped continuation on authorized, immutable test packets."""

import sys
from copy import deepcopy
from time import perf_counter_ns

from tests import driver

from .adaptive_table import require
from .brief_meter import charge, output
from .continuation import LIMIT, Receiver, Window
from .delivery import Authority, BoundOwner, GrantSource
from .demand import wire
from .dependency_frames import collect
from .inline_capture import CASES, LABEL
from .large_run import pack, tokens
from .session_probe import Transcript

TOOL = {
    "type": "function",
    "name": "historical_original",
    "description": "Read one historical delta by its original call ID. At most six reads.",
    "parameters": {
        "type": "object",
        "properties": {"original": {"type": "string"}},
        "required": ["original"],
        "additionalProperties": False,
    },
    "strict": True,
}


def exchange(tag, text, step):
    cid = f"call_repair_{step}"
    call = {
        "type": "function_call",
        "name": TOOL["name"],
        "call_id": cid,
        "id": "fc_" + cid,
        "status": "completed",
        "arguments": wire({"original": tag}),
    }
    result = {"type": "function_call_output", "call_id": cid, "output": text}
    return call, result


class Lane:
    """One host-owned stage with scripted replies. Dispatch inside the grant hold."""

    def __init__(self, owner, raw, body, ids, send):
        self.window = Window(owner, raw, ids)
        self.ticket = owner.lease()
        self.send = send

        def start(envelope):
            self.reader = Receiver(envelope)
            require(self.reader.remaining == set(ids))
            body = self.reader.packet
            require(
                not any(k in body for k in ("previous_response_id", "conversation"))
                and not body.get("store")
                and all(t["name"] != TOOL["name"] for t in body["tools"])
            )
            self.setup = dict(
                body, type="response.create", tools=body["tools"] + [TOOL]
            )
            self.setup.pop("stream", None)
            self.items = self.setup.pop("input")
            self.send(dict(self.setup, input=self.items))

        self.window.start(self.ticket, body, start)

    @property
    def parent(self):
        return f"resp_{self.window.ident}_{self.window.step}"

    def read(self, parent, tag, *, reconnect=False):
        if parent != self.parent:
            raise PermissionError("wrong response lineage")

        def add(line):
            self.reader.accept(line)
            pair = exchange(tag, self.reader.originals[tag], len(self.reader.originals))
            self.items = self.items + list(pair)
            if reconnect:
                self.send(dict(self.setup, input=self.items))
            else:
                self.send(
                    dict(self.setup, previous_response_id=parent, input=[pair[1]])
                )

        self.window.append(self.ticket, self.window.request(tag), add)


def size(packet):
    return len(wire(packet).encode())


def match(old, new):
    """Adjacent identical complete items only, in the local charge serialization."""
    if not old or any(
        old.get(k) != new.get(k)
        for k in ("tools", "instructions", "prompt_cache_key", "model")
    ):
        return 0
    n = 0
    for a, b in zip(old["input"], new["input"]):
        if a != b:
            break
        n += 1
    return max(0, charge(dict(new, input=new["input"][:n]), LABEL) - 2)


def measure(row, raw, body, ids, owner, previous):
    started = perf_counter_ns()
    require(
        raw.get("store") is False
        and not raw.get("conversation")
        and not raw.get("previous_response_id")
    )
    control = dict(raw, type="response.create")
    control.pop("stream", None)
    initial = control
    reserve = 0
    steps = []
    if ids:
        sent = []
        lane = Lane(owner, raw, body, ids, sent.append)
        candidate = sent.pop()
        values = lane.window.outputs.copy()
        first = charge(candidate, LABEL)

        # Keep the previous admission principle. Reserve only the six largest
        # marginal additions, then measure the consequences of counting history.
        def price(tag):
            pair = exchange(tag, values[tag], 1)
            return tokens(LABEL, pack(pair)) + output(pair[0], LABEL)

        reserve = sum(sorted(map(price, ids), reverse=True)[:LIMIT])
        if first + reserve <= row["f"]:
            initial = candidate
            costs = list(map(int, row["deltas"].split()))
            order = sorted(range(len(ids)), key=costs.__getitem__, reverse=True)
            peer = Transcript()
            prior = first
            for step, j in enumerate(order[:LIMIT], 1):
                tag = ids[j]
                call, result = exchange(tag, values[tag], step)
                packet = sent.pop() if sent else initial
                items = peer.accept(packet, lane.parent, call)
                require(items == lane.items)
                parent = lane.parent
                lane.read(parent, tag)
                delta = sent[-1]
                require(delta["input"] == [result])
                expanded = dict(initial, input=items + [call, result])
                require(expanded["input"] == lane.items)
                now = charge(expanded, LABEL)
                events = driver.response_events(
                    raw["model"], step, TOOL["name"], call["arguments"], call["call_id"]
                ).replace(f"resp_probe_{step}".encode(), parent.encode())
                download = sum(
                    len(x) - 6 for x in events.splitlines() if x.startswith(b"data: ")
                )
                steps.append(
                    (now, output(call, LABEL), size(delta), size(expanded), download)
                )
                require(now > prior)
                prior = now
            require(peer.accept(sent.pop(), "end", {}) == lane.items)

    key = row["arm"], row["trial"], row["series"]
    old_full, old_initial = previous.get(key, (None, None))
    row.update(
        full=row["f"],
        baseline_match=match(old_full, control),
        initial_match=match(old_initial, initial),
        initial=charge(initial, LABEL),
        reserve=reserve,
        base_bytes=size(control),
        first_bytes=size(initial),
        catalog_bytes=size(initial["tools"]),
        reads=" ".join(",".join(map(str, s)) for s in steps),
        audit_us=(perf_counter_ns() - started) // 1000,
    )
    # The driver edits user items in place for the second instruction series.
    previous[key] = deepcopy((control, initial))


def capture(case):
    previous = {}

    def observe(row, raw, body, ids, grant):
        issuer = Authority([grant])
        owner = BoundOwner(issuer, GrantSource(issuer))
        try:
            measure(row, raw, body, ids, owner, previous)
        finally:
            owner.revoke()

    collect(case, observe)


if __name__ == "__main__":
    require(len(sys.argv) == 2 and sys.argv[1] in CASES)
    capture(sys.argv[1])
