"""A per-dialogue decision. No signal about the next read enters choose()."""

from collections import deque
from math import ceil


class Gate:
    def __init__(self, policy):
        self.policy = policy
        self.high = 0
        self.observed = deque(maxlen=8)
        self.balance = 0
        self.wait = 0
        self.gap = 6
        self.probe = False

    def choose(self, full, brief):
        self.probe = False
        self.unit = brief + 3 * self.high + 256
        self.benefit = 2 * (full - brief)
        self.risk = 1.0
        if self.policy != "one" and self.observed:
            counts, spend = zip(*self.observed, strict=True)
            self.risk = 0.25 + max(sum(counts), sum(spend)) / len(counts)
        self.reserve = 0
        if self.policy == "inline":
            return False
        if self.policy == "always":
            return True
        reserve = {"protected": 2, "three": 3, "two_retry": 2, "three_retry": 3}.get(
            self.policy
        )
        if self.policy in ("budget_retry", "inline_retry", "six_retry"):
            recent = list(self.observed)[-4:]
            reserve = max(
                [3 - len(recent) // 2] + [max(n, ceil(cost)) for n, cost in recent]
            )
        if self.policy == "six_retry":
            reserve = max(6, reserve)
        self.reserve = reserve or 0
        if reserve and self.balance + self.benefit < reserve * self.unit:
            return False
        if self.benefit > self.risk * self.unit:
            return True
        self.probe = (
            self.policy.endswith("retry")
            and bool(self.observed)
            and self.wait >= self.gap
            and self.benefit > self.unit
        )
        return self.probe

    def observe(self, source, compressed, reads, extra, saved):
        self.high = max(self.high, source)
        self.balance += saved
        if not compressed:
            if self.observed:
                self.wait += 1
            return
        if saved <= 0 and (self.probe or self.wait > 0):
            self.gap = min(24, 2 * self.gap)
        elif saved > 0:
            self.gap = 6
        self.wait = 0
        if saved > 0 and self.probe:
            self.observed.clear()
        self.observed.append((reads, extra / self.unit))
