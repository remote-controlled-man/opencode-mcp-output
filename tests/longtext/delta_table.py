"""Matched delta accounting. Use --collect with raw traces, otherwise CSV only."""

import json
import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .variants import verify, version

MAIN = (
    "web_clock",
    "web_middle",
    "web_unicode",
    "web_cycle",
    "web_whole",
    "web_hidden",
    "web_revision",
    "json_layout",
    "json_shift",
    "json_live",
    "json_revision",
    "text_layout",
    "text_live",
    "text_revision",
    "auth",
)
FAULT = ("web_clock", "json_shift")
ENC = ("o200k_base", "cl100k_base")
MEASURES = (
    "full",
    "legacy",
    "base",
    "records",
    "guide",
    "output",
    "sent",
    "replay",
    "total",
    "edits",
    "aliases",
    "denied",
    "eligible",
    "omitted",
    "requests",
)


def frames(folder, name, q):
    return [json.loads(s) for s in (folder / f"{name}{q}").read_text().splitlines()]


def retry(raw, sent, pair):
    # Post-receipt loss. A local decoder cannot trust its damaged input.
    from copy import deepcopy

    from .delta_check import inspect

    require(
        pair["ids"]
        and not any(
            i.get("output") == "Snapshot unavailable" for i in pair["legacy"]["input"]
        )
    )
    corrupted = deepcopy(sent)
    for item in corrupted["input"]:
        if (
            item.get("type") == "function_call_output"
            and item["call_id"] == pair["ids"][0]
        ):
            patch = json.loads(item["output"])
            patch["sha256"] = "invalid"
            item["output"] = json.dumps(patch)
            break
    try:
        inspect(raw, pair, corrupted, [])
    except ValueError:
        return True
    raise ValueError("The damaged record was accepted")


def transition(previous, current):
    """Classify adjacent OCR observations independently of the chosen reference."""
    if previous is None:
        return "initial"
    if current == previous:
        return "stable"

    def wording(d):
        return d["full_text"], [x["text"] for x in d["lines"]]

    def outside_boxes(d):
        return {
            **d,
            "lines": [
                {k: v for k, v in line.items() if k != "bbox"} for line in d["lines"]
            ],
        }

    if wording(previous) != wording(current):
        return "text"
    return "boxes" if outside_boxes(previous) == outside_boxes(current) else "metadata"


