"""Run the starter options against a recorded ECharts reply and a loopback provider."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import driver, real
from .cost import blocks
from .longtext import replay

ROOT = Path(__file__).resolve().parents[1]


def check(output, reply, enabled):
    texts, images = blocks(output)
    svg = reply["structuredContent"]["svg"]
    image, = [real.file_url(p) for p in reply["content"] if p["type"] == "image"]
    objects = [driver.parse(t) for t in texts if t != svg]
    if images != [image]:
        raise AssertionError("Expected the original PNG exactly once.")
    if objects and json.dumps(objects, sort_keys=True) != json.dumps([reply["structuredContent"]], sort_keys=True):
        raise AssertionError("Expected one complete JSON value matching the recorded reply.")
    if texts.count(svg) > 1:
        raise AssertionError("Found duplicate SVG blocks.")
    present = (svg in texts, image in images, bool(objects))
    print("  ".join(name if ok else "---" for name, ok in zip(("SVG", "PNG", "JSON"), present)), flush=True)
    if enabled and not all(present):
        raise AssertionError("Missing output with Replyfold. Check your CLI version and the starter options.")


def demo():
    if not shutil.which("opencode"):
        raise SystemExit("OpenCode CLI not found on PATH. See docs/guide.md#local-demo.")
    driver.check_version()
    options = json.loads((ROOT / "examples/opencode.json").read_text())["plugins"][0]["options"]
    records = json.loads((ROOT / "evidence/real-tools.json").read_text())
    row = next(r for r in records if r["case"] == "chart" and r["mode"] == "direct" and not r["plugin"])
    reply, = row["replies"]
    args = driver.parse(row["call"]["arguments"])
    print("Recorded ECharts reply | temporary project | local scripted responses", flush=True)
    with TemporaryDirectory() as tmp:
        sample = Path(tmp) / "chart.json"
        sample.write_text(json.dumps({"tool": "chart.render_echart", "schema": reply["outputSchema"],
                                      "args": args, "reply": reply["result"]}))
        command = [sys.executable, "-I", replay.__file__, str(sample), "{receipt}"]
        code = "return await tools.chart.render_echart(" + json.dumps(args) + ")"
        for mode, program in [("Direct", None), ("Code Mode", code)]:
            for enabled in (False, True):
                status = "on" if enabled else "off"
                print(f"{mode:10}  {status:3}  ", end="", flush=True)
                receipts, output = driver.run({"chart": command}, [("chart", "render_echart", args)],
                                              program, options if enabled else None, project_file=True)
                if receipts != ["render_echart"]:
                    raise AssertionError("Expected one chart call")
                check(output, reply["result"], enabled)
    print("PASS  Both routes sent the SVG, original PNG and complete JSON with Replyfold.")


if __name__ == "__main__":
    try:
        demo()
    except (OSError, subprocess.SubprocessError, AssertionError, ValueError) as exc:
        raise SystemExit(
            f"Demo failed ({type(exc).__name__}): {exc}\n"
            "Check the OpenCode version, temporary directory access and local loopback (127.0.0.1). "
            "See docs/guide.md#troubleshooting."
        ) from None
