"""Meter the actual loopback views and matched retry counterfactuals."""

import json
import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .delta_table import ENC, FAULT, MAIN, frames, total, transition
from .variants import verify, version

SETS = {"delta": MAIN, "point": (*FAULT, "auth"), "gate": ("web_notice",)}


def recover_cost(*, ordinary, pinned, alternate, reply):
    """Additional cost relative to a completed unpinned turn, excluding control."""
    require(min(ordinary, pinned, alternate, reply) >= 0)
    return pinned - ordinary, pinned + reply, alternate - ordinary + pinned + reply


def control_size(label, step):
    # Match the JSON serializer of driver.Provider's /local-choice response.
    from .brief_meter import tokens

    return tokens(label, json.dumps(step))


def compare(folder, arm, case, trial):
    from .brief_meter import ENCODERS, charge, length, output, tokens
    from .delta_check import inspect
    from .demand import wire
    from .point import damaged_target, present, request, select

    auth = case == "auth"
    live = arm != "delta"
    old = read(folder / "share.csv")
    previous = None
    turns = 9 if auth else 10
    require(len(old) == turns * 2)
    for q in range(1, turns + 1):
        raw, pairs, sent, events = [
            frames(folder, k, q) for k in ("trace", "pairs", "sent", "events")
        ]
        require(len(raw) == len(pairs) == len(sent) == 2)
        fault = arm == "point" and not auth
        repair = fault and q == 9
        revoke = auth and q in (5, 7)
        status = "denied" if revoke and live else "restored" if repair else ""
        denied = sum(isinstance(e, list) and e[0] == "denied" for e in events)
        require(denied + events.count("granted") == 4)
        actual = json.loads((folder / f"choices{q}").read_text()) if live else None
        if actual:
            require(actual["status"] == status and len(actual["steps"]) == 2)
        packets = []
        checks = []
        for a, b, c in zip(raw, pairs, sent, strict=True):
            old_view = b["legacy"]
            # Unfold only results the native host included. Never price a revoked value.
            approved = {
                **a,
                "input": [
                    y if y.get("output") == "Snapshot unavailable" else x
                    for x, y in zip(a["input"], old_view["input"], strict=True)
                ],
            }
            delta = b["delta"] if live else c
            inspect(a, b, delta, [])
            packets.append([approved, old_view, delta])
            applied = [
                x
                for x in b["ids"]
                if any(
                    t.get("type") == "function_call_output"
                    and t["call_id"] == x
                    and t["output"].startswith('{"from":')
                    for t in c["input"]
                )
            ]
            checks.append(inspect(a, {**b, "ids": applied}, c, []))
        edits, aliases, hidden, eligible = map(sum, zip(*checks, strict=True))
        change = ""
        if not auth:
            latest = sent[1]["input"][-1]["output"]
            doc = json.loads(latest) if case.startswith("json_") else latest
            verify(case, q, doc)
            if isinstance(doc, dict):
                change = transition(previous, doc)
                previous = doc
        if revoke:
            require(sent[1]["input"][-1]["output"] == "Snapshot unavailable")
            if live:
                tag = actual["target"]
                require(
                    any(
                        t.get("call_id") == tag
                        and t.get("output") == "Snapshot unavailable"
                        for t in sent[1]["input"]
                    )
                )
                require(actual["steps"][1][1] is None)
        if repair:
            require(damaged_target(sent[0]) == actual["target"] == pairs[0]["ids"][0])
            require(actual["steps"] == [[2, None], [2, actual["target"]]])
            diff = [
                j
                for j, (x, y) in enumerate(
                    zip(sent[1]["input"], packets[1][2]["input"], strict=True)
                )
                if x != y
            ]
            require(
                len(diff) == 1
                and sent[1]["input"][diff[0]]["call_id"] == actual["target"]
            )
        for row in old[q * 2 - 2 : q * 2]:
            label = row["encoder"]
            require(
                row["case"] == case
                and int(row["trial"]) == trial
                and int(row["q"]) == q
            )
            reply = tokens(label, "OK")
            tail = output(sent[1]["input"][-2], label) + reply
            require(tail == int(row["output"]))
            costs = [[charge(v, label) for v in p] for p in packets]
            full, legacy, delta = [x + y + tail for x, y in zip(*costs, strict=True)]
            require(legacy == int(row["total"]))
            if not auth:
                require(full == int(row["full"]))
            ordinary = [select(p, label)[0] for p in packets]
            # The alternate tokenizer re-prices the same live candidate and applies its own gate.
            idx = ordinary.copy()
            auto = sum(min(x) for x in costs) + tail
            steps = [[i, None] for i in idx]
            tag = None
            if repair:
                tag = actual["target"]
                pin = request("pair", packets[0][0], tag)
                idx[1], check = select(packets[1], label, "pair", pin)
                require(check == tag)
                steps[1] = [idx[1], tag]
            chosen = [
                present(views, *step)
                for views, step in zip(packets, steps, strict=True)
            ]
            if live and label == ENC[0]:
                require(actual["steps"] == steps and sent == chosen)
            for view in chosen:
                require(length(view, ENCODERS[label]) == charge(view, label))
            counted = sum(charge(v, label) for v in chosen) + tail
            control = sum(control_size(label, s) for s in steps)
            base_control = sum(control_size(label, [i, None]) for i in ordinary)
            records = guide = 0
            for v, p in zip(chosen, packets, strict=True):
                bare = {**v, "instructions": p[0].get("instructions")}
                empty = {
                    **bare,
                    "input": [
                        {**x, "output": ""}
                        if x.get("type") == "function_call_output" and x != y
                        else x
                        for x, y in zip(v["input"], p[0]["input"], strict=True)
                    ],
                }
                guide += charge(v, label) - charge(bare, label)
                records += charge(bare, label) - charge(empty, label)
            # These scenarios have the same permissions within the two requests.
            extras = [0, 0, 0]
            controls = [0, 0, 0]
            exposed = not auth and ordinary[0] == 2 and bool(pairs[0]["ids"])
            if exposed:
                second = packets[1]

                def restore(which, first=packets[0][0], second=second, label=label):
                    key = request("pair", first, which)
                    action = select(second, label, "pair", key)
                    body = present(second, *action)
                    require(request("pair", body, which) == key)
                    return charge(body, label), control_size(label, action)

                ids = pairs[0]["ids"]
                cost, ctl = restore(ids[0])
                other, other_ctl = restore(ids[-1])
                # For a sole marker the wrong selection is a no-op, followed by the correct retry.
                empty_ctl = control_size(label, [ordinary[1], None])
                if len(ids) == 1:
                    other, other_ctl = (
                        min(costs[1]),
                        control_size(label, [0, "missing_record"]),
                    )
                extras = recover_cost(
                    ordinary=min(costs[1]), pinned=cost, alternate=other, reply=reply
                )
                controls = [ctl - empty_ctl, ctl, other_ctl - empty_ctl + ctl]
            inline, late, wrong = [
                auto + base_control + x + y
                for x, y in zip(extras, controls, strict=True)
            ]
            if repair:
                require(exposed and inline == counted + control)
            yield {
                "arm": arm,
                "case": case,
                "trial": trial,
                "q": q,
                "encoder": label,
                "version": row["version"],
                "status": status,
                "change": change,
                "full": full,
                "legacy": legacy,
                "delta": delta,
                "auto": auto,
                "restore": counted - auto,
                "control": control,
                "provider": counted,
                "total": counted + control,
                "base": counted - records - guide - tail,
                "records": records,
                "guide": guide,
                "output": tail,
                "whole": delta + (full if repair else 0),
                "late": late if repair else counted + control,
                "wrong": wrong if repair else counted + control,
                "every": inline,
                "serial": late,
                "early_fallback": int(fault and q in (6, 8)),
                "exposed": int(exposed),
                "view_bytes": sum(len(wire(p).encode()) for p in packets),
                "plain": idx.count(0),
                "exact": idx.count(1),
                "shared": idx.count(2),
                "denied": denied,
                "hidden": hidden,
                "edits": edits,
                "aliases": aliases,
                "visible": eligible,
            }


