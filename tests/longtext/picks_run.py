"""Measure model-selected first-call paths in OpenCode. Local simulation unless --send is used."""

import argparse
import http.client
import os
import ssl
import time
from pathlib import Path
from uuid import uuid4

from tests import driver
from .choice_run import INSTRUCTIONS, OUTPUT, Meter, elapsed
from .demand import READER, wire
from .feedback import TASKS
from .feedback_run import normalize, prepare
from .first import PLANS, call_args, schedule
from .first_run import execute, invocation as fixed
from .measure import check
from .picks import AUTO, GUARDED, check_args
from .usage import credential, metering, request


class RetryingMeter(Meter):
    """One more metered attempt on a broken connection. Never release the first hold."""

    def __call__(self, body):
        start = time.monotonic()
        try:
            return super().__call__(body)
        except (ssl.SSLEOFError, http.client.RemoteDisconnected, ConnectionResetError) as error:
            print("Connection interrupted", self.calls, type(error).__name__, elapsed(start), flush=True)
            time.sleep(1)
            return super().__call__(body)


def invocation(name, plan):
    args, settings = fixed(name, "eager" if plan == "eager" else "deferred")
    if plan == "auto":
        settings["autoPreview"] = [TASKS[name]["tool"]]
    elif plan != "eager":
        settings["stableReader"] = True
    if plan == "first":
        settings["firstRead"] = [TASKS[name]["tool"]]
    elif plan == "guarded":
        settings["guardedFirstRead"] = [TASKS[name]["tool"]]
    return args, settings


def source_tool(name, plan, catalog):
    props = {}
    if plan in ("first", "guarded"):
        reader, = [t for t in catalog if t["name"] == READER]
        array = reader["parameters"]["properties"]["path"]["anyOf"][1]
        fallback = "the full result" if plan == "guarded" else "a directory"
        props["_mcpOutput"] = dict(array, description="Optional initial JSON Pointer selections. "
                                   f"Use start and count together for array slices. Omit for {fallback}.")
    return {"type": "function", "name": "open_source", "strict": False,
            "description": f"Call {TASKS[name]['tool']} on the fixed input for this task.",
            "parameters": {"type": "object", "properties": props, "additionalProperties": False}}


class Session:
    def __init__(self, name, plan, respond):
        self.name, self.plan, self.respond = name, plan, respond
        self.group = "mcp-picks-" + uuid4().hex
        self.steps = []
        self.ready = True
        self.answer = None

    def __call__(self, body):
        check(self.ready, "Repeated request")
        self.ready = False
        data = request(driver.parse(normalize(wire(body), str(Path.cwd()))), self.group)
        data.update(instructions=INSTRUCTIONS + " Before any result, call open_source on the fixed input. "
                    "Choose optional fields if useful. After the result you can make at most one read. "
                    'Batch multiple fields as an array of objects with path. Omit chunk.',
                    parallel_tool_calls=False, max_output_tokens=OUTPUT)
        check(all(t["type"] in ("function", "custom") for t in data["tools"]), "Unexpected tool")
        data["tools"].append(source_tool(self.name, self.plan, data["tools"]))
        calls = [p for p in data["input"] if "call_id" in p]
        turn = len(self.steps)
        check(len(calls) == 2 * turn and turn <= 2, "Unexpected history")
        allow = False
        if not turn:
            data["tool_choice"] = {"type": "function", "name": "open_source"}
        else:
            check(calls[0]["call_id"] == calls[1]["call_id"] == driver.CALL_ID, "Wrong source")
            actual = call_args(self.name, calls[0])
            check(actual.get("_mcpOutput") == self.steps[0]["args"].get("_mcpOutput"), "Selection changed")
            view = driver.parse(calls[1]["output"])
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
            check(len(actions) == 1 and actions[0]["name"] == "open_source" and step["status"] == "completed",
                  "Expected one source choice")
            args = driver.parse(actions[0]["arguments"])
            check_args(self.plan, args)
            step["args"] = args
            self.ready = True
            return args or None
        if actions:
            check(allow and len(actions) == 1 and actions[0]["name"] == READER and step["status"] == "completed",
                  "Unexpected action")
            args = driver.parse(actions[0]["arguments"])
            check(isinstance(args, dict) and args.get("ref") == view.get("ref") and args.get("ref") and
                  set(args) <= {"ref", "path", "start", "count", "chunk"}, "Read outside the current result")
            step["read"] = args
            self.read_at = time.monotonic()
            self.ready = True
            return args
        self.answer = "".join(c["text"] for p in result["output"] if p["type"] == "message"
                              for c in p["content"] if c["type"] == "output_text")
        self.finished = time.monotonic()
        return self.answer


def simulate(data):
    from .test_choice import Choice
    if data["tool_choice"] == {"type": "function", "name": "open_source"}:
        args = {}
        if data["tools"][-1]["parameters"]["properties"]:
            args["_mcpOutput"] = [{"path": "/missing"}]
        result = Choice.response(call={"test": True})
        result["output"][0].update(name="open_source", arguments=wire(args))
    elif data["tool_choice"] != "none":
        view = driver.parse(data["input"][-1]["output"])
        result = Choice.response(call={"ref": view["ref"], "path": [{"path": ""}]})
    else:
        result = Choice.response(answer="{}")
    result["model"] = "local"
    result["usage"].update(total_tokens=120, output_tokens_details={"reasoning_tokens": 0})
    return result


def trial(name, plan, respond):
    run = Session(name, plan, respond)
    initial, fingerprint, ms = execute(name, *invocation(name, plan), run)
    check(run.answer is not None and normalize(initial, str(Path.cwd())) == run.initial, "Incomplete session")
    tail = round(1000 * (run.finished - run.read_at)) if len(run.steps) == 3 else 0
    return {"initial": run.initial, "steps": run.steps, "answer": run.answer, "ms": ms,
            "afterReadMs": tail, "sourceHash": fingerprint}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--send", action="store_true", help="Paid, up to 72 requests and USD 8")
    parser.add_argument("--keychain", action="store_true")
    parser.add_argument("--retry-transport", action="store_true", help="Allow one metered reconnect per step")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--auto", action="store_true", help="Study 12 with inline, guarded and automatic arms")
    group.add_argument("--guarded", action="store_true", help="Study 11 with inline, first and guarded arms")
    args = parser.parse_args()
    if args.keychain and not args.send:
        parser.error("--keychain requires --send")
    os.umask(0o077)
    ledger = args.output.with_suffix(".ledger")
    check(ledger != args.output and not ledger.exists() and not args.output.exists(), "Use new paths")
    driver.check_version()
    prepare()
    with args.output.open("x") as fp:
        meter = simulate
        if args.send:
            print("Waiting for credential", flush=True)
            meter_type = RetryingMeter if args.retry_transport else Meter
            meter = meter_type(ledger, credential(args.keychain), limit=72, budget=8)
            print("Starting paid run", flush=True)
        plans = AUTO if args.auto else GUARDED if args.guarded else PLANS
        for name, plan in schedule(plans):
            row = trial(name, plan, meter)
            row["live"] = args.send
            print(wire([name + "." + plan, row]), file=fp, flush=True)
            print(name, plan, len(row["steps"]), row["ms"],
                  (meter.calls, round(meter.spent, 6)) if args.send else "local only", flush=True)


if __name__ == "__main__":
    main()