def assemble(dest):
    from .brief_meter import ENCODERS, charge, length, output, tokens
    from .delta_check import inspect

    times = []
    for arm, cases in (("delta", MAIN), ("fault", FAULT)):
        for case in cases:
            for trial in (1, 2, 3):
                folder = Path(f"{arm}-{case}-{trial}")
                info = read(folder / "share.csv")
                auth = case == "auth"
                n = 9 if auth else 10
                require(len(info) == n * 2)
                previous = None
                for q in range(1, n + 1):
                    raw, pairs, sent, events = [
                        frames(folder, k, q)
                        for k in ("trace", "pairs", "sent", "events")
                    ]
                    require(len(raw) == len(pairs) == len(sent) == 2)
                    counts = [
                        inspect(a, b, c, times)
                        for a, b, c in zip(raw, pairs, sent, strict=True)
                    ]
                    edits, aliases, hidden, eligible = map(
                        sum, zip(*counts, strict=True)
                    )
                    denied = sum(
                        isinstance(e, list) and e[0] == "denied" for e in events
                    )
                    require(denied + events.count("granted") == 4)
                    latest = sent[1]["input"][-1]["output"]
                    change = ""
                    if case.startswith("json_"):
                        observed = json.loads(latest)
                        change = transition(previous, observed)
                        previous = observed
                    if not auth:
                        verify(
                            case,
                            q,
                            json.loads(latest) if case.startswith("json_") else latest,
                        )
                        require(hidden == denied == 0)
                    elif q in (5, 7):
                        require(latest == "Snapshot unavailable")
                    fault = (
                        {6: "corrupt", 8: "missing", 9: "retry"}.get(q, "")
                        if arm == "fault"
                        else ""
                    )
                    if fault == "retry":
                        require(retry(raw[0], sent[0], pairs[0]))
                    for row in info[q * 2 - 2 : q * 2]:
                        label = row["encoder"]
                        require(
                            int(row["q"]) == q
                            and row["case"] == case
                            and int(row["trial"]) == trial
                        )
                        guide = records = actual = legacy = 0
                        for a, b, c in zip(raw, pairs, sent, strict=True):
                            count = charge(c, label)
                            require(count == length(c, ENCODERS[label]))
                            legacy += charge(b["legacy"], label)
                            actual += count
                            plain = {**c, "instructions": a.get("instructions")}
                            empty = {
                                **plain,
                                "input": [
                                    {**x, "output": ""}
                                    if x.get("type") == "function_call_output"
                                    and x.get("call_id") in b["ids"]
                                    else x
                                    for x in c["input"]
                                ],
                            }
                            guide += count - charge(plain, label)
                            records += charge(plain, label) - charge(empty, label)
                        tail = output(sent[1]["input"][-2], label) + tokens(label, "OK")
                        require(
                            tail == int(row["output"])
                            and legacy + tail == int(row["total"])
                        )
                        full = (
                            sum(charge(a, label) for a in raw) + tail if not auth else 0
                        )
                        if not auth:
                            require(full == int(row["full"]))
                        # Price an entire additional original two-step exchange, not just the changed text.
                        replay = full if fault == "retry" else 0
                        yield {
                            "arm": arm,
                            "case": case,
                            "trial": trial,
                            "q": q,
                            "encoder": label,
                            "version": row["version"],
                            "fault": fault,
                            "ocr_change": change,
                            "full": full,
                            "legacy": legacy + tail,
                            "base": actual - guide - records,
                            "records": records,
                            "guide": guide,
                            "output": tail,
                            "sent": actual + tail,
                            "replay": replay,
                            "total": actual + tail + replay,
                            "edits": edits,
                            "aliases": aliases,
                            "denied": denied,
                            "eligible": eligible,
                            "omitted": hidden,
                            "requests": 2,
                            "delta_frames": sum(bool(b["ids"]) for b in pairs),
                        }
    save(dest / "decode-times.csv", [{"kind": kind, "ns": ns} for kind, ns in times])


def total(items, k):
    return sum(int(r[k]) for r in items)


def verify_data(rows):
    groups = {}
    for row in rows:
        groups.setdefault(
            (row["arm"], row["case"], row["trial"], row["encoder"]), []
        ).append(row)
    require(len(groups) == (len(MAIN) + len(FAULT)) * 3 * 2)
    for arm, cases in (("delta", MAIN), ("fault", FAULT)):
        for case in cases:
            for t in ("1", "2", "3"):
                paired = []
                for enc in ENC:
                    items = groups[arm, case, t, enc]
                    auth = case == "auth"
                    require(
                        [int(r["q"]) for r in items]
                        == list(range(1, 10 if auth else 11))
                    )
                    signatures = []
                    for q, r in enumerate(items, 1):
                        v = {
                            k: int(r[k]) for k in (*MEASURES, "version", "delta_frames")
                        }
                        require(all(n >= 0 for n in v.values()))
                        require(
                            v["requests"] == 2
                            and v["sent"]
                            == sum(v[k] for k in ("base", "records", "guide", "output"))
                        )
                        require(
                            v["sent"] + v["replay"] == v["total"] and v["output"] > 0
                        )
                        require(
                            0 <= v["delta_frames"] <= 2
                            and bool(v["guide"])
                            == bool(v["edits"])
                            == bool(v["records"])
                            == bool(v["delta_frames"])
                        )
                        require(
                            v["aliases"] + v["edits"] <= v["eligible"] <= 2 * (q - 1)
                        )
                        fault = (
                            {6: "corrupt", 8: "missing", 9: "retry"}.get(q, "")
                            if arm == "fault"
                            else ""
                        )
                        require(r["fault"] == fault)
                        if case.startswith("json_"):
                            require(
                                r["ocr_change"]
                                in (
                                    {"initial"}
                                    if q == 1
                                    else {"stable", "text", "boxes", "metadata"}
                                )
                            )
                        else:
                            require(not r["ocr_change"])
                        require(v["replay"] == (v["full"] if fault == "retry" else 0))
                        if fault in ("corrupt", "missing"):
                            require(v["edits"] == 0 and v["sent"] == v["full"])
                        if fault == "retry":
                            require(v["edits"] > 0)
                        if auth:
                            require(
                                v["full"] == 0
                                and v["denied"] == {4: 2, 5: 1, 7: 1}.get(q, 0)
                            )
                            require(v["omitted"] == {4: 6, 5: 2, 7: 4}.get(q, 0))
                            code = 867 if q in (4, 5, 6, 8) else 835 if q >= 7 else 713
                        else:
                            require(
                                v["full"] > 0 and not v["omitted"] and not v["denied"]
                            )
                            code = 713 if case == "json_shift" else version(q)
                            if case in ("web_whole", "json_live"):
                                require(v["sent"] == v["full"])
                        require(v["version"] == code)
                        signatures.append(
                            (r["ocr_change"],)
                            + tuple(
                                v[k]
                                for k in (
                                    "edits",
                                    "aliases",
                                    "denied",
                                    "omitted",
                                    "eligible",
                                    "version",
                                    "delta_frames",
                                )
                            )
                        )
                    paired.append(signatures)
                require(paired[0] == paired[1])


