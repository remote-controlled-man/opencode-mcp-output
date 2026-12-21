"""Run isolated MCP sources locally and let the model choose follow-up reads."""

import argparse
import os
import re
import sys
import time
from contextlib import nullcontext
from pathlib import Path
from uuid import uuid4

from tests import driver, real
from .cache_run import targets
from .warm import ready
from .choice import TASKS, schedule
from .cache_cost import charge
from .demand import ENCODERS, READER, count, wire
from .measure import check
from .usage import MODEL, credential, metering, respond

TURNS = 4
OUTPUT = 512
INSTRUCTIONS = (
    "Answer from the supplied MCP result only. Return just one JSON object with the requested "
    "keys, no markdown. Use null for unavailable values. If a directory is shown, numeric fields "
    "are array lengths. A preview contains selected values. A full_text/v1 view stores fields "
    "under data. Decide what, if anything, to read using the available tool."
)


def options(name, plan):
    tool = TASKS[name]["tool"]
    config = {k: [tool] for k in ("tools", "deduplicate", "compactFullText")}
    if tool.startswith("reader."):
        config["allowMissingSchema"] = [tool]
    if plan != "eager":
        config["onDemand"] = [tool]
    if plan == "adaptive":
        config.update(batchRead=True, stableReader=True)
        if tool.startswith(("vision.", "reader.")):
            config["previewReads"] = {tool: targets({"case": name})}
    return config


def elapsed(start):
    return round(1000 * (time.monotonic() - start))


class Session:
    """OpenCode follow callback. Only the local reader can receive a model-selected call."""

    def __init__(self, name, respond):
        self.question = TASKS[name]["question"]
        self.field = {"ocr": "lines", "pdf": "pages", "word": "result", "read": "content"}[name.split("-")[0]]
        self.respond = respond
        self.steps = []
        self.history = []
        self.group = "mcp-choice-" + uuid4().hex
        self.answer = None
        self.initial = None
        self.finished = None

    def __call__(self, body):
        replies = [p for p in body["input"] if p.get("type", "").endswith("_call_output")]
        if not replies:
            return
        check(self.finished is None and len(replies) == len(self.steps) + 1, "Unexpected history")
        check(replies[0]["call_id"] == driver.CALL_ID, "Unrelated source")
        output = replies[-1]["output"]
        check(isinstance(output, str), "Expected a text result")
        if not self.steps:
            try:
                view = driver.parse(output)
            except ValueError:
                raise ValueError("Missing source result") from None
            check(isinstance(view, dict) and self.field in view.get("fields", view.get("data", view)),
                  "Missing source result")
            self.initial = output
            self.history.append({"role": "user", "content": self.question + "\nMCP result\n" + output})
        else:
            call = body["input"][-2]
            check(call["name"] == READER and call["call_id"] == replies[-1]["call_id"] and
                  driver.parse(call["arguments"]) == self.steps[-1]["read"], "Wrong reader call")
            self.steps[-1]["result"] = output
            self.history.append({"type": "function_call_output", "call_id": self.history[-1]["call_id"],
                                 "output": output})

        tools = [t for t in body["tools"] if t.get("name") == READER]
        check(len(tools) <= 1 and all(t["type"] == "function" for t in tools), "Unexpected tool")
        allow = bool(tools) and len(self.steps) < TURNS - 1
        request = {"model": MODEL, "store": False, "instructions": INSTRUCTIONS,
                   "input": list(self.history), "tools": tools, "tool_choice": "auto" if allow else "none",
                   "parallel_tool_calls": False, "reasoning": {"effort": "none"},
                   "max_output_tokens": OUTPUT, "prompt_cache_key": self.group}
        check(not re.search(r"/Users/|/home/|/var/folders/|sk-(?:proj-|[A-Za-z0-9]{24})|127\.0\.0\.1",
                            wire(request)), "Unexpected private data")
        start = time.monotonic()
        response = self.respond(request)
        step = {**metering(response), "ms": elapsed(start), "tier": response.get("service_tier")}
        self.steps.append(step)
        items = response["output"]
        calls = [p for p in items if p["type"] == "function_call"]
        if not calls or step["status"] != "completed":
            self.finished = time.monotonic()
            self.answer = "".join(c["text"] for p in items if p["type"] == "message"
                                  for c in p["content"] if c["type"] == "output_text")
            return
        check(allow and len(calls) == 1 and calls[0]["name"] == READER, "Unexpected action")
        action = calls[0]
        args = driver.parse(action["arguments"])
        check(isinstance(args, dict) and args.get("ref") == driver.parse(self.initial).get("ref")
              and args.get("ref") and set(args) <= {"ref", "path", "start", "count", "chunk"},
              "Read outside the current result")
        step["read"] = args
        self.history.append({k: action[k] for k in ("type", "name", "call_id", "arguments")})
        return args


