"""Run four live MCP servers with an isolated OpenCode client. Local by default."""

import argparse
import os
import sys
import time
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from tests import driver, real
from .cache_run import targets
from .choice_run import INSTRUCTIONS, OUTPUT, Meter, elapsed, options, prepare_pdf, source
from .demand import READER, wire
from .feedback import PAGES, POLICY, TASKS, digest, schedule, stamps
from .measure import check
from .usage import credential, metering, request
from .warm import ready


def normalize(text, root):
    # Vision may return both spellings in one result, including inside a JSON string.
    for prefix in (root, root.removeprefix("/private")):
        text = text.replace(prefix + "/fixtures/", "/tmp/bench/fixtures/")
    check("/private/tmp/" not in text and root.removeprefix("/private") + "/" not in text,
          "Unexpected local path")
    return text


class Session:
    """Meter a no-action calibration, then accept at most one read of the current result."""

    def __init__(self, name, respond):
        self.field = {"ocr": "lines", "pdf": "pages", "word": "result", "read": "content"}[name.split("-")[0]]
        self.respond = respond
        self.group = "mcp-feedback-" + uuid4().hex
        self.steps = []
        self.ready = True
        self.answer = None

    def __call__(self, body):
        check(self.ready, "Repeated request")
        self.ready = False
        data = request(driver.parse(normalize(wire(body), str(Path.cwd()))), self.group)
        data.update(instructions=INSTRUCTIONS + " If no result is present yet, respond OK. "
                    'You have at most one read. For multiple unrelated fields use path "". Omit chunk.',
                    parallel_tool_calls=False, max_output_tokens=OUTPUT)
        check(all(t["type"] in ("function", "custom") for t in data["tools"]), "Unexpected tool type")
        calls = [p for p in data["input"] if "call_id" in p]
        turn = len(self.steps)
        check(len(calls) == 2 * turn and turn <= 2, "Unexpected history")
        allow = False
        if turn:
            check(calls[0]["call_id"] == calls[1]["call_id"] == driver.CALL_ID, "Wrong source")
            view = driver.parse(calls[1]["output"])
            check(self.field in view.get("fields", view.get("data", view)), "Missing result")
            if turn == 1:
                self.initial = calls[1]["output"]
                allow = view.get("$mcpOutput") == READER
                if allow:
                    check(any(t["name"] == READER for t in data["tools"]), "Missing reader")
                    data["tool_choice"] = {"type": "allowed_tools", "mode": "auto",
                                           "tools": [{"type": "function", "name": READER}]}
            else:
                check(self.initial == calls[1]["output"] and calls[2]["name"] == READER and
                      driver.parse(calls[2]["arguments"]) == self.steps[1]["read"] and
                      calls[2]["call_id"] == calls[3]["call_id"], "Changed result or reader call")
                self.steps[1]["result"] = calls[3]["output"]
        start = time.monotonic()
        result = self.respond(data)
        step = {**metering(result), "tier": result.get("service_tier"), "ms": elapsed(start)}
        self.steps.append(step)
        self.usage = result["usage"]
        actions = [p for p in result["output"] if p["type"].endswith("_call")]
        if not turn:
            check(not actions and step["status"] == "completed", "Calibration failed")
            self.ready = True
            return
        if actions:
            check(allow and len(actions) == 1 and actions[0]["type"] == "function_call" and
                  actions[0]["name"] == READER and step["status"] == "completed", "Unexpected action")
            args = driver.parse(actions[0]["arguments"])
            check(isinstance(args, dict) and args.get("ref") and args["ref"] == view["ref"]
                  and isinstance(args.get("path"), str) and set(args) <= {"ref", "path", "start", "count"},
                  "Read outside the current result or invalid arguments")
            step["read"] = args
            self.ready = True
            return args
        self.answer = "".join(c["text"] for p in result["output"] if p["type"] == "message"
                              for c in p["content"] if c["type"] == "output_text")
        self.finished = time.monotonic()
        return self.answer


def config(name, plan):
    settings = options("pdf-three" if name in PAGES else name, "eager" if plan == "eager" else "single")
    tool = TASKS[name]["tool"]
    if plan != "eager":
        settings["readLimitBytes"] = 524288
        if tool.startswith(("vision.", "reader.")):
            settings["previewReads"] = {tool: targets({"case": name})}
    if plan == "feedback":
        settings["autoRead"] = {tool: POLICY}
    return settings


