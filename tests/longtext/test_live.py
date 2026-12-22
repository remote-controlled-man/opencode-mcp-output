import unittest

from . import live
from .scale import fixture


class Live(unittest.TestCase):
    def test_bounded_balanced_pairs_cover_the_three_break_even_brackets(self):
        grid = list(live.schedule())
        self.assertEqual(len(set(grid)), 60)
        self.assertEqual(sum(1 if p == "eager" else 2 for _, _, p in grid), 90)
        self.assertEqual(sum(p == "range" for _, _, p in grid[::2]), 15)
        for i in range(0, len(grid), 2):
            self.assertEqual(grid[i][:2], grid[i+1][:2])
            self.assertEqual({grid[i][2], grid[i+1][2]}, {"range", "eager"})
        for size, share in [(10, 1), (11, 1), (11, 10), (12, 10), (20, 50), (22, 50),
                            (100, 10), (100, 90), (100, 100)]:
            self.assertIn((size * 1000, share, "range"), grid)

    def test_only_exact_range_can_be_executed_and_the_last_step_forbids_tools(self):
        from .live_run import Session
        from .test_choice import Choice
        from .demand import wire
        doc, query, _ = fixture(5000, 10)
        view = wire({"$mcpOutput": "mcp_output_read", "ref": "abcdefghijklmnop", "fields": {"pages": 100}})
        body = Choice.frame(view)
        body.update(model="gpt-5.5")
        body["input"].insert(-1, {"type": "function_call", "name": "docs_extract",
                                 "call_id": "call_mcp_output_probe", "arguments": "{}"})
        body["tools"][0] = {"name": "docs_extract", "type": "function"}
        args = dict(query, ref="abcdefghijklmnop")
        sent = []

        def respond(request):
            sent.append(request)
            if len(sent) == 1:
                return Choice.response(call=args)
            return Choice.response(answer='{"codes":[911]}')

        session = Session(5000, 10, "range", respond)
        self.assertEqual(session(body), args)
        self.assertEqual(sent[0]["tool_choice"], {"type": "function", "name": "mcp_output_read"})
        self.assertFalse(sent[0]["store"])
        self.assertNotRegex(wire(sent[0]), r"Tag [0-9]{3}")
        first = query["start"]
        body["input"].extend([
            {"type": "function_call", "name": "mcp_output_read", "call_id": "read", "arguments": wire(args)},
            {"type": "function_call_output", "call_id": "read", "output": wire(doc["pages"][first:first+10])}])
        self.assertEqual(session(body), '{"codes":[911]}')
        self.assertEqual(sent[1]["tool_choice"], "none")
        self.assertEqual(sent[0]["prompt_cache_key"], sent[1]["prompt_cache_key"])
        self.assertEqual(len(session.steps), 2)
        body["input"] = body["input"][:-2]
        bad = Session(5000, 10, "range", lambda _: Choice.response(call=dict(args, count=11)))
        self.assertEqual(bad(body), "{}")
        self.assertTrue(bad.rejected)
        body["input"][-1]["output"] = "unrelated"
        with self.assertRaises(ValueError):
            Session(5000, 10, "eager", self.fail)(body)

    def test_validate_usage_calls_only_live_complete_payloads_and_counts_wrong_answers(self):
        from copy import deepcopy
        from .demand import wire
        from .scale import pack
        doc, _, gold = fixture(5000, 10)
        calls = [{"type": "function_call", "call_id": "id", "name": "docs_extract", "arguments": "{}"},
                 {"type": "function_call_output", "call_id": "id", "output": wire(doc)}]
        capture = dict(reader=None, calls=calls, layouts=[[[0], [1]], [[0], [1]]], lengths=[10, 20], has_key=True)
        row = pack(capture, 5000, 10, "eager", 500, 0, wire(gold))
        step = dict(status="completed", model="gpt-5.5-2026-04-23", tier="default",
                    input=10000, cached=1000, output=25, ms=350)
        row.update(live=True, steps=[step])
        m = live.score(row)
        self.assertTrue(m["exact"])
        self.assertEqual(m["tags"], 10)
        self.assertEqual(m["tokens"], 10025)
        self.assertAlmostEqual(m["usd"], 0.04625)
        self.assertAlmostEqual(m["cold"], 0.05075)
        wrong = deepcopy(gold)
        wrong["codes"][1] = str(wrong["codes"][1])
        m = live.score(dict(row, answer=wire(wrong)))
        self.assertFalse(m["exact"])
        self.assertEqual(m["tags"], 9)
        self.assertAlmostEqual(m["usd"], 0.04625)
        for changes in [dict(live=False), dict(ms=200), dict(steps=[step, step]),
                        dict(steps=[dict(step, cached=11000)]), dict(steps=[dict(step, tier="priority")])]:
            with self.assertRaises(ValueError):
                live.score(dict(row, **changes))

    def test_compare_reuses_an_entire_observation_even_when_the_policy_loses(self):
        paired = {(30000, 90, "eager"): dict(tokens=38000, exact=True, usd=0.20),
                  (30000, 90, "range"): dict(tokens=44000, exact=False, usd=0.19)}
        decisions = {(30000, 90, "auto"): "range", (30000, 90, "hint"): "eager"}
        for policy in ("auto", "hint"):
            selected = live.select(paired, decisions, policy)
            self.assertEqual(len(selected), 1)
            self.assertEqual(selected[0], paired[30000, 90, decisions[30000, 90, policy]])
        with self.assertRaises(KeyError):
            live.select(paired, {}, "auto")

    def test_incomplete_experiments_cannot_publish_a_grid(self):
        with self.assertRaisesRegex(ValueError, "coverage"):
            live.evaluate({})
