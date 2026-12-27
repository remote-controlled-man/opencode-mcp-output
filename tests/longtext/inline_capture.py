"""Rebuild single-slot packets on the paired loopback fixtures. No model calls."""

import json
import re
import subprocess
from pathlib import Path
from time import perf_counter_ns

from .adaptive_table import read, require, save
from .brief_meter import charge, tokens
from .delta_check import inspect
from .delta_table import frames
from .demand import wire
from .recovery_cases import COUNT, host_order, release

LABEL = "o200k_base"


def fixture(path, web):
    first = frames(path, "trace", 1)[1]["input"][-2]
    args = json.loads(first["arguments"])
    if web:
        require(first["name"] == "fetch_fetch" and set(args) == {"url"})
        require(re.fullmatch(r"http://127\.0\.0\.1:\d+/one\.html", args["url"]))
    else:
        require(first["name"] == "vision_ocr_image")
        require(
            args
            == {"path": str(path.absolute() / "docs/one.png"), "languages": ["en-US"]}
        )
    return {"name": first["name"], "args": first["arguments"]}


def verify_frame(raw, grant, n):
    names = {t["name"] for t in raw["tools"] if t["type"] == "function"}
    require(grant["name"] in names)
    calls = [v for v in raw["input"] if v["type"] == "function_call"]
    tags = ["call_mcp_output_probe" + str(j) for j in range(n)]
    require([c["call_id"] for c in calls] == tags)
    for c in calls:
        require(c["name"] == grant["name"] and c["arguments"] == grant["args"])
    return tags


def quote(compact, before, after):
    """Fixture only. With a stable guide the two neighboring keys stay fixed."""
    from .demand import ENCODERS, count
    from .large_run import pack

    require(
        set(before) == {"call_id", "output", "type"}
        and before["type"] == "function_call_output"
    )
    require(dict(before, output=after["output"]) == after)
    enc = ENCODERS[LABEL]
    return compact + count(enc, pack(after)) - count(enc, pack(before))


def price(raw, pair, plan, full, declared):
    body, fixed, changed = plan["compact"], plan["fixed"], plan["changed"]
    ids = plan["ids"]
    times = []
    inspect(raw, dict(pair, ids=ids), body, times)
    slots = [
        j
        for j, (x, y) in enumerate(zip(raw["input"], body["input"], strict=True))
        if x != y
    ]
    require([body["input"][j]["call_id"] for j in slots] == changed)
    mixed = sum('"rows":' in body["input"][j]["output"] for j in slots)
    checks = len(times)
    if fixed:
        require(fixed == restore(raw, body, slots[0]))
        inspect(
            raw, dict(pair, ids=[tag for tag in ids if tag != changed[0]]), fixed, times
        )
    require(bool(fixed) == bool(slots))
    start = perf_counter_ns()
    compact = charge(body, LABEL)
    primary_ns = perf_counter_ns() - start
    controls = [tokens(LABEL, wire({"restore": tag})) for tag in changed]
    require(all(0 < c <= 32 for c in controls))
    # Stress a one-id contract. Reprice every possible replacement, never
    # just the cheapest one. No point enumerating an ineligible stage.
    maximum = full
    start = perf_counter_ns()
    repaired = min(full, charge(fixed, LABEL)) if fixed else full
    fixed_ns = perf_counter_ns() - start
    reserve_ns = fast_ns = priced = 0
    if declared and compact < full:
        require(bool(slots))
        start = perf_counter_ns()
        # Compare every raw price before capping any repair at the full input.
        exact = [charge(restore(raw, body, j), LABEL) for j in slots]
        reserve_ns = perf_counter_ns() - start
        require(repaired == min(full, exact[0]))
        maximum = min(full, max(exact))
        # Removing the last delta also removes the guide. A quote for the
        # result alone would miss that change, so keep whole-packet pricing.
        if (
            len(ids) > 1
            and len(ids) == len(slots)
            and all(
                set(body["input"][j]) == {"call_id", "output", "type"} for j in slots
            )
        ):
            start = perf_counter_ns()
            quotes = [quote(compact, body["input"][j], raw["input"][j]) for j in slots]
            fast_ns = perf_counter_ns() - start
            require(quotes == exact)
            priced = len(slots)
    return {
        "compact": compact,
        "repaired": repaired,
        "maximum": maximum,
        "control": controls[0] if controls else 0,
        "second": controls[1] if len(controls) > 1 and repaired < full else 0,
        "links": len(slots),
        "mixed": mixed,
        "patches": checks,
        "decoded": len(times),
        "decode_ns": sum(n for _, n in times),
        "price_ns": primary_ns,
        "fixed_ns": fixed_ns,
        "priced": priced,
        "reserve_ns": reserve_ns,
        "fast_ns": fast_ns,
        "fold_ms": round(plan["fold_ms"], 5),
        "fix_ms": round(plan["fix_ms"], 5),
    }


