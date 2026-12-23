"""Paired, local-only tool discovery replay. No API client or model credentials."""

import argparse
import csv
import json
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory

from tests.driver import parse
from . import catalog_run
from .demand import ENCODERS, READER, count, wire
from .discovery import LOADER, index, load
from .feedback_run import normalize
from .measure import check

# The wrong definition is loaded but never executed.
DISTRACTOR = {"pdf-depot": "reader_get_pdf_info", "read-zh": "files_get_file_info"}


def capture(body, stage, source):
    row = catalog_run.compare(body, stage, source)
    frame = parse(normalize(wire(body), str(Path.cwd())))
    # Run the catalog checks before the scripted endpoint returns the next
    # action. Loading a definition must never execute it.
    for broad in (False, True):
        current = index(frame, broad=broad)
        visible = check_index(frame, current)
        check(READER in visible, "Lost page reader")
        if stage == "discover":
            for tool in frame["tools"]:
                if tool["name"] not in visible:
                    activated = load(frame, tool["name"], broad=broad)
                    check(tool in activated["tools"], "Failed to restore exact definition")
            if source not in visible:
                check(source in check_index(frame, load(frame, source, broad=broad)),
                      "Source unavailable for the scheduled call")
            revoked = dict(frame, tools=[t for t in frame["tools"] if t["name"] != source])
            try:
                load(revoked, source, broad=broad)
            except ValueError:
                pass
            else:
                raise ValueError("Revoked definition became available")
        else:
            check(source in visible, "Lost source history")
    return dict(row, frame=frame, name=source)


def check_index(host, variant):
    # Only full current definitions may be activated. Every other name must be discoverable.
    visible = variant["tools"][:-1]
    loader = variant["tools"][-1]
    check(loader["name"] == LOADER, "Expected a loader for these fixtures")
    names = loader["parameters"]["properties"]["name"]["enum"]
    check(visible == [t for t in host["tools"] if t["name"] not in names]
          and names == [t["name"] for t in host["tools"] if t not in visible],
          "Incomplete or changed catalog")
    check(dict(variant, tools=host["tools"], input=host["input"]) == host, "Changed request metadata")
    return {t["name"] for t in visible}


def with_history(frame, events):
    items = frame["input"].copy()
    for at, pair in reversed(events):
        check(at <= len(items) and items[at-1].get("role") == "user", "Changed dialogue history")
        items[at:at] = pair
    return dict(frame, input=items)


def responses(records):
    # Use the same observed source and reader calls on both sides. Count the
    # scripted acknowledgement once as output and again if repeated in history.
    for i, row in enumerate(records):
        if row["stage"] == "answer":
            yield "OK"
            continue
        call = records[i+1]["frame"]["input"][-2]
        expected = row["name"] if row["stage"] == "discover" else READER
        check(call["name"] == expected and records[i+1]["turn"] == row["turn"], "Unexpected action")
        yield wire({k: call[k] for k in ("type", "name", "arguments", "call_id")})


def replay(records, broad, wrong):
    events, loaded = [], []
    for row, output in zip(records, responses(records), strict=True):
        host = row["frame"]
        candidate = index(host, broad=broad, loaded=loaded)
        visible = check_index(host, candidate)
        calls = []
        if row["stage"] == "discover" and row["name"] not in visible:
            targets = ([DISTRACTOR[row["source"]]] if wrong else []) + [row["name"]]
            for name in targets:
                before = with_history(candidate, events)
                result = load(host, name, broad=broad, loaded=loaded)
                pair = result["input"][-2:]
                calls.append((before, wire(pair[0])))
                events.append((len(host["input"]), pair))
                loaded.append(name)
                candidate = dict(result, input=host["input"])
                visible = check_index(host, candidate)
                check(name in visible, "Loaded tool is not callable")
        check(row["name"] in visible and READER in visible, "Missing source or reader")
        final = with_history(candidate, events)
        for enc_name, enc in ENCODERS.items():
            def size(frame):
                return catalog_run.length(frame, enc)

            indexed_input = size(candidate)
            yield dict(round=row["round"], mode=row["mode"], turn=row["turn"], source=row["source"],
                       version=row["version"], stage=row["stage"], encoder=enc_name,
                       scope="functions" if broad else "mcp", wrong=int(wrong),
                       full_input=size(host), common_output=count(enc, output),
                       indexed_input=indexed_input, history_delta=size(final)-indexed_input,
                       loads=len(calls), load_input=sum(size(body) for body, _ in calls),
                       load_output=sum(count(enc, text) for _, text in calls))


def measure(rows):
    for (_, mode), dialogue in groupby(rows, key=lambda r: (r["round"], r["mode"])):
        records = list(dialogue)
        for broad in (False, True):
            for wrong in ((False, True) if mode == "switch" else (False,)):
                yield from replay(records, broad, wrong)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New CSV path for paired token counts")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new output file")
    with TemporaryDirectory() as workspace:
        results = list(measure(catalog_run.run(workspace, measure=capture)))
    with args.output.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