def prepare():
    import fitz

    prepare_pdf()
    for name, pages in PAGES.items():
        with fitz.open("fixtures/en.pdf") as src, fitz.open() as doc:
            for number in stamps(pages):
                doc.insert_pdf(src)
                doc[-1].insert_text((34, 810), f"Dispatch {number}")
            doc.save(f"fixtures/{name}.pdf")


def observer(tmp):
    # Test-only wrapper. Observe the host's own source message at the context hook.
    module = Path(__file__).resolve().parents[2] / "reader.mjs"
    (tmp / "package.json").write_text(wire({"name": "observer", "type": "module", "main": "index.js"}))
    (tmp / "index.js").write_text("""
import { Plugin } from "@opencode/plugin"
import { writeFileSync } from "node:fs"
import { setup } from %s
export default Plugin.define({ id: "observer", async setup(ctx) {
  await setup(ctx)
  let saved = false
  await ctx.session.hook("context", async r => {
    if (saved) return
    const messages = await ctx.session.context({ sessionID: r.sessionID })
    const msg = messages.find(m => m.type === "assistant" && m.content.some(p => p.id === %s))
    if (!msg) return
    const { input, cache } = msg.tokens
    writeFileSync(%s, JSON.stringify({ input, cache, ms: msg.time.streamed - msg.time.created }))
    saved = true
  })
} })
""" % (wire(module.as_uri()), wire(driver.CALL_ID), wire(str(tmp / "signal"))))


def trial(name, plan, respond):
    task = TASKS[name]
    server, tool = task["tool"].split(".")
    cmd, args = source(name)
    if name in PAGES:
        args["file_path"] = str(Path.cwd() / "fixtures" / (name + ".pdf"))
    program = f"return await tools.{task['tool']}({wire(args)})" if task["mode"] == "code" else None
    run = Session(name, respond)
    with TemporaryDirectory() as tmp, patch.dict(os.environ, PLUGIN_DIR=tmp):
        observer(Path(tmp))
        with ready(cmd) if server != "files" else nullcontext(cmd) as target:
            relay = [sys.executable, "-I", real.__file__, "{receipt}", server, *target]
            start = time.monotonic()
            receipts, initial = driver.run({server: relay}, [(server, tool, args)], program, config(name, plan),
                                           follow=run, max_bytes=1048576, prompt=task["question"])
        signal = driver.parse((Path(tmp) / "signal").read_text())
    ((who, reply, schemas),) = receipts
    check(who == server and tool in schemas and not reply.get("isError"), "Source failed")
    check(run.answer is not None and run.initial == normalize(initial, str(Path.cwd())),
          "Incomplete session")
    original = reply.get("structuredContent")
    if original is None:
        original = driver.parse(reply["content"][0]["text"])
    row = {"initial": run.initial, "steps": run.steps, "answer": run.answer, "signal": signal,
           "ms": round(1000 * (run.finished - start)),
           "visibleBytes": len(initial.encode()), "sourceBytes": len(wire(original).encode())}
    original = driver.parse(normalize(wire(original), str(Path.cwd())))
    row["sourceHash"] = digest(original)
    if plan == "eager":
        row["source"] = original
    return row


def simulate(data):
    from .test_choice import Choice

    if data["tool_choice"] == "none":
        result = Choice.response(answer="OK")
    else:
        view = driver.parse(data["input"][-1]["output"])
        result = Choice.response(call={"ref": view["ref"], "path": ""})
    result["usage"].update(input_tokens=10000, input_tokens_details={"cached_tokens": 8000},
                           total_tokens=10020, output_tokens_details={"reasoning_tokens": 0})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--send", action="store_true", help="Paid run, maximum 72 attempts and USD 8")
    parser.add_argument("--keychain", action="store_true", help="Use the project key on macOS")
    args = parser.parse_args()
    if args.keychain and not args.send:
        parser.error("--keychain requires --send")
    ledger = args.output.with_suffix(".ledger")
    output = args.output
    check(not ledger.exists() and not output.exists(), "Use new ledger and output paths")
    os.umask(0o077)
    driver.check_version()
    prepare()
    with output.open("x") as fp:
        meter = simulate
        if args.send:
            print("Waiting for credential", flush=True)
            meter = Meter(ledger, credential(args.keychain), limit=72, budget=8)
            print("Starting paid run", flush=True)
        for name, plan in schedule():
            record = trial(name, plan, meter)
            record["live"] = args.send
            print(wire([name + "." + plan, record]), file=fp, flush=True)
            print(name, plan, record["signal"], record["ms"],
                  (meter.calls, round(meter.spent, 6)) if args.send else "local only", flush=True)


if __name__ == "__main__":
    main()