def saving(rows, key, ref="full"):
    baseline = total(rows, ref)
    require(baseline > 0)
    return round(100 * (baseline - total(rows, key)) / baseline, 5)


def collect(root):
    rows = []
    for arm, cases in SETS.items():
        for case in cases:
            for trial in (1, 2, 3):
                folder = Path(f"{arm}-{case}-{trial}")
                rows.extend(compare(folder, arm, case, trial))
            print(arm, case, len(rows), flush=True)
    root.mkdir(parents=True, exist_ok=True)
    save(root / "ledger.csv", rows)


METRICS = (
    "full",
    "legacy",
    "delta",
    "auto",
    "restore",
    "control",
    "provider",
    "total",
    "base",
    "records",
    "guide",
    "output",
    "whole",
    "late",
    "wrong",
    "every",
    "serial",
    "early_fallback",
    "exposed",
    "view_bytes",
    "plain",
    "exact",
    "shared",
    "denied",
    "hidden",
    "edits",
    "aliases",
    "visible",
)


def validate(rows):
    index = {}
    for r in rows:
        key = r["arm"], r["case"], int(r["trial"]), r["encoder"]
        index.setdefault(key, []).append(r)
    require(len(index) == sum(map(len, SETS.values())) * 6)
    for arm, cases in SETS.items():
        for case in cases:
            auth = case == "auth"
            fault = arm == "point" and not auth
            for t in (1, 2, 3):
                for label in ENC:
                    items = index[arm, case, t, label]
                    require(
                        [int(r["q"]) for r in items]
                        == list(range(1, 10 if auth else 11))
                    )
                    for q, r in enumerate(items, 1):
                        v = {k: int(r[k]) for k in METRICS}
                        require(min(v.values()) >= 0)
                        require(v["plain"] + v["exact"] + v["shared"] == 2)
                        require(v["auto"] <= min(v["legacy"], v["full"], v["delta"]))
                        require(
                            v["auto"] + v["restore"]
                            == v["provider"]
                            == sum(v[k] for k in ("base", "records", "guide", "output"))
                        )
                        require(
                            v["provider"] + v["control"] == v["total"]
                            and v["control"] > 0
                        )
                        require(v["provider"] <= v["full"] and v["output"] > 0)
                        require(v["early_fallback"] == int(fault and q in (6, 8)))
                        if v["early_fallback"]:
                            require(v["edits"] == 0 and v["provider"] == v["full"])
                        repair = fault and q == 9
                        require(v["whole"] == v["delta"] + (v["full"] if repair else 0))
                        require(
                            v["denied"] == ({4: 2, 5: 1, 7: 1}.get(q, 0) if auth else 0)
                        )
                        require(
                            v["hidden"] == ({4: 6, 5: 2, 7: 4}.get(q, 0) if auth else 0)
                        )
                        require(
                            v["edits"] + v["aliases"] <= v["visible"] <= 2 * (q - 1)
                        )
                        blocked = arm == "point" and auth and q in (5, 7)
                        require(
                            r["status"]
                            == ("denied" if blocked else "restored" if repair else "")
                        )
                        if repair:
                            require(
                                v["restore"] > 0
                                and v["total"] == v["every"] < v["late"] <= v["wrong"]
                            )
                        else:
                            require(
                                v["restore"] == 0
                                and v["late"] == v["wrong"] == v["total"]
                            )
                        code = 713 if case == "json_shift" else version(q)
                        if auth:
                            code = 867 if q in (4, 5, 6, 8) else 835 if q >= 7 else 713
                        require(int(r["version"]) == code)
                        match = index[arm, case, t, ENC[0]][q - 1]
                        require(
                            all(
                                match[k] == r[k]
                                for k in (
                                    "version",
                                    "change",
                                    "status",
                                    "edits",
                                    "aliases",
                                    "hidden",
                                    "visible",
                                )
                            )
                        )


