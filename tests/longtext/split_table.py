"""Independent paired replay from ledger.csv. No tokenizer or network for export."""

import math
import sys
from pathlib import Path

from .adaptive_table import require
from .confidence_table import collect
from .confidence_table import export as tables
from .confidence_table import groups as sessions
from .confidence_table import simulate as previous
from .split_cases import ARMS, LANG, task

# Half units. The split policy sets aside two initial full inputs for retries.
RESERVES = {"zero": 0, "one": 2, "half_more": 3, "split": 4}
POLICIES = (*RESERVES, "risk", "confidence", "strict", "oracle")


def groups():
    yield from sessions(ARMS)


def simulate(rows, policy, *, dynamic=False):
    require(policy in POLICIES)
    if policy not in RESERVES:
        return previous(rows, policy)
    trace = []
    credit = seed = reserve = misses = resume = 0
    for r in rows:
        q = int(r["q"])
        step = {"q": q, "pair": "", "net": 0, "extra": 0, "replays": 0, "lost": 0}
        for i in (1, 2):
            full, gain = int(r[f"f{i}"]), int(r[f"g{i}"])
            worst = full + 33 - gain
            can_borrow = (
                dynamic
                and seed
                and not misses
                and int(r[f"released{i}"])
                and gain * 8 >= full
            )
            cover = reserve if misses else (seed or full + 33) + credit
            advance = min(2 * seed, max(0, worst - cover)) if can_borrow else 0
            if not gain:
                reason = "plain"
            elif misses >= 3:
                reason = "stop"
            elif resume and (i == 2 or q < resume):
                reason = "pause"
            elif r[f"level{i}"] != "high":
                reason = "uncertain"
            elif resume and gain * 8 < full:
                reason = "price"
            elif worst > cover + advance:
                reason = "cover"
            else:
                reason = "probe" if resume else "eligible"
            shared = reason in ("probe", "eligible")
            # Only now reveal the demand label to charge the action.
            need = int(r[f"need{i}"])
            fee = int(r[f"r{i}"]) if shared and need else 0
            require(not (need and shared) or 0 < fee <= full + 33)
            delta = gain * shared - fee
            credit += delta
            if shared and not seed:
                seed = full + 33
            if misses:
                reserve += delta
            elif fee:
                reserve = seed * RESERVES[policy] // 2 + max(0, credit)
                if dynamic:
                    reserve = min(reserve, 3 * seed + credit)
            require(credit >= -seed - seed * RESERVES[policy] // 2 and reserve >= 0)
            if fee:
                misses += 1
                resume = q + 1 + min(8, max(2, math.ceil(-delta / gain)))
            elif shared:
                resume = 0
            step["net"] += delta
            step["extra"] += fee
            step["replays"] += int(fee > 0)
            step["lost"] += gain if not shared and not need else 0
            step["pair"] += str(int(shared))
            step[f"reason{i}"] = reason
            step[f"credit{i}"] = credit
            step[f"seed{i}"] = seed
            step[f"reserve{i}"] = reserve
            if dynamic:
                step[f"advance{i}"] = advance if shared else 0
        trace.append(step)
    return trace


def export(dest):
    tables(
        dest,
        arms=ARMS,
        lang=LANG,
        expected=task,
        variants=POLICIES,
        run=simulate,
        live="split",
    )


if __name__ == "__main__":
    dest = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        dest = Path(sys.argv[2])
        dest.mkdir(exist_ok=True, parents=True)
        collect(dest, sessions=groups, task=task)
    export(dest)
