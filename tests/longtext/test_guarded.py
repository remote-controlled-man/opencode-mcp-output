import unittest

from . import test_picks


class Guarded(unittest.TestCase):
    def test_study_compares_three_policies_and_supplies_no_answer_paths(self):
        from .picks import GUARDED
        from .first import schedule
        from .picks_run import Session, invocation

        trials = list(schedule(GUARDED))
        self.assertEqual(len(set(trials)), 24)
        self.assertEqual(set(GUARDED), {"eager", "first", "guarded"})
        for name, _ in trials[::3]:
            args, options = invocation(name, "guarded")
            old_args, legacy = invocation(name, "first")
            self.assertEqual(old_args, args)
            fields = legacy.pop("firstRead")
            self.assertEqual(options, dict(legacy, guardedFirstRead=fields))
        requests = []
        choice = {"_mcpOutput": [{"path": "/lines/-1/text"}]}
        run = Session("ocr-zh", "guarded", lambda body: requests.append(body) or test_picks.Picks.source(choice))
        self.assertEqual(run(test_picks.Picks.frame()), choice)
        prop = requests[0]["tools"][-1]["parameters"]["properties"]["_mcpOutput"]
        self.assertIn("full result", prop["description"])
        self.assertNotIn("/lines", str(requests[0]))

    def test_guarded_audit_checks_full_fallback_metadata_and_resolved_values(self):
        from .picks import route
        from .demand import wire

        doc = {"height": 1500, "line_count": 2, "lines": [{"text": "one"}, {"text": "last"}], "id": 7}
        args = {"_mcpOutput": [{"path": "/lines/-1/text"}, {"path": "/lineCount"}]}
        info = {"$mcpOutput": "mcp_output_read", "ref": "one",
                "fields": {"lines": 2, "height": "number", "line_count": "number", "id": "number"}}
        preview = [dict(args["_mcpOutput"][0], resolvedPath="/lines/1/text", value="last"),
                   dict(args["_mcpOutput"][1], resolvedPath="/line_count", value=2)]
        view = dict(info, preview=preview, metadata={"height": 1500})
        self.assertEqual(route(wire(view), args, doc, guarded=True), "preview")
        self.assertEqual(route(wire(doc), {}, doc, guarded=True), "inline")
        with self.assertRaises(ValueError):
            route(wire(info), {}, doc, guarded=True)
        for update in ({"metadata": {"id": 7}}, {"preview": []}, {"metadata": {"height": 1501}}):
            with self.assertRaises(ValueError):
                route(wire(dict(view, **update)), args, doc, guarded=True)

    def test_study_order_and_shared_subset_use_guarded_arm(self):
        from .picks import GUARDED, verify, common
        from .records import read_records

        with self.assertRaisesRegex(ValueError, "coverage"):
            verify(read_records("picks"), GUARDED)
        rows = {"ocr-en." + p: {"steps": [{"status": "completed"}],
                               "answer": '{"month":"January","notes":713,"width":1786}'} for p in GUARDED}
        self.assertEqual(common(rows, GUARDED), ["ocr-en"])
        self.assertEqual(common(rows), [])

    def test_replay_batch_losslessly_with_resolved_paths_and_errors(self):
        from .picks import read_value

        doc = {"lines": [{"text": "last"}], "line_count": 1}
        q = {"path": [{"path": "/lines/-1/text"}, {"path": "/lineCount"}]}
        self.assertEqual(read_value(doc, q, True), ["last", 1])
        q["path"].append({"path": "/no"})
        self.assertEqual(read_value(doc, q, True), {"$mcpOutput": "partial", "items": [
            {"value": "last", "resolvedPath": "/lines/0/text"},
            {"value": 1, "resolvedPath": "/line_count"}, {"error": "JSON Pointer not found"}]})
        with self.assertRaises(ValueError):
            read_value(doc, q, False)
        self.assertEqual(read_value(doc, {"path": "/lineCount"}, True), 1)

    def test_metadata_distinguishes_false_and_zero_from_other_types(self):
        from .picks import route
        from .demand import wire

        doc = {"has_more": False, "width": 0, "lines": ["one"], "max_chars": None, "height": {"nested": 9}}
        view = {"$mcpOutput": "mcp_output_read", "ref": "here",
                "fields": {"has_more": "boolean", "width": "number", "lines": 1,
                           "max_chars": "null", "height": "object"},
                "metadata": {"has_more": False, "width": 0}, "preview": [{"path": "/lines/0", "value": "one"}]}
        args = {"_mcpOutput": [{"path": "/lines/0"}]}
        self.assertEqual(route(wire(view), args, doc, guarded=True), "preview")
        with self.assertRaises(ValueError):
            route(wire(dict(view, metadata={"has_more": 0, "width": 0})), args, doc, guarded=True)

    def test_an_interrupted_request_keeps_the_first_error_and_stops_callbacks(self):
        import io
        from types import SimpleNamespace
        from unittest.mock import Mock
        from tests.driver import CALL_ID, Provider

        fault = ConnectionResetError("interrupted")
        server = SimpleNamespace(native=False, requests=0, prompt="probe", steps=[], failure=None, source_id=CALL_ID, suffix="",
                                 follow=Mock(side_effect=[fault, ValueError("second call")]))
        data = b'{"input":[{"content":"probe"}],"tools":[]}'
        for _ in range(2):
            handler = SimpleNamespace(server=server, path="/v1/responses", reply=Mock(),
                                      headers={"Content-Length": str(len(data))}, rfile=io.BytesIO(data))
            Provider.do_POST(handler)
        self.assertIs(server.failure, fault)
        self.assertEqual(server.follow.call_count, 1)
