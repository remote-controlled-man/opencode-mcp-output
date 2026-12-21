import unittest

from . import scale
from .demand import wire


class Scale(unittest.TestCase):
    def test_matched_page_ranges_with_a_unique_target_on_each_page(self):
        for size, share in [(1000, 1), (100000, 90)]:
            doc, selection, answer = scale.fixture(size, share)
            self.assertLess(abs(scale.tokens(wire(doc)) - size), 10)
            pages = doc["pages"]
            self.assertEqual(len(pages), 100)
            self.assertEqual(selection["count"], share)
            self.assertEqual(selection["path"], "/pages")
            codes = []
            for i, page in enumerate(pages):
                self.assertTrue(page.startswith(f"P{i} "))
                codes.append(int(page.split("Tag ")[1][:3]))
            self.assertEqual(len(set(codes)), 100)
            first = selection["start"]
            self.assertEqual(answer["codes"], codes[first:first+share])
            self.assertEqual(len(answer["codes"]), share)

    def test_reader_must_deliver_the_entire_requested_range(self):
        selection = {"path": "/pages", "start": 1, "count": 1}
        doc = {"pages": ["unused", "selected"]}
        view = '{"$mcpOutput":"mcp_output_read","ref":"demo","fields":{"pages":2}}'
        self.assertEqual(scale.verify(doc, selection, [view, '["selected"]']), "range")
        self.assertEqual(scale.verify(doc, selection, [wire(doc)]), "eager")
        for replies in ([view], [view, '["unused"]'], [view, '[]'], ['{"pages":[]}']):
            with self.assertRaises(ValueError):
                scale.verify(doc, selection, replies)

    def test_capture_scores_the_visible_pages_and_detects_changed_payloads(self):
        from .scale import assess, pack
        doc, _, gold = scale.fixture(1000, 1)
        snapshot = {"reader": None, "calls": [
            {"type": "function_call", "call_id": "id", "name": "docs_extract", "arguments": "{}"},
            {"type": "function_call_output", "call_id": "id", "output": wire(doc)}],
            "layouts": [[[0], [1]], [[0], [1]]], "lengths": [10, 20], "has_key": True}
        row = pack(snapshot, 1000, 1, "eager", 410, 0, wire(gold))
        result = assess(row)
        self.assertEqual(result["route"], "eager")
        self.assertTrue(result["exact"])
        self.assertGreater(result["tokens"], 1060)
        self.assertGreater(result["usd"], 0.005)
        row["answer"] = '{"codes":[]}'
        self.assertFalse(assess(row)["exact"])
        row["capture"]["calls"][1]["digest"] = "bad"
        with self.assertRaises(ValueError):
            assess(row)

    def test_cost_and_token_winners_can_differ_and_require_equal_accuracy(self):
        eager = dict(exact=True, tokens=1000, usd=0.006)
        read = dict(exact=True, tokens=970, usd=0.0065)
        self.assertTrue(scale.wins(eager, read, "tokens"))
        self.assertFalse(scale.wins(eager, read, "usd"))
        self.assertFalse(scale.wins(eager, dict(read, exact=False), "tokens"))

    def test_local_endpoint_returns_the_actual_answer_as_a_completed_message(self):
        from tests import driver
        import json
        answer = '{"codes":[908,228]}'
        stream = driver.response_events(driver.MODEL, 1, None, answer, driver.CALL_ID).decode()
        events = [json.loads(s[6:]) for s in stream.splitlines() if s.startswith("data: ")]
        self.assertEqual(events[-1]["response"]["output"][0]["content"][0]["text"], answer)
        self.assertEqual([e["delta"] for e in events if e["type"] == "response.output_text.delta"], [answer])
