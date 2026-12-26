"""One-turn budget. The host describes dependency limits, never answer IDs."""

from dataclasses import dataclass
from itertools import accumulate


@dataclass(frozen=True)
class Plan:
    batches: tuple[int, ...]
    estimate: int
    available: int
    take: bool


def decide(full, compact, stages, source, item, balance, cap=8192):
    if any(type(n) is not int or n <= 0 for n in stages) or sum(stages) > 6:
        raise ValueError("Invalid dependency limits")
    width = max(1, cap // max(item, 1))
    batches = tuple(min(width, n - i) for n in stages for i in range(0, n, width))
    estimate = sum(
        compact + source + 256 * j + count * item
        for j, count in enumerate(accumulate(batches), 1)
    )
    gain = 2 * (full - compact)
    available = gain + min(balance // 12, max(gain, 0) // 10)
    take = (
        bool(stages)
        and 0 < item <= cap
        and source > 0
        and gain > 0
        and estimate <= available
    )
    return Plan(batches, estimate, available, take)


def flexible(full, compact, stages, source, item, balance):
    for cap in (8192, 16384, 32768):
        plan = decide(full, compact, stages, source, item, balance, cap)
        if plan.take or cap == 32768 or (plan.batches == tuple(stages) and item <= cap):
            return plan, cap


def dispatch(stages, size, cap=8192):
    for ready in stages:
        group = []
        used = 0
        for ref in ready:
            need = size(ref)
            if group and used + need > cap:
                yield group
                group = []
                used = 0
            group.append(ref)
            used += need
        if group:
            yield group


def cheapest(full, compact, stages, source, item, balance):
    choices = [
        (decide(full, compact, stages, source, item, balance, cap), cap)
        for cap in (8192, 16384, 32768)
        if item <= cap or cap == 32768
    ]
    return min(choices, key=lambda choice: (choice[0].estimate, choice[1]))
