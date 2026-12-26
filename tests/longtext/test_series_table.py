import unittest

from .series_table import simulate


class SeriesAccounting(unittest.TestCase):
    def test_six_serial_controls_are_paid_but_first_and_full_repair_dominate(self):
        row = {
            "full": 1600,
            "a": 300,
            "b": 300,
            "end": 700,
            "fee": 10,
            "demand": 6,
            "costs": [501, 551, 601, 651, 701, 711],
        }
        self.assertEqual(simulate([row], "serial")[0]["cost"], 4716)
        self.assertEqual(simulate([row], "first")[0]["cost"], 1300)
        self.assertEqual(simulate([row], "rapid")[0]["cost"], 1300)
        self.assertEqual(simulate([row], "all")[0]["cost"], 1711)
        self.assertEqual(simulate([row], "serial", 2)[0]["cost"], 2052)

    def test_fast_recovery_waits_one_real_turn_without_counting_it_as_success(self):
        row = {
            "full": 1600,
            "a": 300,
            "b": 300,
            "end": 700,
            "fee": 10,
            "demand": 0,
            "costs": [501, 711],
        }
        rows = [row, dict(row, demand=2), row, row, row]
        fast = simulate(rows, "rapid")
        self.assertEqual([r["cost"] for r in fast], [1300, 1711, 1300, 1000, 1000])
        self.assertEqual(
            [r["cost"] for r in simulate(rows, "slow")], [1300, 1711, 1300, 1300, 1000]
        )
        self.assertEqual(fast[3]["mode"], "probe")
        self.assertEqual(fast[4]["mode"], "share")
        self.assertEqual([r["cost"] for r in simulate(rows, "first")], [1300] * 5)

    def test_partial_reserve_can_lose_money_even_if_full_reserve_would_hold(self):
        row = {
            "full": 1600,
            "a": 300,
            "b": 300,
            "end": 700,
            "fee": 10,
            "demand": 6,
            "costs": [501, 711],
        }
        self.assertEqual(simulate([row], "half")[0]["credit"], -111)
        self.assertEqual(simulate([row], "ramp")[0]["credit"], 300)

    def test_window_moves_both_endpoints_and_counts_single_turn_bursts(self):
        from .series_table import windows

        row = {
            "full": 1600,
            "a": 300,
            "b": 300,
            "end": 700,
            "fee": 10,
            "demand": 0,
            "costs": [501, 711],
        }
        group = [row] * 4
        cases = windows(group)
        self.assertEqual(
            [(x["start"], x["stop"]) for x in cases], [(3, 3), (3, 4), (4, 4)]
        )
        self.assertEqual(cases[0]["rapid"], 1300 + 1000 + 1711 + 1300)
        self.assertEqual(cases[2]["rapid"], 1300 + 1000 + 1000 + 1711)
        self.assertEqual(row["demand"], 0)
