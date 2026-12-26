"""Price complete OpenCode requests, including repeated history and repair steps."""

import csv
import json
from functools import lru_cache
from pathlib import Path

from .brief_cli import NAME, snapshot
from .demand import wire
from .large_run import ENCODERS, length, pack, tokens
from .measure import check


def clean(frame, keep=False):
    ids = {
        x["call_id"]
        for x in frame["input"]
        if x.get("name") == NAME and x["type"] == "function_call"
    }
    return {
        **frame,
        "input": [x for x in frame["input"] if x.get("call_id") not in ids],
        "tools": [t for t in frame["tools"] if keep or t["name"] != NAME],
    }


@lru_cache(maxsize=4096)
def chunk(label, text):
    return tokens(label, text)


def charge(frame, label):
    # The whitespace in 'Read the' is a pre-token boundary in both encoders.
    text = pack([frame.get("instructions"), frame["tools"], frame["input"]])
    left, right = '"text":"Read', " the current sample"
    pieces = text.split(left + right)
    last = len(pieces) - 1
    return sum(
        chunk(label, (right if i else "") + x + (left if i < last else ""))
        for i, x in enumerate(pieces)
    )


def output(call, label):
    return tokens(
        label, wire({k: call[k] for k in ("type", "name", "arguments", "call_id")})
    )


def inspect(row, originals, summaries):
    q = row["turn"]
    prefix = row["steps"][0][0]["input"]
    for i, (raw, after) in enumerate(row["steps"]):
        check(
            raw["input"][: len(prefix)] == prefix
            and len(raw["input"]) == len(prefix) + 2 * i,
            "Unexpected extra step",
        )
        check(
            {**raw, "tools": after["tools"], "input": after["input"]} == after,
            "Unpaired request",
        )
        check(clean(raw)["tools"] == clean(after)["tools"], "Changed tool set")
        check(
            len(after["tools"]) == 61 + int(q > 1 and not row["deny"]),
            "Wrong reader exposure",
        )
        check(len(raw["input"]) == len(after["input"]), "Lost history")
        for j, (before, sent) in enumerate(
            zip(raw["input"], after["input"], strict=True)
        ):
            if j >= len(prefix) or before["type"] != "function_call_output":
                check(before == sent, "Lost non-historical content")
                continue
            call = prefix[j - 1]
            check({**before, "output": sent["output"]} == sent, "Call linkage changed")
            if call["name"] == NAME:
                ref = json.loads(call["arguments"])["ref"]
                entry = summaries.get(ref)
                expected = (
                    entry[1] if entry and not row["deny"] else "Snapshot unavailable"
                )
                check(sent["output"] == expected, "Unexpected copy of a read")
            else:
                check(
                    before["output"] == originals[call["call_id"]], "Host lost original"
                )
                if row["deny"]:
                    check(sent["output"] == before["output"], "Expected fallback")
                else:
                    value = json.loads(sent["output"])
                    ref = snapshot(sent["output"])
                    check(
                        ref
                        and value["bytes"] == len(before["output"].encode())
                        and value["excerpt"] == before["output"][:64],
                        "Bad excerpt",
                    )
                    item = (call["call_id"], sent["output"])
                    check(summaries.setdefault(ref, item) == item, "Reference rebound")
        if i == 1:
            call, result = after["input"][-2:]
            check(
                call["name"] == row["tool"] and call["call_id"] not in originals,
                "Wrong tool",
            )
            originals[call["call_id"]] = result["output"]
    check(len(summaries) == q - 1 - int(bool(row["deny"])), "Reference drift")


def plan(pair, q, stride, previous, sources, short, denied, *, wanted=None):
    # Counterfactual: insert completed read pairs immediately after each source.
    frames = []
    for frame in pair:
        base = clean(frame, True)
        items = []
        for x in base["input"]:
            items.append(x)
            if x["type"] == "function_call_output" and x["call_id"] in previous:
                for call, result in previous[x["call_id"]]:
                    items.extend(
                        [
                            call,
                            {
                                **result,
                                "output": "Snapshot unavailable"
                                if denied
                                else result["output"],
                            },
                        ]
                    )
        frames.append({**base, "input": items})
    if wanted is None:
        if q == 1 or not stride or q % stride or denied:
            return frames, []
        wanted = [max(1, q - 10)]
        if stride < 0 and q >= 3:
            wanted.insert(0, q - 1)
    if not wanted or denied:
        return frames, []
    current = pair[1]["input"][-1]["call_id"]
    previous[current] = []
    for target in wanted:
        name = f"read_{len(frames)}_{q - 1}"
        summary = (
            short[sources[target - 1]["call_id"]]
            if target > 0
            else "Snapshot unavailable"
        )
        call = {
            "type": "function_call",
            "id": "fc_" + name,
            "call_id": name,
            "name": NAME,
            "status": "completed",
            "arguments": wire(
                {"ref": snapshot(summary) if target > 0 else "invalid-snapshot"}
            ),
        }
        result = (
            {**sources[target - 1], "call_id": name}
            if target > 0
            else {"type": "function_call_output", "call_id": name, "output": summary}
        )
        previous[current].append((call, {**result, "output": summary}))
        tail = frames[-1]
        frames.append({**tail, "input": [*tail["input"], call, result]})
    return frames, wanted


