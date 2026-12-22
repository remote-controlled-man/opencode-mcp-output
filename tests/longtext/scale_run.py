"""Capture complete OpenCode requests locally for the page-range study."""

import argparse
import re
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from tests import driver
from . import replay
from .cache_run import summarize
from .demand import READER, wire
from .measure import check
from .scale import assess, fixture, pack, schedule, verify


def trial(size, share, plan, *, defaults=False, code=False, infer=None):
    doc, selection, _ = fixture(size, share)
    text = wire(doc)
    tool = "docs.extract"
    item = {"tool": tool, "args": {},
            "schema": {"type": "object", "properties": {"pages": {"type": "array"}}},
            "reply": {"structuredContent": doc, "content": [{"type": "text", "text": text}]}}
    options = {"tools": [tool]}
    if plan != "eager":
        options.update(onDemand=[tool], readLimitBytes=524288)
    if defaults:
        options.pop("readLimitBytes", None)
    if plan in ("auto", "hint"):
        policy = {} if plan == "auto" else {"expectedFraction": share / 100}
        options["autoRead"] = {tool: policy}
    frames = []
    arrivals = []
    answers = []

    def follow(body):
        arrivals.append(time.monotonic())
        frames.append(body)
        if len(frames) == 1:
            return
        if infer is not None:
            reply = infer(body)
            if isinstance(reply, str):
                answers.append(reply)
            return reply
        output = body["input"][-1]["output"]
        if len(frames) == 2:
            if defaults and not output.startswith('{"$mcpOutput":'):
                return
            view = driver.parse(output)
            if view.get("$mcpOutput") == READER:
                return {"ref": view["ref"], **selection}
        value = driver.parse(output)
        first = selection["start"]
        pages = value if isinstance(value, list) else value["pages"][first:first + share]
        codes = [int(re.search(r"\bTag (\d+)\b", page)[1]) for page in pages]
        answers.append(wire({"codes": codes}))
        return answers[-1]

    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "source.json"
        source.write_text(wire(item))
        command = [sys.executable, "-I", replay.__file__, str(source), "{receipt}"]
        program = "return await tools.docs.extract({})" if code else None
        question = (f"Call docs.extract. Return the Tag integers for {share} consecutive pages "
                    f"starting at P{selection['start']} in order as a JSON object with a codes array. "
                    "If given a directory, use one range read.")
        start = time.monotonic()
        receipts, _ = driver.run({"docs": command}, [("docs", "extract", {})], program, options,
                                 follow=follow, max_bytes=None if defaults else 1048576, prompt=question)
        elapsed = round(1000 * (time.monotonic() - start))
    check(receipts == ["extract"] and len(frames) in (2, 3), "Wrong source or read count")
    if infer is not None and infer.rejected:
        return dict(size=size, share=share, plan=plan, ms=elapsed, rejected=True, answer=answers[0])
    captured = summarize(frames)
    calls = captured["calls"]
    if defaults and len(calls) == 2:
        output = calls[1]["output"]
        check(len(output) < len(text) and "full output saved to " in output and not captured["reader"],
              "Unexpected fallback")
        return "host truncated, no reader"
    route = verify(doc, selection, [p["output"] for p in calls[1::2]])
    if defaults:
        return "verified " + route
    if plan in ("range", "eager"):
        check(route == plan, "Unexpected route")
    check(bool(captured["reader"]) == (route == "range"), "Wrong reader visibility")
    answer, = answers
    read_ms = round(1000 * (arrivals[2] - arrivals[1])) if route == "range" else 0
    return pack(captured, size, share, plan, elapsed, read_ms, answer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--defaults", action="store_true", help="Probe the default host and reader limits")
    args = parser.parse_args()
    driver.check_version()
    if args.defaults:
        for size in (10000, 12000, 100000):
            for code in (False, True):
                print(size, "code" if code else "direct", trial(size, 1, "range", defaults=True, code=code))
        return
    if not args.output:
        parser.error("supply a new output path or use --defaults")
    with args.output.open("x") as fp:
        for size, share, plan in schedule():
            row = trial(size, share, plan)
            result = assess(row)
            print(wire([f"{size}.{share}.{plan}", row]), file=fp, flush=True)
            print(size, share, plan, result["tokens"], row["ms"], flush=True)


if __name__ == "__main__":
    main()
