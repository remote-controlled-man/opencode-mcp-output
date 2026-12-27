"""Reprice declarations on copies of the exact locally recorded views."""

import json
from pathlib import Path

from .adaptive_table import read, require, save
from .delta_table import frames
from .intent_table import collect
from .recovery_cases import COUNT, capped_task, host_order, host_task


def marked_view(packet, prompts):
    items = []
    turn = 0
    for item in packet["input"]:
        if item.get("role") == "user":
            content = item["content"]
            require(turn < len(prompts) and len(content) == 1)
            plain = content[0]["text"]
            marked = prompts[turn]
            require(
                marked
                in (plain, "history=none\n" + plain, "history=required\n" + plain)
            )
            item = dict(item, content=[dict(content[0], text=marked)])
            turn += 1
        items.append(item)
    require(turn == len(prompts))
    return dict(packet, input=items)


def measure_markers(row):
    from .brief_meter import charge

    arm, trial, q = row["arm"], int(row["trial"]), int(row["q"])
    path = Path("{arm}-{case}-{trial}".format(**row))
    prompts = [capped_task(arm, trial, n)[0] for n in range(1, q + 1)]
    for prefix in ("trace", "sent", "aux"):
        data = (path / f"{prefix}{q}").read_text()
        require(
            all(
                word not in data
                for word in ("history=none", "history=required", '"localTask"')
            )
        )
    for i, (raw, pair, stats) in enumerate(
        zip(
            *(frames(path, kind, q) for kind in ("trace", "pairs", "stats")),
            strict=True,
        ),
        1,
    ):
        full = dict(
            raw,
            input=[
                y if y.get("output") == "Snapshot unavailable" else x
                for x, y in zip(raw["input"], pair["legacy"]["input"], strict=True)
            ],
        )
        deltas = {
            charge(marked_view(view, prompts), "o200k_base") - measured
            for view, measured in zip(
                (full, pair["legacy"], pair["delta"]), stats["costs"], strict=True
            )
        }
        require(len(deltas) == 1)
        row[f"marker{i}"] = deltas.pop()
        row[f"bare{i}"] = 0
    # Match the JSON representation of plugin options in the local driver.
    plain = row["prompt"]
    order = json.dumps({"localTask": host_order(arm, trial, q)})
    row["option_bytes"] = len(order.encode())
    row["argv_saved"] = len(prompts[-1].encode()) - len(plain.encode())
    return row


def capture(dest, jobs):
    dest.mkdir(exist_ok=True, parents=True)
    collect(dest, sessions=jobs, task=host_task, count=COUNT)
    ledger = dest / "ledger.csv"
    save(ledger, [measure_markers(r) for r in read(ledger)])


def recognition(case, trial, q, actual):
    """Separate OCR fidelity to the printed page from lossless transport."""
    from .variants import sample

    original = sample(case, trial, q)
    normalized = " ".join(actual.split())
    first = original.splitlines()[1].partition(".")[0] + "."
    return int(" ".join(original.split()) == normalized), int(first in normalized)


def observe_documents(dest, jobs):
    records = []
    for arm, case, trial in jobs():
        if case == "auth":
            continue
        folder = Path(f"{arm}-{case}-{trial}")
        seen = {}
        for q in range(1, COUNT + 1):
            full = frames(folder, "trace", q)[1]["input"][-1]["output"]
            content = full
            exact = key = ""
            if case.startswith("json_"):
                content = json.loads(full)["full_text"]
                exact, key = recognition(case, trial, q, content)
            records.append(
                {
                    "arm": arm,
                    "case": case,
                    "trial": trial,
                    "q": q,
                    "chars": len(full),
                    "text_chars": len(content),
                    "same_text_as": seen.get(content, 0),
                    "page_match": exact,
                    "first_fact": key,
                }
            )
            seen.setdefault(content, q)
    save(dest / "documents.csv", records)
