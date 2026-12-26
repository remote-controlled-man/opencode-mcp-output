import unittest

from .pause_table import replay


class PauseAccounting(unittest.TestCase):
    def test_late_cost_is_whole_prompt_and_control_not_only_payload(self):
        raw = [
            {
                "full": 1300,
                "first": 60,
                "second": 70,
                "end": 600,
                "retry": 531,
                "demand": 1,
            }
        ] * 4
        self.assertEqual(
            [r["cost"] for r in replay(raw, "pause")], [1701, 1300, 1300, 1701]
        )
        self.assertEqual([r["cost"] for r in replay(raw, "reserve")], [1240] * 4)
        self.assertEqual([r["cost"] for r in replay(raw, "always")], [1701] * 4)
        # A future retry cannot influence today's action.
        alt = [dict(r, demand=0) for r in raw]
        self.assertEqual(
            replay(raw, "reserve")[0]["mode"], replay(alt, "reserve")[0]["mode"]
        )

    def test_sweep_enumerates_late_reads_without_leaking_future_outcomes(self):
        from .pause_table import sweep

        raw = [
            {
                "full": 1300,
                "first": 60,
                "second": 70,
                "end": 600,
                "retry": 531,
                "demand": 0,
            }
        ] * 4
        s = sweep(raw)
        self.assertEqual(s["patterns"], 16)
        self.assertEqual(s["negative_reserve"], 0)
        self.assertGreater(s["negative_pause"], 0)
        self.assertEqual(s["min_reserve"], 240)

    def test_tighter_envelope_covers_most_expensive_position(self):
        from .pause_table import replay as budget

        rows = [
            {
                "full": 1000,
                "first": 100,
                "second": 100,
                "end": 500,
                "retry": 150,
                "demand": 1,
                "ceiling": 201,
            }
        ]
        self.assertEqual(budget(rows, "tight")[0]["mode"], "cover")
        self.assertEqual(
            budget([{**rows[0], "ceiling": 200}], "tight")[0]["mode"], "share"
        )
        with self.assertRaises(ValueError):
            budget([{**rows[0], "ceiling": 120}], "tight")
