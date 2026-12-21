"""Check the installed OpenCode CLI against the next request it actually sends."""

import json
import sys
import unittest

from . import driver, fixture


def observe(names, mode="code", select=True, result="a", concurrent=False, deduplicate=False, compact=False):
    calls = [(name, fixture.sample(name)[0], {}) for name in names]
    commands = {s: [sys.executable, "-I", fixture.__file__, s, "{receipt}"] for s in names}
    tools = [f"{s}.{t}" for s, t, _ in calls] if select else ["other.tool"]
    program = "\n".join(f"const {var} = await tools.{s}.{t}({{}})"
                        for var, (s, t, _) in zip("ab", calls)) + "\nreturn " + result
    if concurrent:
        ops = ", ".join(f"tools.{s}.{t}({{}})" for s, t, _ in calls)
        program = f"const [a,b] = await Promise.all([{ops}])\nreturn {result}"
    options = {"tools": tools}
    if deduplicate:
        options["deduplicate"] = tools
    if compact:
        options["compactFullText"] = tools
    receipts, output = driver.run(commands, calls, program if mode == "code" else None, options)
    if sorted(receipts) != sorted(t for _, t, _ in calls):
        raise AssertionError(f"Wrong invocation receipts: {receipts}")
    images = [p["image_url"] for p in output if p["type"] == "input_image"]
    if not all(url.startswith("data:image/png;base64,") for url in images):
        raise AssertionError("Expected native PNGs")
    texts = [p["text"] for p in output if p["type"] == "input_text"]
    return texts, [url.removeprefix("data:image/png;base64,") for url in images]


class Compatibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        driver.check_version()

    def test_direct_and_code(self):
        for server in ("catalog", "maps"):
            _, data, blocks = fixture.sample(server)
            for mode in ("direct", "code"):
                for selected in (False, True):
                    with self.subTest(server=server, mode=mode, selected=selected):
                        texts, images = observe([server], mode, selected)
                        self.assertEqual(images, [x for x in blocks if x in (fixture.RED, fixture.BLUE)])
                        captions = [x for x in blocks if x not in (fixture.RED, fixture.BLUE)]
                        if not selected and mode == "code":
                            captions = []
                        if selected or mode == "code" or server == "maps":
                            value, = [x for x in texts if x not in captions]
                            self.assertEqual(json.dumps(driver.parse(value), sort_keys=True),
                                             json.dumps(data, sort_keys=True))
                            texts.remove(value)
                        self.assertEqual(texts, captions)

    def test_deduplication(self):
        _, value, parts = fixture.sample("diagram")
        for mode in ("direct", "code"):
            for enabled in (False, True):
                with self.subTest(mode=mode, deduplicate=enabled):
                    texts, images = observe(["diagram"], mode, deduplicate=enabled)
                    self.assertEqual(images, [fixture.BLUE])
                    self.assertEqual(driver.parse(texts.pop()), value)
                    self.assertEqual(texts, [parts[2]] if enabled else [parts[0], parts[2]])

    def test_compact_full_text(self):
        _, data, _ = fixture.sample("scan")
        for mode in ("direct", "code"):
            with self.subTest(mode=mode):
                texts, images = observe(["scan"], mode, compact=True)
                self.assertEqual(images, [fixture.BLUE])
                caption, encoded = texts
                self.assertEqual(caption, "Review the first line")
                view = driver.parse(encoded)
                self.assertEqual(view["$mcpOutput"], "full_text/v1")
                self.assertEqual(view["from"], "lines")
                self.assertEqual(view["join"], "\n")
                self.assertEqual(view["data"], {**data, "full_text": None})
                self.assertEqual(view["join"].join(x["text"] for x in view["data"]["lines"]), data["full_text"])

    def test_projection(self):
        texts, images = observe(["catalog"], result="a.items")
        self.assertEqual(images, [fixture.RED])
        self.assertEqual(texts, ['[{"id":7,"inStock":true}]'])

    def test_ambiguous(self):
        texts, images = observe(["catalog", "catalog"], result="[a,b]")
        self.assertEqual(images, [fixture.RED, fixture.BLUE])
        value, = texts
        self.assertEqual(driver.parse(value), [fixture.sample("catalog")[1]] * 2)

    def test_duplicate_images(self):
        texts, images = observe(["catalog", "maps"], result="[b,a]")
        # Both tools supply the same red pixel. Repeated files must suppress all labels.
        self.assertEqual(images, [fixture.RED, fixture.BLUE, fixture.RED])
        value, = texts
        self.assertEqual(driver.parse(value), [fixture.sample("maps")[1], fixture.sample("catalog")[1]])

    def test_concurrent_reversed_results(self):
        texts, images = observe(["catalog", "weather"], result="[b,a]", concurrent=True)
        self.assertEqual(images, [fixture.RED, fixture.BLUE])
        self.assertEqual(driver.parse(texts.pop()), [{"celsius": 15}, fixture.sample("catalog")[1]])
        self.assertEqual(texts, [
            "result[0] · weather.now · files 2", "Cloudy",
            "result[1] · catalog.find_item · files 1", "目录", "only one",
        ])
