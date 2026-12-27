"""Local-only multi-slot trials against audited OpenCode frames."""

import json
import random
import subprocess
from pathlib import Path
from time import perf_counter_ns

from .adaptive_table import read, require, save
from .batch_restore import WIDTHS, worst
from .brief_meter import charge, tokens
from .delta_check import inspect
from .delta_table import frames
from .demand import wire
from .inline_capture import CASES, LABEL, fixture, quote, verify_frame
from .recovery_cases import COUNT, release


def guided(packet, k):
    text = f"For missing historical originals, return one restore list of up to {k} changed call IDs together. Include every needed ID."
    return dict(packet, instructions=packet["instructions"] + "\n" + text)


def control(ids):
    cost = tokens(LABEL, wire({"restore": ids}))
    require(0 < cost <= 32 * (len(ids) if isinstance(ids, list) else 1))
    return cost


def candidates(row, raw, pair, request, proc):
    # Only the host's declared windows need batch candidates. All other
    # frames were validated by the preceding full audit.
    f = int(row["f"])
    row.update(
        compact=f,
        guide=0,
        maximum=f,
        repaired=f,
        control=0,
        second=0,
        links=0,
        deltas="",
        decoded=0,
        fold_ms=0,
        quote_ns=0,
        ipc_bytes=0,
    )
    for k in WIDTHS:
        row.update(
            {
                f"b{k}": f,
                f"max{k}": f,
                f"ask{k}": 0,
                f"more{k}": 0,
                f"maxask{k}": 0,
                f"fix_ms{k}": 0,
                f"positions{k}": "",
                f"largest{k}": "",
            }
        )
    if row["history"] != "none":
        return

    def send(data):
        msg = wire(data).encode() + b"\n"
        proc.stdin.write(msg)
        proc.stdin.flush()
        row["ipc_bytes"] += len(msg)

    def receive():
        data = proc.stdout.readline()
        row["ipc_bytes"] += len(data)
        return json.loads(data)

    send(request)
    reply = receive()
    body, ids = reply["compact"], reply["ids"]
    slots = [
        i
        for i, (x, y) in enumerate(zip(raw["input"], body["input"], strict=True))
        if x != y
    ]
    require(ids == reply["changed"] == [raw["input"][i]["call_id"] for i in slots])
    require(len(ids) > max(WIDTHS))
    times = []
    inspect(raw, dict(pair, ids=ids), body, times)
    compact = charge(body, LABEL)
    guides = {charge(guided(body, k), LABEL) - compact for k in WIDTHS}
    require(len(guides) == 1 and min(guides) > 0)
    guide = guides.pop()
    start = perf_counter_ns()
    deltas = [
        quote(compact, body["input"][i], raw["input"][i]) - compact for i in slots
    ]
    order = list(range(len(ids)))
    random.Random(100000 * row["trial"] + 10 * row["q"] + row["stage"]).shuffle(order)
    groups = [order[:1]]
    for k in WIDTHS:
        groups.extend([order[:k], worst(deltas, k)])
    row["quote_ns"] = perf_counter_ns() - start
    selectors = [[ids[j] for j in group] for group in groups]
    send(selectors)
    row.update(
        compact=compact,
        guide=guide,
        fold_ms=reply["fold_ms"],
        links=len(ids),
        deltas="-".join(map(str, deltas)),
        control=control(ids[order[0]]),
        second=control(ids[order[1]]),
        maximum=min(f, compact + max(deltas)),
    )
    for n, (group, selected) in enumerate(zip(groups, selectors, strict=True)):
        fixed = receive()
        packet = fixed["fixed"]
        remaining = [tag for tag in ids if tag not in selected]
        inspect(raw, dict(pair, ids=remaining), packet, times)
        require(all(packet["input"][slots[j]] == raw["input"][slots[j]] for j in group))
        require(
            all(
                packet["input"][slots[j]] == body["input"][slots[j]]
                for j in range(len(ids))
                if j not in group
            )
        )
        price = charge(packet, LABEL)
        require(price == compact + sum(deltas[j] for j in group))
        if n == 0:
            row["repaired"] = min(f, price)
            continue
        k = len(group)
        priced = guided(packet, k)
        require(charge(priced, LABEL) == price + guide)
        key = "-".join(map(str, group))
        if n % 2:
            # Instrument the in-cap split controls (1+1, 2+2, 4+2).
            if k == 2:
                require(
                    control(selected[:1])
                    == control(selected[1:])
                    == control([ids[order[k]]])
                )
            else:
                require(control(selected[-2:]) == row["ask2"])
            row.update(
                {
                    f"b{k}": price,
                    f"ask{k}": control(selected),
                    f"more{k}": control([ids[order[k]]]),
                    f"fix_ms{k}": fixed["fix_ms"],
                    f"positions{k}": key,
                }
            )
            if (
                row["arm"] == "source_clear"
                and row["stage"] == 1
                and row["q"] == release(row["trial"]) + 1
            ):
                path = Path("audit") / f"{row['case']}-{row['trial']}-batch{k}.json"
                path.write_text(json.dumps(priced))
        else:
            row.update(
                {f"max{k}": price, f"maxask{k}": control(selected), f"largest{k}": key}
            )
            require(row[f"b{k}"] <= price)
    row["decoded"] = len(times)


def collect(case):
    root = Path("audit")
    folder = root / ("json_spaced" if case == "json_spaced" else "json_long")
    rows = []
    with subprocess.Popen(
        ["node", str(Path(__file__).with_name("inline.mjs"))],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:
        for r in read(folder / "ledger.csv"):
            if case != r["case"]:
                continue
            arm, t, q = r["arm"], int(r["trial"]), int(r["q"])
            path = Path(f"{arm}-{case}-{t}")
            web = case == "web_long"
            grant = fixture(path, web)
            for stage, (raw, pair) in enumerate(
                zip(frames(path, "trace", q), frames(path, "pairs", q), strict=True), 1
            ):
                tags = verify_frame(raw, grant, q + stage - 2)
                request = {
                    "raw": raw,
                    "grant": grant,
                    "tags": tags,
                    "session": str(path),
                    "delta": "splice" if web else "ocr",
                    "batch": [1, *(k for k in WIDTHS for _ in range(2))],
                }
                row = {
                    "arm": arm,
                    "case": case,
                    "trial": t,
                    "q": q,
                    "stage": stage,
                    "version": r["version"],
                    "output": r["output"] if stage == 2 else 0,
                    "title": r["title_proxy"] if stage == 2 else 0,
                }
                for key in (
                    "f",
                    "history",
                    "level",
                    "source",
                    "blocked",
                    "held",
                    "argsOK",
                    "simple",
                    "format",
                ):
                    row[key] = r[f"{key}{stage}"]
                candidates(row, raw, pair, request, proc)
                rows.append(row)
        proc.stdin.close()
        require(proc.wait() == 0)
    require(len(rows) == 12 * COUNT)
    save(root / f"{case}.csv", rows)


if __name__ == "__main__":
    import sys

    if sys.argv[1:] == ["delivery"]:
        from .inline_capture import delivery

        delivery(tuple(f"batch{k}" for k in WIDTHS))
    else:
        require(len(sys.argv) == 2 and sys.argv[1] in CASES)
        collect(sys.argv[1])
