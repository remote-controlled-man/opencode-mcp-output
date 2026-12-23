"""Study 19. Verify the prefix before each send. Offline unless --send."""

import argparse
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from tests import driver
from .choice_run import Meter
from .decisions_run import simulate
from .demand import READER, wire
from .feedback import digest
from .measure import check
from .usage import credential
from .versions import QUESTIONS
from .versions_run import FileTurn, dialogue, prepare, variants

LIMIT, BUDGET = 20, 0.50


def jobs(paid):
    if paid:
        return [(1,n,"edit") for n in ("pdf-depot","read-zh","ocr-en","word-stock")]+[(1,"word-stock","steady")]
    return [(r,n,c) for r in (1,2) for n in QUESTIONS for c in ("steady","edit")]


class Monitor:
    """Check each normalized provider input before handing it to the sender."""
    def __init__(self, send):
        self.send = send
        self.scopes = {}

    def begin(self, name):
        self.name = name
        self.previous = []

    def __call__(self, data):
        key = data["prompt_cache_key"]
        check(re.fullmatch("mcp-output-[a-f0-9]{32}",key), "Missing routing key")
        current = (key,digest(data["tools"]))
        if self.name in self.scopes:
            check(current==self.scopes[self.name], "Changed routing key or catalog")
        else:
            check(all(key!=k for k,_ in self.scopes.values()), "Scope collision")
            self.scopes[self.name] = current
        items = data["input"]
        check(items[:len(self.previous)]==self.previous and len(items)>len(self.previous), "Rewritten input history")
        self.previous = items
        # Preserve the partition while using the same QA namespace as Study 18.
        return self.send(dict(data,prompt_cache_key="mcp-picks-"+key.removeprefix("mcp-output-")))


class PrefixTurn(FileTurn):
    native = True

    def same_history(self, prior):
        return prior==self.past

    def __call__(self, body):
        if not self.steps:
            items = body["input"]
            self.group = body["prompt_cache_key"]
            self.source_id = next(s["call_id"] for s in reversed(items) if "output" in s and
                                  s.get("call_id","").startswith("call_mcp_refresh_"))
            user = next(p for p in reversed(items) if p.get("role")=="user")
            content = user["content"]
            text = content if isinstance(content,str) else "".join(p.get("text","") for p in content)
            check(text==self.question,"Unexpected question suffix")
            self.hint = "none"
            last = items[-1]
            self.appended = last.get("call_id","").startswith("call_mcp_append_")
            self.snapshot = last is user or self.appended
            check(any(t.get("name")==READER for t in body["tools"]),"Lost reader definition")
            choice = body.get("tool_choice","auto")
            self.reader = choice=="auto" or (isinstance(choice,dict) and
                any(t["name"]==READER for t in choice.get("tools",[])))
            if self.appended:
                call = items[-2]
                args = driver.parse(call["arguments"])
                origin = next(p for p in items if "output" in p and p["call_id"]==self.source_id)
                check(call["name"]==READER and call["call_id"]==last["call_id"] and
                      args=={"ref":driver.parse(origin["output"])["ref"],"path":args["path"]},
                      "Unexpected appended read")
                self.expanded = dict(path=args["path"],value=driver.parse(last["output"]))
        else:
            check(body["prompt_cache_key"]==self.group,"Key changed after read")
        return super().__call__(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--send",action="store_true",help="Paid, up to 20 attempts and USD 0.50")
    parser.add_argument("--keychain",action="store_true")
    args = parser.parse_args()
    if args.keychain and not args.send:
        parser.error("Use --keychain only with --send")
    os.umask(0o077)
    ledger = args.output.with_suffix(".ledger")
    check(args.output!=ledger and not args.output.exists() and not ledger.exists(),"Use new output and ledger paths")
    driver.check_version()
    prepare()
    files = variants()
    scope = uuid4().hex
    with TemporaryDirectory() as workspace, args.output.open("x") as fp:
        meter = Meter(ledger,credential(args.keychain),LIMIT,BUDGET) if args.send else None
        monitor = Monitor(meter or simulate)
        for r,name,case in jobs(args.send):
            label = f"{r}.{name}.{case}.prefix"
            monitor.begin(name)
            row = dialogue(name,case,"prefix",files,monitor if meter else None,turn=PrefixTurn,
                           offline=monitor,workspace=workspace,cache_scope=scope)
            row["scope"] = digest(monitor.scopes[name][0])
            if meter:
                row.update(attempt=meter.calls,committed=meter.spent)
            print(wire([label,row]),file=fp,flush=True)
            print(label,row["elapsed"],(meter.calls,round(meter.spent,6)) if meter else "local",flush=True)


if __name__=="__main__":
    main()
