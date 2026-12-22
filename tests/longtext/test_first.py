import unittest

from . import choice
from .records import read_records


class FirstCall(unittest.TestCase):
    def test_only_selected_values_reach_the_fixture_scorer(self):
        from .first import TASKS, targets, answer

        prior = read_records("feedback")
        for name, task in TASKS.items():
            with self.subTest(name=name):
                source = prior[name + ".eager"]["source"]
                picked = [choice.selection(source, item) for item in targets(name)]
                self.assertEqual(answer(name, picked), task["gold"])
        self.assertEqual(answer("pdf-late", [50, "Dispatch 1005"]), {"total": 50, "dispatch": 1005})
        self.assertEqual(answer("word-en", ["harbour desk received 11 books. The island desk received 1. "
                                           "Archive note 42"]), {"harbour": 11, "island": 1, "sum": 12, "archive": 42})

    def test_first_and_deferred_use_the_same_fields_in_different_rounds(self):
        from .first import fields, targets
        from .first_run import Session
        from .demand import wire

        picks = targets("pdf-late")
        values = [48, "Dispatch 4567"]
        view = {"$mcpOutput": "mcp_output_read", "ref": "only-this-ref", "fields": {"pages": 48}}
        run = Session("pdf-late", "deferred")
        self.assertEqual(run.exchange([wire(view)]), {"ref": view["ref"], "path": picks})
        self.assertEqual(fields("pdf-late", [wire(view), wire(values)]), values)
        view["preview"] = [{**q, "value": v} for q, v in zip(picks, values)]
        first = Session("pdf-late", "first")
        self.assertEqual(first.exchange([wire(view)]), '{"total":48,"dispatch":4567}')
        view["preview"][1]["path"] = "/pages/0/text"
        with self.assertRaises(ValueError):
            fields("pdf-late", [wire(view)])

    def test_three_arms_keep_the_same_source_arguments_except_the_local_extension(self):
        from .first import TASKS, schedule, targets
        from .first_run import invocation

        self.assertEqual(len(set(schedule())), 24)
        for name in TASKS:
            base = invocation(name, "eager")
            later = invocation(name, "deferred")
            upfront = invocation(name, "first")
            self.assertEqual(base[0], later[0])
            self.assertEqual(upfront[0].pop("_mcpOutput"), targets(name))
            self.assertEqual(base[0], upfront[0])
            self.assertEqual(upfront[1]["firstRead"], [TASKS[name]["tool"]])
            self.assertNotIn("firstRead", later[1])
            self.assertNotIn("onDemand", base[1])

    def test_local_endpoint_counts_the_source_and_final_answer_with_no_followup(self):
        from .first_run import Session
        from tests import driver

        run = Session("pdf-open", "first")
        body = {"model": driver.MODEL, "input": [], "tools": []}
        self.assertIsNone(run(body))
        body["input"] = [{"type": "function_call", "call_id": driver.CALL_ID},
                         {"type": "function_call_output", "call_id": driver.CALL_ID,
                          "output": '{"total_pages":3,"pages":[{"text":"Dispatch 1874"}]}'}]
        self.assertEqual(run(body), '{"total":3,"dispatch":1874}')
        self.assertEqual(len(run.frames), 2)
        self.assertEqual(run.frames[0]["input"], [])

    def test_audit_detects_a_substituted_page_even_when_the_number_is_correct(self):
        from .first import verify_view, targets
        from .demand import wire

        doc = {"total_pages": 2, "pages": [{"text": "Dispatch 1657"}, {"text": "second"}]}
        view = {"$mcpOutput": "mcp_output_read", "ref": "abc", "fields": {"total_pages": "number", "pages": 2},
                "preview": [{**q, "value": v} for q, v in zip(targets("pdf-open"), [2, "Dispatch 1657"])]}
        self.assertTrue(verify_view("pdf-open", "first", [wire(view)], doc))
        view["preview"][1]["value"] = "changed Dispatch 1657"
        with self.assertRaises(ValueError):
            verify_view("pdf-open", "first", [wire(view)], doc)

    def test_counts_source_and_answer_tokens_and_each_repeated_frame(self):
        from .first import usage
        from .demand import wire

        row = {"answer": "{}", "capture": {"lengths": [10, 7], "layouts": [[[0], [1]], [[0], [1]]],
               "reader": None, "calls": [{"name": "x", "arguments": "{}"}, {"output": "abc"}]}}
        inputs, generated, shared, steps = usage(row, len)
        self.assertEqual((shared, steps, generated), (17, 2, 5))
        self.assertEqual(inputs, 34 + sum(len(wire(item)) for item in row["capture"]["calls"]))

    def test_non_json_source_aborts_before_scoring_or_reading(self):
        from .first_run import Session

        for plan in ("first", "eager", "deferred"):
            with self.assertRaisesRegex(ValueError, "word-en.*non-JSON"):
                Session("word-en", plan).exchange(["Error: Unknown tool"])

    def test_replay_reverses_the_full_trial_order(self):
        from .first import TASKS, sessions, schedule

        order = list(schedule())
        self.assertEqual(list(sessions()), [("forward", n, p) for n, p in order] +
                         [("reverse", n, p) for n, p in reversed(order)] +
                         [(label, n, "stable") for label, tasks in (("forward", TASKS),
                                                                  ("reverse", reversed(TASKS)))
                          for n in tasks])

    def test_audit_checks_source_program_and_tool_arguments(self):
        from .first import call_args

        self.assertEqual(call_args("pdf-open", {"name": "reader_read_pdf_as_text", "arguments": "{}"}), {})
        self.assertEqual(call_args("word-en", {"name": "execute",
                         "input": 'return await tools.mark.convert_to_markdown({"uri":"a"})'}), {"uri": "a"})
        for altered in ({"name": "execute", "input": "return 7"},
                        {"name": "execute", "input": "return await tools.mark.convert_to_markdown({}) + 1"}):
            with self.assertRaises(ValueError):
                call_args("word-en", altered)

    def test_clock_projection_charges_every_model_turn_including_the_source(self):
        from .first import aggregate

        cases = [dict(inputs=100, generated=3, shared=20, steps=2, ms=500, exact=True),
                 dict(inputs=300, generated=7, shared=150, steps=3, ms=600, exact=False)]
        m = aggregate(cases)
        self.assertEqual((m["exact"], m["tokens"], m["steps"], m["ms"]), (1, 410, 5, 1100))
        self.assertAlmostEqual(m["cold"], .0023)
        self.assertAlmostEqual(m["warm"], .001535)
        self.assertEqual(m["projected"], 16100)

    def test_stable_arm_changes_only_when_the_reader_is_listed(self):
        from .first_run import invocation

        first_args, first = invocation("pdf-late", "first")
        args, stable = invocation("pdf-late", "stable")
        self.assertEqual(stable, dict(first, stableReader=True))
        self.assertEqual(args, first_args)
