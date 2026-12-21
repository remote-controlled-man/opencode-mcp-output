"""Optional real stdio server trials against the local scripted Responses provider."""

import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


def relay(receipt, name, command):
    """Observe discovery and actual replies, without editing the server's stdout."""
    schemas = {}
    with subprocess.Popen(command, stdout=subprocess.PIPE) as child:
        for line in child.stdout:
            result = json.loads(line).get("result")
            if isinstance(result, dict) and "tools" in result:
                schemas = {tool["name"]: tool.get("outputSchema") for tool in result["tools"]}
            if isinstance(result, dict) and "content" in result:
                with Path(receipt).open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps([name, result, schemas]) + "\n")
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()


def sample_pdf():
    stream = b"BT /F1 18 Tf 18 76 Td (Probe invoice 713) Tj ET\n"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 250 145] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream",
    ]
    data = b"%PDF-1.4\n"
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data += b"%d 0 obj\n" % number + obj + b"\nendobj\n"
    trailer = b"xref\n0 6\n0000000000 65535 f \n"
    trailer += b"".join(b"%010d 00000 n \n" % pos for pos in offsets)
    return data + trailer + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % len(data)


def chart(label, values):
    return {"option": {"title": {"text": label}, "xAxis": {"type": "category", "data": ["A", "B"]},
                       "yAxis": {"type": "value"}, "series": [{"type": "bar", "data": values}]},
            "formats": ["svg", "png"], "width": 320, "height": 200, "devicePixelRatio": 1}


COMMANDS = {
    "chart": ["echarts-mcp"],
    "pdf": ["pdf-toolkit-mcp"],
    "screen": ["chrome-devtools-mcp", "--headless", "--isolated", "--viewport=480x300",
               "--no-page-id-routing", "--no-usage-statistics", "--no-performance-crux"],
}


def trials(case, root):
    path = root / "invoice.pdf"
    if case == "chart":
        return [("chart", "render_echart", chart("Units 713", [4, 7]))]
    if case in ("pair", "triple"):
        calls = trials("screen", root) + trials("chart", root)
        return calls + trials("render", root) if case == "triple" else calls
    if case == "repeat":
        return [("chart", "render_echart", chart("Units 713", [4, 7])),
                ("chart", "render_echart", chart("Units 885", [8, 3]))]
    if case.startswith("screen"):
        return [("screen", "take_screenshot", {"format": "png"})]
    path.write_bytes(sample_pdf())
    if case == "extract":
        return [("pdf", "pdf_extract_text", {"filePath": str(path)})]
    if case == "render":
        return [("pdf", "pdf_render_pages", {"filePath": str(path), "inline": True, "dpi": 96})]
    raise ValueError(case)


def observe(case, mode, enabled, *, deduplicate=False):
    from . import driver

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        calls = trials(case, root)
        first = calls[0][0]
        js = [f"tools.{s}.{t}({json.dumps(a)})" for s, t, a in calls]
        program = "return await " + js[0]
        if case == "pair":
            program = f"const [a,b] = await Promise.all([{js[0]},{js[1]}])\nreturn [b,a]"
        elif case == "triple":
            program = f"const [a,b,c] = await Promise.all([{','.join(js)}])\nreturn {{page:c,graph:b,shot:a}}"
        elif case == "repeat":
            program = f"const a = await {js[0]}\nconst b = await {js[1]}\nreturn {{second:b,first:a}}"
        setup = None
        if first == "screen":
            page = root / "page.html"
            page.write_text("<body style='background:#abc'><h1>Probe 713</h1></body>", encoding="utf-8")
            setup = ("screen", "navigate_page", {"type": "url", "url": page.as_uri()})
        commands = {}
        for server, _, _ in calls:
            command = list(COMMANDS[server])
            if server == "screen" and case in ("screen-typed", "pair", "triple"):
                command.append("--experimental-structured-content")
            commands[server] = [sys.executable, "-I", str(Path(__file__).resolve()), "{receipt}", server, *command]
        options = {"tools": [f"{s}.{t}" for s, t, _ in calls],
                   "allowMissingSchema": ["screen.take_screenshot", "pdf.pdf_render_pages"]}
        if deduplicate:
            options["deduplicate"] = options["tools"]
        receipts, output = driver.run(commands, calls, program if mode == "code" else None,
                                      options if enabled else None, setup)
        if first == "screen":
            name, navigation, _ = receipts.pop(0)
            if name != "screen" or navigation.get("isError") or "page.html" not in json.dumps(navigation):
                raise AssertionError(("navigation failed", str(navigation)[:300]))
        if sorted(name for name, _, _ in receipts) != sorted(s for s, _, _ in calls):
            raise AssertionError("unexpected calls")
        if any(result.get("isError") for _, result, _ in receipts):
            raise AssertionError(("server failure", str(receipts)[:300]))
        return receipts, output


