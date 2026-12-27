import unittest


class CeilingTests(unittest.TestCase):
    def test_reprice_replay_includes_marker_cost_and_rejects_a_second_loan(self):
        from .ceiling_table import replay

        row = {"q": 1, "full": 2020}
        for i in "12":
            for key, value in {
                "history": "none",
                "source": "named",
                "level": "high",
                "blocked": 0,
                "held": 0,
                "argsOK": 1,
                "simple": 1,
                "format": 0,
                "f": 1000,
                "g": 300,
                "need": 0,
                "r": 1011,
                "bare": 10,
            }.items():
                row[key + i] = value
        price = replay([row])[0]
        self.assertEqual(
            (price["pair"], price["net"], price["actual"]), ("10", 280, 1720)
        )
        stress = replay([dict(row, need1=1), dict(row, q=2)])
        self.assertEqual(stress[0]["net"], -731)
        self.assertEqual(stress[1]["pair"], "00")
        self.assertEqual(stress[1]["credit2"], -751)
        self.assertEqual(replay([row], multiple=0)[0]["net"], -20)

    def test_caps_are_pinned_and_an_unchanged_demand_label_never_sets_the_budget(self):
        from .ceiling_table import POLICIES, cost

        first = {"q": 1, "full": 2000}
        for i in "12":
            for key, value in {
                "history": "unknown",
                "source": "named",
                "level": "high",
                "blocked": 0,
                "held": 0,
                "argsOK": 1,
                "simple": 1,
                "format": 0,
                "f": 1000,
                "g": 0,
                "need": 0,
                "r": 0,
                "bare": 0,
            }.items():
                first[key + i] = value
        late = dict(first, q=2, full=6000, history1="none", f1=5000, g1=1000, r1=5011)
        self.assertEqual(cost([first, late], "cap3")[1]["pair"], "00")
        self.assertEqual(cost([first, late], "cap5")[1]["pair"], "10")
        self.assertEqual(cost([first, dict(late, need1=1)], "cap5")[1]["net"], -4011)
        self.assertIn("zero", POLICIES)

    def test_replay_uses_real_attempted_packet_types(self):
        from .ceiling_table import select_packet

        stats = [{"index": 2, "extra": 100}, {"index": 0, "extra": 0}]
        sent = ["delta", "restore", "full"]
        self.assertEqual(
            select_packet(stats, sent, "source_front"), ("restore", "restore")
        )
        self.assertEqual(
            select_packet(stats, sent, "source_clear"), ("shared", "delta")
        )
        self.assertEqual(select_packet(stats, sent, "source_hidden"), ("full", "full"))
        stats[0] = {"index": 0, "extra": 0}
        self.assertEqual(
            select_packet(stats, ["a", "b"], "source_front"), ("full", "a")
        )

    def test_misconfigured_bounded_run_cannot_select_the_old_sender(self):
        from .native_share import bounded

        self.assertFalse(bounded(False, None))
        self.assertTrue(bounded(True, "1"))
        with self.assertRaises(ValueError):
            bounded(False, "1")
        with self.assertRaises(ValueError):
            bounded(True, "true")
