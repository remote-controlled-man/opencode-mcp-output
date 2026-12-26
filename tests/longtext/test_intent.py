import unittest

from .intent_cases import demand, detailed, instruction


class IntentTests(unittest.TestCase):
    def test_same_prompt_can_still_require_different_content(self):
        for t in (1, 2, 3):
            prompts = {
                instruction(a, t, q)
                for q in range(1, 17)
                for a in ("quiet", "pulse", "heat")
            }
            self.assertEqual(len(prompts), 1)
            self.assertEqual(demand("pulse", 3), (1, 0))
            self.assertEqual(demand("heat", 3), (1, 1))
            self.assertEqual(demand("quiet", 3), (0, 0))
        self.assertTrue(detailed("blend", 7) and detailed("blend", 8))
        self.assertNotEqual(demand("blend", 7), demand("blend", 8))

    def test_full_retry_cost_and_same_task_resume(self):
        from .intent_table import replay

        row = {
            "f1": 1000,
            "f2": 1100,
            "g1": 100,
            "g2": 130,
            "r1": 1011,
            "r2": 1111,
            "full": 2150,
            "need1": 0,
            "need2": 0,
            "cue1": "eligible",
            "cue2": "eligible",
            "detail": 0,
        }
        rows = [dict(row, q=i, need1=int(i == 3)) for i in range(3, 8)]
        self.assertEqual(
            [r["net"] for r in replay(rows, "auto")], [-911, 0, 0, 230, 230]
        )
        self.assertEqual([r["net"] for r in replay(rows, "lock")], [-911, 0, 0, 0, 0])
        rows[3]["need2"] = 1
        self.assertEqual(
            [r["net"] for r in replay(rows, "auto")], [-911, 0, 0, -881, 0]
        )

    def test_opportunity_counts_exclude_uncompressible_history(self):
        from .intent_table import classify

        empty = {
            "cue1": "eligible",
            "g1": 0,
            "need1": 1,
            "cue2": "original",
            "g2": 0,
            "need2": 0,
        }
        live = dict(empty, g1=150, g2=110)
        self.assertEqual(classify([empty, live]), {"tp": 0, "fn": 1, "fp": 1, "tn": 0})
