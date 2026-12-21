import json
import unittest

from . import choice


class Choice(unittest.TestCase):
    def test_exact_json_scoring_rejects_guesses_missing_fields_and_coercion(self):
        gold = {"pages": 3, "truncated": True}
        self.assertTrue(choice.correct(' {"truncated":true, "pages":3} ', gold))
        for answer in ['{"pages":3}', '{"pages":"3","truncated":true}',
                       '{"pages":3,"truncated":1}', '{"pages":3,"pages":3,"truncated":true}',
                       'Here is the JSON', '{"pages":3,"truncated":true,"why":"ok"}']:
            self.assertFalse(choice.correct(answer, gold))

    def test_fixed_tasks_rotate_every_plan_and_include_both_routes(self):
        trials = list(choice.schedule())
        self.assertEqual(len(set(trials)), 18)
        self.assertEqual({t[0] for t in trials}, set(choice.TASKS))
        for slot in range(3):
            plans = [p for task, p in trials[slot::3]]
            self.assertEqual(sorted(plans), sorted(["eager", "single", "adaptive"] * 2))
        self.assertEqual({task["mode"] for task in choice.TASKS.values()}, {"direct", "code"})

    def test_only_the_current_result_and_reader_reach_the_model(self):
        from .choice_run import Session

        sent = []
        def respond(body):
            sent.append(json.dumps(body))
            if len(sent) == 1:
                return self.response(call={"ref": "test-ref", "path": [{"path": "/lines/2"}]})
            return self.response(answer='{"text":"end"}')

        run = Session("ocr-zh", respond)
        self.assertIsNone(run(self.frame()))
        frame = self.frame('{"$mcpOutput":"mcp_output_read","ref":"test-ref","fields":{"lines":3}}')
        args = run(frame)
        self.assertEqual(args, {"ref": "test-ref", "path": [{"path": "/lines/2"}]})
        frame["input"].extend([
            {"type": "function_call", "call_id": "read_1", "name": "mcp_output_read",
             "arguments": json.dumps(args)},
            {"type": "function_call_output", "call_id": "read_1", "output": '["end"]'}])
        self.assertIsNone(run(frame))
        self.assertEqual(run.answer, '{"text":"end"}')
        self.assertEqual(len(run.steps), 2)
        self.assertNotIn("private-marker", "".join(sent))
        self.assertNotIn("1500", json.dumps(json.loads(sent[0])["input"]))
        self.assertIn("function_call_output", sent[1])
        self.assertIn("end", sent[1])

    @staticmethod
    def frame(text=None):
        items = [{"role": "developer", "content": "private-marker"}]
        if text:
            items.append({"type": "function_call_output", "call_id": "call_mcp_output_probe", "output": text})
        return {"input": items, "tools": [{"name": "private-marker"},
                {"type": "function", "name": "mcp_output_read"}]}

    @staticmethod
    def response(call=None, answer=None):
        result = {"type": "message", "content": [{"type": "output_text", "text": answer}]}
        if call:
            result = {"type": "function_call", "name": "mcp_output_read", "call_id": "example",
                      "arguments": json.dumps(call)}
        return {"output": [result], "status": "completed", "model": "gpt-5.5-2026-04-23",
                "service_tier": "default", "usage": {"input_tokens": 100, "output_tokens": 20,
                "input_tokens_details": {"cached_tokens": 0}}}

    def test_reader_scope_and_final_turn(self):
        from .choice_run import Session

        frame = self.frame('{"$mcpOutput":"mcp_output_read","ref":"local","fields":{"lines":3}}')
        run = Session("ocr-en", lambda _: self.response(call={"ref": "other", "path": ""}))
        with self.assertRaisesRegex(ValueError, "outside"):
            run(frame)
        run = Session("ocr-en", lambda _: self.response(call={"ref": "local", "path": ""}))
        from unittest.mock import patch
        with patch("tests.longtext.choice_run.TURNS", 1), self.assertRaisesRegex(ValueError, "action"):
            run(frame)

    def test_adaptive_configuration_is_fixed_per_source_and_not_tuned_to_the_question(self):
        from .choice_run import options

        for first, second in [("ocr-en", "ocr-zh"), ("pdf-three", "pdf-limited")]:
            one = options(first, "adaptive")
            self.assertEqual(one, options(second, "adaptive"))
            self.assertTrue(one["batchRead"] and one["stableReader"])
            self.assertEqual(len(one["previewReads"][choice.TASKS[first]["tool"]]), 2)
        self.assertNotIn("onDemand", options("word-en", "eager"))
        self.assertNotIn("batchRead", options("word-en", "single"))

    def test_spend_guard_counts_interrupted_calls_and_both_limits(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from .choice_run import Meter

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger"
            with patch("tests.longtext.choice_run.respond", side_effect=TimeoutError) as post:
                with self.assertRaises(TimeoutError):
                    Meter(path, "fixture")({"model": "gpt-5.5", "max_output_tokens": 512})
                for option in [{"limit": 1}, {"budget": 0.04}]:
                    with self.assertRaisesRegex(ValueError, "budget"):
                        Meter(path, "fixture", **option)({"model": "gpt-5.5", "max_output_tokens": 512})
                self.assertEqual(post.call_count, 1)

    def test_every_follow_up_counts_even_when_the_final_answer_is_wrong(self):
        rows = [{"ms": 2200, "steps": [
            {"input": 1500, "output": 50, "cached": 0, "ms": 1000, "read": {"path": "/width"}},
            {"input": 1800, "output": 20, "cached": 1000, "ms": 800}], "answer": "{}"}]
        stats = choice.metrics(rows)
        self.assertEqual(stats["tokens"], 3370)
        self.assertEqual(stats["calls"], 2)
        self.assertEqual(stats["reads"], 1)
        self.assertAlmostEqual(stats["usd"], 0.0141)
        self.assertEqual(stats["wall"], 2200)
        self.assertEqual(stats["api"], 1800)

    def test_audit_links_each_read_to_the_original_and_rejects_simulation(self):
        from copy import deepcopy

        row = {"initial": '{"$mcpOutput":"mcp_output_read","ref":"current","fields":{"result":"string"}}',
               "ms": 30, "answer": "{}", "live": True, "source": {"result": "abc"}}
        s = {"model": "gpt-5.5-2026-04-23", "status": "completed", "tier": "default",
             "input": 101, "cached": 0, "output": 10, "ms": 10}
        row["steps"] = [dict(s, read={"ref": "current", "path": "/result"}, result='"abc"'), s]
        choice.audit(row, "word-en", "single")
        for key, value in [("live", False), ("ms", 5), ("steps", [])]:
            with self.assertRaises(ValueError):
                choice.audit(dict(row, **{key: value}), "word-en", "single")
        for key, value in [("result", '"wrong"'), ("read", {"ref": "other", "path": "/result"}),
                           ("cached", 110)]:
            bad = deepcopy(row)
            bad["steps"][0][key] = value
            with self.assertRaises(ValueError):
                choice.audit(bad, "word-en", "single")

    def test_group_cost_includes_failed_tasks_and_median_uses_session_time(self):
        from .choice import metrics

        data = [{"answer": result, "ms": ms, "steps": [
            {"input": 500, "cached": 0, "output": 5, "ms": 40}]} for result, ms in
            [("{}", 50), ("wrong", 70), ("null", 500)]]
        self.assertEqual(metrics(data)["median"], 70)
        self.assertAlmostEqual(metrics(data)["usd"], 0.00795)
        self.assertEqual(choice.strategy(data[0]), "initial")
        data[1]["steps"].insert(0, {"read": {"path": [{"path": "/a"}, {"path": "/b"}]}})
        self.assertEqual(choice.strategy(data[1]), "batch(2)")
        data[2]["steps"].insert(0, {"read": {"path": ""}})
        self.assertEqual(choice.strategy(data[2]), "full")

    def test_unavailable_source_never_reaches_the_paid_endpoint(self):
        from unittest.mock import Mock
        from .choice_run import Session

        send = Mock()
        for text in ("Error: Unknown tool", '{"error":"unavailable"}', '""'):
            with self.assertRaisesRegex(ValueError, "source result"):
                Session("word-en", send)(self.frame(text))
        send.assert_not_called()

    def test_audit_checks_directory_lengths_and_both_preview_values(self):
        row = {"live": True, "source": {"width": 40, "lines": ["a", "b"]},
               "ms": 300, "answer": "{}", "steps": [
                   {"ms": 200, "model": "gpt-5.5-2026-04-23", "tier": "default", "input": 80,
                    "output": 10, "status": "completed", "cached": 0}]}
        view = {"$mcpOutput": "mcp_output_read", "ref": "local",
                "fields": {"width": "number", "lines": 2},
                "preview": [{"path": "/width", "value": 40},
                            {"path": "/lines", "start": 0, "count": 3, "value": ["a", "b"]}]}
        choice.audit(dict(row, initial=json.dumps(view)), "ocr-en", "adaptive")
        for invalid in [dict(view, preview=[]), dict(view, fields={"width": "number", "lines": 9})]:
            with self.assertRaises(ValueError):
                choice.audit(dict(row, initial=json.dumps(invalid)), "ocr-en", "adaptive")

    def test_rejected_batch_is_counted_and_checked_against_the_actual_bad_paths(self):
        query = {"ref": "test", "path": ["/height", {"path": "/line_count"}]}
        message = ('Invalid arguments for tool "mcp_output_read":\n- path[0]: Expected object'
                   '\n\nArguments provided:\n' + json.dumps(query)
                   + '\n\nUpdate the arguments and call the tool again.')
        step = {"read": query, "result": json.dumps(
            {"error": {"type": "tool.execution", "message": message}, "content": []})}
        self.assertTrue(choice.rejected(step))
        self.assertEqual(choice.strategy({"steps": [step, {}]}), "batch(2) rejected")
        query["path"][0] = {"path": "/height"}
        with self.assertRaises(ValueError):
            choice.rejected(step)
