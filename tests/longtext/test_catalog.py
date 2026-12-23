import unittest
from copy import deepcopy

from .catalog import trim


class Catalog(unittest.TestCase):
    def setUp(self):
        self.pdf = {"type": "function", "name": "pdf_read"}
        self.reader = {"type": "function", "name": "mcp_output_read"}
        self.files = {"type": "function", "name": "files_read"}
        self.frame = dict(tools=[self.files, self.reader, self.pdf], prompt_cache_key="same",
                          input=[{"type": "function_call", "name": "pdf_read", "call_id": "a"},
                                 {"type": "function_call_output", "call_id": "a", "output": "{}"}],
                          tool_choice={"type": "allowed_tools", "mode": "auto", "tools": [self.reader]})

    def test_restricted_read_keeps_schema_history_and_order(self):
        self.reader["parameters"] = {"type": "object"}
        self.frame["tool_choice"]["tools"] = [{"type": "function", "name": "mcp_output_read"}]
        before = deepcopy(self.frame)
        self.assertEqual(trim(self.frame), dict(before, tools=[self.reader, self.pdf]))
        self.assertEqual(self.frame, before)

    def test_switch_uses_current_catalog_and_permissions(self):
        restricted = trim(self.frame)
        self.assertNotIn(self.files, restricted["tools"])
        for choice in ("auto", "required", self.files, None):
            current = dict(self.frame, tools=[self.files, self.reader], tool_choice=choice)
            self.assertEqual(trim(current), current)
        history = self.frame["input"] + [{"type": "custom_tool_call", "name": "execute"}]
        custom = dict(type="custom", name="execute")
        current = dict(self.frame, input=history, tools=[custom, *self.frame["tools"]], tool_choice="none")
        self.assertEqual(trim(current), dict(current, tools=[custom, self.reader, self.pdf]))

    def test_uncertain_contract_never_guesses_or_resurrects_a_tool(self):
        choice = self.frame["tool_choice"]
        for change in [dict(tools=[self.files, self.reader]),
                       dict(tools=[self.files, self.reader, self.pdf, self.reader]),
                       dict(tools=[self.pdf, self.reader, {"type": "web_search"}]),
                       dict(tools=[self.files, self.pdf, dict(self.reader, type="custom")]),
                       dict(input=[{"type": "unknown_call", "name": "files_read"}]),
                       dict(input=[{"type": "item_reference", "id": "unknown"}]),
                       dict(tool_choice=dict(choice, tools=[])),
                       dict(tool_choice=dict(choice, tools=[dict(self.files, name="absent")])),
                       dict(tool_choice=dict(choice, mode="unexpected")),
                       dict(previous_response_id="opaque")]:
            with self.subTest(change=change):
                current = dict(self.frame, **change)
                self.assertEqual(trim(deepcopy(current)), current)

    def test_required_allowlist_keeps_newly_permitted_tool_only_in_this_request(self):
        choice = dict(self.frame["tool_choice"], mode="required", tools=[self.files])
        current = dict(self.frame, tool_choice=choice)
        self.assertEqual(trim(current), current)
        self.assertNotIn(self.files, trim(self.frame)["tools"])
        revoked = dict(self.frame, tools=[self.reader, self.pdf])
        self.assertEqual(trim(revoked), revoked)
