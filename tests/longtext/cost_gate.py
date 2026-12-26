"""Causal cost policies for the isolated large-catalog harness only."""

from collections import deque
from random import Random

from .large_catalog import History, sequence


def schedule(names, trial):
    if trial <= 3:
        yield from sequence(names, trial)
        return
    rng = Random(174000 + len(names) * 100 + trial - 3)
    order = rng.sample(names, len(names))
    for phase in ("cold", "pair", "shuffle", "trio", "uniform", "again"):
        if phase in ("cold", "shuffle"):
            for _ in range(60 // len(names)):
                for name in rng.sample(names, len(names)):
                    yield phase, name
            continue
        favorites, rate = (order[2:5], 0.7) if phase == "trio" else (order[:2], 0.9)
        tail = [n for n in names if n not in favorites]
        for _ in range(60):
            choices = names if phase == "uniform" else (favorites if rng.random() < rate else tail)
            yield phase, rng.choice(choices)


class Gate(History):
    def __init__(self, policy):
        super().__init__()
        self.policy = policy
        self.observations = deque(maxlen=8)

    def choose(self, scope, host, pool, full, trim):
        prior = self.key
        keep = super().choose(scope, host, pool, "repeat8")
        if prior != self.key:
            self.observations.clear()
        misses = [m for m, _ in self.observations]
        paid = [p for _, p in self.observations if p]
        self.risk = (sum(misses) + 1) / (len(misses) + 2)
        self.cost = (full + sum(paid)) / (1 + len(paid))
        if self.policy == "full":
            return None
        if self.policy == "repeat8":
            return keep
        if self.policy == "reserve":
            self.risk = max(self.risk, 0.25, sum(misses[-4:]) / 4)
            self.cost = max(self.cost, full)
        if keep is None or len(misses) < 8 or 2 * (full - trim) <= self.risk * self.cost:
            return None
        return keep

    def record(self, target, paid=0, wrong=()):
        if self.key and target in self.key[1]:
            self.observations.append((target not in self.names, paid))
            for name in wrong:
                self.success(name)
            self.success(target)
