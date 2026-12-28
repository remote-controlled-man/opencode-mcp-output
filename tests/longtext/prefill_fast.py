"""One immutable six-return Fetch archive per trusted local owner."""

import re
from copy import deepcopy

from .adaptive_table import require
from .brief_meter import tokens
from .demand import wire
from .large_run import pack
from .prefill_guard import prefer_compact, retain
from .prefill_guard_replay import LABEL, measure, proposal
from .prefill_live import SOURCE, TAGS, packet
from .stable_batch import Stage, attach


class Planner:
    def __init__(self, owner, *, reuse=True):
        self.owner = owner
        self.ticket = owner.lease()
        self.reuse = reuse
        self.previous = None
        self.folds = self.quotes = self.ipc = 0
        self.signature = None
        self.plan = None
        self.prices = {}

    def send(self, raw, estimate, sink):
        if not self.owner.permits(self.ticket, raw):
            raise PermissionError("expired or unrelated archive")
        items = raw["input"]
        require(len(items) == 23 and items[-3].get("role") == "user")
        question = items[-3]
        signature = wire(
            dict(raw, input=items[:-3] + [dict(question, content="")] + items[-2:])
        )
        if self.signature is not None and signature != self.signature:
            raise ValueError("new archive required")
        self.signature = signature
        if not self.reuse:
            self.prices.clear()
            self.plan = None

        width = tokens(LABEL, pack([question]))
        if "full" not in self.prices:
            data = measure(packet(raw, "full", "full", False), "full")
            self.prices["full"] = (data["full_in"] - width, data["full_prefix"])
            self.quotes += 1
        base, full = self.prices["full"]
        limit = estimate.limit(full)
        editions = [
            int(re.search(r"Edition (\d+)", items[4 * i + 2]["output"])[1])
            for i in range(5)
        ]
        ids = retain(question["content"], editions)
        use = False
        # If even a free compact input cannot pay the switch cost, no
        # compact candidate needs to be built. Keep a fresh reference path.
        if (
            self.reuse
            and self.previous == "full"
            and limit is not None
            and not prefer_compact(base + width, 0, full, 0, limit, self.previous)
        ):
            limit = None
        if ids is not None and limit is not None:
            tags = tuple(TAGS[i - 1] for i in ids if i != 1)
            if self.plan is None:
                grant = {"name": SOURCE["name"], "args": items[1]["arguments"]}
                plan, size = proposal(raw, grant)
                require(plan["ids"] == plan["changed"] == TAGS[1:5])
                self.plan = plan["compact"]
                self.folds += 1
                self.ipc += size
            compact = dict(self.plan, input=self.plan["input"][:-3] + items[-3:])
            if tags not in self.prices:
                originals = {k: items[4 * TAGS.index(k) + 2]["output"] for k in tags}
                draft = attach(compact, list(tags), originals, "local")
                data = measure(packet(draft, "new", "selective", False), "new")
                self.prices[tags] = (data["new_in"] - width, data["new_prefix"])
                self.quotes += 1
            short, prefix = self.prices[tags]
            use = prefer_compact(
                base + width,
                short + width,
                full,
                prefix if prefix >= 2048 else 0,
                limit,
                self.previous,
            )
        if use:
            # No Stage or lease is transferred between requests.
            stage = Stage(self.owner, raw, compact, TAGS[1:5])
            stage.send(
                list(tags), lambda body: sink(packet(body, "new", "selective", False))
            )
        else:
            self.owner.write(
                self.ticket,
                raw,
                lambda: sink(packet(deepcopy(raw), "full", "full", False)),
            )
        self.previous = "compact" if use else "full"
        return use
