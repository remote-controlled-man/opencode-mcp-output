"""Test-only policy for independent sessions with trusted scope metadata."""

import json
from collections import deque

from .catalog import retained
from .demand import wire
from .discovery import LOADER, index, load
from .measure import check


class History:
    def __init__(self):
        self.names = deque(maxlen=8)
        self.key = None

    def success(self, name):
        if self.key and name in self.key[1]:
            self.names.append(name)

    def choose(self, scope, frame, roster, policy):
        pool = frozenset(roster)
        if (
            not isinstance(scope, tuple)
            or len(scope) != 4
            or not all(scope)
            or frame.get("tool_choice", "auto") != "auto"
            or retained(frame) is None
            or LOADER in {t["name"] for t in frame["tools"]}
            or not pool <= {t["name"] for t in frame["tools"] if t["type"] == "function"}
        ):
            self.key = None
            self.names.clear()
            return None
        key = (scope, pool, json.dumps(frame["tools"], sort_keys=True))
        if key != self.key:
            self.names.clear()
            self.key = key
        active = set(self.names)
        if policy == "repeat8" and len(active) == len(self.names):
            return None
        return active


def sequence(names, trial):
    from random import Random

    rng = Random(73100 + len(names) * 100 + trial)
    order = rng.sample(names, len(names))
    a, b = order[:2], order[2:4]
    for i in range(60):
        yield "cycle", order[i % len(names)]
    for phase in ("hot", "jump", "drift", "diffuse", "return"):
        for i in range(60):
            if phase == "diffuse":
                if i % len(names) == 0:
                    shuffled = rng.sample(order, len(names))
                yield phase, shuffled[i % len(names)]
                continue
            group = b if phase == "jump" or (phase == "drift" and rng.random() > i / 59) else a
            tail = [n for n in order if n not in group]
            yield phase, rng.choice(group if rng.random() < 0.8 else tail)


def view(host, pool, keep):
    if keep is None:
        return host
    pinned = {t["name"] for t in host["tools"]} - set(pool)
    return index(host, broad=True, loaded=pinned | keep)


def plan(host, pool, keep, pairs, target, error):
    """Replay the loader only against the filtered host frame for this question."""
    known = {t["name"]: t for t in host["tools"]}
    check(target in pool and set(pool) <= known.keys(), "Unknown or revoked tool")
    current = view(host, pool, keep)
    history = host["input"].copy()

    def step(stage, pair):
        call = pair[0]
        output = {k: call[k] for k in ("type", "name", "arguments", "call_id")}
        check(call["call_id"] == pair[1]["call_id"], "Unpaired receipt")
        frame = dict(current, input=history.copy())
        history.extend(pair)
        return stage, frame, wire(output)

    if known[target] not in current["tools"]:
        hidden = [n for n in pool if n != target and known[n] not in current["tools"]]
        wrong = min(hidden, key=lambda n: n.partition("_")[0] != target.partition("_")[0], default=None)
        loaded = (known.keys() - set(pool)) | keep
        for name in [wrong, target] if wrong and error != "clean" else [target]:
            result = load(host, name, broad=True, loaded=loaded)
            yield step("load", result["input"][-2:])
            loaded.add(name)
            current = dict(result, input=host["input"])
            check(known[name] in current["tools"], "Definition not restored")
            if name != target and error == "execute":
                pair = [dict(item, call_id="call_wrong") for item in pairs[name]]
                pair[0].pop("id", None)
                pair[0]["id"] = "fc_call_wrong"
                yield step("wrong", pair)
    check(known[target] in current["tools"], "Target unavailable")
    yield step("source", pairs[target])
    yield "answer", dict(current, input=history), "OK"
