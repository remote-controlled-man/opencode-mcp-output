"""Collect real OpenCode request sequences for fixed, public OCR and PDF replies."""

import json
import os
import sys
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import tiktoken

from tests import driver
from . import replay
from .measure import ENC, check
from .records import read_records

READER = "mcp_output_read"
ENCODERS = {name: tiktoken.get_encoding(name) for name in ENC}


def wire(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def count(enc, text):
    return len(enc.encode_ordinary(text))


def plans(item):
    yield "baseline", []
    if item["case"] == "pdf-short":
        yield "short", []
        return
    ocr = item["case"].startswith("ocr")
    field = {"path": "/lines/0/confidence" if ocr else "/pages/0/char_count"}
    page = {"path": "/lines" if ocr else "/pages", "start": 0, "count": 3 if ocr else 1}
    yield "field", [field]
    yield "page", [page]
    yield "both", [field, page]
    yield "full", [{"path": ""}]
    if item["mode"] == "code":
        yield "known-field", []
        yield "known-page", []


def replay_call(item, source, plan):
    path = item["tool"]
    server, tool = path.split(".")
    args = item["args"]
    program = None
    if item["mode"] == "code":
        program = (
            f"const r = await tools.{path}({json.dumps(args)})\n"
            'if (typeof r.full_text !== "string" || !r.full_text.length) throw Error("Missing original")\n'
            "return r"
        )
        if plan.startswith("known-"):
            ocr = server == "vision"
            if plan == "known-field":
                expression = "r.lines[0].confidence" if ocr else "r.pages[0].char_count"
            else:
                expression = "r.lines.slice(0,3)" if ocr else "r.pages.slice(0,1)"
            program = program.removesuffix("return r") + "return {value:" + expression + ",warning:r.warning}"
    commands = {server: [sys.executable, "-I", replay.__file__, str(source), "{receipt}"]}
    options = {k: [path] for k in ("tools", "deduplicate", "compactFullText")}
    if server == "reader":
        options["allowMissingSchema"] = [path]
    if plan != "baseline":
        options["onDemand"] = [path]

    return commands, [(server, tool, args)], program, options


def observe(item, source, plan, queries):
    commands, calls, program, options = replay_call(item, source, plan)
    frames = []

    def follow(body):
        # Keep only the synthetic calls and reader definition. Count unrelated context in place.
        items = [p for p in body["input"] if "call_id" in p]
        defs = [t for t in body["tools"] if t.get("name") == READER]
        other = [p for p in body["input"] if "call_id" not in p]
        other += [t for t in body["tools"] if t.get("name") != READER]
        context = {k: sum(count(enc, wire(p)) for p in other) for k, enc in ENCODERS.items()}
        step = len(frames)
        frames.append({"calls": items, "reader": defs, "context": context})
        check(len(items) == 2 * step, "Missing or repeated call")
        if 1 <= step <= len(queries):
            view = driver.parse(items[1]["output"])
            check(view.get("$mcpOutput") == READER, (item["case"], plan, list(view)))
            return {"ref": view["ref"], **queries[step - 1]}

    use_old = patch.dict(os.environ, PLUGIN_DIR=os.environ["BASELINE_DIR"])
    with use_old if plan == "baseline" else nullcontext():
        seen, _ = driver.run(commands, calls, program, options, follow=follow)
    check(seen == [calls[0][1]] and len(frames) == len(queries) + 2, "Wrong number of calls")
    for i, frame in enumerate(frames):
        check(frame["calls"] == frames[-1]["calls"][:2*i], "History changed during a read")
        check(len(frame["reader"]) == int(i > 0 and bool(queries)), "Unexpected reader exposure")
        if i:
            check(frame["reader"] == frames[1]["reader"], "Reader schema changed")
    return {"context": [f["context"] for f in frames], "reader": frames[-1]["reader"],
            "calls": frames[-1]["calls"]}


if __name__ == "__main__":
    driver.check_version()
    dest = Path(sys.argv[1])
    dest.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "replay.json"
        for key, item in read_records("internal").items():
            if len(sys.argv) > 2 and key not in sys.argv[2:]:
                continue
            source.write_text(wire(item))
            for plan, queries in plans(item):
                name = key.removesuffix(".json") + "." + plan + ".json"
                if (dest / name).exists():
                    raise FileExistsError(name)
                result = observe(item, source, plan, queries)
                (dest / name).write_text(wire(result))
                print(name, len(result["calls"]), flush=True)
