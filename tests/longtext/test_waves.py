import unittest

from .waves import decide


class Plan(unittest.TestCase):
    def test_same_history_serial_or_independent(self):
        ready = decide(70000, 24000, (6,), 2000, 1300, 0)
        serial = decide(70000, 24000, (1,) * 6, 2000, 1300, 0)
        self.assertTrue(ready.take)
        self.assertEqual(ready.batches, (6,))
        self.assertFalse(serial.take)
        self.assertEqual(serial.batches, (1,) * 6)

    def test_available_credit_and_size_limit(self):
        self.assertFalse(decide(40000, 24000, (1,), 6000, 3000, 0).take)
        self.assertTrue(decide(40000, 24000, (1,), 6000, 3000, 96000).take)
        self.assertFalse(decide(40000, 24000, (1,), 6000, 3000, -5000).take)
        self.assertEqual(
            decide(120000, 24000, (3, 3), 4000, 4000, 0).batches, (2, 1, 2, 1)
        )
        self.assertFalse(decide(200000, 24000, (), 6000, 3000, 1000).take)
        for bad in [(0,), (1, -1), (7,), (2, 5), (True,)]:
            with self.assertRaises(ValueError):
                decide(40000, 24000, bad, 6000, 3000, 0)

    def test_ready_items_fit_without_crossing_a_dependency(self):
        from .waves import dispatch

        seen = []

        def stages():
            seen.append("stage1")
            yield [1, 2, 3]
            seen.append("stage2")
            yield [4, 5, 6]

        replies = dispatch(stages(), lambda n: {1: 6000, 2: 3000, 3: 800}.get(n, 500))
        self.assertEqual(next(replies), [1])
        self.assertEqual(next(replies), [2, 3])
        self.assertEqual(seen, ["stage1"])
        self.assertEqual(next(replies), [4, 5, 6])
        self.assertEqual(list(replies), [])

    def test_soft_limit_grows_only_when_needed_and_never_crosses_stages(self):
        from .waves import flexible

        plan, cap = flexible(62000, 24000, (6,), 2000, 2200, 0)
        self.assertTrue(plan.take)
        self.assertEqual(cap, 8192)
        plan, cap = flexible(52000, 24000, (6,), 2000, 2200, 0)
        self.assertTrue(plan.take)
        self.assertEqual(cap, 16384)
        self.assertEqual(plan.batches, (6,))
        plan, cap = flexible(52000, 24000, (3, 3), 2000, 2200, 0)
        self.assertFalse(plan.take)
        self.assertEqual(plan.batches, (3, 3))

    def test_forecast_is_capped_even_when_past_savings_are_large(self):
        from .wave_run import shape

        self.assertEqual(shape("wallet", 40), (1,) * 6)
        self.assertEqual(shape("cash", 41), (6,))
        self.assertEqual(shape("cash", 51), (2, 2, 1, 1))
        self.assertFalse(decide(40000, 24000, (1,), 7000, 4800, 1500000).take)

    def test_richer_budget_does_not_force_more_trips(self):
        from .waves import cheapest

        plan, cap = cheapest(120000, 24000, (6,), 2000, 2200, 1200000)
        self.assertTrue(plan.take)
        self.assertEqual((plan.batches, cap), ((6,), 16384))
        staged, cap = cheapest(120000, 24000, (2, 2, 1, 1), 2000, 2200, 1200000)
        self.assertEqual((staged.batches, cap), ((2, 2, 1, 1), 8192))
        self.assertFalse(cheapest(120000, 24000, (1,), 2000, 40000, 0)[0].take)
