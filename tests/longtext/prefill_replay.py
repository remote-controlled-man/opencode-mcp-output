"""Grade pre-tool packets only after dispatch, then replay exact local repair costs."""

import json
import re
import subprocess
import sys
from pathlib import Path
from time import perf_counter_ns

from tests import driver

from .adaptive_table import require, save
from .brief_meter import charge, output, tokens
from .delivery import Authority, BoundOwner, GrantSource
from .delta_table import frames
from .dependency_frames import exchange
from .inline_capture import LABEL, fixture, verify_frame
from .prefill import select
from .prefill_capture import TOPICS
from .prefill_cases import schedule
from .prefill_holdout import final_set, held_out
from .prefill_lookup import lookup, selective
from .session_frames import match
from .stable_batch import Archive, Stage, fixed
from .stable_frames import cost, size


def verify(stage, packet, tags):
    if tags:
        require(
            [x["text"] for x in packet["input"][-1]["output"]]
            == [stage.window.outputs[k] for k in tags]
        )


def submit(stage, ids, archive):
    sent = []
    stage.send(ids, sent.append, archive=archive)
    packet = sent.pop()
    verify(stage, packet, ids)
    return packet


def recover(stage, missing):
    if not missing:
        return None, None
    sent = []
    stage.repair(stage.window.ident, missing, sent.append)
    stage.restart(sent.append)
    repair, restart = sent
    verify(stage, repair, missing)
    require(restart == fixed(stage.window.full))
    return repair, restart


def meter(previous, head, tail, repair, restart):
    front = charge(head, LABEL)
    extra = shared = reply = upload = download = 0
    reset = reset_shared = failure = restart_bytes = events = 0
    if repair:
        extra, shared, reply, upload, download = cost(repair, front)
        require(shared == match(head, repair))
        reset = charge(restart, LABEL)
        reset_shared = match(repair, restart)
        error = "Incomplete selection. Need full history."
        failure = tokens(LABEL, error)
        events = len(driver.response_events(head["model"], 2, None, error, None))
        restart_bytes = size(restart)
    return {
        "front": front,
        "front_match": match(previous, head),
        "back": charge(tail, LABEL),
        "back_match": match(repair or head, tail),
        "back_match_reset": match(restart or head, tail),
        "upload": size(head) + size(tail),
        "extra_in": extra,
        "extra_match": shared,
        "extra_out": reply,
        "extra_up": upload,
        "extra_down": download,
        "reset_in": reset,
        "reset_match": reset_shared,
        "reset_out": failure,
        "reset_up": restart_bytes,
        "reset_down": events,
    }


def paired(owner, raw, plans, tags, guess, read_gold, archive, previous):
    ids = plans[0]["ids"]
    require(ids == plans[1]["ids"] and set(ids) <= set(tags))

    def open_stage(i):
        return Stage(owner, raw[i], plans[i]["compact"], ids)

    def select_ids(indices):
        selected = {tags[j - 1] for j in indices}
        return [k for k in ids if k in selected]

    early = ids if guess is None else select_ids(guess)
    first = open_stage(0)
    head = submit(first, early, archive)
    required = select_ids(read_gold())
    late = [k for k in required if k not in early]
    repair, restart = recover(first, late)
    require(set(required) <= set(early + late))
    # After a correction the host knows exactly which extra IDs were read.
    # Carry them once into the next packet, paying for every repeated original.
    tail = submit(open_stage(1), early + late, archive)
    return dict(
        eligible=int(len(early) < len(ids)),
        fallback=int(guess is None),
        miss=int(bool(late)),
        needed=len(required),
        brought=len(early),
        waste=len(set(early) - set(required)),
        missing=len(late),
        **meter(previous, head, tail, repair, restart),
    ), tail


def validate(items, history):
    results = [x["output"] for x in items if x["type"] == "function_call_output"]
    require(len(results) == len(history) + 1 and results[:-1] == history)
    latest = results[-1]
    text = json.loads(latest)["full_text"] if latest.startswith("{") else latest
    require(re.findall(r"Edition (\d+)", text) == [str(401 + len(history))])
    return latest


