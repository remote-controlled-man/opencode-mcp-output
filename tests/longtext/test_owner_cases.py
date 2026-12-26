import unittest

from .owner_cases import task


class Cases(unittest.TestCase):
    def test_distinct_bilingual_prompts_and_hidden_pressure(self):
        for language in ("zh", "en"):
            samples = {
                task(language, t, q)[0] for q in range(3, 17) for t in range(1, 4)
            }
            self.assertEqual(len(samples), 42)
        for t in (1, 2, 3):
            for q in range(1, 17):
                self.assertEqual(
                    len({task(a, t, q)[0] for a in ("light", "flare", "heavy")}), 1
                )
            self.assertEqual(
                sum(task("flare", t, q)[1] for q in range(1, 17)), 2 * t + 2
            )

    def test_recovery_cost_and_long_pressure(self):
        from .owner_table import steps

        rows = [
            {
                "q": q,
                "cue1": "eligible",
                "cue2": "eligible",
                "f1": 1000,
                "f2": 1000,
                "g1": 200,
                "g2": 200,
                "r1": 1011,
                "r2": 1011,
                "need1": int(q < 9),
                "need2": 0,
            }
            for q in range(1, 17)
        ]
        trace = steps(rows, "owned")
        self.assertEqual([x["q"] for x in trace if x["replays"]], [1, 4])
        self.assertEqual(trace[8]["pair"], "11")
        self.assertEqual(sum(x["net"] for x in trace), 8 * 400 - 1622)
        self.assertEqual(steps(rows, "two")[-1]["pair"], "00")
        for row in rows:
            row["need1"] = 1
        self.assertEqual(sum(x["net"] for x in steps(rows, "owned")), -2433)
