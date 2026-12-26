"""Offline downstream operations on the actual and candidate route frames."""

import json
import re
from pathlib import Path
from statistics import median

from .adaptive_table import require, save
from .delta_check import unpack
from .delta_table import frames
from .variants import TOPICS


def rows(data):
    return [
        (identifier, int(n))
        for identifier, n in re.findall(
            r"At \w+ ([a-zA-Z]), the \w+ record lists (\d+) units", data
        )
    ]


def project(old, now, trial):
    alt = TOPICS[trial - 1][0] in old
    floor = median(v for _, v in rows(old))
    return (
        alt,
        floor,
        "id" if alt else "units",
        [k if alt else v for k, v in rows(now) if v > floor],
    )


def extract(packet, case):
    bases = {}
    results = []
    for i, item in enumerate(packet["input"]):
        if item["type"] != "function_call_output":
            continue
        call = packet["input"][i - 1]
        require(call["call_id"] == item["call_id"])
        text, kind = unpack(
            bases,
            item["call_id"],
            (call["name"], call["arguments"]),
            item["output"],
            [],
        )
        results.append(
            (json.loads(text)["full_text"] if case == "json_shift" else text, kind)
        )
    return results


def evaluate(arm="scope_route"):
    from .source_cases import switch_at

    for case in ("json_shift", "web_clock"):
        for t in (1, 2, 3):
            start = switch_at(arm, t)
            folder = Path(f"{arm}-{case}-{t}")
            for q in range(start, 17):
                ref = frames(folder, "trace", q)[-1]
                real = frames(folder, "sent", q)[-1]
                alt = frames(folder, "pairs", q)[-1]["delta"]
                old, now = extract(ref, case)[-2:]
                site, floor, key, answer = project(old[0], now[0], t)
                require(site == ((q - start) % 2 == 0) and len(answer) > 0)
                n = (9, 12, 15)[t % 3 if site else t - 1]
                prev = (9, 12, 15)[t % 3 if q > start and not site else t - 1]
                require(len(rows(old[0])) == prev and len(rows(now[0])) == n)
                require(floor == 21 + 3 * (prev + 1) / 2)
                row = {
                    "case": case,
                    "trial": t,
                    "q": q,
                    "alternate": int(site),
                    "threshold": floor,
                    "column": key,
                    "matches": len(answer),
                    "identifier_drift": sum(
                        k != chr(65 + i) for i, (k, _) in enumerate(rows(now[0]))
                    ),
                }
                for name, packet in [("sent", real), ("candidate", alt)]:
                    a, b = extract(packet, case)[-2:]
                    require(project(a[0], b[0], t) == (site, floor, key, answer))
                    row[name + "_prior_delta"] = int(a[1] != "original")
                    row[name + "_equal"] = 1
                yield row


if __name__ == "__main__":
    save("results/downstream.csv", list(evaluate()))
