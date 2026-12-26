import unittest


class Matrix(unittest.TestCase):
    def test_fixed_prompts_do_not_reveal_hidden_demand(self):
        from .confidence_cases import task

        for t in (1, 2, 3):
            for q in range(1, 17):
                self.assertEqual(
                    len(
                        {
                            task(a, t, q)[0]
                            for a in ("steadyid", "surge", "alwaysid", "lateid")
                        }
                    ),
                    1,
                )
            self.assertEqual(
                sum(task("surge", t, q)[1] for q in range(1, 17)), 2 + 2 * t
            )
            self.assertEqual(
                sum(task("lateid", t, q)[2] for q in range(1, 17)), (2, 4, 7)[t - 1]
            )

    def test_unseen_pairs_and_both_directions_per_category(self):
        from .confidence_cases import LANG, task
        from .owner_cases import BANK

        old = {prompt for group in BANK for _, zh, en in group for prompt in (zh, en)}
        seen = set()
        for arm in LANG:
            for t in range(1, 4):
                labels = set()
                for q in range(3, 17):
                    prompt, x, y, group = task(arm, t, q)
                    self.assertNotIn(prompt, old | seen)
                    self.assertIn((x, y), [(0, 0), (1, 0), (0, 1), (1, 1)])
                    seen.add(prompt)
                    labels.add((group, bool(x or y)))
                self.assertEqual(
                    labels,
                    {
                        ("C", False),
                        ("N", False),
                        ("N", True),
                        ("R", False),
                        ("R", True),
                    },
                )
        self.assertEqual(len(seen), 168)

    def test_repeat_cannot_spend_a_second_uncovered_restore(self):
        from .confidence_table import simulate

        rows = [
            {
                "q": q,
                "cue1": "eligible",
                "cue2": "eligible",
                "level1": "high",
                "level2": "high",
                "f1": 1000,
                "f2": 1000,
                "g1": 200,
                "g2": 200,
                "r1": 1011,
                "r2": 1011,
                "need1": 1,
                "need2": 1,
            }
            for q in range(1, 17)
        ]
        self.assertEqual(sum(x["net"] for x in simulate(rows, "risk")), -811)
        self.assertEqual(sum(x["net"] for x in simulate(rows, "strict")), 0)
        self.assertEqual(sum(x["net"] for x in simulate(rows, "owner")), -2433)
        rows[0]["level1"] = "medium"
        rows[0]["level2"] = "low"
        self.assertEqual(simulate(rows, "risk")[0]["pair"], "00")
