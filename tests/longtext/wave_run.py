"""Run preflight decisions on OpenCode Direct before any candidates are requested."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tests import driver

from .adaptive_table import save
from .brief_cli import NAME, PDF, TEXT, changes, install, s, turn, update
from .brief_meter import ENCODERS, charge, clean, length, price, tokens, wire
from .measure import check
from .waves import cheapest, decide, dispatch, flexible

SHAPES = {"s4": (2, 2, 1, 1), "s5": (2, 1, 1, 1, 1), "s6": (1,) * 6, "flat": (6,)}
CASES = (*SHAPES, "ordinary", "wide6", "drift", "opaque", "wideflat", "wallet", "cash")
LABEL = "o200k_base"
EXTRA = {
    "flexflat": "flat",
    "flexwide": "wideflat",
    "flexdrift": "drift",
    "force5": "s5",
    "force6": "s6",
    "bestflat": "flat",
    "bestwide": "wideflat",
    "bestdrift": "drift",
}


def shape(case, q):
    if case in ("wallet", "cash"):
        return SHAPES["s6" if q <= 40 else "flat" if q <= 50 else "s4"]
    if case in SHAPES:
        return SHAPES[case]
    if case == "ordinary":
        return (2,)
    if case in ("wide6", "wideflat"):
        return SHAPES["s6" if case == "wide6" else "flat"]
    return SHAPES[("flat", "s6", "s4", "flat", "s5", "s6")[(q - 1) // 10]]


def candidates(case, q, stages):
    # The script, not the controller, owns the answers. A new stage is
    # requested only once the previous response is validated by turn().
    if case == "ordinary":
        yield changes(q, 1)[0]
        return
    plan = [
        "invalid-snapshot",
        q - 2,
        "invalid-snapshot",
        q - 3,
        "invalid-snapshot",
        q - 11,
    ]
    offset = 0
    for count in stages:
        yield plan[offset : offset + count]
        offset += count


def run(dest, case, trial):
    scenario = EXTRA.get(case, case)
    check(scenario in CASES, "Unknown scenario")
    driver.check_version()
    dest.mkdir()
    root = (dest / "fixture").resolve()
    s.prepare(root)
    plugin = (dest / "plugin").resolve()
    install(plugin)
    past = []
    sizes = []
    deltas = []
    balance = 0
    with patch.dict(os.environ, PLUGIN_DIR=str(plugin)), TemporaryDirectory() as home:
        for q in range(1, 91 if case == "s6" else 61):
            version = 500 + q
            scale = (
                2
                if scenario.startswith("wide")
                or (scenario in ("drift", "opaque") and (q - 1) // 10 % 2)
                else 1
            )
            update(root, version, scale)
            name = TEXT if q % 2 else PDF
            deny = [NAME] if q == 35 else []
            decisions = []
            reads = []
            sent = []
            stages = shape(scenario, q)
            limit = (1,) * 6 if case == "opaque" else stages
            high = max(deltas[-8:], default=0)
            item = max(sizes, default=0)

            def choose(
                views,
                decisions=decisions,
                block=bool(deny) or q < 11,
                high=high,
                item=item,
                limit=limit,
                credit=0 if case == "cash" else balance,
                q=q,
            ):
                check(not decisions, "Duplicate choice")
                full, compact = views
                check(
                    [t for t in compact["tools"] if t["name"] != NAME] == full["tools"],
                    "Tools changed",
                )
                a = charge(clean(full), LABEL)
                b = charge(compact, LABEL)
                if case.startswith(("flex", "best")):
                    choose_cap = cheapest if case.startswith("best") else flexible
                    plan, cap = choose_cap(a, b, limit, high, item, credit)
                else:
                    plan = decide(a, b, limit, high, item, credit)
                    cap = 8192
                use = (q == 60 if case.startswith("force") else plan.take) and not block
                decisions.append(
                    (a, b, plan, use, b if use else charge(full, LABEL), cap)
                )
                return use

            def schedule(
                decisions=decisions, case=case, q=q, stages=stages, item=item, sent=sent
            ):
                if not decisions[0][3]:
                    return
                # The same authorization scope is fixed in these trials. A
                # missing reference is still sent and reserves a full slot.
                for group in dispatch(
                    candidates(case, q, stages),
                    lambda idx: sizes[idx] if isinstance(idx, int) else item,
                    cap=decisions[0][5],
                ):
                    sent.append(len(group))
                    yield group

            record, _ = turn(
                home,
                root,
                q - 1,
                name,
                version,
                past,
                reads,
                deny,
                decide=choose,
                inline=True,
                width=6,
                schedule=schedule(),
            )
            [(a, b, choice, active, first, cap)] = decisions
            raw, actual = zip(*record["steps"], strict=True)
            ctrl = [clean(f) for f in raw[:2]]
            check(
                charge(actual[0], LABEL) == first and charge(ctrl[0], LABEL) == a,
                "Mismatched first request",
            )
            if not active:
                check([clean(f) for f in actual] == ctrl, "Full fallback changed")
            for f in (*actual, *ctrl):
                check(
                    charge(f, LABEL) == length(f, ENCODERS[LABEL]), "Tokenizer mismatch"
                )
            expected = (
                [ref for stage in candidates(case, q, stages) for ref in stage]
                if active
                else []
            )
            check(
                reads == expected and len(actual) == 2 + len(sent),
                "Unexpected selection",
            )
            targets = record["read"]
            costs = price(actual, [0] * len(sent), LABEL)
            extra = sum(costs.pop(k) for k in ("correct", "wrong", "invalid"))
            full = price(ctrl, [], LABEL)["total"]
            balance += full - costs["total"]
            deltas.append(charge(ctrl[1], LABEL) - a)
            sizes.append(tokens(LABEL, wire(wire([past[-1][1]]))))
            print(case, trial, q, active, sent, balance, flush=True)
            yield dict(
                case=case,
                trial=trial,
                q=q,
                scale=scale,
                stages=wire(stages),
                limits=wire(limit),
                source=high,
                item=item,
                delta=deltas[-1],
                size=sizes[-1],
                base=a,
                compact=b,
                available=choice.available,
                estimate=choice.estimate,
                forecast=wire(choice.batches),
                active=int(active),
                blocked=int(bool(deny)),
                reads=wire(targets),
                groups=wire(sent),
                steps=len(actual),
                full=full,
                **costs,
                extra=extra,
                balance=balance,
                cap=cap,
            )


if __name__ == "__main__":
    case = sys.argv[1]
    trial = int(sys.argv[2])
    dest = Path(f"{case}-{trial}")
    save(dest / "cost.csv", list(run(dest, case, trial)))
