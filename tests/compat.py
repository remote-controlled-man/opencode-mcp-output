"""Check the installed OpenCode CLI against the next request it actually sends."""

import json
import sys
import time
from tempfile import TemporaryDirectory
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

    def test_on_demand(self):
        _, data, _ = fixture.sample("scan")
        for mode in ("direct", "code"):
            with self.subTest(mode=mode):
                seen = []

                def follow(body):
                    calls = [p for p in body["input"] if p["type"].endswith("_call_output")]
                    if not calls:
                        return
                    seen.append(calls[-1]["output"])
                    if len(seen) == 1:
                        texts = [p["text"] for p in seen[0] if p["type"] == "input_text"]
                        view = driver.parse(texts[-1])
                        if view.get("$mcpOutput") == "mcp_output_read":
                            return {"ref": view["ref"], "path": "/lines", "start": 1, "count": 1}

                program = "return await tools.scan.read({})" if mode == "code" else None
                commands = {"scan": [sys.executable, "-I", fixture.__file__, "scan", "{receipt}"]}
                options = {key: ["scan.read"] for key in ("tools", "compactFullText", "onDemand")}
                receipts, _ = driver.run(commands, [("scan", "read", {})], program, options, follow=follow)
                self.assertEqual(receipts, ["read"])
                self.assertEqual(len(seen), 2)
                self.assertEqual(driver.parse(seen[1]), data["lines"][1:])
                self.assertEqual([p["image_url"].split(",")[1] for p in seen[0] if p["type"] == "input_image"],
                                 [fixture.BLUE])
                self.assertEqual(seen[0][0]["text"], "Review the first line")

    def test_batch_read(self):
        _, data, _ = fixture.sample("scan")
        for mode in ("direct", "code"):
            with self.subTest(mode=mode):
                definitions, seen = [], []

                def follow(body):
                    reader, = [t for t in body["tools"] if t.get("name") == "mcp_output_read"]
                    definitions.append(reader)
                    results = [p["output"] for p in body["input"] if p["type"].endswith("_call_output")]
                    if not results:
                        return
                    seen.append(results[-1])
                    view = driver.parse([p["text"] for p in results[0] if p["type"] == "input_text"][-1])
                    if len(seen) == 1:
                        self.assertEqual(view["preview"], [{"path": "/lines/1/text", "value": "终点"}])
                        return {"ref": view["ref"], "path": [
                            {"path": "/lines/0/confidence"}, {"path": "/lines", "start": 1, "count": 1}]}
                    if len(seen) == 2:
                        return {"ref": view["ref"], "path": ""}

                program = "return await tools.scan.read({})" if mode == "code" else None
                commands = {"scan": [sys.executable, "-I", fixture.__file__, "scan", "{receipt}"]}
                options = {key: ["scan.read"] for key in ("tools", "compactFullText", "onDemand")}
                options.update(batchRead=True, stableReader=True,
                               previewReads={"scan.read": [{"path": "/lines/1/text"}]})
                receipts, _ = driver.run(commands, [("scan", "read", {})], program, options, follow=follow)
                self.assertEqual(receipts, ["read"])
                self.assertEqual(len(seen), 3)
                self.assertEqual(definitions, [definitions[0]] * 4)
                self.assertEqual(seen[0][0]["text"], "Review the first line")
                self.assertEqual([p["image_url"].split(",")[1] for p in seen[0] if p["type"] == "input_image"],
                                 [fixture.BLUE])
                self.assertEqual(driver.parse(seen[1]), [1, data["lines"][1:]])
                self.assertEqual(driver.parse(seen[2]), data)

    def test_large_read(self):
        _, data, _ = fixture.sample("book")
        for mode in ("direct", "code"):
            with self.subTest(mode=mode):
                chunks = []

                def follow(body):
                    replies = [p["output"] for p in body["input"] if p["type"].endswith("_call_output")]
                    if not replies:
                        return
                    view = driver.parse(replies[0])
                    params = {"ref": view["ref"], "path": ""}
                    if len(replies) == 1:
                        return params
                    part = driver.parse(replies[-1])
                    self.assertEqual(part["$mcpOutput"], "chunk")
                    chunks.append(part["json"])
                    if part["next"] is not None:
                        self.assertEqual(part["next"], len(chunks))
                        self.assertLess(len(chunks), 16)
                        return {**params, "chunk": part["next"]}

                program = "return await tools.book.extract({})" if mode == "code" else None
                commands = {"book": [sys.executable, "-I", fixture.__file__, "book", "{receipt}"]}
                options = {key: ["book.extract"] for key in ("tools", "compactFullText", "onDemand")}
                receipts, _ = driver.run(commands, [("book", "extract", {})], program, options, follow=follow)
                self.assertEqual(receipts, ["extract"])
                self.assertGreater(len(chunks), 1)
                self.assertEqual(driver.parse("".join(chunks)), data)

    def test_auto_read(self):
        _, data, _ = fixture.sample("book")
        for mode in ("direct", "code"):
            for fraction in (0.1, 1):
                with self.subTest(mode=mode, fraction=fraction):
                    seen = []

                    def follow(body):
                        replies = [p["output"] for p in body["input"] if p["type"].endswith("_call_output")]
                        if not replies:
                            return
                        seen.append(driver.parse(replies[-1]))
                        available = any(t.get("name") == "mcp_output_read" for t in body["tools"])
                        self.assertEqual(available, fraction == 0.1)
                        if available and len(seen) == 1:
                            return {"ref": seen[0]["ref"], "path": ""}

                    program = "return await tools.book.extract({})" if mode == "code" else None
                    commands = {"book": [sys.executable, "-I", fixture.__file__, "book", "{receipt}"]}
                    options = {"tools": ["book.extract"], "onDemand": ["book.extract"],
                               "readLimitBytes": 24000,
                               "autoRead": {"book.extract": {"expectedFraction": fraction, "overheadBytes": 4096}}}
                    receipts, _ = driver.run(commands, [("book", "extract", {})], program, options, follow=follow)
                    self.assertEqual(receipts, ["extract"])
                    self.assertEqual(len(seen), 2 if fraction == 0.1 else 1)
                    self.assertEqual(seen[-1], data)

    def test_step_feedback(self):
        _, data, _ = fixture.sample("book")
        for mode in ("direct", "code"):
            for cached, ceiling, directory in [(0, 30000, False), (8000, 30000, True), (8000, 1, False)]:
                with self.subTest(mode=mode, cached=cached, ceiling=ceiling):
                    seen = []

                    def follow(body):
                        replies = [p["output"] for p in body["input"] if p["type"].endswith("_call_output")]
                        if not replies:
                            time.sleep(0.03)
                            return
                        seen.append(driver.parse(replies[-1]))
                        self.assertEqual(any(t.get("name") == "mcp_output_read" for t in body["tools"]), directory)
                        if directory and len(seen) == 1:
                            return {"ref": seen[0]["ref"], "path": ""}

                    follow.usage = {"input_tokens": 10000, "input_tokens_details": {"cached_tokens": cached},
                                    "output_tokens": 1, "output_tokens_details": {"reasoning_tokens": 0},
                                    "total_tokens": 10001}
                    program = "return await tools.book.extract({})" if mode == "code" else None
                    commands = {"book": [sys.executable, "-I", fixture.__file__, "book", "{receipt}"]}
                    policy = {"expectedFraction": 0.1, "overheadBytes": 22000, "maxStepMs": ceiling}
                    options = {"tools": ["book.extract"], "onDemand": ["book.extract"],
                               "readLimitBytes": 24000, "autoRead": {"book.extract": policy}}
                    receipts, _ = driver.run(commands, [("book", "extract", {})], program, options, follow=follow)
                    self.assertEqual(receipts, ["extract"])
                    self.assertEqual(len(seen), 2 if directory else 1)
                    self.assertEqual(seen[-1], data)

    def test_first_read(self):
        _, data, _ = fixture.sample("scan")
        args = {"_mcpOutput": [{"path": "/lines/1/text"}]}
        for mode in ("direct", "code"):
            with self.subTest(mode=mode):
                seen = []

                def follow(body):
                    replies = [p["output"] for p in body["input"] if p["type"].endswith("_call_output")]
                    if not replies:
                        if mode == "direct":
                            tool = next(t for t in body["tools"] if t["name"] == "scan_read")
                            self.assertIn("_mcpOutput", tool["parameters"]["properties"])
                        return
                    seen.append(replies[-1])
                    if len(replies) == 1:
                        self.assertEqual(seen[0][0]["text"], "Review the first line")
                        self.assertEqual([p["image_url"].split(",")[1] for p in seen[0]
                                          if p["type"] == "input_image"], [fixture.BLUE])
                        text, = [p["text"] for p in seen[0][1:] if p["type"] == "input_text"]
                        view = driver.parse(text)
                        self.assertEqual(view["preview"], [{"path": "/lines/1/text", "value": "终点"}])
                        return {"ref": view["ref"], "path": ""}

                commands = {"scan": [sys.executable, "-I", fixture.__file__, "scan", "{receipt}"]}
                program = f"return await tools.scan.read({json.dumps(args)})" if mode == "code" else None
                options = {key: ["scan.read"] for key in ("tools", "onDemand", "compactFullText", "firstRead")}
                receipts, _ = driver.run(commands, [("scan", "read", args)], program, options, follow=follow)
                self.assertEqual(receipts, ["read"])
                self.assertEqual(len(seen), 2)
                self.assertEqual(driver.parse(seen[1]), data)

    def test_guarded_first_read(self):
        _, data, _ = fixture.sample("scan")
        for mode in ("direct", "code"):
            for args in ({}, {"_mcpOutput": [{"path": "/lines/-1/text"}]}):
                with self.subTest(mode=mode, args=args):
                    seen = []

                    def follow(body):
                        replies = [p["output"] for p in body["input"] if p["type"].endswith("_call_output")]
                        if not replies:
                            return
                        seen.append(replies[-1])
                        if len(seen) == 1:
                            self.assertEqual(seen[0][0]["text"], "Review the first line")
                            images = [p["image_url"].split(",")[1] for p in seen[0] if p["type"] == "input_image"]
                            self.assertEqual(images, [fixture.BLUE])
                            view = driver.parse(next(p["text"] for p in seen[0][1:] if p["type"] == "input_text"))
                            if not args:
                                self.assertEqual(view, data)
                                return
                            self.assertEqual(view["metadata"], {"height": 1500, "line_count": 2})
                            self.assertEqual(view["preview"], [{"path": "/lines/-1/text",
                                             "resolvedPath": "/lines/1/text", "value": "终点"}])
                            paths = ["/lineCount", "/lines/-1/text", "/missing"]
                            return {"ref": view["ref"], "path": [{"path": p} for p in paths]}

                    cmd = {"scan": [sys.executable, "-I", fixture.__file__, "scan", "{receipt}"]}
                    program = f"return await tools.scan.read({json.dumps(args)})" if mode == "code" else None
                    opts = {key: ["scan.read"] for key in ("tools", "onDemand", "guardedFirstRead")}
                    receipts, _ = driver.run(cmd, [("scan", "read", args)], program,
                                             dict(opts, batchRead=True), follow=follow)
                    self.assertEqual(receipts, ["read"])
                    self.assertEqual(len(seen), 2 if args else 1)
                    if args:
                        result = driver.parse(seen[1])
                        self.assertEqual(result["$mcpOutput"], "partial")
                        self.assertEqual([v["value"] for v in result["items"][:2]], [2, "终点"])
                        self.assertEqual(result["items"][2], {"error": "JSON Pointer not found"})

    def test_auto_preview(self):
        _, doc, _ = fixture.sample("volume")
        for mode in ("direct", "code"):
            cases = (("Read page 3", True, None), ("Read page 3 and 5", False, None),
                     ("Read page 3", True, 0), ("Read page 3", False, 9000))
            for prompt, preview, cached in cases:
                with self.subTest(mode=mode, prompt=prompt, cached=cached):
                    seen, catalogs = [], []

                    def follow(body):
                        replies = [p["output"] for p in body["input"] if p["type"].endswith("_call_output")]
                        tools = {t["name"]: t for t in body["tools"]}
                        self.assertEqual("mcp_output_read" in tools, cached is not None or preview and bool(replies))
                        if cached is not None:
                            catalogs.append(body["tools"])
                            self.assertEqual(catalogs[0], catalogs[-1])
                        if not replies:
                            if mode == "direct":
                                self.assertNotIn("_mcpOutput", tools["volume_extract"]["parameters"]["properties"])
                            return
                        view = driver.parse(replies[-1])
                        seen.append(view)
                        if preview and len(seen) == 1:
                            self.assertEqual(view["metadata"], {"total_pages": 8})
                            self.assertEqual(view["preview"], [{"path": "/pages/2", "value": doc["pages"][2]}])
                            return {"ref": view["ref"], "path": ""}

                    cmd = {"volume": [sys.executable, "-I", fixture.__file__, "volume", "{receipt}"]}
                    program = "return await tools.volume.extract({})" if mode == "code" else None
                    kind = "autoPreview"
                    if cached is not None:
                        kind = "cacheAwarePreview"
                        follow.usage = {"input_tokens": 10000, "input_tokens_details": {"cached_tokens": cached},
                                        "output_tokens": 1, "output_tokens_details": {"reasoning_tokens": 0},
                                        "total_tokens": 10001}
                    opts = {key: ["volume.extract"] for key in ("tools", "onDemand", kind)}
                    receipts, _ = driver.run(cmd, [("volume", "extract", {})], program, dict(opts, readLimitBytes=64000),
                                             prompt=prompt, follow=follow, max_bytes=64000)
                    self.assertEqual(receipts, ["extract"])
                    self.assertEqual(len(seen), 2 if preview else 1)
                    self.assertEqual(seen[-1], doc)

    def test_document_reuse(self):
        _, doc, _ = fixture.sample("volume")
        cmd = {"volume":[sys.executable, "-I", fixture.__file__, "volume", "{receipt}"]}
        opts = {key:["volume.extract"] for key in ("tools", "onDemand", "reuseDocuments")}
        for mode in ("direct", "code"):
            program = "return await tools.volume.extract({})" if mode == "code" else None
            with TemporaryDirectory() as home, self.subTest(mode=mode):
                for turn, prompt in enumerate(["Read page 3", "Now inspect page 5", "Consider page 5 again"]):
                    observed, reads = [], []

                    def follow(body):
                        replies = [p for p in body["input"] if p["type"].endswith("_call_output")]
                        if replies and replies[-1]["call_id"].endswith("_" + str(turn)):
                            reads.append(driver.parse(replies[-1]["output"]))
                        self.assertIn("mcp_output_read", [t["name"] for t in body["tools"]])
                        if not replies or replies[-1]["call_id"] != driver.CALL_ID + str(turn):
                            return
                        view = driver.parse(replies[-1]["output"])
                        observed.append(view)
                        if turn == 0:
                            return {"ref":view["ref"], "path":"/pages/4"}
                        self.assertEqual(view["sameAsCall"], replies[1]["call_id"])
                        if turn == 2:
                            return {"ref":view["ref"], "path":""}

                    receipts, _ = driver.run(cmd, [("volume","extract",{})], program,
                                             dict(opts,readLimitBytes=64000), follow=follow, max_bytes=64000,
                                             prompt=prompt, dialogue=(home, turn, False))
                    self.assertEqual(receipts, ["extract"])
                    self.assertEqual(len(observed), 1)
                    self.assertEqual(reads, [[doc["pages"][4]], [], [doc]][turn])
                    if turn == 0:
                        self.assertEqual(observed[0]["preview"][0]["value"], doc["pages"][2])

    def test_current_file(self):
        from pathlib import Path
        from copy import deepcopy

        _, doc, _ = fixture.sample("volume")
        # Two of eight equal pages plus the wrapper exceed the quarter limit.
        doc["pages"].append({"page_number":9, "text":"9"*2600})
        doc["total_pages"] = 9
        edited = deepcopy(doc)
        edited["pages"][4]["text"] = "x"*2600
        for mode in ("direct","code"):
            with TemporaryDirectory() as home, self.subTest(mode=mode):
                path = Path(home).resolve()/"volume.json"
                args = {"file":str(path)}
                cmd = {"volume":[sys.executable, "-I", fixture.__file__, "volume", "{receipt}", str(path)]}
                opts = {key:["volume.extract"] for key in ("tools","onDemand","reuseDocuments")}
                opts["currentFile"] = dict(tool="volume.extract",argument="file",args=args,revision="1")
                program = f"return await tools.volume.extract({json.dumps(args)})" if mode=="code" else None
                path.write_text(json.dumps(doc))
                for turn,page in enumerate([3,5,5]):
                    if turn==2:
                        path.write_text(json.dumps(edited))
                    prompt = "Current file: show page "+str(page)
                    def follow(body):
                        return None

                    def select(body):
                        message = body["input"][-1]
                        if message.get("role")=="user" and "Verified unchanged." in json.dumps(message):
                            return driver.CALL_ID+"0"

                    follow.select_source = select
                    receipts, output = driver.run(cmd,[("volume","extract",args)],program,opts,follow=follow,
                                                  prompt=prompt,dialogue=(home,turn,False),max_bytes=64000)
                    self.assertEqual(receipts,[] if turn==1 else ["extract"])
                    preview = driver.parse(output)["preview"]
                    self.assertEqual([p["value"] for p in preview],
                                     [[doc["pages"][2]], [doc["pages"][2],doc["pages"][4]],
                                      [edited["pages"][4]]][turn])

    def test_native_refresh(self):
        from pathlib import Path
        from copy import deepcopy

        _, doc, _ = fixture.sample("volume")
        doc["pages"].append({"page_number":9, "text":"9"*2600})
        doc["total_pages"] = 9
        edited = deepcopy(doc)
        edited["pages"][4]["text"] = "x"*2600
        for code,stable in ((False,False),(True,False),(False,True),(True,True)):
            with TemporaryDirectory() as home, self.subTest(code=code,stable=stable):
                path = Path(home).resolve()/"volume.json"
                args = {"file":str(path)}
                cmd = {"volume":[sys.executable, "-I", fixture.__file__, "volume", "{receipt}", str(path)]}
                opts = {key:["volume.extract"] for key in ("tools","onDemand","reuseDocuments")}
                opts["currentFile"] = dict(tool="volume.extract",argument="file",args=args,
                                           revision="1",refresh="openai-http")
                program = "return await tools.volume.extract("+json.dumps(args,separators=(",",":"))+")" if code else None
                path.write_text(json.dumps(doc))
                sequence = (3,5,5,5) if stable else (3,5,5)
                if stable:
                    opts["currentFile"]["cacheScope"] = "opencode-test-account"
                prior = []
                for turn,page in enumerate(sequence):
                    if turn==len(sequence)-1:
                        path.write_text(json.dumps(edited))
                    frames = []
                    def follow(body):
                        frames.append(body)
                        if stable and turn==0 and len(frames)==1:
                            view = driver.parse(body["input"][-1]["output"])
                            return {"ref":view["ref"],"path":"/total_pages"}
                    receipts, output = driver.run(cmd,[("volume","extract",args)],program,opts,follow=follow,
                                                  prompt=f"Current file: show page {page}",
                                                  dialogue=(home,turn,False),max_bytes=64000,native=True)
                    self.assertEqual(receipts,["extract"] if turn in (0,len(sequence)-1) else [])
                    self.assertEqual(len(frames),2 if stable and turn==0 else 1)
                    preview = driver.parse(output)["preview"]
                    if stable:
                        if not turn:
                            key,tools = frames[0]["prompt_cache_key"], frames[0]["tools"]
                            self.assertRegex(key,r"^mcp-output-[a-f0-9]{32}$")
                            self.assertEqual(driver.parse(frames[-1]["input"][-1]["output"]),9)
                        for frame in frames:
                            self.assertEqual(frame.get("prompt_cache_key"),key)
                            self.assertEqual(frame["tools"],tools)
                            items = [{k:v for k,v in p.items() if k!="id"}for p in frame["input"]]
                            self.assertTrue(items[:len(prior)]==prior,"History changed")
                            prior = items
                        self.assertEqual([p["value"] for p in preview],[edited["pages"][4] if turn==3 else doc["pages"][2]])
                        fills=[p["output"] for p in items if "output" in p and p.get("call_id","").startswith("call_mcp_append_")]
                        self.assertEqual([driver.parse(x)for x in fills],[doc["pages"][4]] if turn else [])
                        if turn in (1,2):
                            self.assertEqual(frame["tool_choice"]["type"],"allowed_tools")
                            self.assertNotIn("mcp_output_read",[t["name"]for t in frame["tool_choice"]["tools"]])
                        continue
                    self.assertEqual([p["value"] for p in preview],
                                     [[doc["pages"][2]], [doc["pages"][2],doc["pages"][4]],
                                      [edited["pages"][4]]][turn])
                    if turn==1:
                        self.assertNotIn("mcp_output_read",[t["name"] for t in frames[0]["tools"]])

    def test_denied_refresh_cannot_reach_the_model(self):
        from pathlib import Path
        with TemporaryDirectory() as home:
            path = Path(home).resolve()/"volume.json"
            path.write_text(json.dumps(fixture.sample("volume")[1]))
            args = {"file":str(path)}
            cmd = {"volume":[sys.executable, "-I", fixture.__file__, "volume", "{receipt}", str(path)]}
            opts = {key:["volume.extract"] for key in ("tools","onDemand","reuseDocuments")}
            opts["currentFile"] = dict(tool="volume.extract",argument="file",args=args,
                                       revision="1",refresh="openai-http")
            with self.assertRaisesRegex(AssertionError,"exit=[1-9].*receipt=False, output=False"):
                driver.run(cmd,[("volume","extract",args)],None,opts,follow=self.fail,deny_source=True,
                           prompt="Current file: show page 2",dialogue=(home,0,False),native=True)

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
