"""Control for nondeterministic key order. Preserve the observed OCR tool reply."""

import json
import sys
from pathlib import Path

ROOT = Path.cwd()
CAP = ROOT / "captures"
CONFIGS = ("off", "default", "dedup")


def serve(source, receipt):
    item = json.loads(Path(source).read_text())
    name = item["tool"].split(".")[1]
    props = {key: {} for key in item["args"]}
    tool = {"name": name, "inputSchema": {"type": "object", "properties": props}}
    if item["schema"] is not None:
        tool["outputSchema"] = item["schema"]
    for line in sys.stdin:
        req = json.loads(line)
        if "id" not in req:
            continue
        if req["method"] == "initialize":
            result = {
                "protocolVersion": req["params"]["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "replay", "version": "1"},
            }
        elif req["method"] == "tools/list":
            result = {"tools": [tool]}
        elif req["method"] == "tools/call":
            if req["params"]["name"] != name or req["params"].get("arguments", {}) != item["args"]:
                raise AssertionError("Unexpected replay arguments")
            result = item["reply"]
            with open(receipt, "a") as fp:
                print(json.dumps(name), file=fp)
        elif req["method"] == "ping":
            result = {}
        else:
            print(
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": req["id"],
                        "error": {"code": -32601, "message": "Unknown method"},
                    }
                ),
                flush=True,
            )
            continue
        print(
            json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": result}, ensure_ascii=False),
            flush=True,
        )


def freeze():
    from tests import driver

    driver.check_version()
    for lang in ("en", "zh"):
        for mode in ("direct", "code"):
            key = f"ocr_image-{lang}.{mode}"
            source = CAP / (key + ".default.json")
            item = json.loads(source.read_text())
            path = item["tool"]
            server, name = path.split(".")
            args = item["args"]
            program = f"return await tools.{path}({json.dumps(args)})" if mode == "code" else None
            cmd = [sys.executable, "-I", str(Path(__file__).resolve()), str(source), "{receipt}"]
            for config in CONFIGS:
                options = None if config == "off" else {"tools": [path]}
                if config == "dedup":
                    options["deduplicate"] = [path]
                calls, output = driver.run({server: cmd}, [(server, name, args)], program, options)
                if calls != [name] or output != item["output"]:
                    raise AssertionError(
                        (key, config, calls, len(str(output)), len(str(item["output"])))
                    )
                (CAP / f"{key}.frozen-{config}.json").write_text(json.dumps(output, ensure_ascii=False))
            print(key, "all three identical", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        serve(*sys.argv[1:])
    else:
        freeze()
