import unittest
from copy import deepcopy

from .discovery import index, load


class Discovery(unittest.TestCase):
    def setUp(self):
        self.pdf = dict(type="function", name="reader_read_pdf_as_text",
                        parameters={"type": "object"}, description="Extract pages")
        self.zh = dict(type="function", name="files_read_text_file", description="Read UTF-8",
                       parameters={"type": "object"})
        self.patch = dict(type="custom", name="patch")
        self.read = dict(type="function", name="mcp_output_read")
        self.shell = dict(type="function", name="shell", parameters={"type": "object"})
        self.question = [{"type": "message", "role": "user", "content": "page 7"}]
        self.frame = dict(tools=[self.patch, self.pdf, self.shell, self.read, self.zh],
                          input=self.question, prompt_cache_key="fixed")

    def test_load_exact_schema_only_and_leave_host_request_intact(self):
        original = deepcopy(self.frame)
        first = index(self.frame)
        self.assertEqual(first["tools"][:-1], [self.patch, self.shell, self.read])
        loader = first["tools"][-1]
        self.assertEqual(loader["parameters"]["properties"]["name"]["enum"],
                         ["reader_read_pdf_as_text", "files_read_text_file"])
        self.assertIn("Extract pages", loader["description"])
        second = load(self.frame, self.pdf["name"])
        self.assertEqual(second["tools"][:-1], [self.patch, self.pdf, self.shell, self.read])
        self.assertEqual(second["input"][:-2], self.question)
        call, receipt = second["input"][-2:]
        self.assertEqual(call["call_id"], receipt["call_id"])
        self.assertEqual(call["arguments"], '{"name":"reader_read_pdf_as_text"}')
        self.assertEqual(second["prompt_cache_key"], "fixed")
        self.assertEqual(self.frame, original)

    def test_deny_stale_hidden_or_duplicate_requests_after_permissions_change(self):
        revoked = dict(self.frame, tools=[self.read, self.zh])
        self.assertNotIn(self.pdf["name"], str(index(revoked, loaded=[self.pdf["name"]])))
        for name in [self.pdf["name"], "files_unknown", "files_read_text_file ", self.read["name"]]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                load(revoked, name)
        with self.assertRaises(ValueError):
            load(self.frame, self.zh["name"], loaded=[self.zh["name"]])
        replacement = dict(self.zh, parameters={"required": ["path"]})
        changed = dict(self.frame, tools=[replacement, self.pdf])
        self.assertEqual(load(changed, self.zh["name"])["tools"][0], replacement)
        for choice in ["none", "required", {"type": "function", "name": "shell"},
                       {"type": "allowed_tools", "mode": "auto", "tools": [self.zh]}]:
            request = dict(self.frame, tool_choice=choice)
            self.assertEqual(index(request), request)
            with self.assertRaises(ValueError):
                load(request, self.zh["name"])

    def test_prior_calls_stay_native_without_crossing_sessions(self):
        history = [{"type": "function_call", "name": self.pdf["name"], "call_id": "one"},
                   {"type": "function_call_output", "call_id": "one", "output": "{}"}]
        earlier = dict(self.frame, input=history + self.question)
        self.assertIn(self.pdf, index(earlier)["tools"])
        self.assertNotIn(self.pdf, index(self.frame)["tools"])
        broad = index(self.frame, broad=True)
        self.assertEqual(broad["tools"][:-1], [self.patch, self.read])
        self.assertEqual(load(self.frame, "shell", broad=True)["tools"][1], self.shell)
        with self.assertRaises(ValueError):
            load(self.frame, "shell")

    def test_opaque_or_conflicting_context_keeps_the_current_list(self):
        for changes in (dict(tools=self.frame["tools"]+[self.pdf]),
                        dict(tools=self.frame["tools"]+[dict(type="function", name="replyfold_load_schema")]),
                        dict(tools=[self.zh, {"type": "web_search"}]),
                        dict(previous_response_id="opaque"), dict(conversation="elsewhere"),
                        dict(input=[dict(type="item_reference", id="one")]),
                        dict(input=[dict(type="function_call", name="revoked")]),
                        dict(input=[dict(type="custom_tool_call", name=self.zh["name"])])):
            request = dict(self.frame, **changes)
            with self.subTest(changes=changes):
                self.assertEqual(index(request), request)
                with self.assertRaises(ValueError):
                    load(request, self.zh["name"])

    def test_distinct_receipts_when_correcting_a_schema_selection(self):
        first = load(self.frame, self.pdf["name"])
        second = load(self.frame, self.zh["name"], loaded=[self.pdf["name"]])
        self.assertNotEqual(first["input"][-1]["call_id"], second["input"][-1]["call_id"])
        self.assertIn(self.pdf, second["tools"])
        self.assertIn(self.zh, second["tools"])

    def test_invalid_description_or_collision_cannot_trigger_a_load(self):
        bad = dict(self.frame, tools=[dict(self.pdf, description=None), self.zh])
        self.assertEqual(index(bad), bad)
        conflict = dict(self.frame, input=[dict(type="function_call", name="shell",
                                                call_id="call_replyfold_1_0")])
        with self.assertRaises(ValueError):
            load(conflict, self.pdf["name"])

    def test_accounting_includes_the_extra_request_reply_and_repeated_history(self):
        from .discovery_table import totals
        row = dict(full_input="100", common_output="4", indexed_input="40", history_delta="5",
                   loads="1", load_input="50", load_output="3")
        self.assertEqual(totals([row]), (104, 44, 58, 102))
        with self.assertRaises(ValueError):
            totals([dict(row, load_input="0")])

    def test_table_requires_the_complete_paired_design(self):
        import csv
        from .discovery_table import DEFAULT, validate
        with DEFAULT.open() as source:
            rows = list(csv.DictReader(source))
        validate(rows)
        for incomplete in (rows[1:], rows + rows[:1], [dict(rows[0], full_input="42"), *rows[1:]]):
            with self.assertRaises(ValueError):
                validate(incomplete)
