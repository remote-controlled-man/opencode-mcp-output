"""Run local OpenCode and real MCP sources with predetermined field selections."""

import argparse
import os
import sys
import time
from contextlib import nullcontext
from pathlib import Path

from tests import driver, real
from .cache_run import summarize
from .choice_run import options, source
from .demand import READER, wire
from .feedback import PAGES, TASKS, digest
from .feedback_run import normalize, prepare
from .first import answer, fields, sessions, targets
from .measure import check
from .usage import request
from .warm import ready


def invocation(name, plan):
    _, args = source(name)
    if name in PAGES:
        args["file_path"] = str(Path.cwd() / "fixtures" / (name + ".pdf"))
    tool = TASKS[name]["tool"]
    settings = options("pdf-three" if name in PAGES else name, plan)
    if plan != "eager":
        settings["readLimitBytes"] = 524288
    if plan == "deferred":
        settings["batchRead"] = True
    if plan == "stable":
        settings["stableReader"] = True
    if plan in ("first", "stable"):
        settings["firstRead"] = [tool]
        args["_mcpOutput"] = targets(name)
    return args, settings


class Session:
    def __init__(self, name, plan):
        self.name, self.plan = name, plan
        self.frames = []

    def exchange(self, replies):
        try:
            view = driver.parse(replies[0])
        except ValueError:
            raise ValueError(f"{self.name}.{self.plan} returned a non-JSON source result") from None
        if self.plan == "deferred" and len(replies) == 1 and view.get("$mcpOutput") == READER:
            return {"ref": view["ref"], "path": targets(self.name)}
        return wire(answer(self.name, fields(self.name, replies)))

    def __call__(self, body):
        frame = request(driver.parse(normalize(wire(body), str(Path.cwd()))), "local")
        self.frames.append(frame)
        replies = [p["output"] for p in frame["input"] if p.get("type", "").endswith("_call_output")]
        check(len(replies) + 1 == len(self.frames) <= 3, "Unexpected history")
        if replies:
            result = self.exchange(replies)
            if isinstance(result, str):
                self.answer = result
                self.finished = time.monotonic()
            return result


def execute(name, args, settings, run, *, question=None, launched=None, dialogue=None):
    task = TASKS[name]
    server, tool = task["tool"].split(".")
    command, _ = source(name)
    program = f"return await tools.{task['tool']}({wire(args)})" if task["mode"] == "code" else None
    server_context = ready(command) if server != "files" else nullcontext(command)
    with server_context if launched is None else nullcontext(launched) as target:
        relay = [sys.executable, "-I", real.__file__, "{receipt}", server, *target]
        start = time.monotonic()
        receipts, initial = driver.run({server: relay}, [(server, tool, args)], program, settings,
                                       follow=run, max_bytes=1048576, prompt=question or task["question"], dialogue=dialogue,
                                       native=getattr(run,"native",False))
    if dialogue and (dialogue[2] or getattr(run,"snapshot",False)):
        check(not receipts, "Snapshot unexpectedly reopened")
        return initial, None, round(1000 * (run.finished - start))
    ((who, reply, schemas),) = receipts
    check(who == server and tool in schemas and not reply.get("isError"), "Source failed")
    original = reply.get("structuredContent")
    if original is None:
        original = driver.parse(reply["content"][0]["text"])
    document = driver.parse(normalize(wire(original), str(Path.cwd())))
    if dialogue:
        run.document = document
    return initial, digest(document), round(1000 * (run.finished - start))


def trial(name, plan):
    run = Session(name, plan)
    initial, fingerprint, ms = execute(name, *invocation(name, plan), run)
    capture = summarize(run.frames)
    check(capture["calls"][1]["output"] == normalize(initial, str(Path.cwd())), "Source view changed")
    return {"capture": capture, "answer": run.answer, "ms": ms, "sourceHash": fingerprint}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    driver.check_version()
    prepare()
    with args.output.open("x") as fp:
        for label, name, plan in sessions():
            row = trial(name, plan)
            print(wire([f"{label}.{name}.{plan}", row]), file=fp, flush=True)
            print(label, name, plan, row["ms"], len(row["capture"]["layouts"]), flush=True)


if __name__ == "__main__":
    main()
