"""Prepare a fixed replay of public fixtures. Network requests require explicit opt-in."""

import argparse
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4

from .cache_cost import charge, validate as validate_trial
from .cache_run import collect, summarize
from .demand import ENCODERS, count, wire
from .measure import check
from .records import read_records

CASES = ("ocr-en.code", "pdf-three.direct")
PLANS = ("eager", "serial", "batch", "stable-batch", "preview", "stable-preview")
MODEL = "gpt-5.5"
LIMIT = 35
BUDGET = 3.0


def request(body, group):
    check(body["model"] == MODEL, "Unexpected model")
    # Only session-independent test content. No original client identifiers or headers.
    data = {
        "model": MODEL, "store": False, "tool_choice": "none",
        "instructions": "Return only OK. Do not call tools.",
        "prompt_cache_key": group, "max_output_tokens": 32, "reasoning": {"effort": "none"},
        "tools": body["tools"],
        "input": [{k: v for k, v in p.items() if k != "id"} for p in body["input"]],
    }
    text = re.sub(r"(?:/private)?/var/folders/[^/]+/[^/]+/T/[a-zA-Z0-9_.-]+", "/tmp/fixture", wire(data))
    check(not re.search(r"/Users/|/home/|/var/folders/|sk-(?:proj-|[A-Za-z0-9]{24})|127\.0\.0\.1", text),
          "Unexpected local data. Review this isolated setup before proceeding.")
    return json.loads(text)


def steps(plan):
    return 4 if plan == "serial" else 3 if "batch" in plan else 2


def validate(rows):
    expected = [(c, p, i) for c in CASES for p in PLANS for i in range(steps(p))]
    check([tuple(row[:3]) for row in rows] == expected, "Unexpected replay sequence")
    for _, _, _, body in rows:
        check(body == request(body, body["prompt_cache_key"]), "Unexpected request options")
        check(all(t["type"] in ("function", "custom") for t in body["tools"]), "Unexpected tool")
    sources = read_records("internal")
    for case in CASES:
        for plan in PLANS:
            frames = [b for c, p, _, b in rows if (c, p) == (case, plan)]
            validate_trial(summarize(frames), plan, sources[case + ".json"], (case, plan))


def prepare(destination):
    sources = read_records("internal")
    rows = []
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "source.json"
        for case in CASES:
            item = sources[case + ".json"]
            source.write_text(wire(item))
            for plan in PLANS:
                group = "mcp-output-" + uuid4().hex
                frames = collect(item, source, plan)
                check(len(frames) == steps(plan), "Incomplete capture")
                for step, frame in enumerate(frames):
                    rows.append([case, plan, step, request(frame, group)])
    validate(rows)
    with destination.open("x") as f:
        for row in rows:
            print(wire(row), file=f)


def credential(keychain):
    if keychain:
        key = subprocess.check_output(
            ["/usr/bin/security", "find-generic-password", "-s", "opencode-mcp-output.openai",
             "-a", "benchmark", "-w"], text=True, stderr=subprocess.DEVNULL
        ).removesuffix("\n")
    else:
        key = os.environ.get("OPENAI_API_KEY", "")
    check(re.fullmatch(r"[!-~]+", key), "Invalid OpenAI API key")
    return key


def respond(body, key):
    conn = http.client.HTTPSConnection("api.openai.com", timeout=45)
    try:
        conn.request("POST", "/v1/responses", body=wire(body).encode(),
                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        response = conn.getresponse()
        status = response.status
        raw = response.read()
        if status != 200:
            # Error text can contain parts of a credential or prompt. Never log it.
            try:
                err = json.loads(raw)["error"]
                info = [err.get("code"), err.get("param")]
            except (ValueError, KeyError, TypeError, AttributeError):
                info = []
            safe = [v for v in info if v and re.fullmatch("[a-z0-9_.]{1,64}", str(v))]
            raise RuntimeError(f"Responses HTTP {status} {safe}")
        return json.loads(raw)
    finally:
        conn.close()


def metering(result):
    usage = result["usage"]
    return {"model": result["model"], "status": result["status"],
            "input": usage["input_tokens"], "cached": usage["input_tokens_details"]["cached_tokens"],
            "output": usage["output_tokens"]}


def send(body, key):
    return metering(respond(body, key))


def run(rows, log, key):
    # Charge all attempts against the request limit, including interruptions.
    # Reserve twice the serialized token estimate plus 2,048 tokens for API framing.
    attempts = log.read_text().splitlines() if log.exists() else []
    spent = 0
    completed = 0
    reserve = None
    for line in attempts:
        record = json.loads(line)
        check(completed < len(rows) and rows[completed][:3] == [
            record["case"], record["plan"], record["step"]], "Unexpected replay log")
        if "reserve" in record:
            reserve = record["reserve"]
            check(reserve > 0, "Invalid reservation")
            spent += reserve
        else:
            check(reserve is not None, "Orphaned usage")
            result = record["usage"]
            spent += charge(result["input"], result["output"], result["cached"]) - reserve
            completed += 1
            reserve = None
    n = len(attempts) - completed
    for case, plan, step, body in rows[completed:]:
        check(body["model"] == MODEL and body["max_output_tokens"] == 32 and body["store"] is False
              and body["tool_choice"] == "none", "Unexpected request")
        size = count(ENCODERS["o200k_base"], wire(body))
        reserve = charge(2 * size + 2048, 32, 0)
        check(n < LIMIT and spent + reserve <= BUDGET, "Local request or spend limit reached")
        info = {"case": case, "plan": plan, "step": step}
        with log.open("a") as f:
            print(wire({**info, "reserve": reserve}), file=f)
        n += 1
        usage = send(body, key)
        with log.open("a") as f:
            print(wire({**info, "usage": usage}), file=f)
        spent += charge(usage["input"], usage["output"], usage["cached"])
        print(n, case, plan, step, usage, round(spent, 6), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--send", type=Path, metavar="NEW_LOG", help="Paid API replay. Review FILE first.")
    parser.add_argument("--keychain", action="store_true", help="Use the macOS benchmark key with --send")
    args = parser.parse_args()
    if args.keychain and not args.send:
        parser.error("--keychain requires --send")
    if args.send:
        rows = [json.loads(row) for row in args.file.read_text().splitlines()]
        validate(rows)
        check(not args.send.exists(), "Choose a new log for a new experiment")
        key = credential(args.keychain)
        args.send.touch(mode=0o600, exist_ok=False)
        run(rows, args.send, key)
    else:
        from tests.driver import check_version
        check_version()
        prepare(args.file)
