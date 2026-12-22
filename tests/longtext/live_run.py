"""Run paired page tasks with the real OpenCode catalog. Local simulation unless --send is set."""

import argparse
import os
from pathlib import Path
import time
from uuid import uuid4

from tests import driver
from .choice import correct
from .choice_run import Meter, OUTPUT, elapsed
from .demand import READER, wire
from .measure import check
from .scale import fixture, verify
from .usage import credential, metering, request
from .scale_run import trial
from .live import schedule


class Session:
    """Allow only one exact reader action from a directory, then require an answer."""

    def __init__(self, size, share, plan, respond):
        self.doc, self.query, _ = fixture(size, share)
        self.plan = plan
        self.respond = respond
        self.steps = []
        self.group = "mcp-range-" + uuid4().hex
        self.rejected = False
        self.ready = True

    def __call__(self, body):
        check(self.ready, "Repeated request")
        self.ready = False
        data = request(body, self.group)
        calls = [p for p in data["input"] if "call_id" in p]
        check(len(calls) == 2 + 2*len(self.steps) and calls[1]["call_id"] == driver.CALL_ID, "Bad source")
        check(calls[0]["name"] == "docs_extract" and calls[0]["call_id"] == driver.CALL_ID
              and correct(calls[0]["arguments"], {}), "Unexpected arguments")
        select = self.plan == "range" and not self.steps
        instructions = ("Use only the supplied docs.extract result. The page label P0 is index zero. "
                        "Return just one JSON object with a codes array of Tag integers in page order. "
                        "No markdown or explanation.")
        if select:
            directory = driver.parse(calls[1]["output"])
            ref = directory["ref"]
            check(directory == {"$mcpOutput": READER, "ref": ref, "fields": {"pages": 100}}
                  and isinstance(ref, str) and len(ref) == 16, "Unexpected directory")
            expected = {"ref": ref, **self.query}
            instructions += (f" Call {READER} once with the directory ref, path /pages, "
                             f"start {self.query['start']}, count {self.query['count']}. Omit chunk.")
            data["tool_choice"] = {"type": "function", "name": READER}
        else:
            check(verify(self.doc, self.query, [p["output"] for p in calls[1::2]]) == self.plan,
                  "Unverified source or slice")
            if self.steps:
                check(calls[2]["name"] == READER and correct(calls[2]["arguments"], self.steps[0]["read"])
                      and calls[2]["call_id"] == calls[3]["call_id"], "Unmatched read")
        data.update(instructions=instructions, max_output_tokens=OUTPUT, parallel_tool_calls=False)
        check(all(t["type"] in ("function", "custom") for t in data["tools"]), "Unexpected tool type")
        start = time.monotonic()
        result = self.respond(data)
        step = {**metering(result), "tier": result.get("service_tier"), "ms": elapsed(start)}
        self.steps.append(step)
        actions = [p for p in result["output"] if p["type"].endswith("_call")]
        if select:
            if (step["status"] != "completed" or len(actions) != 1 or actions[0]["type"] != "function_call"
                    or actions[0]["name"] != READER or not correct(actions[0]["arguments"], expected)):
                self.rejected = True
                return "{}"
            step["read"] = driver.parse(actions[0]["arguments"])
            self.ready = True
            return step["read"]
        check(not actions, "Tool call on answer turn")
        return "".join(c["text"] for item in result["output"] if item["type"] == "message"
                       for c in item["content"] if c["type"] == "output_text")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--send", action="store_true", help="Paid run, maximum 90 attempts and USD 15")
    parser.add_argument("--keychain", action="store_true", help="Use the project key on macOS")
    args = parser.parse_args()
    if args.keychain and not args.send:
        parser.error("--keychain requires --send")
    ledger = args.output.with_suffix(".ledger")
    check(not args.output.exists() and not ledger.exists(), "Use new paths")
    os.umask(0o077)
    driver.check_version()
    with args.output.open("x") as fp:
        if args.send:
            print("Waiting for credential", flush=True)
            meter = Meter(ledger, credential(args.keychain), limit=90, budget=15)
            print("Starting paid run", flush=True)
        else:
            from .test_choice import Choice

            def meter(data):
                if data["tool_choice"] == "none":
                    return Choice.response(answer="{}")
                view = driver.parse(data["input"][-1]["output"])
                return Choice.response(call={"ref": view["ref"], **session.query})

        for size, share, plan in schedule():
            session = Session(size, share, plan, meter)
            row = trial(size, share, plan, infer=session)
            row.update(steps=session.steps, live=args.send)
            key = f"{size}.{share}.{plan}"
            print(wire([key, row]), file=fp, flush=True)
            if args.send:
                print(key, meter.calls, round(meter.spent, 6), row["ms"],
                      "rejected" if session.rejected else session.steps[-1]["status"], flush=True)
            else:
                print(key, "local simulation", flush=True)


if __name__ == "__main__":
    main()