def price(frames, reads, label):
    first, second, *more = frames
    history = definition = basic = 0
    for f in (first, second):
        no_reads = charge(clean(f, True), label)
        base = charge(clean(f), label)
        basic += base
        definition += no_reads - base
        history += charge(f, label) - no_reads
    costs = {
        "basic": basic,
        "output": output(second["input"][-2], label) + tokens(label, "OK"),
        "definition": definition,
        "carry": history,
        "correct": 0,
        "wrong": 0,
        "invalid": 0,
    }
    for j, (f, t) in enumerate(zip(more, reads, strict=True)):
        key = "invalid" if t < 0 else "correct" if j + 1 == len(more) else "wrong"
        costs[key] += charge(f, label) + output(f["input"][-2], label)
    return {**costs, "total": sum(costs.values())}


def ledger(mode):
    originals, summaries = {}, {}
    changing = mode.startswith("every")
    plans = {} if changing else {s: {} for s in (0, 20, 10, 5, 2, 1, -1)}
    sources = []
    for q in range(1, 61):
        row = json.loads(Path(f"run-{mode}/{q}.json").read_text())
        check(
            row["cap"] is None
            and q == row["turn"]
            and row["version"] == (400 + q if changing else (207 if q <= 30 else 603)),
            "Unexpected run",
        )
        inspect(row, originals, summaries)
        raw, after = zip(*row["steps"], strict=True)
        sources.append(raw[1]["input"][-1])
        check(len(row["read"]) + 2 == len(after), "Lost read")
        for pair, target in zip(after[2:], row["read"], strict=True):
            current = pair["input"][-1]["output"]
            expected = (
                sources[target - 1]["output"] if target > 0 else "Snapshot unavailable"
            )
            check(current == expected, "Different snapshot")
            if target > 0:
                ref = json.loads(pair["input"][-2]["arguments"])["ref"]
                check(
                    summaries[ref][0] == sources[target - 1]["call_id"],
                    "Different reference",
                )
        short = dict(summaries.values())
        variants = {"cli": (after, row["read"])}
        for stride, state in plans.items():
            variants[str(stride)] = plan(
                after[:2], q, stride, state, sources, short, bool(row["deny"])
            )
        if row["deny"]:
            check(q == 35, "Unexpected fallback")
            # The immediately following request contains the same earlier calls with a working reader.
            next_frame = json.loads(Path(f"run-{mode}/36.json").read_text())["steps"][
                0
            ][1]
            history = next_frame["input"][: len(after[0]["input"])]
            check(
                [x.get("call_id") for x in history]
                == [x.get("call_id") for x in after[0]["input"]],
                "Different prefix",
            )
            variants["available"] = (
                [
                    {
                        **f,
                        "tools": next_frame["tools"],
                        "input": [
                            f["input"][0],
                            *history[1:],
                            *f["input"][len(history) :],
                        ],
                    }
                    for f in after[:2]
                ],
                [],
            )
        if mode in ("zh", "pdf"):
            check(
                list(after) == variants["10"][0], "Read replay differs from real host"
            )
        for label, encoder in ENCODERS.items():
            control = [clean(f) for f in raw[:2]]
            full = price(control, [], label)["total"]
            if q in (1, 10, 30, 31, 35, 40, 60):
                for frame in [
                    *control,
                    *after,
                    variants.get("-1", variants["cli"])[0][-1],
                ]:
                    check(
                        charge(frame, label) == length(frame, encoder),
                        "Unexpected tokenizer boundary",
                    )
            for policy, (frames, reads) in variants.items():
                costs = price(frames, reads, label)
                check(
                    costs["total"]
                    == sum(charge(f, label) for f in frames)
                    + costs["output"]
                    + sum(output(f["input"][-2], label) for f in frames[2:]),
                    "Bad attribution",
                )
                yield {
                    "mode": mode,
                    "encoder": label,
                    "policy": policy,
                    "q": q,
                    "version": row["version"],
                    "fallback": int(bool(row["deny"]) and policy != "available"),
                    "steps": len(frames),
                    "reads": " ".join(map(str, reads)),
                    "full": full,
                    **costs,
                }


if __name__ == "__main__":
    with open("ledger.csv", "x") as stream:
        for mode in ["zh", "pdf", "mixed", "every4", "every2", "every1"]:
            for row in ledger(mode):
                if stream.tell() == 0:
                    writer = csv.DictWriter(stream, fieldnames=row, lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
            print(mode, "verified", flush=True)
