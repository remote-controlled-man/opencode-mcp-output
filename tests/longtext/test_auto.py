import unittest


class AutoPreview(unittest.TestCase):
    def test_same_initial_request_as_inline_with_no_target_hint(self):
        from .first import schedule
        from .picks import AUTO
        from .picks_run import invocation, source_tool
        from .feedback import TASKS

        self.assertEqual(len(set(schedule(AUTO))), 24)
        self.assertEqual(set(AUTO), {"auto", "guarded", "eager"})
        for name, task in TASKS.items():
            args, opts = invocation(name, "auto")
            baseline, inline = invocation(name, "eager")
            self.assertEqual(args, baseline)
            self.assertEqual(opts, dict(inline, onDemand=[task["tool"]], autoPreview=[task["tool"]],
                                        batchRead=True, readLimitBytes=524288))
            self.assertEqual(source_tool(name, "auto", []), source_tool(name, "eager", []))

    def test_transport_retry_stays_within_the_same_meter_and_retains_the_failed_reservation(self):
        import ssl
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from .picks_run import RetryingMeter, OUTPUT
        from .usage import MODEL

        request = {"model": MODEL, "max_output_tokens": OUTPUT}
        response = {"model": MODEL, "status": "completed", "usage": {"input_tokens": 24,
                    "input_tokens_details": {"cached_tokens": 0}, "output_tokens": 6}}
        with TemporaryDirectory() as tmp, patch("time.sleep"), patch(
            "tests.longtext.choice_run.respond", side_effect=[ssl.SSLEOFError(), response]) as send:
            meter = RetryingMeter(Path(tmp) / "test", "dummy", limit=2, budget=8)
            self.assertEqual(meter(request), response)
            self.assertEqual(meter.calls, 2)
            self.assertGreater(meter.spent, 0.0003)
            self.assertEqual(send.call_count, 2)
            with self.assertRaisesRegex(ValueError, "budget"):
                meter(request)
            self.assertEqual(send.call_count, 2)

    def test_compare_ocr_ignores_only_serialization_and_its_checksum(self):
        from .auto_checks import same_request
        from .demand import wire
        from tests.driver import CALL_ID

        def body(data, checksum, tools=()):
            view = {"$mcpOutput":"full_text/v1", "from":"lines", "data":data, "sha256":checksum}
            return {"tools":tools, "input":[{"call_id":CALL_ID, "type":"function_call_output", "output":wire(view)}]}
        data = {"path":"/tmp/bench/fixtures/en.png", "lines":[{"text":"ok"}]}
        base = body(data, "a"*43)
        self.assertTrue(same_request(base, body(dict(reversed(data.items())), "b"*43)))
        self.assertFalse(same_request(base, body(data, "b"*43, ["reader"])))
        self.assertFalse(same_request(base, body(dict(data, lines=[]), "a"*43)))
        self.assertFalse(same_request(base, body(data, "bad")))

    def test_automatic_audit_requires_local_page_and_real_metadata_without_model_hint(self):
        from .records import read_records
        from .picks import audit
        from .demand import wire
        from .feedback import digest

        doc = read_records("feedback")["pdf-open.eager"]["source"]
        step = dict(tier="default", model="gpt-5.5-test", status="completed",
                    input=200, cached=0, output=20, ms=100)
        view = {"$mcpOutput": "mcp_output_read", "ref":"r", "metadata":{"total_pages":18},
                "fields":{"pages":18, "total_pages":"number", "full_text":"string", "extracted_pages":18},
                "preview":[{"path":"/pages/0", "value":doc["pages"][0]}]}
        row = dict(steps=[dict(step, args={}), step], initial=wire(view), live=True,
                   sourceHash=digest(doc), answer="{}", ms=240, afterReadMs=0)
        self.assertEqual(audit("auto", row, doc, wire(doc), "pdf-open"), "preview")
        for bad in (dict(view, metadata={}), dict(view, preview=[{"path":"/pages/1","value":doc["pages"][1]}]), doc):
            with self.assertRaises(ValueError):
                audit("auto", dict(row, initial=wire(bad)), doc, wire(doc), "pdf-open")
        with self.assertRaises(ValueError):
            audit("auto", row, doc, wire(doc), "ocr-zh")
        row["steps"][0]["args"] = {"_mcpOutput":[{"path":"/pages/0"}]}
        with self.assertRaises(ValueError):
            audit("auto", row, doc, wire(doc), "pdf-open")

    def test_ordinary_overhead_separates_source_schema_cost_from_cached_pricing(self):
        from .picks import comparison
        import copy

        source = dict(input=1000, output=10, cached=0, ms=100)
        base = {"steps":[source, dict(source, input=2000, cached=1000)], "ms":250}
        new = copy.deepcopy(base)
        new["steps"][0]["cached"] = 500
        new["steps"][1]["input"] += 2
        new["ms"] = 260
        self.assertEqual(comparison("doc", base, new),
                         "| doc | +0 | +2 | +0 | +500 | +0 | +0.0000100 | -0.0022400 | +0.010 |")