def summary(rows):
    return {
        "questions": len(rows),
        **{k: total(rows, k) for k in METRICS},
        "net": total(rows, "full") - total(rows, "total"),
        **{
            k + "_pct": saving(rows, k)
            for k in (
                "delta",
                "provider",
                "total",
                "whole",
                "late",
                "wrong",
                "every",
                "serial",
            )
        },
        "vs_delta": saving(rows, "total", "delta"),
        "losses": sum(int(r["total"]) > int(r["full"]) for r in rows),
        "repair_count": sum(r["status"] == "restored" for r in rows),
    }


def export(root):
    rows = read(root / "ledger.csv")
    validate(rows)
    save(
        root / "permissions.csv",
        [r for r in rows if r["case"] == "auth" and r["encoder"] == ENC[0]],
    )
    results = []
    trials = []
    for arm, all_cases in SETS.items():
        cases = [k for k in all_cases if k != "auth"]
        for label in ENC:
            for case in [*cases, "all"]:
                items = [
                    r
                    for r in rows
                    if r["arm"] == arm
                    and r["encoder"] == label
                    and r["case"] in cases
                    and case in ("all", r["case"])
                ]
                fields = {"arm": arm, "case": case, "encoder": label}
                splits = [
                    {
                        **fields,
                        "trial": t,
                        **summary([r for r in items if int(r["trial"]) == t]),
                    }
                    for t in (1, 2, 3)
                ]
                trials.extend(splits)
                results.append(
                    {
                        **fields,
                        **summary(items),
                        "low": min(r["total_pct"] for r in splits),
                        "high": max(r["total_pct"] for r in splits),
                    }
                )
    save(root / "summary.csv", results)
    save(root / "trials.csv", trials)


if __name__ == "__main__":
    dest = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        dest = Path(sys.argv[2])
        collect(dest)
    export(dest)
