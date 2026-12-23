"""Run Study 15 on disposable copies of four generated fixtures. Offline unless --send."""

import argparse
import hashlib
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from tests import driver
from .choice_run import elapsed
from .demand import wire
from .feedback import TASKS
from .feedback_run import normalize
from .first_run import execute
from .history_run import Turn, scripted
from .measure import check
from .picks_run import RetryingMeter
from .stability_run import invocation, prepare, remaining, warm
from .usage import credential
from .versions import QUESTIONS, schedule


class FileTurn(Turn):
    expanded = None

    def select_source(self, body):
        notice = "\nVerified unchanged. Use the latest file result and read missing fields without reopening."
        user = body["input"][-1]
        if user.get("role")!="user":
            return
        content = user["content"]
        text = content if isinstance(content,str) else "".join(p.get("text","") for p in content)
        if text != self.question + notice:
            return
        sources = [p for p in body["input"] if p.get("call_id","").startswith(driver.CALL_ID) and "output" in p]
        check(sources,"Missing verified source")
        self.snapshot = True
        self.source_id = sources[-1]["call_id"]
        return self.source_id

    def same_history(self, prior):
        if prior == self.past:
            return True
        if not self.snapshot or self.steps or len(prior)!=len(self.past):
            return False
        # The only permitted change is one additional selection in the latest preview.
        for i,(a,b) in enumerate(zip(self.past,prior)):
            if a==b:
                continue
            if a.get("call_id")!=self.source_id or "output" not in a or self.expanded is not None:
                return False
            old,new = driver.parse(a["output"]),driver.parse(b["output"])
            if dict(a,output=b["output"])!=b or len(new.get("preview",[]))!=len(old["preview"])+1:
                return False
            self.expanded = new["preview"].pop()
            if new!=old:
                return False
        return True

def variants():
    import fitz
    import pypdfium2
    from docx import Document
    from io import BytesIO

    root = Path.cwd()/"fixtures"
    result = {}
    for name, filename in [("ocr-en","en.png"),("read-zh","zh.txt"),("pdf-depot","pdf-depot.pdf"),
                           ("word-stock","word-stock.docx")]:
        path = root/filename
        old = path.read_bytes()
        if name=="read-zh":
            new = old.decode().replace("七个","九个").replace("924","853").encode()
        elif name=="word-stock":
            doc = Document(path)
            for p in doc.paragraphs[-2:]:
                p.text = p.text.replace("271","367").replace("5621","6395")
            buf = BytesIO()
            doc.save(buf)
            new = buf.getvalue()
        elif name=="ocr-en":
            with fitz.open(root/"en.pdf") as doc:
                x, = doc[0].get_contents()
                doc.update_stream(x,doc.xref_stream(x).replace(b"184",b"268").replace(b"924",b"853"))
                with pypdfium2.PdfDocument(doc.tobytes()) as pdf:
                    buf = BytesIO()
                    pdf[0].render(scale=3).to_pil().save(buf,format="PNG")
                    new = buf.getvalue()
        else:
            with fitz.open(path) as doc:
                for page,block,a,b in [(6,0,"207","603"),(10,-1,"1357","8654")]:
                    x = doc[page].get_contents()[block]
                    doc.update_stream(x,doc.xref_stream(x).replace(a.encode().hex().encode(),b.encode().hex().encode()))
                new = doc.tobytes()
        check(old!=new,"No edit")
        result[name] = path,old,new
    return result


