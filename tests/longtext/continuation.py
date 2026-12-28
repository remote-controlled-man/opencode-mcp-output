"""One in-memory window for a single audited stage. No provider or persistent store."""

import base64
import hashlib
import json
import secrets

from .adaptive_table import require
from .delivery import BoundOwner
from .delta_check import inspect
from .demand import wire

LIMIT = 6


def addition(frame, step, tag, text):
    return wire({"frame": frame, "step": step, "call_id": tag, "text": text})


class Window:
    def __init__(self, owner, full, changed):
        if not isinstance(owner, BoundOwner):
            raise PermissionError("live binding required")
        self.owner = owner
        self.ident = f"{secrets.randbelow(10**30):030d}"
        self.full = json.loads(wire(full))
        items = self.full["input"]
        end = max(i for i, x in enumerate(items) if x.get("role") == "user")
        self.outputs = {
            x["call_id"]: x["output"]
            for x in items[:end]
            if x["type"] == "function_call_output" and x["call_id"] in changed
        }
        if len(changed) != len(self.outputs) or not owner.permits(
            owner.lease(), self.full
        ):
            raise PermissionError("invalid stage")
        self.step = 1
        self.closed = False
        self.started = False
        self.interrupted = False

    def start(self, ticket, packet, send):
        def write():
            if self.started or self.closed:
                raise PermissionError("stage already opened")
            inspect(
                self.full, {"legacy": self.full, "ids": list(self.outputs)}, packet, []
            )
            envelope = wire({"frame": self.ident, "packet": packet})
            self.started = True
            self.interrupted = True
            send(envelope)
            self.interrupted = False

        self.owner.write(ticket, self.full, write)

    def request(self, tag):
        return wire({"frame": self.ident, "step": self.step, "get": tag})

    def append(self, ticket, notice, send):
        def write():
            try:
                tag = json.loads(notice)["get"]
            except (KeyError, ValueError, TypeError) as error:
                raise PermissionError("bad notice") from error
            if (
                not self.started
                or self.closed
                or self.interrupted
                or not isinstance(tag, str)
                or notice != self.request(tag)
                or tag not in self.outputs
                or self.step > LIMIT
            ):
                raise PermissionError("invalid restore")
            record = addition(self.ident, self.step, tag, self.outputs[tag])
            del self.outputs[tag]
            self.step += 1
            self.interrupted = True
            send(record)
            self.interrupted = False

        self.owner.write(ticket, self.full, write)

    def restart(self, ticket, send):
        """Only the host can request a full restart of this same frozen stage."""

        def write():
            if not self.started or self.closed:
                raise PermissionError("expired window")
            self.closed = True
            send(wire(self.full))

        self.owner.write(ticket, self.full, write)


class Receiver:
    """Separate scripted reader. The compact wire frame is its sole starting state."""

    def __init__(self, message):
        data = json.loads(message)
        self.ident = data["frame"]
        self.packet = data["packet"]
        items = self.packet["input"]
        end = max(i for i, x in enumerate(items) if x.get("role") == "user")
        # These two fixtures reserve the same historical envelope as delta_check.
        self._digests = {
            x["call_id"]: json.loads(x["output"])["sha256"]
            for x in items[:end]
            if x["type"] == "function_call_output"
            and x["output"].startswith('{"from":')
        }
        self.originals = {}

    @property
    def remaining(self):
        return self._digests.keys() - self.originals.keys()

    def ack(self):
        return wire({"frame": self.ident, "ack": len(self.originals)})

    def accept(self, line):
        item = json.loads(line)
        require(
            isinstance(item, dict) and set(item) == {"frame", "step", "call_id", "text"}
        )
        tag, text = item["call_id"], item["text"]
        require(
            item["frame"] == self.ident
            and type(item["step"]) is int
            and item["step"] == len(self.originals) + 1 <= LIMIT
            and isinstance(tag, str)
            and tag in self.remaining
            and isinstance(text, str)
        )
        digest = (
            base64.urlsafe_b64encode(hashlib.sha256(text.encode()).digest())
            .decode()
            .rstrip("=")
        )
        require(digest == self._digests[tag])
        self.originals[tag] = text
        return self.ack()