def prepare_pdf():
    import fitz

    root = Path("fixtures")
    with fitz.open(root / "en.pdf") as src, fitz.open() as doc:
        for number in (1903, 5826, 4079):
            doc.insert_pdf(src)
            doc[-1].insert_text((34, 810), f"Dispatch {number}")
        doc.save(root / "dispatch.pdf")


def source(name):
    root = Path.cwd()
    inputs = root / "fixtures"
    if name.startswith("ocr"):
        lang = name.split("-")[1]
        args = {"path": str(inputs / f"{lang}.png"),
                "languages": ["en-US"] if lang == "en" else ["zh-Hans", "en-US"]}
        return [sys.executable, "-I", str(root / "vision/server.py")], args
    if name.startswith("pdf"):
        args = {"file_path": str(inputs / "dispatch.pdf")}
        if name == "pdf-limited":
            args["max_chars"] = 3200
        return [sys.executable, "-I", str(root / "reader/src/pdf_reader_mcp/server.py")], args
    if name == "word-en":
        return [str(root / "web-env/bin/markitdown-mcp")], {"uri": (inputs / "en.docx").as_uri()}
    check(name == "read-zh", "Unexpected source")
    return ["mcp-server-filesystem", str(inputs)], {"path": str(inputs / "zh.txt")}


def trial(name, plan, respond):
    task = TASKS[name]
    server, tool = task["tool"].split(".")
    cmd, args = source(name)
    program = None
    if task["mode"] == "code":
        program = f"return await tools.{task['tool']}({wire(args)})"
    run = Session(name, respond)
    with ready(cmd) if server != "files" else nullcontext(cmd) as target:
        relay = [sys.executable, "-I", real.__file__, "{receipt}", server, *target]
        start = time.monotonic()
        receipts, initial = driver.run({server: relay}, [(server, tool, args)], program,
                                       options(name, plan), follow=run)
    ((who, reply, schemas),) = receipts
    check(who == server and tool in schemas and not reply.get("isError"), "Source failed")
    check(run.finished is not None and run.initial == initial, "Incomplete session")
    original = reply.get("structuredContent")
    if original is None:
        original = driver.parse(reply["content"][0]["text"])
    return {"initial": initial, "steps": run.steps, "answer": run.answer,
            "ms": round(1000 * (run.finished - start)), "source": original}


class Meter:
    """Keep outstanding reservations in the local ledger even on a transport error."""

    def __init__(self, path, key, limit=72, budget=5):
        self.path, self.key = path, key
        self.limit, self.budget = limit, budget
        self.calls, self.spent = 0, 0
        if path.exists():
            last = driver.parse(path.read_text().splitlines()[-1])
            self.calls, self.spent = last["attempt"], last["committed"]

    def record(self, amount, state):
        with self.path.open("a") as fp:
            print(wire({"attempt": self.calls, "committed": amount, "state": state}), file=fp)

    def __call__(self, request):
        check(request["model"] == MODEL and request["max_output_tokens"] == OUTPUT, "Wrong model or cap")
        size = count(ENCODERS["o200k_base"], wire(request))
        reserve = charge(2 * size + 2048, OUTPUT, 0)
        check(self.calls < self.limit and self.spent + reserve <= self.budget, "Request or spend budget")
        self.calls += 1
        self.spent += reserve
        self.record(self.spent, "reserved")
        result = respond(request, self.key)
        usage = metering(result)
        check(result.get("service_tier") in ("default", None)
              and not result["usage"]["input_tokens_details"].get("cache_write_tokens"),
              "Check charges before proceeding")
        self.spent += charge(usage["input"], usage["output"], usage["cached"]) - reserve
        self.record(self.spent, "complete")
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New file for this run")
    parser.add_argument("--send", action="store_true", help="Run the paid experiment")
    parser.add_argument("--keychain", action="store_true", help="Use the macOS benchmark key")
    args = parser.parse_args()
    if args.keychain and not args.send:
        parser.error("--keychain requires --send")
    ledger = args.output.with_suffix(".ledger")
    check(not ledger.exists() and not args.output.exists(), "Use new output and ledger paths")
    os.umask(0o077)
    driver.check_version()
    prepare_pdf()
    if args.send:
        meter = Meter(ledger, credential(args.keychain))
    else:
        # Only exercise the source and local reader. Never score this as inference.
        from .test_choice import Choice

        def meter(body):
            if body["tools"] and len(body["input"]) == 1:
                value = driver.parse(body["input"][0]["content"].split("\nMCP result\n")[1])
                if value.get("$mcpOutput") == READER:
                    return Choice.response(call={"ref": value["ref"], "path": ""})
            return Choice.response(answer="{}")

    with args.output.open("x") as fp:
        for name, plan in schedule():
            record = trial(name, plan, meter)
            record["live"] = args.send
            print(wire([name + "." + plan, record]), file=fp, flush=True)
            if args.send:
                print(name, plan, len(record["steps"]), record["ms"], meter.calls,
                      round(meter.spent, 6), flush=True)
            else:
                print(name, plan, "local only", flush=True)


if __name__ == "__main__":
    main()
