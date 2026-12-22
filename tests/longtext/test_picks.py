import json
import unittest

from tests import driver


class Picks(unittest.TestCase):
    def test_first_turn_cannot_change_the_document_or_return_executable_code(self):
        args = {"file": "fixed"}
        paths = [{"path": '/literal"); throw 0; //'}]
        for name, text in [("docs_extract", '{"file":"fixed"}'),
                           ("execute", 'return await tools.docs.extract({"file":"fixed"})')]:
            with self.subTest(name=name):
                payload = driver.with_selection(name, text, {"_mcpOutput": paths})
                if name == "execute":
                    self.assertTrue(payload.startswith("return await tools.docs.extract("))
                    payload = payload.partition("(")[2][:-1]
                self.assertEqual(json.loads(payload), dict(args, _mcpOutput=paths))
                for attempt in [{"file": "other"}, {"input": "return 0"}, {"_mcpOutput": "{code}"}]:
                    with self.assertRaises(ValueError):
                        driver.with_selection(name, text, attempt)

    @staticmethod
    def frame():
        from .records import read_records
        reader = read_records("first")["forward.ocr-zh.deferred"]["capture"]["reader"]
        return {"model": driver.MODEL, "tools": [reader], "input": []}

    @staticmethod
    def source(args):
        from .test_choice import Choice
        reply = Choice.response(call={"dummy": True})
        reply["output"][0].update(name="open_source", arguments=json.dumps(args))
        return reply

    def test_only_first_can_select_paths_and_no_correct_paths_are_supplied(self):
        from .picks_run import Session

        for plan in ("eager", "deferred", "first"):
            sent = []
            picks = {"_mcpOutput": [{"path": "/pages/7/text"}]} if plan == "first" else {}
            run = Session("pdf-late", plan, lambda x: sent.append(x) or self.source(picks))
            self.assertEqual(run(self.frame()), picks or None)
            self.assertEqual(sent[0]["tool_choice"], {"type": "function", "name": "open_source"})
            definition = sent[0]["tools"][-1]
            self.assertEqual("_mcpOutput" in definition["parameters"]["properties"], plan == "first")
            self.assertNotIn("/pages/46", json.dumps(sent[0]))
            self.assertEqual(run.steps[0]["args"], picks)
        for plan, bad in [("first", {"file_path": "other"}), ("deferred", picks),
                          ("first", {"_mcpOutput": ["a"]})]:
            with self.assertRaises(ValueError):
                Session("pdf-late", plan, lambda x: self.source(bad))(self.frame())

    def test_missing_evidence_allows_one_batch_then_forces_an_answer(self):
        from .test_choice import Choice
        from .picks_run import Session

        sent = []
        args = {"_mcpOutput": [{"path": "/height"}]}
        read = {"ref": "here", "path": [{"path": "/lines/1/text"}, {"path": "/width"}]}
        for ref in ("here", "elsewhere"):
            sequence = iter([self.source(args), Choice.response(call=dict(read, ref=ref)),
                             Choice.response(answer='{"width":500}')])
            run = Session("ocr-zh", "first", lambda x: sent.append(x) or next(sequence))
            frame = self.frame()
            run(frame)
            view = {"$mcpOutput": "mcp_output_read", "ref": "here", "fields": {"lines": 2},
                    "preview": [{"path": "/height", "value": 7}]}
            frame["input"] = [{"type": "function_call", "name": "vision_ocr_image", "call_id": driver.CALL_ID,
                               "arguments": json.dumps(args)},
                              {"type": "function_call_output", "call_id": driver.CALL_ID, "output": json.dumps(view)}]
            if ref != "here":
                with self.assertRaisesRegex(ValueError, "outside"):
                    run(frame)
                continue
            self.assertEqual(run(frame), read)
            self.assertEqual(sent[-1]["tool_choice"]["tools"][0]["name"], "mcp_output_read")
            frame["input"].extend([
                {"type": "function_call", "name": "mcp_output_read", "call_id": "two", "arguments": json.dumps(read)},
                {"type": "function_call_output", "call_id": "two", "output": '["end",500]'}])
            self.assertEqual(run(frame), '{"width":500}')
            self.assertEqual(sent[-1]["tool_choice"], "none")
            self.assertEqual(run.steps[1]["result"], '["end",500]')
            self.assertGreaterEqual(run.finished, run.read_at)
            with self.assertRaisesRegex(ValueError, "Repeated"):
                run(frame)

    def test_arms_share_sources_and_limits_without_any_preset_preview(self):
        from .first import schedule
        from .picks_run import invocation
        from .feedback import TASKS

        self.assertEqual(len(set(schedule())), 24)
        for name, task in TASKS.items():
            eager, later, first = [invocation(name, p) for p in ("eager", "deferred", "first")]
            self.assertEqual(first[0], later[0])
            self.assertEqual(first[0], eager[0])
            self.assertNotIn("_mcpOutput", first[0])
            self.assertNotIn("onDemand", eager[1])
            self.assertTrue(later[1]["stableReader"] and later[1]["batchRead"])
            self.assertEqual(first[1], dict(later[1], firstRead=[task["tool"]]))
            self.assertNotIn("previewReads", first[1])

    def test_simulated_first_call_selects_a_missing_field_without_charge(self):
        from .picks_run import Session, simulate

        run = Session("ocr-en", "first", simulate)
        self.assertEqual(run(self.frame()), {"_mcpOutput": [{"path": "/missing"}]})
        self.assertEqual(run.steps[0]["model"], "local")

    def test_read_tail_counts_cached_input_and_final_answer_separately(self):
        from .picks import tail_cost

        initial = {"input": 1000, "cached": 100, "output": 100, "ms": 500}
        read = dict(initial, read={"path": "/page"})
        last = {"input": 5000, "cached": 4000, "output": 20, "ms": 720}
        measured = tail_cost([{"steps": [initial, read, last], "afterReadMs": 760},
                              {"steps": [initial, last], "afterReadMs": 0}])
        self.assertEqual(measured["calls"], 1)
        self.assertEqual(measured["tokens"], 5020)
        self.assertAlmostEqual(measured["usd"], 0.0076)
        self.assertEqual(measured["wall"], 760)
        self.assertEqual(tail_cost([])["usd"], 0)

    def test_distinguish_invalid_path_inline_from_omission_and_incomplete_preview(self):
        from .picks import route
        from .demand import wire

        original = {"pages": [{"text": "one"}, {"text": "two"}], "total": 2}
        first = {"$mcpOutput": "mcp_output_read", "fields": {"pages": 2, "total": "number"}, "ref": "here"}
        selected = {"_mcpOutput": [{"path": "/total"}]}
        self.assertEqual(route(wire(first), {}, original), "directory")
        self.assertEqual(route(wire(original), selected, original), "inline")
        preview = dict(first, preview=[{"path": "/total", "value": 2}])
        self.assertEqual(route(wire(preview), selected, original), "preview")
        for path in ("/pages/-1", "/pages/01", "/other", "/pages/3/text"):
            bad = {"_mcpOutput": [{"path": path}]}
            self.assertEqual(route(wire(original), bad, original), "invalid")
        preview["preview"][0]["value"] = 3
        with self.assertRaises(ValueError):
            route(wire(preview), selected, original)
        with self.assertRaises(ValueError):
            route(wire(first), selected, original)

    def test_audit_rejects_wrong_reference_wrong_reply_or_simulated_usage(self):
        from .picks import audit
        from .demand import wire
        from copy import deepcopy

        original = {"pages": ["one", "two"], "total": 2}
        args = {"_mcpOutput": [{"path": "/total"}]}
        view = {"$mcpOutput": "mcp_output_read", "fields": {"pages": 2, "total": "number"}, "ref": "here",
                "preview": [{"path": "/total", "value": 2}]}
        step = dict(tier="default", model="gpt-5.5-2026-04-23", status="completed",
                    input=500, cached=100, output=20, ms=600)
        follow = dict(step, read={"ref": "here", "path": [{"path": "/pages", "start": 1, "count": 1}]},
                      result='[["two"]]')
        from .feedback import digest
        row = dict(steps=[dict(step, args=args), follow, step], initial=wire(view), live=True,
                   sourceHash=digest(original), answer="{}", ms=2200, afterReadMs=700)
        self.assertEqual(audit("first", row, original, wire(original)), "preview")
        for updates in ({"live": False}, {"ms": 100}, {"afterReadMs": 0}, {"sourceHash": "changed"}):
            with self.assertRaises(ValueError):
                audit("first", dict(row, **updates), original, wire(original))
        for key, value in (("result", '[["one"]]'), ("read", {"ref": "other", "path": ""}), ("cached", 501)):
            bad = deepcopy(row)
            bad["steps"][1][key] = value
            with self.assertRaises(ValueError):
                audit("first", bad, original, wire(original))
        with self.assertRaises(ValueError):
            audit("deferred", row, original, wire(original))

    def test_reject_partial_or_unordered_sessions_before_aggregation(self):
        from .picks import verify

        for records in ({}, {"ocr-en.first": {}}, {"ocr-en.deferred": {}, "ocr-en.eager": {}}):
            with self.assertRaisesRegex(ValueError, "coverage"):
                verify(records)

    def test_report_counts_missed_answers_and_reports_a_token_weighted_hit_rate(self):
        from .picks import summary

        def row(data, cached, text):
            return {"steps": [{"input": data, "output": 5, "ms": 100,
                               "status": "completed", "cached": cached}], "ms": 130,
                    "answer": text, "afterReadMs": 0}
        batch = {"ocr-en.first": row(2000, 1000, '{"month":"January","notes":713,"width":1786}'),
                 "word-en.first": row(8000, 0, '{}')}
        self.assertIn("| 1/2 | 2 | 0 | 10,000 | 1,000 | 10.00% | 10 | 10,010 |", summary(batch))

    def test_table_distinguishes_preview_and_recovery_turns(self):
        from .picks import detail

        row = {"steps": [
            {"args": {"_mcpOutput": [{"path": "/pages", "start": 0, "count": 2}]}, "input": 200,
             "output": 10, "cached": 0, "ms": 190},
            {"read": {"ref": "here", "path": "/total"}, "input": 300, "output": 15, "cached": 0, "ms": 320},
            {"input": 450, "output": 20, "cached": 0, "ms": 500, "status": "completed"}],
            "ms": 1200, "afterReadMs": 540, "answer": "{}"}
        line = detail("ocr-en.first", row, "preview")
        for part in ("preview", "/pages[0:2]", "/total", "no", "995", "470", "0.540"):
            self.assertIn(part, line)
        self.assertNotIn("here", line)

    def test_compare_normalized_ocr_content_without_requiring_the_same_private_path_checksum(self):
        from .picks import same_inline
        from .demand import wire

        raw = {"$mcpOutput": "full_text/v1", "from": "lines", "join": "\n", "sha256": "a"*43,
               "data": {"path": "/tmp/bench/fixtures/en.png", "resolved_path": "/tmp/bench/fixtures/en.png",
                        "full_text": None, "lines": [{"text": "ok"}]}}
        changed = dict(raw, sha256="b"*43)
        self.assertTrue(same_inline(wire(changed), wire(raw)))
        self.assertFalse(same_inline(wire(dict(changed, join=" ")), wire(raw)))
        self.assertFalse(same_inline(wire(dict(changed, sha256="bad")), wire(raw)))
        self.assertFalse(same_inline(wire(dict(changed, data={})), wire(dict(raw, data={}))))

    def test_controlled_wrong_page_reads_page_47_and_does_not_answer_from_page_one(self):
        from .miss import Probe

        view = {"$mcpOutput": "mcp_output_read", "ref": "this-pdf", "preview": [
            {"path": "/total_pages", "value": 48},
            {"path": "/pages/0/text", "value": "Dispatch 1234"}]}
        run = Probe("pdf-late", "wrong")
        output = json.dumps(view)
        self.assertEqual(run.exchange([output]), {"ref": "this-pdf", "path": "/pages/46/text"})
        self.assertEqual(json.loads(run.exchange([output, '"Dispatch 2345"'])), {"dispatch": 2345, "total": 48})

    def test_failed_batch_must_really_contain_an_invalid_pointer(self):
        from .picks import read_failed
        from .demand import wire

        failure = wire({"error": {"type": "unknown", "message": "JSON Pointer not found"}, "content": []})
        doc = {"lines": [{"text": "last"}]}
        q = {"ref": "here", "path": [{"path": "/lines/-1/text"}]}
        self.assertTrue(read_failed({"read": q, "result": failure}, doc))
        q["path"][0]["path"] = "/lines/0/text"
        with self.assertRaises(ValueError):
            read_failed({"read": q, "result": failure}, doc)
        self.assertFalse(read_failed({"read": q, "result": '["last"]'}, doc))

    def test_wrong_page_control_cannot_substitute_the_first_page_for_the_followup(self):
        from .miss import validate
        from .demand import wire
        from .records import read_records

        doc = read_records("feedback")["pdf-late.eager"]["source"]
        pages = doc["pages"]
        preview = [{"path": "/total_pages", "value": 48}, {"path": "/pages/0/text", "value": pages[0]["text"]}]
        view = wire({"$mcpOutput": "mcp_output_read", "ref": "here", "preview": preview})
        validate("wrong", [view, wire(pages[46]["text"])], doc)
        with self.assertRaises(ValueError):
            validate("wrong", [view, wire(pages[0]["text"])], doc)

    def test_common_success_excludes_a_task_if_any_arm_is_incorrect(self):
        from .picks import common
        from .first import PLANS

        batch = {}
        for p in PLANS:
            batch["ocr-en."+p] = {"steps": [{"status":"completed"}],
                                  "answer": '{"month":"January","notes":713,"width":1786}'}
            batch["pdf-late."+p] = {"steps": [{"status":"completed"}], "answer": "{}"}
        batch["ocr-en.first"]["steps"][0]["status"] = "incomplete"
        self.assertEqual(common(batch), [])
        batch["ocr-en.first"]["steps"][0]["status"] = "completed"
        self.assertEqual(common(batch), ["ocr-en"])

    def test_evidence_preserves_preview_types_and_rejects_inconsistent_read_shapes(self):
        from .picks import route, read_failed
        from .demand import wire

        doc = {"total": 1}
        view = {"$mcpOutput": "mcp_output_read", "ref": "r", "fields": {"total": "number"},
                "preview": [{"path": "/total", "value": True}]}
        with self.assertRaises(ValueError):
            route(wire(view), {"_mcpOutput": [{"path": "/total"}]}, doc)
        for q in ({"path": [], "ref": "r"}, {"ref": "r", "path": [{"path": "/total"}], "count": 1},
                  {"ref": "r", "path": "/total", "extra": True}):
            with self.assertRaises(ValueError):
                read_failed({"read": q, "result": "[1]"}, doc)
