"""Isolated OpenCode primary requests with deterministic local tool choices."""

import json
import os
import shutil
import sys
import time
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tests import driver, real

from . import scale_sources as s
from .demand import wire
from .measure import check

# The local test controller outlives its CLI children, with one monotonic clock.
AUTHORITY = str(uuid.uuid4())
NAME = "mcp_history_read"
TEXT = "files_read_text_file"
PDF = "reader_read_pdf_as_text"
PROMPT = "Read the current sample and verify the requested historical snapshot if needed. Say OK."


def install(target):
    here = Path(__file__).resolve().parent
    repo = here.parents[1]
    target.mkdir()
    for source in [repo / "package.json", *repo.glob("*.mjs")]:
        shutil.copyfile(source, target / source.name)
    shutil.copyfile(here / "brief_entry.mjs", target / "index.js")
    for name in ("fold.mjs", "checkpoint.mjs"):
        shutil.copyfile(here / name, target / name)


def update(root, code, scale=1):
    import fitz

    article = Path("fixtures/zh.txt").read_text()
    note = root / "docs/status.txt"
    file = root / "docs/sample.pdf"
    with fitz.open() as doc:
        for p in range(1, 4):
            page = doc.new_page()
            page.insert_text((40, 50), f"Sensor {code}  Sheet {p}  Archive log")
            for i in range(14 * scale):
                page.insert_text(
                    (40, 90 + (35 // scale) * i),
                    f"Dock {p}   item {i + 1}   Check the dispatch count before the next delivery. Verified lot {code * p + i}.",
                    fontsize=10,
                )
        binary = doc.tobytes(no_new_id=True)
    for path, data in [
        (
            note,
            (
                f"Sensor {code}\n" + (article + "\n") * (3 * scale) + f"End {code}"
            ).encode(),
        ),
        (file, binary),
    ]:
        stat = path.stat()
        path.write_bytes(data)
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        check(path.stat().st_mtime_ns == stat.st_mtime_ns, "Uncontrolled mtime")


def snapshot(value):
    try:
        view = json.loads(value)
        if isinstance(view, dict) and view.get("snapshot") is True:
            return view["ref"]
    except (TypeError, ValueError):
        pass
    return None


def partition_reads(reads, width):
    if width in (2211, 21111):
        if not reads:
            return []
        if len(reads) != 6:
            raise ValueError("Six candidates required for serial tails")
        split = 4 if width == 2211 else 2
        return [reads[i : i + 2] for i in range(0, split, 2)] + [
            [v] for v in reads[split:]
        ]
    if not 0 <= width <= 6:
        raise ValueError("Invalid width")
    size = width or 1
    return [reads[i : i + size] for i in range(0, len(reads), size)]


def turn(
    home,
    root,
    index,
    name,
    code,
    past,
    read=(),
    deny=(),
    cap=None,
    trial=None,
    decide=None,
    inline=False,
    width=0,
    schedule=None,
):
    cases = s.cases(root)
    cases[PDF]["pages"] = "1-3"
    names = [name, TEXT if name == PDF else PDF]
    calls = [(n.partition("_")[0], n.partition("_")[2], cases[n]) for n in names]
    commands = {
        k: [sys.executable, "-I", real.__file__, "{receipt}", k, *v]
        for k, v in s.commands(root).items()
        if k in ("reader", "files")
    }
    trace = Path(home) / f"trace-{index}"
    grants = [{"name": n, "args": wire(cases[n])} for n in names if n not in deny]
    opts = {
        "tools": [],
        "simulatedHost": trial is None,
        "grants": grants,
        "epoch": "test-grant",
        "managed": [TEXT, PDF],
        "trace": str(trace),
    }
    if trial:
        opts["trial"] = {
            **trial,
            "run": trial.get("run", AUTHORITY),
            "tick": time.monotonic_ns() // 1000000,
        }
        opts["epoch"] = trial.get("epoch", "test-grant")
    if decide:
        opts["dynamic"] = True
        opts["inline"] = inline
    opts["batch"] = bool(width)
    frames = []
    refs = {}

    issued = []

    def grouped():
        return issued if schedule is not None else partition_reads(read, width)

    def follow(body):
        frames.append(body)
        items = body["input"]
        active = {t["name"] for t in body["tools"]}
        check(
            set(names) - set(deny) <= active and not set(deny) & active,
            "Grant mismatch",
        )
        if len(frames) == 1:
            earlier = {
                p["call_id"]: p["output"]
                for p in items
                if p.get("type") == "function_call_output"
            }
            if trial:
                for x in items:
                    if x.get("role") == "user":
                        text = x["content"][0]["text"]
                        if "Historical snapshot refs: " in text:
                            saved = json.loads(
                                text.split("Historical snapshot refs: ")[-1]
                            )
                            for j in trial.get("recover", []):
                                refs[j] = next(
                                    d["ref"]
                                    for d in saved
                                    if d["id"] == driver.CALL_ID + str(j)
                                )
            for j, (tool, raw) in enumerate(past):
                cid = driver.CALL_ID + str(j)
                if trial and cid not in earlier:
                    continue
                sent = earlier[cid]
                if tool in deny or trial and trial.get("deny_path") == tool:
                    check(sent == "Snapshot unavailable", "Revoked source leaked")
                elif NAME in deny or decide and NAME not in active:
                    if inline and sent != raw:
                        origin = json.loads(sent)["identical_text_from"]
                        earlier_index = next(
                            k for k in range(j) if driver.CALL_ID + str(k) == origin
                        )
                        check(
                            earlier[origin] == raw
                            and past[earlier_index] == (tool, raw),
                            "Unresolvable inline output",
                        )
                    else:
                        check(sent == raw, "Lost fallback")
                else:
                    refs[j] = snapshot(sent)
                    check(
                        refs[j] and raw[:50] in json.loads(sent)["excerpt"],
                        f"Expected summary for {j}, type={type(sent)}, size={len(sent)}",
                    )
            return None
        recent = [p for p in items if p.get("type") == "function_call_output"][-1]
        if len(frames) == 2:
            check(
                recent["call_id"] == driver.CALL_ID + str(index)
                and not snapshot(recent["output"]),
                "Current source was altered",
            )
        else:
            group = grouped()[len(frames) - 3]
            values = [past[t][1] if isinstance(t, int) else None for t in group]
            check(
                (
                    json.loads(recent["output"]) == values
                    if width
                    else recent["output"] == (values[0] or "Snapshot unavailable")
                ),
                "Non-exact reconstruction or foreign access",
            )
        pos = len(frames) - 2
        if schedule is not None:
            next_group = next(schedule, None)
            if next_group:
                issued.append(next_group)
                read.extend(next_group)
        if pos < len(grouped()):
            ids = [refs[t] if isinstance(t, int) else t for t in grouped()[pos]]
            return {"refs": ids} if width else {"ref": ids[0]}
        return "OK"

    follow.decide = decide
    follow.reader = NAME
    follow.cap = cap
    follow.rules = [{"action": n, "resource": "*", "effect": "deny"} for n in deny]
    if trial and trial.get("deny_path"):
        target = trial["deny_path"]
        arg = cases[target]
        follow.rules.append(
            {
                "action": target,
                "resource": arg.get("file_path", arg.get("path")),
                "effect": "deny",
            }
        )
    receipts, answer = driver.run(
        commands,
        calls,
        None,
        opts,
        follow=follow,
        dialogue=(home, index, False),
        prompt=PROMPT,
        max_bytes=524288,
    )
    check(
        len(frames) == 2 + len(grouped()) and len(receipts) == 1,
        "Wrong calls or missing reread",
    )
    check(
        isinstance(answer, str) and receipts[0][1]["content"][0]["text"] == answer,
        "Source bytes changed",
    )
    s.check_revision(name, answer, code)
    if name == PDF:
        check(len(json.loads(answer)["pages"]) == 3, "Wrong PDF range")
    check(trace.is_file(), "Missing history hook")
    raw = [json.loads(line) for line in trace.read_text().splitlines()]
    check(len(raw) == len(frames), "Unobserved step")
    past.append((name, answer))
    return {
        "turn": index + 1,
        "tool": name,
        "version": code,
        "read": [j + 1 if isinstance(j, int) else -1 for j in read],
        "deny": list(deny),
        "cap": cap,
        "steps": list(zip(raw, frames, strict=True)),
    }, refs


def changes(q, stride):
    if q == 35:
        return [], [NAME]
    if q == 1 or q % stride:
        return [], []
    read = []
    if q % 12 == 0:
        read.append(q - 3)
    elif q % 20 == 0:
        read.append("invalid-snapshot")
    return [*read, max(0, q - 10)], []


def run(dest, mode, count):
    driver.check_version()
    dest.mkdir()
    root = (dest / "fixture").resolve()
    s.prepare(root)
    plugin = (dest / "plugin").resolve()
    install(plugin)
    past = []
    with patch.dict(os.environ, PLUGIN_DIR=str(plugin)), TemporaryDirectory() as home:
        for i in range(count):
            code = 207 if i < count // 2 else 603
            changing = mode in ("every4", "every2", "every1")
            if changing:
                code = 401 + i
            if changing or i in (0, count // 2):
                update(root, code)
            name = (
                TEXT
                if mode == "zh" or ((mode == "mixed" or changing) and i % 2 == 0)
                else PDF
            )
            read = []
            if i % 10 == 9:
                if mode == "mixed" and i in (19, 39, 59):
                    read.append(i - 2)
                if mode == "mixed" and i in (29, 49):
                    read.append("invalid-snapshot")
                read.append(max(0, i - 10))
            deny = [NAME] if mode == "mixed" and i == 34 else []
            if changing:
                read, deny = changes(i + 1, int(mode[-1]))
                if len(read) == 2 and isinstance(read[0], int):
                    check(
                        past[read[0]][1] != past[read[1]][1],
                        "Indistinguishable wrong target",
                    )
            record, _ = turn(home, root, i, name, code, past, read, deny)
            (dest / f"{i + 1}.json").write_text(wire(record))
            print(mode, i + 1, code, len(past[-1][1]), len(read), flush=True)


if __name__ == "__main__":
    run(Path("run-" + sys.argv[1]), sys.argv[1], int(sys.argv[2]))
