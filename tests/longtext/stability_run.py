"""Run Study 13 using live stdio sources. Local scripted responder unless --send."""

import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tests import driver
from .choice_run import source
from .demand import READER, wire
from .feedback import digest, hit_fraction
from .feedback_run import normalize, observer, prepare as original_inputs
from .first_run import execute
from .measure import check
from .picks_run import Session, invocation as settings, simulate
from .stability import SHEETS, TASKS, schedule
from .usage import credential
from .warm import ready


def prepare():
    import fitz
    from docx import Document

    original_inputs()
    root = Path("fixtures")
    for name, (pages, _, base) in SHEETS.items():
        label = {"pdf-depot":"Verified lot number", "pdf-tide":"Confirmed tide station reading",
                 "pdf-audit":"Clearance code"}[name]
        with fitz.open() as doc:
            for n in range(1, pages + 1):
                page = doc.new_page()
                page.insert_text((40, 48), f"{name}   Sheet {n}   Sensor tag {200+n}", fontsize=13)
                for i in range(24):
                    text = (f"Sample {i+1}    Bay {n+30}    Local index {n*103+i*13}    "
                            "Inspection finished. The preliminary value is for comparison only.")
                    page.insert_text((40, 82 + 27*i), text, fontsize=9)
                page.insert_text((40, 781), f"{label}    {base + 7*n}", fontsize=12)
            doc.save(root / (name + ".pdf"))
    doc = Document()
    doc.add_heading("Timber intake", 0)
    doc.add_paragraph("Cedar received 500. Accepted cedar quantity 438. Exclude quarantined lots.")
    for n in range(120):
        doc.add_paragraph(f"Bin {n+1} received transfer ticket {9387-n}. Transfers do not change intake totals.")
    doc.add_paragraph("Pine received 300. Accepted pine quantity 271. Superseded manifest code 7943.")
    doc.add_paragraph("Final manifest code 5621.")
    doc.save(root / "word-stock.docx")


def invocation(name, arm):
    alias = name
    if name in SHEETS:
        alias = "pdf-limited" if TASKS[name]["mode"] == "code" else "pdf-three"
    if name == "word-stock":
        alias = "word-en"
    args, opts = settings(alias, "eager" if arm == "eager" else "auto")
    root = Path.cwd() / "fixtures"
    if name in SHEETS:
        args = {"file_path":str(root / (name + ".pdf"))}
    elif name == "word-stock":
        args = {"uri":(root / "word-stock.docx").as_uri()}
    if arm == "stable":
        opts["stableReader"] = True
    if arm == "aware":
        opts["cacheAwarePreview"] = opts.pop("autoPreview")
    return alias, args, opts


def instrument(respond, trace):
    def record(data):
        tools = data["tools"]
        trace.append({"catalog":digest(tools), "reader":any(t["name"] == READER for t in tools)})
        return respond(data)
    return record


def scripted(hot):
    def mock(data):
        result = simulate(data)
        result["usage"].update(input_tokens=10000, input_tokens_details={"cached_tokens":10000 if hot else 0},
                               total_tokens=10000+result["usage"]["output_tokens"])
        return result
    return mock


def trial(name, arm, respond, target):
    alias, args, opts = invocation(name, arm)
    trace = []
    run = Session(alias, "eager" if arm == "eager" else "auto", instrument(respond, trace))
    with TemporaryDirectory() as tmp, patch.dict(os.environ, PLUGIN_DIR=tmp):
        observer(Path(tmp))
        initial, fingerprint, ms = execute(alias, args, opts, run, question=TASKS[name]["question"], launched=target)
        signal = driver.parse((Path(tmp) / "signal").read_text())
    check(run.answer is not None and normalize(initial, str(Path.cwd())) == run.initial, "Missing result")
    for s, entry in zip(run.steps, trace, strict=True):
        s.update(entry)
    tail = round(1000 * (run.finished - run.read_at)) if len(run.steps) == 3 else 0
    row = dict(initial=run.initial, sourceHash=fingerprint, signal=signal, steps=run.steps, answer=run.answer,
               ms=ms, afterReadMs=tail)
    hit_fraction(row)
    return row


