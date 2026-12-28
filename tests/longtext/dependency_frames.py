"""Reprice isolated, authorized frames. Never pass a demand bit to the planner."""

import json
import subprocess
from pathlib import Path
from time import perf_counter_ns

from .adaptive_table import read, require, save
from .batch_frames import control, guided
from .batch_restore import worst
from .brief_meter import charge
from .delta_check import inspect
from .delta_table import frames
from .demand import wire
from .inline_capture import CASES, LABEL, fixture, quote, verify_frame
from .recovery_cases import COUNT, host_order, release


def instruction(arm, t, q, series):
    text = host_order(arm, t, q)["task"]
    if series == "base":
        return text
    zh = t == 2
    if q == 28:
        return text + (
            "按之前的口径附上那几条。" if zh else " Include the usual records."
        )
    if q == 27:
        return text + (
            "另附第2条和最近6条原文。"
            if zh
            else " Include records 2 and the previous 6."
        )
    if q in (8, 12, release(t) + 1, release(t) + 2, 21, 24, 26):
        return text + (
            f"另附第2、{q - 1}条和最近2条原文。"
            if zh
            else f" Include records 2, {q - 1} and the previous 2."
        )
    return text


def exchange(proc, row, message, count):
    line = wire(message).encode() + b"\n"
    proc.stdin.write(line)
    proc.stdin.flush()
    row["bytes"] += len(line)
    for _ in range(count):
        response = proc.stdout.readline()
        row["bytes"] += len(response)
        yield json.loads(response)


def price(proc, raw, meta, users, row):
    q, t, stage = row["q"], row["trial"], row["stage"]
    f = row["f"]
    row.update(
        bytes=0,
        expansion=0,
        retry_us=0,
        guide=0,
        ask=0,
        pair=0,
        next=0,
        one=f,
        two=f,
        first=f,
        decoded=0,
        deltas="",
        quote_us=0,
    )
    (reply,) = exchange(proc, row, dict(meta, raw=raw, users=users), 1)
    body, ids = reply["packet"], reply["ids"]
    row.update(
        why=reply["why"],
        required=len(reply["required"]),
        added=len(reply["added"]),
        links=len(ids),
        plan_us=round(1000 * reply["ms"]),
    )
    times = []
    inspect(raw, {"legacy": raw, "ids": ids}, body, times)
    if reply["why"] in ("known", "edit"):
        expected = set()
        if 4 <= q < release(t) or q in (23, 24):
            expected.add(1)
        if row["series"] == "listed" and q in (
            8,
            12,
            release(t) + 1,
            release(t) + 2,
            21,
            24,
            26,
        ):
            expected.update((2, q - 2, q - 1))
        require(reply["required"] == [meta["tags"][j - 1] for j in sorted(expected)])
        for tag in reply["required"]:
            require(tag not in ids)
    else:
        require(raw == body)
    sample = (
        row["series"] == "listed"
        and row["arm"] == "source_clear"
        and stage == 2
        and q == release(t) + 1
    )
    if not ids:
        require(raw == body and not sample)
        return body, ids
    slots = [j for j, x in enumerate(body["input"]) if x != raw["input"][j]]
    require([body["input"][j]["call_id"] for j in slots] == ids)
    start = perf_counter_ns()
    packet = guided(body, 2)
    first = charge(packet, LABEL)
    if reply["added"]:
        replaced = {x["call_id"]: x for x in reply["replaced"]}
        prior = [
            replaced.get(x.get("call_id"), x)
            if x["type"] == "function_call_output"
            else x
            for x in packet["input"]
        ]
        row["expansion"] = first - charge(dict(packet, input=prior), LABEL)
        require(row["expansion"] > 0)
    costs = [quote(first, body["input"][j], raw["input"][j]) - first for j in slots]
    row["deltas"] = " ".join(map(str, costs))
    order = worst(costs, min(3, len(ids)))
    selected = [ids[i] for i in order]
    row.update(
        first=first,
        guide=first - charge(body, LABEL),
        ask=control(selected[:1]),
        pair=control(selected[:2]),
        next=control(selected[2:3]) if len(ids) > 2 else 0,
        quote_us=(perf_counter_ns() - start) // 1000,
    )
    require(row["guide"] > 0 and all(control([tag]) == row["ask"] for tag in ids))
    groups = [selected[:i] for i in range(1, min(2, len(ids)) + 1)]
    for group, result in zip(
        groups, exchange(proc, row, groups, len(groups)), strict=True
    ):
        fixed = result["packet"]
        row["retry_us"] += round(1000 * result["ms"])
        remaining = [x for x in ids if x not in group]
        if row["added"] + len(group) > 6:
            remaining = []
        inspect(raw, {"legacy": raw, "ids": remaining}, fixed, times)
        if remaining:
            size = charge(guided(fixed, 2), LABEL)
            require(size == first + sum(costs[i] for i in order[: len(group)]))
        else:
            require(fixed == raw)
            size = f
        row["one" if len(group) == 1 else "two"] = min(f, size)
    row["decoded"] = len(times)
    if sample:
        require(row["added"] == 3)
        (Path("audit") / f"{row['case']}-{t}-deps.json").write_text(wire(packet))
    return body, ids


def collect(case, observe=None):
    root = Path("audit")
    folder = root / ("json_spaced" if case == "json_spaced" else "json_long")
    rows = []
    with subprocess.Popen(
        ["node", str(Path(__file__).with_name("dependency.mjs"))],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:
        for r in read(folder / "ledger.csv"):
            if r["case"] != case:
                continue
            arm, t, q = r["arm"], int(r["trial"]), int(r["q"])
            path = Path(f"{arm}-{case}-{t}")
            web = case == "web_long"
            grant = fixture(path, web)
            for stage, raw in enumerate(frames(path, "trace", q), 1):
                tags = verify_frame(raw, grant, q + stage - 2)
                meta = {
                    "tags": tags,
                    "session": str(path),
                    "grant": grant,
                    "delta": "splice" if web else "ocr",
                }
                parts = [
                    v["content"][0] for v in raw["input"] if v.get("role") == "user"
                ]
                for series in ("base", "listed"):
                    users = [instruction(arm, t, i, series) for i in range(1, q + 1)]
                    if series == "base":
                        require([x["text"] for x in parts] == users)
                    else:
                        for part, text in zip(parts, users, strict=True):
                            part["text"] = text
                    row = {
                        "arm": arm,
                        "case": case,
                        "trial": t,
                        "q": q,
                        "stage": stage,
                        "series": series,
                        "version": r["version"],
                        "f": charge(raw, LABEL),
                        "output": int(r["output"]) if stage == 2 else 0,
                        "title": int(r["title_proxy"]) if stage == 2 else 0,
                    }
                    if series == "base":
                        require(row["f"] == int(r[f"f{stage}"]))
                    body, ids = price(proc, raw, meta, users, row)
                    if observe is not None:
                        observe(row, raw, body, ids, grant)
                    rows.append(row)
        proc.stdin.close()
        require(proc.wait() == 0)
    require(len(rows) == 24 * COUNT)
    save(root / f"{case}.csv", rows)


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["delivery"]:
        from .inline_capture import delivery

        delivery(("deps",))
    else:
        require(len(sys.argv) == 2 and sys.argv[1] in CASES)
        collect(sys.argv[1])
