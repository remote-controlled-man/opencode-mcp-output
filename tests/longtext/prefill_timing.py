"""Time paired local preparation. Check the serialized sends outside the timers."""

from contextlib import chdir
from time import perf_counter_ns

from .adaptive_table import require, save
from .brief_meter import chunk, tokens
from .demand import wire
from .prefill_backtest import route, schedules
from .prefill_calibration import ROOT, trained
from .prefill_fast import Planner
from .prefill_guard_cases import NEW, REGRESSION
from .prefill_guard_replay import fixture, host, measure
from .prefill_guard_table import load


def compare(kind, trial, tasks, prior, shares, ledger=None):
    inputs = [fixture(task, kind, trial) for task in tasks]
    result = {}
    baseline = None
    for reuse in (False, True) if trial % 2 else (True, False):
        owner = host(kind)
        chunk.cache_clear()
        tokens.cache_clear()
        estimate = prior
        packets = []
        decisions = []
        planner = Planner(owner, reuse=reuse)
        try:
            start = perf_counter_ns()
            for raw, share in zip(inputs, [0, *shares], strict=True):
                previous = planner.previous
                use = planner.send(raw, estimate, packets.append)
                decisions.append(use)
                if (
                    not use
                    and previous == "full"
                    and estimate.limit(planner.prices["full"][1]) is not None
                ):
                    estimate = estimate.observe(share)
            elapsed = (perf_counter_ns() - start) // 1000
        finally:
            owner.revoke()
        key = "reuse" if reuse else "fresh"
        result.update(
            {
                key + "_us": elapsed,
                key + "_folds": planner.folds,
                key + "_quotes": planner.quotes,
                key + "_ipc": planner.ipc,
            }
        )
        if baseline is None:
            baseline = wire(packets)
        else:
            require(baseline == wire(packets))
    if ledger is not None:
        planned = route(ledger, shares, prior, "adaptive")
        for r, use, pkt in zip(planned, decisions, packets, strict=True):
            arm = "new" if use else "full"
            counts = measure(pkt, arm)
            require(
                use == r["choose0"]
                and all(
                    counts[arm + k] == r[arm + k] for k in ("_in", "_prefix", "_bytes")
                )
            )
    result["compact"] = sum(decisions)
    return result


def timing():
    with chdir(ROOT / "docs/guarded-prefill"):
        ledger = load()
    tasks = {t.label: t for t in REGRESSION + NEW}
    prior = trained()
    for i in (1, 2, 3):
        for name, windows in schedules(i):
            if name not in ("transfer", "cold"):
                continue
            for kind in ("long", "extended"):
                rows = [r for r in ledger if r["kind"] == kind and r["trial"] == i]
                values = compare(
                    kind, i, [tasks[r["label"]] for r in rows], prior, windows[0], rows
                )
                yield {
                    "mode": name,
                    "trial": i,
                    "kind": kind,
                    "questions": len(rows),
                    **values,
                }


if __name__ == "__main__":
    save("timing.csv", list(timing()))
