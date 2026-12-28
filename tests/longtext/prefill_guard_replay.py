"""Only local sinks. Reuse the paid experiment's request shape, never its sender."""

import re
from time import perf_counter_ns

from tests.driver import parse

from .adaptive_table import require
from .brief_meter import charge, output, tokens
from .delivery import Authority, BoundOwner, GrantSource
from .demand import wire
from .prefill_guard import RATES, eligible, prefer_compact, retain
from .prefill_live import PREFIX, SEALS, SOURCE, TAGS, URL, frame, packet, page
from .prefill_lookup import selective
from .prefill_replay import recover, submit
from .session_frames import match
from .stable_batch import Archive, Stage

LABEL = "o200k_base"


def body(kind, trial, i):
    if kind == "short":
        return page(i)
    lines = []
    for j in range({"long": 82, "extended": 216}[kind]):
        if trial == 1:
            text = f"<p>Warehouse rack {j + 1}. Allocate {136 + j * 13} units of dried fruit to depot {j % 13}. Confirm the weight on scale {j % 9} and file the packing slip under order {6003 + j} before the evening shipment.</p>"
        elif trial == 2:
            text = f"<p>第{j + 1}号区间，审核批次{803 + j}，实际出库{j * 13 + 52}件。检查托盘编号、装箱单和签收记录，发现异常时保留当日原件。</p>"
        else:
            text = f"<tr><td>Rack {j + 1}</td><td>批次 {512 + j}</td><td>Load {320 + 6 * j} boxes of maps, verify seals, and print receipt {j + 8203}.</td></tr>"
        lines.append(text)
    if trial == 3:
        # Move a second edit away from the header to make the splices larger.
        k = len(lines) // 3
        lines[k] = lines[k].replace("Rack", f"Recount {i} rack")
    return page(i).replace("</body>", "".join(lines) + "</body>")


def source(kind):
    if kind == "short":
        return SOURCE
    return dict(SOURCE, args=wire({"url": URL, "raw": True, "max_length": 64000}))


def host(kind):
    issuer = Authority([source(kind)])
    return BoundOwner(issuer, GrantSource(issuer))


def fixture(task, kind, trial):
    raw = frame(task)
    for i in range(1, 7):
        raw["input"][4 * i - 3]["arguments"] = source(kind)["args"]
        raw["input"][4 * i - 2]["output"] = f"{PREFIX}{URL}:\n{body(kind, trial, i)}"
    return raw


def proposal(raw, grant):
    import subprocess
    from pathlib import Path

    message = {
        "raw": raw,
        "grant": grant,
        "tags": TAGS,
        "session": "synthetic",
        "delta": "splice",
    }
    p = subprocess.run(
        ["node", str(Path(__file__).with_name("inline.mjs"))],
        input=wire(message) + "\n",
        text=True,
        capture_output=True,
        check=True,
        timeout=10,
    )
    return parse(p.stdout), len((wire(message) + "\n" + p.stdout).encode())


def measure(body, arm):
    prefix = max(
        i for i, item in enumerate(body["input"]) if item.get("role") == "user"
    )
    common = charge(dict(body, input=body["input"][:prefix]), LABEL) - 2
    return {
        arm + "_in": charge(body, LABEL),
        arm + "_prefix": common,
        arm + "_block": eligible(common),
        arm + "_bytes": len(wire(body).encode()),
    }


