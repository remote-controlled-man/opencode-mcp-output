import unittest

from .point import select


def frame(value, tag="h", path="A", guide=""):
    return {
        "tools": [],
        "instructions": guide,
        "input": [
            {"type": "message", "role": "user"},
            {
                "type": "function_call",
                "name": "read",
                "arguments": path,
                "call_id": tag,
            },
            {"type": "function_call_output", "call_id": tag, "output": value},
            {"type": "message", "role": "user"},
        ],
    }


class Point(unittest.TestCase):
    def test_price_whole_request_including_instructions(self):
        original = frame("abcd " * 400)
        compact = frame("short", guide="rules " * 1200)
        self.assertEqual(
            select(
                [original, original, frame("short", guide="rules " * 600)], "o200k_base"
            ),
            (2, None),
        )
        self.assertEqual(select([original, original, compact], "o200k_base"), (0, None))
        self.assertEqual(
            select([original, frame("short"), compact], "o200k_base"), (1, None)
        )
        self.assertEqual(
            select([original, original, frame("x")], "o200k_base"), (2, None)
        )

    def test_restore_one_approved_original_but_leave_other_history_compact(self):
        from .point import present, request

        raw, small = frame("first " * 1000), frame("ref1")
        for b, s in [(raw, "second " * 1000), (small, "ref2")]:
            b["input"] += frame(s, "k")["input"][1:]
        views = [raw, raw, small]
        pin = request("scope", raw, "k")
        i, t = select(views, "o200k_base", "scope", pin)
        self.assertEqual((i, t), (2, "k"))
        show = present(views, i, t)
        self.assertEqual(show["input"][2]["output"], "ref1")
        self.assertEqual(show["input"][5]["output"], "second " * 1000)
        self.assertEqual(small["input"][5]["output"], "ref2")
        for bad in ("other", "", None):
            with self.assertRaises(ValueError):
                select(views, "o200k_base", bad, pin)
        for denied in [
            frame("Snapshot unavailable"),
            frame("first " * 1000, path="B"),
            frame("different"),
        ]:
            with self.assertRaises(ValueError):
                select([denied] * 3, "o200k_base", "scope", request("scope", raw, "h"))
        with self.assertRaises(ValueError):
            request("scope", raw, "absent")
        live = frame("current")
        live["input"].pop()
        with self.assertRaises(ValueError):
            request("scope", live, "h")

    def test_same_turn_denial_never_uses_cached_output(self):
        from .point import Controller

        allowed = frame("original")
        denied = frame("Snapshot unavailable")
        c = Controller("deny")
        decision = c.decide(["session", allowed, allowed, allowed])
        self.assertEqual(decision, [0, None])
        c.observe(allowed)
        self.assertEqual(c.decide(["session", denied, denied, denied]), [0, None])
        c.observe(denied)
        self.assertEqual(c.status, "denied")

    def test_bad_delta_is_replaced_by_the_authorized_original_on_second_request(self):
        import json

        from .point import Controller

        full, delta = frame("value " * 1000), frame("value " * 1000)
        for b, x in [
            (full, "value " * 1000 + "!"),
            (
                delta,
                json.dumps(
                    {"from": "h", "sha256": "damaged", "splice": [6000, 0, "!"]}
                ),
            ),
        ]:
            b["input"] += frame(x, "k")["input"][1:]
        c = Controller("repair")
        self.assertEqual(c.decide(["session", full, full, delta]), [2, None])
        c.observe(delta)
        self.assertEqual(c.decide(["session", full, full, delta]), [0, "k"])
        c.observe(full)
        self.assertEqual(c.status, "restored")

    def test_large_notice_updates_then_repeats(self):
        from .variants import DELTA_CASES, sample

        self.assertIn("web_notice", DELTA_CASES)
        self.assertNotEqual(sample("web_notice", 1, 1), sample("web_notice", 1, 2))
        self.assertEqual(sample("web_notice", 1, 2), sample("web_notice", 1, 4))
        self.assertNotEqual(sample("web_notice", 1, 4), sample("web_notice", 1, 5))

    def test_only_failed_end_of_turn_pays_another_prompt(self):
        from .point_table import recover_cost

        a = recover_cost(ordinary=1000, pinned=1090, alternate=1050, reply=2)
        self.assertEqual(a, (90, 1092, 1142))
        self.assertEqual(
            recover_cost(ordinary=1000, pinned=1000, alternate=1000, reply=2),
            (0, 1002, 1002),
        )

    def test_aggregate_charges_control_and_compares_summed_tokens(self):
        from .point_table import saving

        self.assertEqual(
            saving(
                [{"full": "100", "total": "110"}, {"full": "900", "total": "790"}],
                "total",
            ),
            10,
        )
        with self.assertRaises(ValueError):
            saving([], "total")

    def test_count_loopback_json_exactly_including_separator_space(self):
        from .point_table import control_size

        self.assertEqual(control_size("o200k_base", [0, None]), 5)
        self.assertEqual(control_size("o200k_base", [2, "call_mcp_output_probe1"]), 11)
