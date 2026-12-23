"""Run consecutive OpenCode turns on isolated fixtures. No paid requests without --send."""

import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from tempfile import TemporaryDirectory
from uuid import uuid4
from pathlib import Path

from tests import driver
from .choice_run import INSTRUCTIONS, OUTPUT, elapsed
from .demand import READER, wire
from .feedback import digest
from .feedback_run import normalize
from .first_run import execute
from .history import QUESTIONS, schedule
from .measure import check
from .stability_run import invocation, prepare, remaining, warm
from .picks_run import RetryingMeter, source_tool
from .usage import credential, metering, request


class Turn:
    autonomous = False
    native = False

    def __init__(self, alias, arm, index, group, respond, past, answers):
        self.alias, self.group, self.respond = alias, group, respond
        self.snapshot = arm == "snapshot" and index > 0
        self.source_id = driver.CALL_ID + str(0 if self.snapshot else index)
        self.past, self.answers = past, answers
        self.steps = []
        self.answer = None
        self.initial = None

    def same_history(self, prior):
        return prior == self.past

    def __call__(self, body):
        check(self.answer is None and len(self.steps) < 3, "Unexpected additional request")
        data = request(driver.parse(normalize(wire(body), str(Path.cwd()))), self.group)
        data.update(instructions=INSTRUCTIONS + " Answer the latest question with integer values. "
                    "sameAsCall identifies earlier visible content for this same document. "
                    "Read only from the latest document reference, at most once per question.",
                    parallel_tool_calls=False, max_output_tokens=OUTPUT)
        check(all(t["type"] in ("function","custom") for t in data["tools"]), "Unexpected tool")
        if not self.native:
            data["tools"].append(source_tool(self.alias, "auto", data["tools"]))
        calls = [p for p in data["input"] if "call_id" in p]
        prior = [wire(p["content"]) if not isinstance(p["content"],str) else p["content"]
                 for p in data["input"] if p.get("role") == "assistant"]
        check(self.same_history(calls[:len(self.past)]) and len(prior) == len(self.answers)
              and all(a in p or wire(a)[1:-1] in p for a,p in zip(self.answers,prior)), "Lost dialogue history")
        self.calls = calls
        opening = not self.native and not self.snapshot and not self.steps
        final = bool(self.steps and self.steps[-1]["action"] == "read")
        local = int(self.native and (not self.snapshot or getattr(self,"appended",False)))
        check(len(calls) == len(self.past) + 2*(len(self.steps)+local), "Unexpected call count")
        ref = None
        if opening:
            data["tool_choice"] = {"type":"function", "name":"open_source"}
        else:
            source, reply = [p for p in calls if p["call_id"] == self.source_id]
            self.initial = reply["output"]
            view = driver.parse(self.initial)
            if final:
                check(driver.parse(calls[-2]["arguments"]) == self.steps[-1]["read"], "Changed selection")
                self.steps[-1]["result"] = calls[-1]["output"]
            elif view.get("$mcpOutput") == READER and (not self.native or self.reader):
                ref = view["ref"]
                check(any(t["name"] == READER for t in data["tools"]), "Missing reader")
                data["tool_choice"] = {"type":"allowed_tools","mode":"auto",
                                       "tools":[{"type":"function","name":READER}]}
        deciding = self.autonomous and not self.steps
        if deciding:
            allowed = ["open_source"] + ([READER] if ref else [])
            data["tool_choice"] = {"type":"allowed_tools", "mode":"auto",
                                   "tools":[{"type":"function","name":name} for name in allowed]}
        start = time.monotonic()
        result = self.respond(data)
        step = dict(**metering(result), tier=result.get("service_tier"), ms=elapsed(start),
                    catalog=digest(data["tools"]), prior=len(self.past)//2)
        self.steps.append(step)
        self.usage = result["usage"]
        actions = [p for p in result["output"] if p["type"].endswith("_call")]
        if (opening and not deciding) or (deciding and actions and actions[0]["name"]=="open_source"):
            check(len(actions)==1 and actions[0]["name"]=="open_source" and
                  driver.parse(actions[0]["arguments"]) == {} and step["status"]=="completed", "Unexpected source")
            step["action"] = "source"
            return
        if actions:
            check(ref and len(actions)==1 and actions[0]["name"]==READER and step["status"]=="completed",
                  "Unexpected action")
            args = driver.parse(actions[0]["arguments"])
            check(isinstance(args,dict) and args.get("ref")==ref and
                  set(args) <= {"ref","path","start","count","chunk"}, "Read outside the current result")
            step.update(action="read", read=args)
            self.read_at = time.monotonic()
            return args
        step["action"] = "answer"
        self.answer = "".join(c["text"] for p in result["output"] if p["type"]=="message"
                              for c in p["content"] if c["type"]=="output_text")
        self.finished = time.monotonic()
        return self.answer


def todo(output, ledger, resume):
    def count(row):
        check(len(row["turns"]) == 3, "Incomplete dialogue")
        return sum(len(turn["steps"]) for turn in row["turns"])

    return remaining(output, ledger, resume, jobs=list(schedule()), count=count)


def scripted(data):
    from .test_choice import Choice
    from .picks_run import simulate
    if data["tool_choice"] != "none" and data["tool_choice"].get("type") == "allowed_tools":
        view = next(driver.parse(x["output"]) for x in reversed(data["input"])
                    if x.get("call_id","").startswith(driver.CALL_ID) and "output" in x)
        reply = Choice.response(call={"ref":view["ref"],"path":""})
        reply["model"] = "local"
        reply["usage"].update(total_tokens=120, output_tokens_details={"reasoning_tokens":0})
        return reply
    return simulate(data)


def dialogue(name, arm, meter):
    alias, args, opts = invocation(name, "eager" if arm=="eager" else "stable")
    if arm in ("reuse","snapshot"):
        opts["reuseDocuments"] = opts.pop("autoPreview")
    group = "mcp-picks-" + uuid4().hex
    past, answers, turns = [], [], []
    start = time.monotonic()
    with TemporaryDirectory() as home, ExitStack() as servers, ThreadPoolExecutor(max_workers=3) as pool:
        targets = [pool.submit(warm, name, servers.enter_context(ExitStack())) for _ in range(3)]
        for i, (question, _) in enumerate(QUESTIONS[name]):
            run = Turn(alias, arm, i, group, meter or scripted, past, answers)
            initial, fingerprint, ms = execute(alias, args, opts, run, question=question,
                                               launched=targets[i].result(), dialogue=(home, i, run.snapshot))
            check(run.answer is not None and normalize(initial, str(Path.cwd()))==run.initial, "Missing result")
            turns.append(dict(steps=run.steps, ms=ms, answer=run.answer, initial=run.initial, sourceHash=fingerprint,
                              afterReadMs=(round(1000*(run.finished-run.read_at)) if hasattr(run,"read_at") else 0)))
            answers.append(run.answer)
            past = run.calls
    return dict(turns=turns, elapsed=elapsed(start), live=meter is not None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--send", action="store_true", help="Paid, up to 432 attempts and USD 20")
    parser.add_argument("--keychain", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Resume the same reviewed ledger")
    args = parser.parse_args()
    if (args.keychain or args.resume) and not args.send:
        parser.error("--keychain and --resume require --send")
    os.umask(0o077)
    ledger = args.output.with_suffix(".ledger")
    jobs = todo(args.output, ledger, args.resume)
    if not jobs:
        return
    driver.check_version()
    prepare()
    with args.output.open("a" if args.resume else "x") as fp:
        meter = RetryingMeter(ledger, credential(args.keychain), limit=432, budget=20) if args.send else None
        for r, name, arm in jobs:
            key = f"{r}.{name}.{arm}"
            row = dialogue(name, arm, meter)
            if meter:
                row.update(attempt=meter.calls, committed=meter.spent)
            print(wire([key,row]), file=fp, flush=True)
            print(key, row["elapsed"], (meter.calls,round(meter.spent,6)) if meter else "local", flush=True)


if __name__ == "__main__":
    main()
