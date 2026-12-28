"""Calibrate a within-dialogue prefix proxy from archived usage only."""

import json
from dataclasses import dataclass, replace
from pathlib import Path

from .adaptive_table import require
from .prefill_guard import eligible

ROOT = Path(__file__).resolve().parents[2]
FIT = ("history", "versions")
TEST = ("decisions", "hybrid", "native", "prefix")


def observations(record):
    require(record["live"] is True)
    previous = None
    for turn in record["turns"]:
        for step in turn["steps"]:
            require(
                step["status"] == "completed"
                and step["model"] == "gpt-5.5-2026-04-23"
                and step["tier"] == "default"
                and 0 <= step["cached"] <= step["input"]
                and step["input"] > 0
            )
            if previous and previous["catalog"] == step["catalog"]:
                yield previous["input"], step["cached"]
            previous = step


@dataclass(frozen=True)
class Estimate:
    low: int
    high: int
    mean: float
    error: float

    def limit(self, prefix):
        if not self.low <= prefix <= self.high:
            return None
        return min(1.0, self.mean + self.error)

    def observe(self, share):
        require(0 <= share <= 1)
        return replace(
            self,
            mean=0.8 * self.mean + 0.2 * share,
            error=0.8 * self.error + 0.2 * abs(share - self.mean),
        )


def fit(pairs):
    bounded = [(n, min(c, n)) for n, c in pairs]
    require(bounded and all(0 <= c <= n and n > 0 for n, c in bounded))
    sizes = [n for n, c in bounded]
    mean = sum(c for n, c in bounded) / sum(sizes)
    return Estimate(
        min(sizes),
        max(sizes),
        mean,
        sum(abs(c - mean * n) for n, c in bounded) / sum(sizes),
    )


def dialogues(study):
    with (ROOT / "evidence" / f"{study}.jsonl").open() as log:
        for line in log:
            key, record = json.loads(line)
            pairs = list(observations(record))
            count = sum(len(t["steps"]) for t in record["turns"])
            yield int(key.split(".")[0]), pairs, count - 1 - len(pairs)


def trained():
    return fit(
        pair for name in FIT for _, pairs, _ in dialogues(name) for pair in pairs
    )


def score(prior):
    for name in TEST:
        n = prior_tokens = cached = over = changed = 0
        base = frozen = dynamic = margin = 0
        for _, pairs, skipped in dialogues(name):
            changed += skipped
            estimate = prior
            for size, actual in pairs:
                n += 1
                over += actual > size
                prior_tokens += size
                cached += actual
                base += abs(eligible(size) - actual)
                frozen += abs(prior.mean * size - actual)
                dynamic += abs(estimate.mean * size - actual)
                margin += max(0, actual - estimate.limit(size) * size)
                estimate = estimate.observe(min(1, actual / size))
        yield {
            "study": name,
            "n": n,
            "changed": changed,
            "over": over,
            "prior_input": prior_tokens,
            "cached": cached,
            "old_mae": round(base / n, 2),
            "frozen_mae": round(frozen / n, 2),
            "online_mae": round(dynamic / n, 2),
            "uncovered_per_step": round(margin / n, 2),
        }
