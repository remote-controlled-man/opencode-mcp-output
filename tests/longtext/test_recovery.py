import unittest


class RecoveryTests(unittest.TestCase):
    def test_first_loss_spends_part_of_the_reserved_retries(self):
        from .recovery_table import simulate

        row = {"q": 1}
        for stage in "12":
            row.update(
                {
                    k + stage: v
                    for k, v in {
                        "level": "high",
                        "source": "named",
                        "simple": 1,
                        "format": 0,
                        "standing": 0,
                        "contract": 0,
                        "argsOK": 1,
                        "held": 0,
                        "blocked": 0,
                        "released": 0,
                        "need": 0,
                        "f": 967,
                        "g": 0,
                        "r": 978,
                    }.items()
                }
            )
        first = dict(row, g1=100)
        later = dict(
            row, q=2, released1=1, released2=1, f1=2467, g1=500, need1=1, r1=2478
        )
        self.assertEqual(simulate([first, later], "fixed")[-1]["pair"], "00")
        decision = simulate([first, later], "recovery")[-1]
        self.assertEqual(
            (decision["pair"], decision["reserve1"], decision["credit1"]),
            ("10", 1122, -1878),
        )

    def test_only_hidden_dependency_differs_in_the_stress_task(self):
        from .recovery_cases import task

        for t in (1, 2, 3):
            clean = [task("source_clear", t, q) for q in range(1, 29)]
            stress = [task("source_hidden", t, q) for q in range(1, 29)]
            self.assertEqual([x[0] for x in clean], [x[0] for x in stress])
            self.assertGreater(sum(x[2] for x in stress), sum(x[2] for x in clean))

    def test_both_cancellations_must_have_observable_recovery_lags(self):
        from .recovery_cases import task
        from .recovery_table import lag

        rows = [{"group": task("source_clear", 1, q)[3]} for q in range(1, 29)]
        steps = [{"pair": "01" if q == 16 else "00"} for q in range(1, 29)]
        self.assertEqual(lag(rows, steps, "first"), 2)
        self.assertEqual(lag(rows, steps, "second"), -1)