def wait_import(marker, timeout=45):
    limit = time.monotonic() + timeout
    while not marker.exists():
        if time.monotonic() >= limit:
            raise RuntimeError("MarkItDown import timeout")
        time.sleep(0.1)


def warm(name, stack):
    alias, _, _ = invocation(name, "eager")
    command, _ = source(alias)
    if alias == "word-en":
        # Same console entry point. Do not start the client while imports are still running.
        marker = Path(stack.enter_context(TemporaryDirectory())) / "imported"
        code = ("import sys,pathlib; from markitdown_mcp.__main__ import main; "
                "pathlib.Path(sys.argv.pop()).touch(); sys.exit(main())")
        target = stack.enter_context(ready([str(Path(command[0]).with_name("python")), "-I", "-c", code, str(marker)]))
        wait_import(marker)
        return target
    return command if alias.startswith("read-") else stack.enter_context(ready(command))


def measure(jobs, respond):
    # One provider session at a time. Only the next server's startup overlaps.
    with ExitStack() as servers, ThreadPoolExecutor(max_workers=1) as pool:
        def launch(name):
            stack = servers.enter_context(ExitStack())
            return stack, pool.submit(warm, name, stack)

        pending = launch(jobs[0][1])
        for i, (r, name, arm) in enumerate(jobs):
            stack, result = pending
            target = result.result()
            if i+1 < len(jobs):
                pending = launch(jobs[i+1][1])
            with stack:
                row = trial(name, arm, respond if respond else scripted(r == 2), target)
            row["live"] = respond is not None
            yield f"{r}.{name}.{arm}", row


def remaining(output, ledger, resume, *, jobs=None, count=lambda row: len(row["steps"])):
    if jobs is None:
        jobs = list(schedule())
    check(output != ledger, "Use distinct paths")
    if not resume:
        check(not output.exists() and not ledger.exists(), "Use new paths")
        return jobs
    check(output.is_file() and ledger.is_file(), "Both records and ledger are required")
    events = [driver.parse(line) for line in ledger.read_text().splitlines()]
    check(events, "Missing reservations")
    completed = {e["attempt"]:e["committed"] for e in events if e["state"] == "complete"}
    last = 0
    rows = output.read_text().splitlines()
    check(len(rows) <= len(jobs), "Too many completed rows")
    for line, job in zip(rows, jobs):
        key, row = driver.parse(line)
        check(key == ".".join(map(str, job)) and row["live"] is True and
              last + count(row) <= row["attempt"] and completed.get(row["attempt"]) == row["committed"],
              "Unexpected trial or ledger")
        last = row["attempt"]
    return jobs[len(rows):]


def main():
    from .picks_run import RetryingMeter

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--send", action="store_true", help="Paid, up to 432 attempts and USD 20")
    parser.add_argument("--keychain", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Only after reviewing the partial ledger")
    args = parser.parse_args()
    if (args.keychain or args.resume) and not args.send:
        parser.error("--keychain and --resume require --send")
    os.umask(0o077)
    ledger = args.output.with_suffix(".ledger")
    jobs = remaining(args.output, ledger, args.resume)
    if not jobs:
        return
    driver.check_version()
    prepare()
    with args.output.open("a" if args.resume else "x") as fp:
        meter = RetryingMeter(ledger, credential(args.keychain), limit=432, budget=20) if args.send else None
        for key, row in measure(jobs, meter):
            if meter:
                row.update(attempt=meter.calls, committed=meter.spent)
            print(wire([key, row]), file=fp, flush=True)
            print(key, len(row["steps"]), row["ms"], (meter.calls, round(meter.spent, 6)) if meter else "local",
                  flush=True)


if __name__ == "__main__":
    main()
