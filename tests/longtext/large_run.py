"""Offline exact paired token accounting using captured OpenCode frames."""

import csv
import json
import re
from functools import lru_cache
from itertools import groupby
from pathlib import Path

from . import scale_sources as sources
from .catalog_run import length
from .demand import ENCODERS, count
from .large_catalog import History, plan, sequence, view
from .measure import check


def pack(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


@lru_cache(maxsize=768)
def tokens(label, text):
    return count(ENCODERS[label], text)


def size(frame, label):
    # Both encoders split "You are" between the words. Cache the two exact halves.
    history = pack(frame["input"])
    start = '[{"content":"You'
    check(history.startswith(start + " are "), "Check tokenizer boundary")
    prefix = pack([frame.get("instructions"), frame["tools"]])[:-1] + "," + start
    return tokens(label, prefix) + tokens(label, history[len(start) :] + "]")


def measure(host, pair, events, label, *, size=size):
    result = dict(
        load_input=0,
        load_output=0,
        wrong_input=0,
        wrong_output=0,
        normal_input=0,
        normal_output=0,
        history=0,
    )
    for stage, frame, output in events:
        amount = size(frame, label)
        if stage in ("source", "answer"):
            ordinary = host["input"] + (pair if stage == "answer" else [])
            clean = amount if frame["input"] == ordinary else size(dict(frame, input=ordinary), label)
            result["history"] += amount - clean
            amount, stage = clean, "normal"
        result[stage + "_input"] += amount
        result[stage + "_output"] += tokens(label, output)
    result["total"] = sum(result.values())
    return result


def canonical(data, root):
    return json.loads(pack(data).replace(str(root), "/tmp/bench/sample"))


def prepare_frames(root):
    records = sources.reference(root, Path("probes"))
    base = records[207, "reader_read_pdf_as_text"][0]
    for a, b in records.values():
        check(
            a["tools"] == b["tools"] == base["tools"] and b["input"][:-2] == a["input"],
            "Unstable definitions or unexpected host history",
        )
        check(not a.get("instructions") and not b.get("instructions"), "Extra instructions")
    content = base["input"][0]["content"]
    folder = re.search(r"Working directory: (/.+)", content)[1]
    base["input"][0]["content"] = content.replace(folder, "/tmp/bench/work").replace(
        str(Path(folder).parent) + "/opencode", "/tmp/bench/opencode"
    )
    # Hold one real developer prompt and user message fixed for all paired observations.
    host = {k: base[k] for k in ("input", "tools")}
    pairs = {k: canonical(b["input"][-2:], root) for k, (_, b) in records.items()}
    return host, pairs


def restricted(base, pool, servers):
    native = {t["name"] for t in base["tools"] if t["name"].partition("_")[0] not in servers}
    tools = [t for t in base["tools"] if t["name"] in native or t["name"] in pool]
    check(len(native) == 32 and len(tools) == 32 + len(pool), "Changed catalog")
    return dict(base, tools=tools)


def replay(group, scope, host, pool, policy, stress):
    history = History()
    warmed = False
    misses = 0
    for i, phase, target, code, pairs in group:
        recent = set(history.names)
        keep = None if policy == "full" else history.choose(scope, host, pool, policy)
        miss = keep is not None and target not in keep
        misses += int(miss)
        error = stress
        if stress == "mixed":
            error = "clean" if misses % 5 else ("schema" if misses % 10 else "execute")
        events = list(plan(host, pool, keep, pairs, target, error))
        wrong = [json.loads(out)["name"] for stage, _, out in events if stage == "wrong"]
        loads = sum(stage == "load" for stage, _, _ in events)
        check(loads == int(miss) * (1 + int(error != "clean")), "Unexpected schema path")
        fallback = int(warmed and keep is None)
        for label, enc in ENCODERS.items():
            row = measure(host, pairs[target], events, label)
            if i % 97 == 0:
                check(
                    row["total"] == sum(length(f, enc) + count(enc, o) for _, f, o in events),
                    "Full-frame token check failed",
                )
            premium = 0
            if fallback:
                premium = size(host, label) - size(view(host, pool, recent), label)
            yield dict(
                turn=i + 1,
                phase=phase,
                tool=target,
                version=code,
                policy=policy,
                stress=stress,
                encoder=label,
                compact=int(keep is not None),
                fallback=fallback,
                fallback_first_delta=premium,
                miss=int(miss),
                loads=loads,
                wrong_exec=len(wrong),
                extra=loads + len(wrong),
                **row,
            )
        warmed |= keep is not None
        for n in wrong + [target]:
            history.success(n)


def run():
    root = Path("cli-case").resolve()
    roster = list(sources.cases(root))
    base, observations = prepare_frames(root)
    servers = set(sources.commands(root))
    with Path("live.jsonl").open() as live:
        series = groupby(map(json.loads, live), key=lambda rec: tuple(rec[:2]))
        for (n, trial), stream in series:
            group = []
            for i, ((phase, name), line) in enumerate(
                zip(sequence(roster[:n], trial), stream, strict=True)
            ):
                code = (207, 603)[(i // 30 + trial - 1) % 2]
                check(line[:-1] == [n, trial, i, phase, name, code], "Wrong workload")
                sources.check_revision(name, line[-1], code)
                pairs = {t: observations[code, t] for t in roster}
                pair = pairs[name]
                pairs[name] = [pair[0], dict(pair[1], output=canonical(line[-1], root))]
                group.append((i, phase, name, code, pairs))
            for width in sorted({n, 30}):
                pool = roster[:width]
                host = restricted(base, pool, servers)
                scope = ("fixture", f"{n}-{trial}", "six", str(width))
                for policy in ("full", "window8", "repeat8"):
                    for stress in (
                        ("clean",) if policy == "full" else ("clean", "mixed", "schema", "execute")
                    ):
                        for row in replay(group, scope, host, pool, policy, stress):
                            yield dict(active=n, width=width, trial=trial, **row)
                print("completed", n, trial, width, flush=True)


if __name__ == "__main__":
    with Path("counts.csv").open("w", newline="") as f:
        writer = None
        for row in run():
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
