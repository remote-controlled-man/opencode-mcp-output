"""Use OpenCode v2.6.6 and the original v0.2.0 stdio relay and Responses driver."""

import http.server
import json
import sys
import threading
from contextlib import nullcontext
from pathlib import Path

from tests import driver, real

from .warm import ready

ROOT = Path.cwd()
INPUT = ROOT / "fixtures"
CAP = ROOT / "captures"
COMMANDS = {
    "fetch": [
        "mcp-server-fetch",
        "--allow-private-ips",
        "--allowed-hosts",
        "127.0.0.1",
        "--no-readability-js",
    ],
    "mark": ["markitdown-mcp"],
    "files": ["mcp-server-filesystem", str(INPUT)],
    "vision": [str(ROOT / "ocr-env/bin/python"), str(ROOT / "vision/server.py")],
    "pdf": [str(ROOT / "pdfkit/node_modules/.bin/pdf-toolkit-mcp")],
}


class Article(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/robots.txt":
            data, kind = b"User-agent: *\nAllow: /\n", "text/plain"
        elif self.path in ("/en.html", "/zh.html"):
            data, kind = (INPUT / self.path[1:]).read_bytes(), "text/html"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def cases(port):
    for lang in ("en", "zh"):
        url = f"http://127.0.0.1:{port}/{lang}.html"
        yield "fetch-" + lang, "fetch", "fetch", {"url": url}
        yield "web-" + lang, "mark", "convert_to_markdown", {"uri": url}
        yield "word-" + lang, "mark", "convert_to_markdown", {"uri": (INPUT / f"{lang}.docx").as_uri()}
        yield "read-" + lang, "files", "read_text_file", {"path": str(INPUT / f"{lang}.txt")}
        for tool in ("ocr_text", "ocr_image"):
            yield (
                tool + "-" + lang,
                "vision",
                tool,
                {
                    "path": str(INPUT / f"{lang}.png"),
                    "languages": ["en-US"] if lang == "en" else ["zh-Hans", "en-US"],
                },
            )
    yield "pdf-en", "mark", "convert_to_markdown", {"uri": (INPUT / "en.pdf").as_uri()}
    yield "extract-en", "pdf", "pdf_extract_text", {"filePath": str(INPUT / "en.pdf")}


def call(case, mode, config):
    name, server, tool, args = case
    row = [server, tool, args]
    command = [sys.executable, "-I", real.__file__, "{receipt}", server]
    path = server + "." + tool
    program = f"return await tools.{path}({json.dumps(args)})" if mode == "code" else None
    options = None if config == "off" else {"tools": [path]}
    if config == "dedup":
        options["deduplicate"] = [path]
    context = ready(COMMANDS[server]) if server == "mark" else nullcontext(COMMANDS[server])
    with context as target:
        readings, output = driver.run({server: command + target}, [row], program, options)
    ((who, reply, schemas),) = readings
    if who != server or reply.get("isError"):
        raise AssertionError(str(reply)[:240])
    schema = schemas[tool]
    record = {
        "case": name,
        "tool": path,
        "args": args,
        "mode": mode,
        "config": config,
        "schema": schema,
        "reply": reply,
        "output": output,
    }
    (CAP / f"{name}.{mode}.{config}.json").write_text(json.dumps(record, ensure_ascii=False))
    return f"{name} {mode} {config} schema={bool(schema)}"


def run(case):
    failed = 0
    for mode in ("direct", "code"):
        for config in ("default", "dedup", "off"):
            try:
                print(call(case, mode, config), flush=True)
            except (AssertionError, OSError, ValueError, RuntimeError) as e:
                failed += 1
                print("FAIL", case[0], mode, config, repr(e)[:300], flush=True)
    return failed


if __name__ == "__main__":
    driver.check_version()
    CAP.mkdir(exist_ok=True)
    with http.server.HTTPServer(("127.0.0.1", 0), Article) as web:
        t = threading.Thread(target=web.serve_forever, daemon=True)
        t.start()
        try:
            selected = [
                item for item in cases(web.server_port) if len(sys.argv) == 1 or item[0] in sys.argv[1:]
            ]
            if not selected:
                raise ValueError("No such case")
            errors = sum(map(run, selected))
            print("Runs", len(selected) * 6, "failed", errors, flush=True)
            if errors:
                raise SystemExit(1)
        finally:
            web.shutdown()
            t.join()
