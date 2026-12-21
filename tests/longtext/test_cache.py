import unittest

from .cache_cost import prefix, charge


class CacheAccounting(unittest.TestCase):
    def test_only_contiguous_complete_items_are_reused(self):
        first = [(0, 1200), (1, 800), (2, 400)]
        self.assertEqual(prefix([], first), 0)
        self.assertEqual(prefix(first, first + [(3, 128)]), 2400)
        self.assertEqual(prefix(first, [(0, 1200), (3, 800), (2, 400)]), 1200)
        self.assertEqual(prefix(first, [(1, 800), (0, 1200), (2, 400)]), 0)

    def test_cached_input_is_counted_once_and_output_at_its_own_rate(self):
        self.assertAlmostEqual(charge(3000, 100, 2000), 0.009)
        self.assertAlmostEqual(charge(3000, 100, 0), 0.018)
        with self.assertRaises(ValueError):
            charge(3000, 100, 3001)

    def test_serialized_history_and_reader_are_recounted_for_each_request(self):
        from .cache_cost import measure

        trial = {"calls": [{"name": "x", "arguments": "{}"}, {"output": "done"}],
                 "lengths": [1000, 200, 300], "reader": {"name": "read"},
                 "layouts": [[[0, 1], [2]], [[0, "reader", 1], [2]]]}
        # One token per serialized new item. First frame is cold. Only slot 0 survives.
        self.assertEqual(measure(trial, lambda _: 1), (3003, 2, 1000, 2))
        trial["layouts"][0][0].insert(1, "reader")
        self.assertEqual(measure(trial, lambda _: 1), (3004, 2, 1501, 2))

    def test_metered_replay_removes_local_identifiers_and_disables_tools(self):
        from .usage import request

        body = {"model": "gpt-5.5", "tools": [{"type": "function", "name": "read"}],
                "input": [{"type": "message", "role": "developer",
                           "content": "working in /private/var/folders/xx/yy/T/tmpabc"},
                          {"type": "function_call", "name": "read", "arguments": "{}",
                           "id": "fc_fake", "call_id": "read_1"}]}
        data = request(body, "group1")
        self.assertNotIn("folders", str(data))
        self.assertNotIn("fc_fake", str(data))
        self.assertEqual(data["tool_choice"], "none")
        self.assertFalse(data["store"])
        self.assertLessEqual(data["max_output_tokens"], 32)
        body["input"][0]["content"] = "/Users/example"
        with self.assertRaises(ValueError):
            request(body, "group1")

    def test_failed_attempts_consume_the_limits_before_any_retry(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from . import usage

        row = ["ocr-en.code", "eager", 0, {"model": usage.MODEL, "max_output_tokens": 32,
                                          "store": False, "tool_choice": "none"}]
        with tempfile.TemporaryDirectory() as tmp, patch.object(usage, "send", side_effect=OSError) as send:
            log = Path(tmp) / "log"
            with self.assertRaises(OSError):
                usage.run([row], log, "fixture")
            with patch.object(usage, "LIMIT", 1), self.assertRaises(ValueError):
                usage.run([row], log, "fixture")
            with patch.object(usage, "BUDGET", 0.015), self.assertRaises(ValueError):
                usage.run([row], log, "fixture")
            self.assertEqual(send.call_count, 1)

    def test_evidence_rejects_wrong_read_missing_result_or_unstable_tools(self):
        from copy import deepcopy
        from .cache_cost import verify
        from .records import read_records

        rows = read_records("cache")
        verify(deepcopy(rows))
        sample = "ocr-en.code.stable-batch.json"
        for section in ("reader", "calls", "layouts"):
            bad = deepcopy(rows)
            if section == "reader":
                bad[sample]["reader"] = None
            elif section == "layouts":
                bad[sample]["layouts"][0][0].remove("reader")
            else:
                bad[sample]["calls"][3]["output"] = "[]"
            with self.assertRaises(ValueError):
                verify(bad)

    def test_metered_report_checks_steps_cache_and_call_estimates(self):
        from copy import deepcopy
        from .records import read_records
        from .usage_table import totals

        data = read_records("usage")
        self.assertEqual(totals(data)["serial"], (8, 56010, 35072, 40, 206))
        for field, invalid in [("cached", 100000), ("output", -1), ("script", None), ("status", "failed")]:
            bad = deepcopy(data)
            bad["ocr-en.code.serial.1"][field] = invalid
            with self.assertRaises(ValueError):
                totals(bad)
        del data["ocr-en.code.serial.1"]
        with self.assertRaises(ValueError):
            totals(data)

    def test_preflight_rejects_unexpected_tools_or_changed_order(self):
        from .usage import CASES, PLANS, steps, validate, request

        rows = [[c, p, i, request({"model": "gpt-5.5", "input": [], "tools": []}, c + p)]
                for c in CASES for p in PLANS for i in range(steps(p))]
        with self.assertRaisesRegex(ValueError, "sequence"):
            validate(rows[::-1])
        rows[-1][3]["tools"].append({"type": "web_search"})
        with self.assertRaisesRegex(ValueError, "Unexpected tool"):
            validate(rows)

    def test_credentials_are_opt_in_and_invalid_values_are_never_echoed(self):
        import os
        from unittest.mock import patch
        from .usage import credential

        with patch.dict(os.environ, OPENAI_API_KEY="sk-example"), patch("subprocess.check_output") as read:
            self.assertEqual(credential(False), "sk-example")
            read.assert_not_called()
            read.return_value = "sk-local-only\n"
            self.assertEqual(credential(True), "sk-local-only")
            self.assertEqual(read.call_args.args[0][:2], ["/usr/bin/security", "find-generic-password"])
            for invalid in ("", "sk-example\nprivate", "sk-example\r", "sk-example☂"):
                os.environ["OPENAI_API_KEY"] = invalid
                with self.assertRaisesRegex(ValueError, "^Invalid OpenAI API key$"):
                    credential(False)
