import json
import unittest

from tests import driver


class Feedback(unittest.TestCase):
    def test_completed_event_carries_input_and_cache_usage_without_account_fields(self):
        usage = {"input_tokens": 10000, "input_tokens_details": {"cached_tokens": 7500},
                 "output_tokens": 12, "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": 10012}
        result = driver.response_events(driver.MODEL, 1, "book_extract", "{}", driver.CALL_ID, usage)
        events = [json.loads(s[6:]) for s in result.decode().splitlines() if s.startswith("data: ")]
        self.assertEqual(events[-1]["response"]["usage"], usage)

    def test_only_followup_can_request_a_read(self):
        from .feedback_run import Session
        from .test_choice import Choice

        requests = []

        def respond(body):
            requests.append(body)
            if len(requests) == 2:
                return Choice.response(call={"ref": "current", "path": "/result"})
            return Choice.response(answer="OK")

        session = Session("word-en", respond)
        frame = {"model": driver.MODEL, "input": [], "tools": []}
        self.assertIsNone(session(frame))
        self.assertEqual(session.usage["input_tokens"], 100)
        self.assertEqual(requests[0]["tool_choice"], "none")
        frame["input"] = [{"type": "function_call", "call_id": driver.CALL_ID},
                          {"type": "function_call_output", "call_id": driver.CALL_ID,
                           "output": '{"$mcpOutput":"mcp_output_read","ref":"current","fields":{"result":"string"}}'}]
        frame["tools"].append({"type": "function", "name": "mcp_output_read"})
        args = session(frame)
        self.assertEqual(requests[1]["tool_choice"]["tools"], frame["tools"])
        frame["input"].extend([
            {"type": "function_call", "call_id": "read_1", "name": "mcp_output_read",
             "arguments": json.dumps(args)},
            {"type": "function_call_output", "call_id": "read_1", "output": '"text"'}])
        self.assertEqual(session(frame), "OK")
        self.assertEqual(requests[2]["tool_choice"], "none")
        with self.assertRaises(ValueError):
            session(frame)
        self.assertEqual(len(requests), 3)

    def test_each_task_has_three_arms_and_the_same_per_tool_assumptions(self):
        from .feedback import TASKS, schedule
        from .feedback_run import config

        self.assertEqual(len(set(schedule())), 24)
        self.assertEqual(len(set(t["tool"] for t in TASKS.values())), 4)
        for name, task in TASKS.items():
            opts = config(name, "feedback")
            self.assertEqual(opts.pop("autoRead"), {task["tool"]: {"expectedFraction": .1, "maxStepMs": 4000}})
            self.assertEqual(opts, config(name, "directory"))
            self.assertNotIn("onDemand", config(name, "eager"))

    def test_ocr_realpath_and_macos_tmp_alias_are_normalized_even_inside_json(self):
        from .feedback_run import normalize

        text = '{"path":"/private/tmp/run/fixtures/en.png","resolved_path":"/tmp/run/fixtures/en.png"}'
        self.assertEqual(json.loads(normalize(text, "/private/tmp/run")),
                         dict.fromkeys(("path", "resolved_path"), "/tmp/bench/fixtures/en.png"))
        with self.assertRaises(ValueError):
            normalize('"/private/tmp/other/fixtures/en.png"', "/private/tmp/run")

    def test_signal_must_match_provider_and_excludes_followups(self):
        from .feedback import hit_fraction, use_directory

        row = {"signal": {"ms": 4000, "input": 2000, "cache": {"read": 8000, "write": 0}},
               "steps": [{"input": 10000, "cached": 8000, "ms": 3999},
                         {"input": 100000, "cached": 0, "ms": 9000}]}
        self.assertEqual(hit_fraction(row), .8)
        self.assertTrue(use_directory(25000, .8, 4000))
        self.assertFalse(use_directory(25000, 0, 4000))
        self.assertFalse(use_directory(60000, .8, 4001))
        row["signal"]["input"] = 10000
        with self.assertRaises(ValueError):
            hit_fraction(row)

    def test_audit_rejects_a_changed_source_view_or_missing_charge(self):
        from .feedback import audit, digest

        source = {"result": "document"}
        step = {"input": 200, "cached": 0, "output": 2, "tier": "default", "ms": 9,
                "model": "gpt-5.5-2026-04-23", "status": "completed"}
        row = {"steps": [step, step], "ms": 19, "live": True, "answer": "{}",
               "signal": {"ms": 10, "input": 200, "cache": {"read": 0, "write": 0}},
               "initial": json.dumps(source), "sourceHash": digest(source)}
        audit("word-en", row, source, False)
        for changed in [dict(row, initial="{}"), dict(row, steps=[step]),
                        dict(row, ms=15), dict(row, sourceHash="invalid"), dict(row, live=False)]:
            with self.assertRaises(ValueError):
                audit("word-en", changed, source, False)

    def test_grid_replay_uses_only_the_measured_arm_selected_for_each_signal(self):
        from .feedback import replay

        observations = [(0, 2000), (.9, 2300), (.9, 5000)]
        pair = (30000, {"usd": .2, "wall": 2000}, {"usd": .1, "wall": 3000})
        self.assertEqual(list(replay([pair], observations, 4000)), [pair[1], pair[2], pair[1]])
        self.assertEqual(list(replay([pair], observations, None)), [pair[1]]*3)

    def test_only_a_range_on_an_object_can_explain_the_recorded_root_error(self):
        from .feedback import invalid_root_range

        error = {"error": {"type": "unknown", "message": "Invalid array range"}, "content": []}
        step = {"read": {"ref": "x", "path": "", "start": 46, "count": 1}, "result": json.dumps(error)}
        self.assertTrue(invalid_root_range(step, "x"))
        self.assertFalse(invalid_root_range(step, "y"))
        step["read"]["path"] = "/pages"
        self.assertFalse(invalid_root_range(step, "x"))
