"""Compare the actual Responses output before and after enabling deduplication."""

from contextlib import redirect_stdout
import hashlib
import json
import os
import sys
from unittest.mock import patch

from . import driver, real


def digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def describe(receipts, case):
    tools = {"screen": "take_screenshot", "chart": "render_echart",
             "pdf": "pdf_extract_text" if case == "extract" else "pdf_render_pages"}
    return sorted([{"tool": server + "." + tools[server], "outputSchema": schemas[tools[server]], "result": result}
                   for server, result, schemas in receipts], key=digest)


def expected(before, replies):
    # Independent oracle for these fixtures. Only ECharts has a long duplicated block.
    svgs = [r["result"]["structuredContent"]["svg"] for r in replies if r["tool"] == "chart.render_echart"]
    if not svgs:
        return [], before
    removed = [i for i, p in enumerate(before) if p["type"] == "input_text" and p["text"] in svgs]
    if sorted(before[i]["text"] for i in removed) != sorted(svgs):
        raise ValueError("Expected a standalone copy of each chart SVG")
    return removed, [part for i, part in enumerate(before) if i not in removed]


def trial(case, mode):
    def run(enabled):
        receipts, output = real.observe(case, mode, True, deduplicate=enabled)
        return describe(receipts, case), output

    replies, before = run(False)
    if "DEDUP_BASELINE_DIR" in os.environ:
        with patch.dict(os.environ, PLUGIN_DIR=os.environ["DEDUP_BASELINE_DIR"]):
            if run(False) != (replies, before):
                raise AssertionError(f"Default behavior changed for {case} {mode}")
    compact_replies, after = run(True)
    removed, target = expected(before, replies)
    if compact_replies != replies or after != target:
        raise AssertionError(f"Unexpected change in MCP replies or outgoing blocks for {case} {mode}")
    return {"case": case, "mode": mode, "replies_sha256": digest(replies), "before_sha256": digest(before),
            "after_sha256": digest(after), "removed": removed}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        driver.check_version()
    cases = [(case, mode) for case in ("chart", "extract", "render", "screen", "screen-typed")
             for mode in ("code", "direct")]
    cases.extend((case, "code") for case in ("pair", "repeat", "triple"))
    rows = []
    for case, mode in sorted(cases):
        print(case, mode, file=sys.stderr, flush=True)
        rows.append(trial(case, mode))
    print(json.dumps(rows, indent=2))
