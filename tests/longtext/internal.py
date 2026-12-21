"""Real OCR/PDF calls plus same-reply controls for the two plugin versions."""

import json
import os
import sys
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

from tests import driver, real

from . import replay
from .warm import ready

ROOT = Path.cwd()
FIX = ROOT / "fixtures"
SAVE = ROOT / "internal"


def cases():
    import fitz

    with fitz.open(FIX / "en.pdf") as src, fitz.open() as doc:
        for _ in range(3):
            doc.insert_pdf(src)
        doc.save(FIX / "three.pdf")
    for lang in ("en", "zh"):
        yield (
            "ocr-" + lang,
            "vision.ocr_image",
            {
                "path": str(FIX / (lang + ".png")),
                "languages": ["en-US"] if lang == "en" else ["zh-Hans", "en-US"],
            },
        )
    for case, file, extra in (
        ("one", "en", {}),
        ("three", "three", {}),
        ("limited", "three", {"max_chars": 3200}),
        ("short", "en", {"max_chars": 120}),
    ):
        yield (
            "pdf-" + case,
            "reader.read_pdf_as_text",
            {"file_path": str(FIX / (file + ".pdf")), **extra},
        )


def observe(name, path, args, mode):
    server, tool = path.split(".")
    source = ROOT / ("vision/server.py" if server == "vision" else "reader/src/pdf_reader_mcp/server.py")
    program = None
    if mode == "code":
        program = (
            f"const r = await tools.{path}({json.dumps(args)})\n"
            'if (typeof r.full_text !== "string" || !r.full_text.length) throw Error("Missing original")\n'
            "return r"
        )
    calls = [(server, tool, args)]
    options = {"tools": [path], "deduplicate": [path]}
    if server == "reader":
        options["allowMissingSchema"] = [path]
    enabled = {**options, "compactFullText": [path]}
    with ready([sys.executable, "-I", str(source)]) as target:
        command = [sys.executable, "-I", real.__file__, "{receipt}", server, *target]
        receipts, live = driver.run({server: command}, calls, program, enabled)
    ((who, reply, schemas),) = receipts
    if who != server or reply.get("isError") or bool(schemas[tool]) != (server == "vision"):
        raise AssertionError((name, str(reply)[:160]))
    item = {
        "case": name,
        "mode": mode,
        "tool": path,
        "args": args,
        "schema": schemas[tool],
        "reply": reply,
        "live": live,
    }
    dest = SAVE / f"{name}.{mode}.json"
    dest.write_text(json.dumps(item, ensure_ascii=False))
    cmd = [sys.executable, "-I", replay.__file__, str(dest), "{receipt}"]
    for key, config in (("baseline", options), ("compact", enabled)):
        baseline = (
            patch.dict(os.environ, PLUGIN_DIR=os.environ["BASELINE_DIR"])
            if key == "baseline"
            else nullcontext()
        )
        with baseline:
            seen, output = driver.run({server: cmd}, calls, program, config)
        if seen != [tool] or not isinstance(output, str):
            raise AssertionError((name, key, "wrong output"))
        item[key] = output
    if item["compact"] != live:
        raise AssertionError("Live and replay mismatch")
    view = driver.parse(live)
    if ("$mcpOutput" in view) != (name != "pdf-short"):
        raise AssertionError((name, "unexpected shape", list(view)))
    dest.write_text(json.dumps(item, ensure_ascii=False))
    print(name, mode, len(item["baseline"]), len(live), flush=True)


if __name__ == "__main__":
    driver.check_version()
    SAVE.mkdir(exist_ok=True)
    for case in cases():
        if len(sys.argv) == 1 or case[0] in sys.argv[1:]:
            for mode in ("direct", "code"):
                observe(*case, mode)