def restore(raw, body, j):
    items = body["input"].copy()
    items[j] = raw["input"][j]
    fixed = dict(body, input=items)
    if not any(p.get("output", "").startswith('{"from":') for p in items):
        fixed.pop("instructions", None)
    return fixed


def collect(case):
    web = case == "web_long"
    out = Path("audit")
    folder = out / ("json_spaced" if case == "json_spaced" else "json_long")
    rows = []
    with subprocess.Popen(
        ["node", str(Path(__file__).with_name("inline.mjs"))],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as proc:
        for r in read(folder / "ledger.csv"):
            if r["case"] != case:
                continue
            arm, t, q = r["arm"], int(r["trial"]), int(r["q"])
            path = Path(f"{arm}-{case}-{t}")
            grant = fixture(path, web)
            for i, (raw, pair) in enumerate(
                zip(frames(path, "trace", q), frames(path, "pairs", q), strict=True), 1
            ):
                tags = verify_frame(raw, grant, q + i - 2)
                request = {
                    "raw": raw,
                    "grant": grant,
                    "tags": tags,
                    "session": str(path),
                    "delta": "splice" if web else "ocr",
                }
                proc.stdin.write(json.dumps(request) + "\n")
                proc.stdin.flush()
                plan = json.loads(proc.stdout.readline())
                require(host_order(arm, t, q)["history"] == r[f"history{i}"])
                costs = price(
                    raw, pair, plan, int(r[f"f{i}"]), r[f"history{i}"] == "none"
                )
                if arm == "source_clear" and q == release(t) + 1 and i == 1:
                    for name in ("compact", "fixed"):
                        require(plan[name] is not None)
                        (out / f"{case}-{t}-{name}.json").write_text(
                            json.dumps(plan[name])
                        )
                row = {
                    "arm": arm,
                    "case": case,
                    "trial": t,
                    "q": q,
                    "stage": i,
                    "version": r["version"],
                    "output": r["output"] if i == 2 else 0,
                    "title": r["title_proxy"] if i == 2 else 0,
                    "sent": r["pair"][i - 1],
                }
                for key in (
                    "f",
                    "g",
                    "r",
                    "history",
                    "level",
                    "source",
                    "blocked",
                    "held",
                    "argsOK",
                    "simple",
                    "format",
                ):
                    row[key] = r[f"{key}{i}"]
                rows.append(dict(row, **costs))
        proc.stdin.close()
        require(proc.wait() == 0)
    require(len(rows) == 12 * COUNT)
    save(out / f"{case}.csv", rows)


CASES = ("web_long", "json_long", "json_spaced")


def audit(cases):
    from .host_local import observe_documents
    from .intent_table import collect as baseline
    from .recovery_cases import host_task
    from .recovery_check import check

    def jobs():
        for case in cases:
            arms = (
                ("source_access",)
                if case == "auth"
                else ("source_clear", "source_anon")
            )
            for arm in arms:
                for trial in range(1, 4):
                    yield arm, case, trial

    dest = Path("audit") / cases[0]
    dest.mkdir(parents=True, exist_ok=True)
    baseline(dest, sessions=jobs, task=host_task, count=COUNT)
    check(dest, jobs, primary="auth" in cases)
    observe_documents(dest, jobs)


def delivery(kinds=("compact", "fixed")):
    from .owner_probe import race

    out = Path("audit")
    rows = []
    for case in CASES:
        for t in range(1, 4):
            grant = fixture(Path(f"source_clear-{case}-{t}"), case == "web_long")
            for kind in kinds:
                packet = json.loads((out / f"{case}-{t}-{kind}.json").read_text())
                size = charge(packet, LABEL)
                for mode in (
                    "clean",
                    "missing",
                    "mismatch",
                    "replace",
                    "disconnect",
                    "silent",
                    "detached",
                ):
                    result = race(t, mode, packet=packet, permission=grant, bound=True)
                    rows.append(
                        dict(
                            tool=case,
                            q=release(t) + 1,
                            kind=kind,
                            **result,
                            input_tokens=size * result["received"],
                        )
                    )
    save(out / "delivery.csv", rows)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("audit", "delivery", *CASES))
    step = parser.parse_args().step
    if step == "audit":
        audit(("json_long", "web_long", "auth"))
        audit(("json_spaced",))
    elif step == "delivery":
        delivery()
    else:
        collect(step)