def file_url(image):
    return "data:" + image["mimeType"] + ";base64," + image["data"]


class RealTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from .driver import check_version

        check_version()

    def test_batches(self):
        from .driver import parse as parse_json

        for case in ("repeat", "pair", "triple"):
            for enabled in (False, True):
                with self.subTest(case=case, enabled=enabled):
                    receipts, output = observe(case, "code", enabled)
                    if case == "repeat":
                        # Calls here are sequential. Other trials can finish in any order.
                        names = ['"second"', '"first"']
                    else:
                        order = ["screen", "chart", "pdf"]
                        receipts.sort(key=lambda row: order.index(row[0]))
                        names = ["0", "1"] if case == "pair" else ['"page"', '"graph"', '"shot"']
                    urls, values, captions = [], [], []
                    for index, (server, reply, schemas) in enumerate(receipts, 1):
                        tool = {"screen": "take_screenshot", "chart": "render_echart", "pdf": "pdf_render_pages"}[server]
                        self.assertEqual(bool(schemas[tool]), server == "chart")
                        text, image = reply["content"]
                        self.assertEqual(image["mimeType"], "image/png")
                        urls.append(file_url(image))
                        values.append(text["text"] if server == "pdf" else reply["structuredContent"])
                        label = f"result[{names[-index]}] · {server}.{tool} · files {index}"
                        captions.insert(0, [label, text["text"]])
                    self.assertEqual(len(set(urls)), len(receipts))
                    self.assertEqual([p["image_url"] for p in output if p["type"] == "input_image"], urls)
                    texts = [p["text"] for p in output if p["type"] == "input_text"]
                    combined = parse_json(texts.pop())
                    if case == "pair":
                        expected = [values[1], values[0]]
                    elif case == "repeat":
                        expected = {"second": values[1], "first": values[0]}
                    else:
                        expected = {"page": values[2], "graph": values[1], "shot": values[0]}
                    self.assertEqual(json.dumps(combined, sort_keys=True), json.dumps(expected, sort_keys=True))
                    self.assertEqual(texts, [t for group in captions for t in group] if enabled else [])

    def test_single(self):
        from .driver import parse as parse_json

        for case in ("chart", "extract", "render", "screen", "screen-typed"):
            for mode in ("direct", "code"):
                for enabled in (False, True):
                    with self.subTest(case=case, mode=mode, enabled=enabled):
                        receipts, output = observe(case, mode, enabled)
                        server, reply, schemas = receipts[0]
                        self.assertEqual(server, {"extract": "pdf", "render": "pdf", "chart": "chart"}.get(case, "screen"))
                        tool = {"extract": "pdf_extract_text", "render": "pdf_render_pages",
                                "chart": "render_echart"}.get(case, "take_screenshot")
                        self.assertEqual(bool(schemas[tool]), case == "chart")
                        typed = case in ("chart", "screen-typed")
                        self.assertEqual("structuredContent" in reply, typed)
                        if case == "extract":
                            text, = reply["content"]
                            self.assertEqual(parse_json(output), parse_json(text["text"]))
                            self.assertEqual(parse_json(output)["pages"][0]["text"], "Probe invoice 713")
                            continue
                        caption, image = reply["content"]
                        self.assertEqual(image["mimeType"], "image/png")
                        self.assertTrue(base64.b64decode(image["data"], validate=True).startswith(b"\x89PNG\r\n\x1a\n"))
                        self.assertEqual([p["image_url"] for p in output if p["type"] == "input_image"],
                                         [file_url(image)])
                        texts = [p["text"] for p in output if p["type"] == "input_text"]
                        if typed and (mode == "code" or enabled):
                            self.assertEqual(json.dumps(parse_json(texts.pop()), sort_keys=True),
                                             json.dumps(reply["structuredContent"], sort_keys=True))
                        expected = [] if typed and mode == "code" and not enabled else [caption["text"]]
                        self.assertEqual(texts, expected)


if __name__ == "__main__" and not __package__:
    relay(sys.argv[1], sys.argv[2], sys.argv[3:])