def dialogue(name, case, arm, files, meter, oracle=None, *, turn=FileTurn, offline=scripted,
             workspace=None, cache_scope=None):
    path, old, new = files[name]
    alias,args,opts = invocation(name,"stable")
    opts["reuseDocuments"] = opts.pop("autoPreview")
    if arm in ("version","fill","hybrid","native","prefix"):
        field = next(k for k in ("path","file_path","uri") if k in args)
        opts["currentFile"] = dict(tool=TASKS[alias]["tool"], argument=field, args=args,
                                   revision="study15-v1",fill=arm in ("fill","hybrid","native","prefix"))
        if arm=="prefix":
            opts["currentFile"].update(refresh="openai-http",cacheScope=cache_scope)
        elif arm=="native":
            opts["currentFile"]["refresh"] = "openai-http"
    group = "mcp-picks-" + uuid4().hex
    past, answers, turns = [], [], []
    path.write_bytes(old)
    start = time.monotonic()
    try:
        with TemporaryDirectory() as home, ExitStack() as servers, ThreadPoolExecutor(max_workers=3) as pool:
            targets = [pool.submit(warm,name,servers.enter_context(ExitStack())) for _ in range(3)]
            for i,(question,_) in enumerate(QUESTIONS[name]):
                if case=="edit" and i==1:
                    stamp = path.stat()
                    path.write_bytes(new)
                    os.utime(path,ns=(stamp.st_atime_ns,stamp.st_mtime_ns))
                    check(path.stat().st_mtime_ns==stamp.st_mtime_ns,"mtime changed")
                fingerprint = hashlib.sha256(path.read_bytes()).hexdigest()
                run = turn(alias,arm,i,group,meter or offline,past,answers)
                run.question = "Current file: "+question
                run.workspace = workspace
                initial, source, ms = execute(alias,args,opts,run,question=run.question,
                                              launched=targets[i].result(),dialogue=(home,i,False))
                shown = normalize(initial,str(Path.cwd())) if initial is not None else None
                check(run.answer is not None and shown==run.initial,"Missing result")
                check(hashlib.sha256(path.read_bytes()).hexdigest()==fingerprint,"Concurrent edit")
                if source and oracle is not None:
                    oracle.setdefault(name+(".new" if case=="edit" and i else ".old"),run.document)
                turns.append(dict(steps=run.steps, ms=ms, answer=run.answer, initial=run.initial,
                                  fileHash=fingerprint, sourceHash=source, used=run.source_id, added=run.expanded,
                                  afterReadMs=(round(1000*(run.finished-run.read_at)) if hasattr(run,"read_at") else 0)))
                if hasattr(run,"hint"):
                    turns[-1]["hint"] = run.hint
                if hasattr(run,"forced"):
                    turns[-1]["forced"] = run.forced
                if arm in ("native","prefix"):
                    turns[-1]["reader"] = run.reader
                answers.append(run.answer)
                past = past+run.calls[len(past):]
        return dict(turns=turns,elapsed=elapsed(start),live=meter is not None)
    finally:
        path.write_bytes(old)

LIMIT, BUDGET = 432, 12


def todo(output, ledger, resume, *, order=schedule):
    def count(row):
        check(len(row["turns"])==3,"Incomplete dialogue")
        return sum(len(v["steps"]) for v in row["turns"])
    return remaining(output,ledger,resume,jobs=list(order()),count=count)


def main(*, turn=FileTurn, offline=scripted, jobs_for=todo, limit=LIMIT, budget=BUDGET, description=__doc__):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("output",type=Path)
    parser.add_argument("--send",action="store_true",help=f"Paid, up to {limit} attempts and USD {budget}")
    parser.add_argument("--keychain",action="store_true")
    parser.add_argument("--resume",action="store_true")
    parser.add_argument("--controls",action="store_true",help="Capture both file versions with scripted answers")
    args = parser.parse_args()
    if (args.keychain or args.resume) and not args.send or (args.controls and args.send):
        parser.error("Only --send supports --keychain and --resume. Controls must be offline.")
    os.umask(0o077)
    ledger = args.output.with_suffix(".ledger")
    jobs = jobs_for(args.output,ledger,args.resume)
    if not jobs:
        return
    driver.check_version()
    prepare()
    files = variants()
    with args.output.open("a" if args.resume else "x") as fp:
        if args.controls:
            oracle = {}
            for name in QUESTIONS:
                dialogue(name,"edit","fill",files,None,oracle)
            for item in oracle.items():
                print(wire(item),file=fp)
            return
        meter = RetryingMeter(ledger,credential(args.keychain),limit=limit,budget=budget) if args.send else None
        for r,name,case,arm in jobs:
            label = f"{r}.{name}.{case}.{arm}"
            row = dialogue(name,case,arm,files,meter,turn=turn,offline=offline)
            if meter:
                row.update(attempt=meter.calls,committed=meter.spent)
            print(wire([label,row]), file=fp, flush=True)
            print(label,row["elapsed"],(meter.calls,round(meter.spent,6)) if meter else "local",flush=True)


if __name__ == "__main__":
    main()
