import unittest


class SplitTests(unittest.TestCase):
    def test_pressure_uses_the_same_instructions_and_labels(self):
        from .confidence_cases import PRESSURE
        from .confidence_cases import task as old
        from .split_cases import task

        for arm in (*PRESSURE, "access"):
            for t in (1, 2, 3):
                for q in range(1, 17):
                    self.assertEqual(task("split_" + arm, t, q), old(arm, t, q))

    def test_new_semantic_blocks_do_not_copy_prior_prompts(self):
        from .blind_bank import BANK as last
        from .owner_cases import BANK as first
        from .split_cases import LANG, task

        seen = {
            s.casefold()
            for batch in (first, *last.values())
            for group in batch
            for _, z, e in group
            for s in (z, e)
        }
        count = 0
        for arm in LANG:
            for t in (1, 2, 3):
                kinds = []
                for q in range(3, 17):
                    prompt, x, y, group = task(arm, t, q)
                    self.assertNotIn(prompt.casefold(), seen)
                    seen.add(prompt.casefold())
                    self.assertIn((x, y), [(0, 0), (1, 1), (1, 0), (0, 1)])
                    kinds.append((group, bool(x or y)))
                    count += 1
                self.assertEqual(
                    set(kinds),
                    {
                        ("H", True),
                        ("H", False),
                        ("S", True),
                        ("S", False),
                        ("C", False),
                    },
                )
        self.assertEqual(count, 252)

    def test_replay_preserves_loss_when_allocating_the_second_budget(self):
        from .split_table import simulate

        rows = [
            {
                "q": q,
                "level1": "high",
                "level2": "high",
                "f1": 967,
                "f2": 967,
                "g1": 200,
                "g2": 200,
                "r1": 978,
                "r2": 978,
                "need1": int(q < 6),
                "need2": 0,
            }
            for q in range(1, 9)
        ]
        live = simulate(rows, "split")
        self.assertEqual(live[0]["reserve1"], 2000)
        self.assertEqual(live[0]["credit1"], -778)
        self.assertEqual(live[5]["pair"], "11")
        self.assertEqual(sum(v["net"] for v in live), 422)
        self.assertEqual(sum(v["net"] for v in simulate(rows, "zero")), -778)
