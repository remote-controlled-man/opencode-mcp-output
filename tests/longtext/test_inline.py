import unittest


class Inline(unittest.TestCase):
    def test_late_repair_repeats_the_frame_but_a_local_read_only_expands_one_slot(self):
        from .inline_table import settle

        # 1,000 full, 350 compact, 450 with the first original back in place.
        row = {"f": 1000, "compact": 350, "repaired": 450, "control": 9, "second": 10}
        self.assertEqual(settle(row, "late", True), (350, 460, 1))
        self.assertEqual(settle(row, "early", True), (450, 0, 0))
        self.assertEqual(settle(row, "early", False), (350, 0, 0))
        self.assertEqual(settle(row, "twice", True), (350, 1471, 2))
        self.assertEqual(settle(row, "wrong", True), (450, 1011, 1))

    def test_reserve_prices_worst_slot_before_it_knows_the_requested_id(self):
        from .inline_table import admit

        row = {
            "history": "none",
            "level": "high",
            "blocked": 0,
            "held": 0,
            "argsOK": 1,
            "source": "named",
            "simple": 1,
            "stage": 1,
            "f": 1000,
            "compact": 350,
            "repaired": 450,
            "maximum": 630,
        }
        self.assertFalse(admit(row, "reserve", 12, 0))
        self.assertTrue(admit(row, "reserve", 13, 0))
        self.assertFalse(admit(dict(row, held=1), "reserve", 5000, 0))
        self.assertFalse(admit(dict(row, source="unknown"), "reserve", 5000, 0))
        self.assertTrue(admit(row, "late", 0, 383))
        self.assertFalse(admit(row, "late", 0, 382))

    def test_one_late_loss_stops_borrowing_and_both_requests_are_billed(self):
        from .inline_table import simulate

        row = {
            "history": "none",
            "level": "high",
            "blocked": 0,
            "held": 0,
            "argsOK": 1,
            "source": "named",
            "simple": 1,
            "f": 1000,
            "compact": 700,
            "repaired": 800,
            "maximum": 820,
            "control": 9,
            "second": 10,
            "output": 1,
            "title": 4,
        }
        rows = [dict(row, stage=i, q=q) for q in (1, 2) for i in (1, 2)]
        summary = simulate(rows, "late", [(1, 1), (2, 1)])
        self.assertEqual((summary["full"], summary["actual"]), (4004, 4514))
        self.assertEqual((summary["shared"], summary["retries"]), (1, 1))
        self.assertEqual(simulate(rows, "reserve", [(1, 1)])["net"], 0)

    def test_unconditional_prefill_pays_even_when_no_history_is_needed(self):
        from .inline_table import settle

        r = {"f": 1000, "compact": 350, "repaired": 450, "control": 9, "second": 10}
        self.assertEqual(settle(r, "pin", False), (450, 0, 0))
        self.assertEqual(settle(r, "wrong", False), (450, 0, 0))
        self.assertEqual(settle(r, "wrong", True), (450, 1011, 1))
        self.assertEqual(
            settle(dict(r, repaired=1000, second=0), "wrong", True), (1000, 0, 0)
        )


class Incremental(unittest.TestCase):
    def test_repricing_one_changed_slot_includes_escaping_and_multilingual_text(self):
        from .brief_meter import charge
        from .inline_capture import quote

        def body(s):
            return {
                "instructions": "guide",
                "tools": [],
                "input": [
                    {"type": "function_call_output", "call_id": "b", "output": s}
                ],
            }

        compact = body('{"from":"a"}')
        before = charge(compact, "o200k_base")
        for text in ['新 🧭\n"quote"', '{"from":"another"}', "line\\\n}"]:
            fixed = body(text)
            self.assertEqual(
                quote(before, compact["input"][0], fixed["input"][0]),
                charge(fixed, "o200k_base"),
            )
        with self.assertRaises(ValueError):
            quote(before, compact["input"][0], dict(fixed["input"][0], call_id="c"))

    def test_one_eligible_delta_removes_the_guide_and_uses_the_full_price(self):
        import base64
        import hashlib
        import json

        from .brief_meter import charge
        from .inline_capture import price

        original = "word " * 800
        edited = original + "!"
        patch = {
            "from": "a",
            "splice": [len(original), 0, "!"],
            "sha256": base64.urlsafe_b64encode(hashlib.sha256(edited.encode()).digest())
            .decode()
            .rstrip("="),
        }
        items = []
        for key, text in (("a", original), ("b", edited)):
            items.extend(
                [
                    {
                        "type": "function_call",
                        "name": "read",
                        "arguments": "{}",
                        "call_id": key,
                    },
                    {"type": "function_call_output", "output": text, "call_id": key},
                ]
            )
        items.append({"type": "message", "role": "user"})
        raw = {"input": items, "tools": []}
        compact = {"input": items.copy(), "tools": [], "instructions": "guide"}
        compact["input"][3] = dict(items[3], output=json.dumps(patch))
        plan = {
            "compact": compact,
            "fixed": raw,
            "changed": ["b"],
            "ids": ["b"],
            "fold_ms": 1,
            "fix_ms": 1,
        }
        full = charge(raw, "o200k_base")
        row = price(raw, {"legacy": raw}, plan, full, True)
        self.assertLess(row["compact"], full)
        self.assertEqual(
            (row["repaired"], row["maximum"], row["priced"]), (full, full, 0)
        )
