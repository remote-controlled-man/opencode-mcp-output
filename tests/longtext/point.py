"""One-turn single-record restore controller for isolated localhost experiments."""

import json
from hashlib import sha256

from .adaptive_table import require
from .brief_meter import charge
from .delta_check import unpack


def request(scope, full, tag):
    """Bind to a visible, historical call in the host's already guarded view."""
    require(scope and isinstance(tag, str) and tag)
    items = full["input"]
    cutoff = max(i for i, x in enumerate(items) if x.get("role") == "user")
    ids = [
        i
        for i, x in enumerate(items)
        if x.get("type") == "function_call_output" and x.get("call_id") == tag
    ]
    require(len(ids) == 1 and 0 < ids[0] < cutoff)
    i = ids[0]
    call, result = items[i - 1 : i + 1]
    require(
        call["type"] == "function_call"
        and call["call_id"] == tag
        and result["output"] != "Snapshot unavailable"
    )
    return (
        scope,
        tag,
        call["name"],
        call["arguments"],
        sha256(result["output"].encode()).digest(),
    )


def present(views, index, tag):
    body = views[index]
    if not tag:
        return body
    return {
        **body,
        "input": [
            a if b.get("type") == "function_call_output" and b["call_id"] == tag else b
            for a, b in zip(views[0]["input"], body["input"], strict=True)
        ],
    }


def select(views, label, scope=None, pin=None):
    tag = None
    if pin:
        tag = pin[1]
        require(request(scope, views[0], tag) == pin)
    best = min(range(len(views)), key=lambda i: charge(present(views, i, tag), label))
    return best, tag


class Controller:
    """One source call, two provider requests. No archive or general reader."""

    def __init__(self, event="", path=None):
        self.event = event
        self.path = path
        self.pin = None
        self.pending = None
        self.status = ""
        self.steps = []

    def decide(self, packet):
        scope, *views = packet
        require(len(views) == 3 and len(self.steps) < 2 and self.pending is None)
        try:
            choice = select(views, "o200k_base", scope, self.pin)
        except ValueError:
            if not self.pin:
                raise
            self.status = "denied"
            choice = select(views, "o200k_base")
        self.pending = (scope, views[0], present(views, *choice))
        self.steps.append(list(choice))
        return list(choice)

    def observe(self, frame):
        scope, full, expected = self.pending
        self.pending = None
        require(frame == expected)
        if len(self.steps) == 1 and self.event == "deny":
            calls = [
                x
                for x in frame["input"]
                if x.get("type") == "function_call"
                and (not self.path or json.loads(x["arguments"])["path"] == self.path)
            ]
            self.pin = request(scope, full, calls[-1]["call_id"])
        if len(self.steps) == 1 and self.event == "repair":
            self.pin = request(scope, full, damaged_target(frame))
        if len(self.steps) == 2 and self.pin:
            require(
                self.status == "denied"
                or request(scope, frame, self.pin[1]) == self.pin
            )
            if not self.status:
                self.status = "restored"


def damaged_target(frame):
    """Inject receiver-side checksum damage in the first historical delta."""
    items = frame["input"]
    cutoff = max(i for i, x in enumerate(items) if x.get("role") == "user")
    bases = {}
    for i, item in enumerate(items[:cutoff]):
        if item.get("type") != "function_call_output":
            continue
        call = items[i - 1]
        key = call["name"], call["arguments"]
        value = item["output"]
        if value.startswith('{"from":'):
            patch = json.loads(value)
            patch["sha256"] = "damaged"
            try:
                unpack(bases, item["call_id"], key, json.dumps(patch), [])
            except ValueError:
                return item["call_id"]
            raise ValueError("Accepted damaged history")
        if value != "Snapshot unavailable":
            unpack(bases, item["call_id"], key, value, [])
    raise ValueError("No delta to damage")
