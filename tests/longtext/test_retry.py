import unittest

from .adaptive import Gate


class Retry(unittest.TestCase):
    def test_retry_needs_six_completed_full_questions_and_can_relearn(self):
        g = Gate("retry")
        self.assertTrue(g.choose(36000, 20000))
        g.observe(1000, True, 3, 64000, -32000)
        for _ in range(6):
            self.assertFalse(g.choose(36000, 20000))
            g.observe(1000, False, 0, 0, -300)
        self.assertTrue(g.choose(36000, 20000))
        g.observe(1000, True, 0, 0, 31700)
        self.assertTrue(g.choose(36000, 20000))
        self.assertEqual(g.balance, -2100)

    def test_second_loss_extends_wait_but_never_waives_budget(self):
        for policy in ["retry", "three_retry"]:
            g = Gate(policy)
            self.assertTrue(g.choose(56000, 20000))
            g.observe(1000, True, 3, 78000, -6000)
            for _ in range(6):
                self.assertFalse(g.choose(36000, 20000))
                g.observe(1000, False, 0, 0, 0)
            take = g.choose(36000, 20000)
            self.assertEqual(take, policy == "retry")
            if take:
                g.observe(1000, True, 3, 69000, -37000)
                for _ in range(12):
                    self.assertFalse(g.choose(36000, 20000))
                    g.observe(1000, False, 0, 0, 0)
                self.assertTrue(g.choose(36000, 20000))
