import unittest

from .phase_table import simulate


def sample(early=0, late=0):
    return {
        "f1": 1000,
        "g1": 100,
        "r1": 1011,
        "need1": early,
        "f2": 1100,
        "g2": 100,
        "r2": 1111,
        "need2": late,
        "full": 2150,
    }


class StageCosts(unittest.TestCase):
    def test_unfunded_cold_start_and_complete_retry(self):
        rows = [sample(1, 1)] * 4
        self.assertEqual([x["actual"] for x in simulate(rows, "strict")], [2150] * 4)
        self.assertEqual(
            [x["actual"] for x in simulate(rows, "phase")], [3061, 2150, 2150, 2150]
        )
        self.assertEqual(simulate(rows, "forced")[0]["actual"], 4072)
        self.assertEqual(simulate(rows, "first")[0]["actual"], 3061)
        self.assertEqual(simulate([sample(0, 0)], "phase")[0]["pair"], "10")

    def test_only_completed_inputs_can_reopen_the_first_phase(self):
        rows = [sample(1)] + [sample()] * 15
        a = simulate(rows, "plus3")
        self.assertEqual([r["pair"] for r in a], ["10"] + ["00"] * 12 + ["10"] * 3)
        self.assertEqual(a[13]["limit"], 1033 + 13 * 63)
        self.assertEqual(simulate(rows, "plus1")[-1]["credit2"], -911)

    def test_second_phase_is_funded_and_cools_independently(self):
        rows = [sample()] * 10 + [sample(0, 1)] + [sample()] * 4
        a = simulate(rows, "phase")
        self.assertEqual(a[10]["pair"], "11")
        self.assertEqual(a[10]["credit2"], 89)
        self.assertEqual(a[11]["mode2"], "cool")
        self.assertEqual(a[11]["mode1"], "share")
        self.assertEqual(a[13]["mode2"], "cover")

    def test_second_chance_is_bounded_even_if_every_first_request_misses(self):
        r = simulate([sample(1)] * 16, "second")
        self.assertEqual([i for i, x in enumerate(r, 1) if x["replays"]], [1, 4])
        self.assertEqual([x["limit"] for x in r], [1033] * 3 + [2066] * 13)
        self.assertEqual(r[-1]["credit2"], -1822)
        clean = simulate([sample()] * 16, "second")
        self.assertTrue(all(x["limit"] == 1033 for x in clean))


class SignalScheduleTests(unittest.TestCase):
    def test_early_mismatch_does_not_use_the_response_as_a_permit(self):
        from .native_share import declaration

        self.assertEqual(declaration("wrong", 3), ("bind", "compact", "compact"))
        self.assertEqual(declaration("right", 3), ("bind", "original", "compact"))
        self.assertEqual(declaration("right", 8), ("quote", "compact", "original"))
        self.assertEqual(declaration("stock", 6), None)

    def test_missing_signal_sends_full_and_wrong_signal_pays_the_entire_retry(self):
        from .signal_table import replay

        first = sample(early=1)
        rows = [dict(first, q=3), dict(first, q=4), dict(sample(), q=6)]
        self.assertEqual([r["actual"] for r in replay(rows, "stock")], [2150] * 3)
        self.assertEqual(
            [r["actual"] for r in replay(rows, "wrong")], [3061, 2150, 1950]
        )
        self.assertEqual([r["pair"] for r in replay(rows, "right")], ["01", "01", "11"])

    def test_replay_locks_bad_job_until_a_distinct_contract_arrives(self):
        from .signal_table import switches

        rows = [dict(sample(), q=q) for q in range(1, 17)]
        for row in rows[:2]:
            row.update(g1=0, g2=0)
        sweep = switches(rows)
        self.assertEqual(sweep[0]["q"], 3)
        self.assertEqual(sweep[0]["correct"], 2600)
        self.assertEqual(sweep[0]["wrong"], 1689)
        self.assertEqual(sweep[0]["same"], -911)
        self.assertEqual(sweep[-1]["q"], 16)
        self.assertEqual(sweep[-1]["wrong"], -911)