def summary(items):
    data = {k: total(items, k) for k in MEASURES}
    cost = data["total"]
    full = data["full"]
    old = data["legacy"]
    require(full > 0)
    risk = total([r for r in items if int(r["edits"]) > 0], "full")
    net = full - cost
    return dict(
        questions=len(items),
        **data,
        net=net,
        pct=round(100 * net / full, 5),
        vs_legacy=old - cost,
        vs_legacy_pct=round(100 * (old - cost) / old, 5),
        worse=sum(int(r["full"]) < int(r["total"]) for r in items),
        risk=risk,
        after5=round((100 * net - 5 * risk) / full, 5) if not data["replay"] else "",
        break_even=round(100 * net / risk, 5) if risk and not data["replay"] else "",
    )


def export(dest):
    data = read(dest / "ledger.csv")
    verify_data(data)
    save(
        dest / "permissions.csv",
        [r for r in data if r["case"] == "auth" and r["encoder"] == ENC[0]],
    )
    results = []
    trials = []
    for arm, cases in (("delta", MAIN[:-1]), ("fault", FAULT)):
        for enc in ENC:
            for case in (*cases, "all"):
                subset = [
                    r
                    for r in data
                    if r["arm"] == arm
                    and r["encoder"] == enc
                    and r["case"] in cases
                    and case in ("all", r["case"])
                ]
                group = [
                    dict(
                        arm=arm,
                        case=case,
                        encoder=enc,
                        trial=t,
                        **summary([r for r in subset if int(r["trial"]) == t]),
                    )
                    for t in (1, 2, 3)
                ]
                trials += group
                results.append(
                    dict(
                        arm=arm,
                        case=case,
                        encoder=enc,
                        **summary(subset),
                        low=min(g["pct"] for g in group),
                        high=max(g["pct"] for g in group),
                    )
                )
    save(dest / "trials.csv", trials)
    save(dest / "summary.csv", results)
    recovery = []
    for r in results:
        if r["arm"] != "delta":
            continue
        for p in (0, 1, 5, 10, 20, 50, 100):
            # Expected overhead if each delta-bearing turn has the same replay probability.
            recovery.append(
                {
                    "case": r["case"],
                    "encoder": r["encoder"],
                    "replay_pct": p,
                    "extra": round(p * r["risk"] / 100, 2),
                    "pct": round((100 * r["net"] - p * r["risk"]) / r["full"], 5),
                    "vs_legacy_pct": round(
                        (100 * r["vs_legacy"] - p * r["risk"]) / r["legacy"], 5
                    ),
                }
            )
    save(dest / "sensitivity.csv", recovery)


if __name__ == "__main__":
    root = Path(".")
    if len(sys.argv) > 1:
        require(len(sys.argv) == 3 and sys.argv[1] == "--collect")
        root = Path(sys.argv[2])
        root.mkdir(exist_ok=True, parents=True)
        save(root / "ledger.csv", list(assemble(root)))
    export(root)
