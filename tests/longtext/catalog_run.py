"""Local catalog study. Run from a disposable fixture directory. No model client."""

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from tests import driver, real
from .catalog import trim
from .choice_run import source
from .demand import ENCODERS, READER, count, wire
from .feedback_run import normalize
from .measure import check
from .stability_run import invocation
from .versions import controls
from .versions_run import variants
from .warm import ready

PDF, ZH = "pdf-depot", "read-zh"
SOURCES = {PDF: "reader.read_pdf_as_text", ZH: "files.read_text_file"}
READ_ONLY = {"type": "allowed_tools", "mode": "auto", "tools": [{"type": "function", "name": READER}]}


def length(frame, encoder):
    fields = [frame.get("instructions"), frame["tools"], frame["input"]]
    return count(encoder, json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def compare(body, stage, source_name):
    # Model only the caller's existing restriction after a source returns.
    # Keep discovery open, including each new question after a trimmed answer.
    original = driver.parse(normalize(wire(body), str(Path.cwd())))
    if stage != "discover":
        check(original.get("tool_choice", "auto") == "auto", "Unexpected host restriction")
        original["tool_choice"] = READ_ONLY if stage == "read" else "none"
    before = wire(original)
    candidate = trim(original)
    check(wire(original) == before and wire(dict(candidate, tools=original["tools"])) == before,
          "Rewrote host input or permissions")
    names = [t["name"] for t in candidate["tools"]]
    if stage == "discover":
        check(candidate == original, "Open discovery request changed")
        for tool in SOURCES.values():
            check(tool.replace(".", "_") in names, f"Source absent from host catalog: {tool}")
    else:
        used = {p["name"] for p in original["input"] if "call_id" in p and "name" in p}
        expected = [t for t in original["tools"] if t["name"] in used | {READER}]
        check(candidate["tools"] == expected and source_name in names and READER in names,
              "Lost source history or reader")
    row = dict(stage=stage, definitions=len(original["tools"]), kept=len(names))
    for name, enc in ENCODERS.items():
        row[name + "_full"] = length(original, enc)
        row[name + "_trim"] = length(candidate, enc)
    # Also evaluate the untouched host frame, before applying the QA protocol.
    check(trim(body) == body, "Unrestricted host tools changed")
    return row


def turn(home, index, name, target, *, workspace, keys, measure=compare, native=False, foreign=None, denied=False):
    _, args, opts = invocation(name, "stable")
    pdf = SOURCES[PDF]
    opts.update(tools=list(SOURCES.values()), onDemand=[pdf], allowMissingSchema=[pdf],
                deduplicate=[pdf], compactFullText=[pdf], previewReads={pdf: [{"path": "/pages/0"}]})
    del opts["autoPreview"]
    prompt = "Read the sensor tag on page 7." if name == PDF else "Read the duplicate count and archive number."
    if native:
        opts.update(reuseDocuments=[pdf], currentFile=dict(tool=pdf, args=args, argument="file_path",
                    revision="catalog-v1", refresh="openai-http", cacheScope="local-catalog-scope"))
        prompt = "Current file: " + prompt
    calls, commands = [], {}
    for key in ([PDF] if native else [name, ZH if name == PDF else PDF]):
        server, tool = SOURCES[key].split(".")
        command, params = source(key)
        commands[server] = [sys.executable, "-I", real.__file__, "{receipt}", server]
        if key != PDF:
            commands[server].extend(command)
        calls.append((server, tool, args if key == name else params))
    rows = []
    ref = None

    def follow(body):
        nonlocal ref
        check(not denied, "Denied source reached the answer endpoint")
        if native:
            key = body["prompt_cache_key"]
            if foreign and len(rows) == 1:
                # A rejected reference cannot establish a verified continuation.
                check(not key.startswith("mcp-output-"), "Unexpected file scope on denied read")
            else:
                keys.add(key)
                check(key.startswith("mcp-output-") and len(keys) == 1, "Verified requests changed scope")
        current = body["input"][-1]
        if not rows and not native:
            check(current.get("role") == "user", "Unexpected first step")
            rows.append(measure(body, "discover", SOURCES[name].replace(".", "_")))
            return
        check(len(rows) < 4 and current.get("type") == "function_call_output", "Missing response")
        call = body["input"][-2]
        check(call["call_id"] == current["call_id"], "Unpaired result")
        value = current["output"]
        is_source = call["name"] == SOURCES[name].replace(".", "_")
        check(is_source or call["name"] == READER, "Wrong tool")
        read = name == PDF and (is_source or (foreign and len(rows) == 1))
        rows.append(measure(body, "read" if read else "answer", SOURCES[name].replace(".", "_")))
        if is_source:
            if name == ZH:
                text, structured = value
                check(text["type"] == structured["type"] == "input_text"
                      and text["text"] == target["content"], "Missing original caption")
                value = structured["text"]
            view = driver.parse(value)
            if name == ZH:
                check(view == target, "Text differs from the current fixture")
                return "OK"
            check(view["preview"] == [{"path": "/pages/0", "value": target["pages"][0]}]
                  and target["pages"][6]["text"] not in value, "Expected only page 1")
            ref = view["ref"]
            return {"ref": foreign or ref, "path": "/pages/6"}
        if foreign and len(rows) == 2:
            check(driver.parse(call["arguments"]) == {"ref": foreign, "path": "/pages/6"}
                  and foreign != ref and "Unavailable result" in value and "Sensor tag" not in value,
                  "Cross-session result leaked")
            return {"ref": ref, "path": "/pages/6"}
        check(driver.parse(call["arguments"]) == {"ref": ref, "path": "/pages/6"}
              and driver.parse(value) == target["pages"][6], "Stale or wrong page")
        return "OK"

    follow.workspace = workspace
    # Allow the Python extractor to import before the host starts discovery.
    with ready(source(PDF)[0]) as reader:
        commands["reader"].extend(reader)
        receipts, _ = driver.run(commands, calls, None, opts, follow=follow, max_bytes=524288,
                                 prompt=prompt, dialogue=(home, index, False), native=native, deny_source=denied)
    (server, reply, _), = receipts
    check(server == calls[0][0] and not reply.get("isError"), "Wrong or failed MCP call")
    raw = reply.get("structuredContent")
    if raw is None:
        raw = driver.parse(reply["content"][0]["text"])
    check(driver.parse(normalize(wire(raw), str(Path.cwd()))) == target, "Wrong source version")
    expected = ([] if native else ["discover"]) + (["read"] * (1 + bool(foreign)) if name == PDF else [])
    check([r["stage"] for r in rows] == expected + ["answer"], "Missing or duplicate step")
    return rows, ref


def run(workspace, *, measure=compare):
    driver.check_version()
    files, docs = variants(), controls()
    for n in range(1, 4):
        common = dict(workspace=workspace, keys=set())
        order = [PDF, ZH] if n % 2 else [ZH, PDF]
        for mode, sequence in (("switch", order * 2), ("refresh", [PDF, PDF])):
            with TemporaryDirectory() as home:
                seen = set()
                for i, name in enumerate(sequence):
                    version = "new" if name in seen else "old"
                    path, old, new = files[name]
                    check(path.read_bytes() == old, "Use fresh fixtures")
                    stat = path.stat()
                    try:
                        if version == "new":
                            path.write_bytes(new)
                            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
                        check(path.stat().st_mtime_ns == stat.st_mtime_ns, "mtime changed")
                        target = docs[name + "." + version]
                        rows, ref = turn(home, i, name, target, measure=measure,
                                         native=mode == "refresh", **common)
                        if mode == "refresh" and not i:
                            first_reference = ref
                        check(path.read_bytes() == (old if version == "old" else new), "Concurrent edit")
                        seen.add(name)
                        for row in rows:
                            yield dict(round=n, mode=mode, turn=i+1, source=name, version=version, **row)
                    finally:
                        if version == "new":
                            path.write_bytes(old)
                            os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
                if mode == "refresh":
                    # Permissions revoked after an authorized read and a content change.
                    try:
                        turn(home, 2, PDF, docs[PDF + ".old"], native=True, denied=True, **common)
                    except AssertionError as exc:
                        if not re.fullmatch(r"exit=[1-9][0-9]*, requests=\d+, steps left=0, receipt=False, output=False", str(exc)):
                            raise
                    else:
                        raise AssertionError("Denied tool still callable")
            print(n, mode, "passed", flush=True)
        with TemporaryDirectory() as other:
            turn(other, 0, PDF, docs[PDF + ".old"], native=True, foreign=first_reference, **common)
        print(n, "foreign reference rejected, current reference succeeded", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New CSV file for paired input counts")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new output file")
    with TemporaryDirectory() as workspace:
        rows = list(run(workspace))
    with args.output.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
