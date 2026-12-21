"""Replay paired MCP replies through OpenCode. Local only. No provider credentials."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tests import driver
from .demand import ENCODERS, READER, count, replay_call, wire
from .measure import check
from .records import read_records

ARMS = ("eager", "serial", "stable-serial", "batch", "stable-batch", "preview", "stable-preview",
        "stable-batch-full")


def targets(item):
    if item["case"].startswith("ocr"):
        return [{"path": "/width"}, {"path": "/lines", "start": 0, "count": 3}]
    return [{"path": "/total_pages"}, {"path": "/pages", "start": 0, "count": 1}]


def summarize(frames):
    # Repeated slot numbers denote byte-identical items within this run only.
    slots, lengths, layouts = {}, [], []

    def slot(item):
        text = wire(item)
        if text not in slots:
            slots[text] = len(slots)
            lengths.append(count(ENCODERS["o200k_base"], text))
        return slots[text]

    last = frames[-1]
    calls = [p for p in last["input"] if "call_id" in p]
    reader = next((t for t in last["tools"] if t.get("name") == READER), None)
    for i, body in enumerate(frames):
        check(body.get("model") == driver.MODEL, "unexpected model")
        check(body.get("prompt_cache_key") == last.get("prompt_cache_key"), "routing key changed")
        tools = []
        for tool in body["tools"]:
            if tool.get("name") == READER:
                check(reader == tool, "schema changed")
                tools.append("reader")
            else:
                tools.append(slot(tool))
        messages = body["input"]
        check(messages[len(messages)-2*i:] == calls[:2*i], "changed call history")
        initial = messages[:len(messages)-2*i]
        check(all("call_id" not in p for p in initial), "unexpected call")
        layouts.append([tools, [slot(p) for p in initial]])
    return {"lengths": lengths, "layouts": layouts, "reader": reader, "calls": calls,
            "has_key": bool(last.get("prompt_cache_key"))}


def collect(item, source, arm):
    commands, calls, program, options = replay_call(item, source, "baseline" if arm == "eager" else "read")
    picks = targets(item)
    if arm.startswith("stable-"):
        options["stableReader"] = True
    if "batch" in arm:
        options["batchRead"] = True
    if "preview" in arm:
        options["previewReads"] = {item["tool"]: picks}
    if arm == "serial":
        package = os.environ["SERIAL_DIR"]
    elif arm == "eager":
        package = os.environ["EAGER_DIR"]
    else:
        package = os.environ.get("PLUGIN_DIR", str(Path(__file__).resolve().parents[2]))
    frames = []

    def follow(body):
        frames.append(body)
        step = len(frames) - 1
        if not step:
            return
        first = next(p for p in body["input"] if p.get("call_id") == driver.CALL_ID and "output" in p)
        view = driver.parse(first["output"])
        if view.get("$mcpOutput") != READER:
            return
        if "serial" in arm and step <= 2:
            return {"ref": view["ref"], **picks[step-1]}
        if "batch" in arm and step == 1:
            return {"ref": view["ref"], "path": picks}
        if arm.endswith("-full") and step == 2:
            return {"ref": view["ref"], "path": ""}

    with patch.dict(os.environ, PLUGIN_DIR=package):
        receipts, _ = driver.run(commands, calls, program, options, follow=follow)
    check(receipts == [calls[0][1]], "expected exactly one MCP call")
    check(2 <= len(frames) <= 4, "unexpected request count")
    return frames


if __name__ == "__main__":
    driver.check_version()
    dest = Path(sys.argv[1])
    dest.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "reply.json"
        for key, item in read_records("internal").items():
            if len(sys.argv) > 2 and key not in sys.argv[2:]:
                continue
            source.write_text(wire(item))
            for arm in ARMS:
                name = key.removesuffix(".json") + "." + arm + ".json"
                record = summarize(collect(item, source, arm))
                with (dest / name).open("x") as f:
                    print(wire(record), file=f)
                print(name, len(record["layouts"]), flush=True)