def replay(owner, raw, grade, state=None):
    """Build three independent local first sends. Reveal labels only afterwards."""
    start = perf_counter_ns()
    if state is None:
        state = {}
    if state.setdefault("owner", owner) is not owner:
        raise PermissionError("different archive owner")
    sent = []
    owner.write(
        owner.lease(), raw, lambda: sent.append(packet(raw, "full", "full", False))
    )
    full = sent.pop()
    state.setdefault("full", Archive()).accept(full)
    record = measure(full, "full")
    record["full_us"] = (perf_counter_ns() - start) // 1000
    args = raw["input"][1]["arguments"]
    grant = {"name": SOURCE["name"], "args": args}
    plan, record["ipc_bytes"] = proposal(raw, grant)
    require(plan["ids"] == plan["changed"] == TAGS[1:5])
    users = [p["content"] for p in raw["input"] if p.get("role") == "user"]
    results = [p["output"] for p in raw["input"] if p["type"] == "function_call_output"]
    editions = [int(re.search(r"Edition (\d+)", s)[1]) for s in results]
    require(
        editions == list(range(401, 407))
        and all(
            f"Seal {seal}." in text for seal, text in zip(SEALS, results, strict=True)
        )
    )
    record["doc"] = tokens(LABEL, results[-1])
    record["setup_us"] = (perf_counter_ns() - start) // 1000
    candidates = {}
    for name in ("old", "new"):
        start = perf_counter_ns()
        ids = (
            selective(users[-1], users[:-1], editions[:-1])
            if name == "old"
            else retain(users[-1], editions[:-1])
        )
        if name == "new" and ids is None:
            record["new_us"] = (perf_counter_ns() - start) // 1000
            continue
        stage = Stage(owner, raw, plan["compact"], plan["ids"])
        early = [
            k
            for i, k in enumerate(TAGS, 1)
            if k in stage.remaining and (ids is None or i in ids)
        ]
        head = packet(submit(stage, early, None), name, "selective", False)
        state.setdefault(name, Archive()).accept(head)
        record.update(measure(head, name))
        record[name + "_us"] = (perf_counter_ns() - start) // 1000
        candidates[name] = (stage, early, head)
    start = perf_counter_ns()
    for rate in RATES:
        use = "new" in candidates and prefer_compact(
            record["full_in"],
            record["new_in"],
            record["full_block"],
            record["new_block"],
            rate / 100,
            state.get(rate),
        )
        state[rate] = "compact" if use else "full"
        record[f"choose{rate}"] = int(use)
    record["decision_us"] = (perf_counter_ns() - start) // 1000
    wanted = grade()
    answer = wire({"seals": [SEALS[i - 1] for i in (*wanted, 6)]})
    record.update(
        answer=tokens(LABEL, answer),
        answer_bytes=len(answer.encode()),
        need=" ".join(map(str, wanted)),
        unresolved=int("new" not in candidates),
    )
    for name in ("old", "new"):

        def put(name=name, **fields):
            record.update({name + "_" + k: v for k, v in fields.items()})

        put(
            early="",
            missed="",
            repair=0,
            repair_block=0,
            call=0,
            reset=0,
            repair_bytes=0,
            reset_bytes=0,
            repair_us=0,
        )
        if name not in candidates:
            put(prefix=0, block=0, **{"in": 0, "bytes": 0})
            continue
        stage, early, head = candidates[name]
        missing = [TAGS[i - 1] for i in wanted if TAGS[i - 1] in stage.remaining]
        put(
            early=" ".join(k[-1] for k in early),
            missed=" ".join(k[-1] for k in missing),
        )
        # With complete evidence, quote a separate stress case: an unnecessary
        # read of one omitted original followed by a cold restart.
        probe = missing or sorted(stage.remaining)[:1]
        if probe:
            begin = perf_counter_ns()
            repair, restart = recover(stage, probe)
            follow = packet(
                repair, name, "selective", False, {"call_id": "call_fixture"}
            )
            call = follow["input"][-2]
            reset = packet(restart, name, "selective", False)
            reset["tool_choice"] = "none"
            require(
                follow["input"][:-2] == head["input"]
                and reset["input"] == full["input"]
            )
            put(
                repair=charge(follow, LABEL),
                repair_block=eligible(match(head, follow)),
                call=output(call, LABEL),
                reset=charge(reset, LABEL),
                repair_bytes=len((wire(call) + wire(follow)).encode()),
                reset_bytes=len(wire(reset).encode()),
                repair_us=(perf_counter_ns() - begin) // 1000,
            )
    return record
