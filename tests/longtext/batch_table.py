"""Assemble local traces with --assemble, or verify the shareable ledgers offline."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from .adaptive import Gate
from .adaptive_table import read, require, save

TRIALS = (1, 2, 3)
ARMS = {"live": (0, 1, 21111, 2211, 2, 3, 6), "standard": (0, 6)}
SOURCES = ("fetch", "word", "ocr_text", "ocr_image", "ocr_order", "short", "auth")
ENC = ("o200k_base", "cl100k_base")
COST = ("basic", "output", "definition", "carry", "extra")


def assemble(dest):
    from .adaptive_run import share
    from .brief_meter import charge

    ledger, sources = [], []
    for trial in TRIALS:
        for group, widths in ARMS.items():
            for width in widths:
                for r in read(f"{group}-{trial}-{width}/cost.csv"):
                    require(
                        int(r["width"]) == width
                        and r["mode"] == ("mixed" if group == "live" else "unique")
                    )
                    r["extra"] = sum(
                        int(r.pop(k)) for k in ("correct", "wrong", "invalid")
                    )
                    ledger.append({"trial": trial, **r})
        for kind in SOURCES:
            base = Path(f"source-{kind}-{trial}")
            for r in read(base / "share.csv"):
                require(int(r["trial"]) == trial and r["case"] == kind)
                q = r["q"]
                frames = [
                    json.loads(s) for s in (base / f"trace{q}").read_text().splitlines()
                ]
                events = [
                    json.loads(s)
                    for s in (base / f"events{q}").read_text().splitlines()
                ]
                require(len(frames) == 2)
                r["denied_checks"] = sum(
                    isinstance(x, list) and x[0] == "denied" for x in events
                )
                require(events.count("granted") + r["denied_checks"] == 4)
                r["strict"] = r["guidance"] = ""
                if kind != "auth":
                    ids = {
                        p["call_id"]
                        for p in frames[0]["input"]
                        if p.get("type") == "function_call_output"
                    }

                    def value(f, label=r["encoder"]):
                        return charge(f, label)

                    tail = int(r["output"])
                    require(sum(map(value, frames)) + tail == int(r["full"]))
                    r["strict"] = sum(value(share(f, ids)) for f in frames) + tail
                    # Offline sensitivity only. A constant prefix even on misses.
                    require(all(f.get("instructions") is None for f in frames))
                    guide = "For historical tool results, identical_text_from points to the exact earlier output by call_id in this request. Always use a fresh tool call for current data."
                    if kind == "ocr_order":
                        guide += " For same_json_from use that earlier JSON, order each object's keys by the matching key_order set and serialize with indent 2. Keep arrays in order."
                    r["guidance"] = sum(
                        value({**f, "instructions": guide}) - value(f) for f in frames
                    )
                sources.append(r)
    dest.mkdir(parents=True, exist_ok=True)
    save(dest / "ledger.csv", ledger)
    save(dest / "sources.csv", sources)


def schedule(mode, q):
    if mode == "mixed":
        return [-1, q - 1, -1, q - 2, -1, q - 10]
    extra = [q - 2] if q % 12 == 0 else [-1] if q % 20 == 0 else []
    return extra + [max(1, q - 9)]


def add(rows, k):
    return sum(int(r[k]) for r in rows)


def group_by(rows, *keys):
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    return groups


def summarize(rows):
    groups = group_by(rows, "mode", "width", "trial")
    require(len(rows) == 1620 and len(groups) == 27)
    for group, widths in ARMS.items():
        mode = "mixed" if group == "live" else "unique"
        for width in widths:
            for trial in TRIALS:
                items = groups[mode, str(width), str(trial)]
                require(len(items) == 60)
                gate = Gate("inline_retry")
                changes = []
                wrong = invalid = logical = offcarry = 0
                for q, r in enumerate(items, 1):
                    require(
                        int(r["q"]) == q
                        and r["encoder"] == ENC[0]
                        and r["policy"] == gate.policy
                    )
                    require(r["pattern"] == ("burst" if mode == "mixed" else "script"))
                    require(int(r["total"]) == sum(int(r[k]) for k in COST))
                    require(
                        int(r["blocked"]) == int(q == 35) and int(r["markers"]) == 0
                    )
                    # unit and benefit are measured at send time. Replay the decisions,
                    # not a claim that raw tokenizer inputs can be recovered from the CSV.
                    b = int(r["unit"]) - 256
                    active = gate.choose(b + int(r["benefit"]) // 2, b) and q not in (
                        1,
                        35,
                    )
                    require(
                        active == int(r["active"]) and gate.reserve == int(r["reserve"])
                    )
                    require(
                        round(gate.risk, 5) == float(r["risk"])
                        and (active and gate.probe) == int(r["probe"])
                    )
                    refs = list(map(int, r["reads"].split()))
                    require(refs == (schedule(mode, q) if active else []))
                    require(all(t == -1 or 0 < t < q for t in refs))
                    size = width or 1
                    trips = (len(refs) + size - 1) // size
                    if width > 6:
                        trips = len(str(width)) if refs else 0
                    require(int(r["steps"]) == 2 + trips)
                    require((int(r["extra"]) > 0) == bool(trips))
                    require(bool(int(r["definition"])) == active)
                    logical += len(refs)
                    wrong += sum(v > 0 for v in refs[:-1])
                    invalid += refs.count(-1)
                    if not active:
                        offcarry += int(r["carry"])
                    net = int(r["full"]) - int(r["total"])
                    changes.append(net)
                    gate.observe(0, active, trips, int(r["extra"]), net)
                    require(gate.balance == int(r["balance"]))
                yield {
                    "mode": mode,
                    "width": width,
                    "trial": trial,
                    **{
                        k: add(items, k)
                        for k in (*COST, "active", "probe", "steps", "full", "total")
                    },
                    "net": gate.balance,
                    "logical": logical,
                    "wrong": wrong,
                    "invalid": invalid,
                    "offcarry": offcarry,
                    "first": next(
                        i for i, r in enumerate(items, 1) if int(r["active"])
                    ),
                    "q31": changes[30],
                    "min_balance": min(int(r["balance"]) for r in items),
                    "worst": min(changes),
                    "losses": sum(v < 0 for v in changes),
                }


def aggregate(rows):
    for (mode, width), items in group_by(rows, "mode", "width").items():
        require(len(items) == 3)
        result = {
            k: add(items, k)
            for k in (
                *COST,
                "active",
                "probe",
                "steps",
                "logical",
                "wrong",
                "invalid",
                "offcarry",
                "full",
                "total",
                "net",
                "losses",
            )
        }
        require(result["net"] == result["full"] - result["total"])
        yield {
            "mode": mode,
            "width": width,
            **result,
            "pct": round(100 * result["net"] / result["full"], 5),
            **{k: min(r[k] for r in items) for k in ("min_balance", "worst", "q31")},
        }


def sources_summary(rows):
    groups = group_by(rows, "case", "encoder")
    require(len(groups) == len(SOURCES) * len(ENC))
    for kind in SOURCES:
        count = {"auth": 9, "short": 6}.get(kind, 12)
        for enc in ENC:
            items = groups[kind, enc]
            require(
                [(int(r["trial"]), int(r["q"])) for r in items]
                == [(t, q) for t in TRIALS for q in range(1, count + 1)]
            )
            auth = kind == "auth"
            for r in items:
                q = int(r["q"])
                code = (
                    867
                    if auth and q in (4, 5, 6, 8)
                    else (835 if 7 <= q <= 10 else 713)
                )
                require(int(r["version"]) == code and int(r["output"]) > 0)
                expected = {4: "path", 5: "late", 7: "late"}.get(q, "") if auth else ""
                require(r["deny"] == expected)
                require(
                    int(r["denied_checks"]) == {"": 0, "path": 2, "late": 1}[expected]
                )
                require(int(r["checks"]) == (7 if expected == "path" else 9))
                require(0 <= int(r["links"]) <= max(0, q - 2))
                if auth:
                    require(not r["full"] and not r["strict"])
                else:
                    require(int(r["strict"]) <= int(r["full"]))
                    require(kind == "ocr_order" or int(r["total"]) == int(r["strict"]))
                    require(
                        bool(int(r["links"])) == (int(r["total"]) != int(r["full"]))
                    )
                if kind == "short":
                    require(int(r["links"]) == 0)
            part = {
                "case": kind,
                "encoder": enc,
                "questions": len(items),
                **{
                    k: add(items, k)
                    for k in ("checks", "denied_checks", "links", "total", "output")
                },
            }
            full = strict = net = pct = replay = guidance = p2 = p5 = zero = ""
            if not auth:
                full = add(items, "full")
                strict = add(items, "strict")
                net = full - part["total"]
                pct = round(100 * net / full, 5)
                replay = add([r for r in items if int(r["links"])], "full")
                guidance = add(items, "guidance")
                require(guidance > 0)
                p2, p5 = [
                    round((100 * (net - guidance) - p * replay) / full, 5)
                    for p in (2, 5)
                ]
                if replay:
                    zero = round(100 * (net - guidance) / replay, 5)
            yield {
                **part,
                "full": full,
                "strict": strict,
                "net": net,
                "pct": pct,
                "replay_base": replay,
                "guidance": guidance,
                "guided_2pct": p2,
                "guided_5pct": p5,
                "guided_break_even_pct": zero,
            }


if __name__ == "__main__":
    path = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--assemble")
        path = Path(sys.argv[2])
        assemble(path)
    trials = list(summarize(read(path / "ledger.csv")))
    save(path / "trials.csv", trials)
    save(path / "results.csv", list(aggregate(trials)))
    save(path / "summary.csv", list(sources_summary(read(path / "sources.csv"))))