def prepare(proc, path, case, grant, raw, tasks, history, meta):
    plans = []
    for i, frame in enumerate(raw):
        tags = verify_frame(frame, grant, len(history) + i)
        users = [x for x in frame["input"] if x.get("role") == "user"]
        for item, task in zip(users, tasks, strict=True):
            (part,) = item["content"]
            require(part["type"] == "input_text")
            part["text"] = task.text
        if i == 0:
            require(
                [
                    x["output"]
                    for x in frame["input"]
                    if x["type"] == "function_call_output"
                ]
                == history
            )
        else:
            history.append(validate(frame["input"], history))
        (plan,) = exchange(
            proc,
            meta,
            {
                "raw": frame,
                "grant": grant,
                "tags": tags,
                "session": path.name,
                "delta": "splice" if case == "web_long" else "ocr",
            },
            1,
        )
        require(plan["ids"] == plan["changed"])
        plans.append(plan)
    require(len(plans) == 2 and raw[1]["input"][:-2] == raw[0]["input"])
    meta.update(changes=len(plans[0]["ids"]), edition=400 + len(history))
    return tags[:-1], plans


def trial(proc, case, number, bank):
    path = Path(f"source_clear-{case}-{number}")
    grant = fixture(path, case == "web_long")
    tasks = {"A": schedule, "B": held_out, "C": final_set}[bank](
        3 * list(TOPICS).index(case) + number - 1
    )
    owner = BoundOwner(issuer := Authority([grant]), GrantSource(issuer))
    names = (
        ("target", "guard") if bank == "A" else ("target", "guard", "lookup", "backup")
    )
    if bank == "C":
        names = ("lookup", "backup", "selective")
    archives = {key: Archive() for key in (*names, "ideal")}
    editions = []
    previous = {}
    history = []
    try:
        for q, task in enumerate(tasks, 1):
            raw = frames(path, "trace", q)
            meta = {
                "bank": bank,
                "case": case,
                "trial": number,
                "q": q,
                "template": task.template,
                "bytes": 0,
            }
            estimates = {}
            for name in names:
                start = perf_counter_ns()
                if name == "selective":
                    estimates[name] = (
                        selective(
                            task.text, [old.text for old in tasks[: q - 1]], editions
                        ),
                        (perf_counter_ns() - start) // 1000,
                    )
                    continue
                estimates[name] = (
                    lookup(
                        task.text,
                        [old.text for old in tasks[: q - 1]],
                        editions,
                        backup=name == "backup",
                    )
                    if name in ("lookup", "backup")
                    else select(task.text, "one", q - 1, cautious=name == "guard"),
                    (perf_counter_ns() - start) // 1000,
                )
            start = perf_counter_ns()
            tags, plans = prepare(
                proc, path, case, grant, raw, tasks[:q], history, meta
            )
            editions.append(int(re.search(r"Edition (\d+)", history[-1])[1]))
            meta["prepare_us"] = (perf_counter_ns() - start) // 1000
            call = raw[1]["input"][-2]
            meta["output"] = output(call, LABEL) + tokens(LABEL, "OK")
            meta["down"] = sum(
                len(driver.response_events(raw[0]["model"], *args))
                for args in [
                    (1, call["name"], call["arguments"], call["call_id"]),
                    (2, None, None, None),
                ]
            )
            aux = json.loads((path / f"aux{q}").read_text())
            meta["title"] = sum(
                charge(dict(pkt, tools=[]), LABEL)
                for kind, _, pkt in aux
                if kind == "title"
            )
            require(
                owner.permits(owner.ticket, raw[0])
                and owner.permits(owner.ticket, raw[1])
            )
            full = meter(previous.get("full"), *raw, None, None)
            previous["full"] = raw[1]
            for name, archive in archives.items():
                guess, us = estimates[name] if name != "ideal" else (task.need, 0)
                start = perf_counter_ns()
                row, previous[name] = paired(
                    owner,
                    raw,
                    plans,
                    tags,
                    guess,
                    lambda task=task: task.need,
                    archive,
                    previous.get(name),
                )
                yield dict(
                    **meta,
                    policy=name,
                    select_us=us,
                    audit_us=(perf_counter_ns() - start) // 1000,
                    full_in=full["front"] + full["back"],
                    full_match=full["front_match"] + full["back_match"],
                    full_up=full["upload"],
                    **row,
                )
    finally:
        owner.revoke()


if __name__ == "__main__":
    case, bank = sys.argv[1:]
    require(case in TOPICS and bank in ("A", "B", "C"))
    with subprocess.Popen(
        ["node", str(Path(__file__).with_name("inline.mjs"))],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as proc:
        rows = [row for t in (1, 2, 3) for row in trial(proc, case, t, bank)]
        proc.stdin.close()
        require(proc.wait() == 0)
    save(f"{bank}-{case}.csv", rows)
