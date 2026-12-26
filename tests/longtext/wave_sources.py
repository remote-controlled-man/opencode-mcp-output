"""Verify source versions and price exact matches and a possible extra explanation."""

import json
from pathlib import Path

from .adaptive_table import read, require, save
from .variants import CASES, verify, version

ENCODERS = ("o200k_base", "cl100k_base")


def collect():
    from .adaptive_run import share
    from .brief_meter import charge

    for case in CASES:
        for trial in (1, 2, 3):
            base = Path(f"source-{case}-{trial}")
            previous = []
            rows = read(base / "share.csv")
            for q in range(1, 11):
                raw = [
                    json.loads(line)
                    for line in (base / f"trace{q}").read_text().splitlines()
                ]
                events = [
                    json.loads(line)
                    for line in (base / f"events{q}").read_text().splitlines()
                ]
                require(len(raw) == 2 and events.count("granted") == 4)
                ids = {
                    p["call_id"]
                    for p in raw[0]["input"]
                    if p.get("type") == "function_call_output"
                }
                require(len(ids) == q - 1)
                output = raw[1]["input"][-1]["output"]
                structured = case.startswith("json_")
                verify(case, q, json.loads(output) if structured else output)
                source_text = json.loads(output)["full_text"] if structured else output
                if case == "web_hidden":
                    require("<!--" not in output and "render " not in output)
                if case == "web_revision":
                    require("Field notes" in output)
                same = output in [x[0] for x in previous]
                same_text = source_text in [x[1] for x in previous]
                previous.append((output, source_text))
                guide = "For historical tool results, identical_text_from points to the exact earlier output by call_id in this request. Always use a fresh tool call for current data."
                if structured:
                    guide += " For same_json_from use that earlier JSON, order each object's keys by the matching key_order set and serialize with indent 2. Keep arrays in order."
                for row in rows[2 * q - 2 : 2 * q]:
                    require(
                        row["case"] == case
                        and int(row["q"]) == q
                        and int(row["trial"]) == trial
                    )
                    require(int(row["chars"]) == len(output))
                    enc = row["encoder"]
                    full = sum(charge(f, enc) for f in raw)
                    require(full + int(row["output"]) == int(row["full"]))
                    strict = sum(charge(share(f, ids), enc) for f in raw) + int(
                        row["output"]
                    )
                    require(all(f.get("instructions") is None for f in raw))
                    extra = (
                        sum(charge({**f, "instructions": guide}, enc) for f in raw)
                        - full
                    )
                    yield {
                        **row,
                        "strict": strict,
                        "guide": extra,
                        "same": int(same),
                        "same_text": int(same_text),
                    }


def totals(rows):
    require(len(rows) == 600)
    for case in CASES:
        for enc in ENCODERS:
            items = [r for r in rows if r["case"] == case and r["encoder"] == enc]
            require(
                [(int(r["trial"]), int(r["q"])) for r in items]
                == [(t, q) for t in range(1, 4) for q in range(1, 11)]
            )
            for r in items:
                q = int(r["q"])
                require(
                    int(r["version"]) == version(q)
                    and not r["deny"]
                    and int(r["checks"]) == 9
                )
                require(int(r["guide"]) > 0 and int(r["output"]) > 0)
                require(0 <= int(r["links"]) <= max(q - 2, 0))
                require(int(r["total"]) <= int(r["strict"]) <= int(r["full"]))
                require(bool(int(r["links"])) == (int(r["full"]) != int(r["total"])))
                if not case.startswith("json_"):
                    require(int(r["total"]) == int(r["strict"]))
                if case.endswith(("_clock", "_live")):
                    require(int(r["links"]) == 0 and int(r["same_text"]) == 0)
            sums = {
                k: sum(int(r[k]) for r in items)
                for k in (
                    "links",
                    "same",
                    "same_text",
                    "full",
                    "strict",
                    "total",
                    "output",
                    "guide",
                )
            }
            full = sums["full"]
            net = full - sums["total"]
            repeated = sum(int(r["full"]) for r in items if int(r["links"]))
            guided = sum(int(r["guide"]) for r in items if int(r["links"]))
            yield {
                "case": case,
                "encoder": enc,
                **sums,
                "net": net,
                "pct": round(100 * net / full, 5),
                "replay": repeated,
                "always_5": round(
                    (100 * (net - sums["guide"]) - 5 * repeated) / full, 5
                ),
                "linked_5": round((100 * (net - guided) - 5 * repeated) / full, 5),
            }


def export(path, assemble):
    if assemble:
        save(path / "sources.csv", list(collect()))
    save(path / "sources-summary.csv", list(totals(read(path / "sources.csv"))))
