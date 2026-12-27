"""Additional local checks on the final wire representation and field availability."""

import json
import re
from pathlib import Path

from .adaptive_table import require, save
from .delta_check import inspect
from .delta_table import frames
from .owner_probe import setup
from .recovery_cases import COUNT
from .recovery_table import groups
from .variants import LONG_IMAGES, LONG_TOPICS, SHIFTED, TOPICS


def layout(item):
    return tuple(
        round(line["bbox"][k], 4) for line in item["lines"] for k in ("min_x", "min_y")
    )


def check(dest, jobs=groups, trials=(1, 2, 3), *, primary=True):
    summary = []
    reference = {}
    for a, k, t in jobs():
        folder = Path(f"{a}-{k}-{t}")
        for q in range(1, 10 if k == "auth" else COUNT + 1):
            times = []
            wire = iter(frames(folder, "sent", q))
            raw = frames(folder, "trace", q)
            aux = json.loads((folder / f"aux{q}").read_text())
            originals = [
                item["output"]
                for item in raw[-1]["input"]
                if item["type"] == "function_call_output"
            ]
            for _, _, pkt in aux:
                text = json.dumps(pkt["input"], ensure_ascii=False)
                require(
                    not any(
                        s in text
                        for s in ("Field notes ", "Archive note ", "New edition ")
                    )
                    and not any(v in text for v in originals if v)
                )
            stats = frames(folder, "stats", q)
            for x, p, s in zip(raw, frames(folder, "pairs", q), stats, strict=True):
                pkt = next(wire)
                inspect(
                    x, {**p, "ids": p["ids"] if s["index"] == 2 else []}, pkt, times
                )
                if s["extra"]:
                    pkt = next(wire)
                    inspect(x, {**p, "ids": []}, pkt, times)
            require(next(wire, None) is None)
            fields = stats[-1]["d"]["fields"]
            returns = [
                i["output"] for i in pkt["input"] if i["type"] == "function_call_output"
            ]
            if k in SHIFTED:
                signature = layout(json.loads(returns[-1]))
                if a == "source_clear":
                    require(signature not in reference)
                    reference[signature] = (t, q)
                require(reference[signature] == (t, q))
            if fields:
                require(returns == originals)
                text = (
                    json.loads(returns[0])["full_text"] if k in SHIFTED else returns[0]
                )
                match = re.search(r"At (\w+) A, the \w+ record lists (\d+) units", text)
                topics = LONG_TOPICS if k in ("web_long", *LONG_IMAGES) else TOPICS
                require(match and match.groups() == (topics[t - 1][1], "24"))
            summary.append(
                {
                    "arm": a,
                    "case": k,
                    "trial": t,
                    "q": q,
                    "fields_checked": len(fields),
                    "changes": len(times),
                    "decode_ns": sum(x for _, x in times),
                    "title_match": 0,
                }
            )
    require(len(reference) == len(trials) * COUNT)
    save(dest / "decode.csv", summary)
    if not primary:
        return
    save(
        dest / "primary.csv",
        [setup(Path(f"source_access-primary-{t}"), t, "native") for t in trials],
    )


if __name__ == "__main__":
    check(Path("results"))
