import unittest


class CalibrationTests(unittest.TestCase):
    def test_never_borrows_first_calls_or_changed_catalogs(self):
        from .prefill_calibration import observations

        def s(n, c, key="shared"):
            return {
                "model": "gpt-5.5-2026-04-23",
                "tier": "default",
                "status": "completed",
                "input": n,
                "cached": c,
                "catalog": key,
            }

        sample = {
            "live": True,
            "turns": [
                {"steps": [s(7000, 5000), s(8000, 6000)]},
                {"steps": [s(9000, 7000, "other"), s(9500, 9050, "other")]},
            ],
        }
        self.assertEqual(list(observations(sample)), [(7000, 6000), (9000, 9050)])
        with self.assertRaises(ValueError):
            list(observations(dict(sample, live=False)))

    def test_error_reserve_rises_after_miss_and_relaxes_after_stable_feedback(self):
        from .prefill_calibration import fit

        trained = fit([(6000, 0), (8000, 0)])
        self.assertIsNone(trained.limit(8500))
        self.assertIsNone(trained.limit(5900))
        self.assertEqual(trained.limit(6500), 0)
        changed = trained.observe(1)
        self.assertGreater(changed.limit(6500), changed.mean)
        self.assertEqual(trained.limit(6500), 0)
        calm = changed
        for _ in range(15):
            calm = calm.observe(0)
        self.assertLess(calm.limit(6500), changed.limit(6500))
        self.assertEqual(fit([(6000, 6200)]).limit(6000), 1)
        with self.assertRaises(ValueError):
            trained.observe(float("nan"))

    def test_calibration_is_frozen_before_scoring_later_requests(self):
        from .prefill_calibration import score, trained

        prior = trained()
        self.assertEqual((prior.low, prior.high), (5710, 26641))
        summaries = list(score(prior))
        self.assertEqual(
            [r["study"] for r in summaries], ["decisions", "hybrid", "native", "prefix"]
        )
        self.assertEqual(sum(r["n"] for r in summaries), 695)
        self.assertEqual(sum(r["changed"] for r in summaries), 4)
        self.assertEqual(trained(), prior)

    def test_switch_cost_is_included_and_the_decision_precedes_the_discount(self):
        from contextlib import chdir

        from .prefill_backtest import route
        from .prefill_calibration import ROOT, Estimate
        from .prefill_guard_table import load

        with chdir(ROOT / "docs/guarded-prefill"):
            rows = [r for r in load() if r["kind"] == "long" and r["trial"] == 1]
        prior = Estimate(1, 30000, 0.25, 0.2)
        a = route(rows, [0.0] * 29, prior, "adaptive")
        b = route(rows, [1.0] * 29, prior, "adaptive")
        self.assertEqual(a[0]["choose0"], b[0]["choose0"])
        self.assertEqual(a[1]["choose0"], b[1]["choose0"])
        self.assertGreater(sum(x["choose0"] for x in a), sum(x["choose0"] for x in b))
        self.assertTrue(all(not r["choose0"] for r in a if r["unresolved"]))
        self.assertTrue(
            all(
                not r["choose0"]
                for r in route(rows, [0] * 29, Estimate(500, 1000, 0, 0), "adaptive")
            )
        )

    def test_all_followups_are_priced_once_per_size_without_rolling_sessions_together(
        self,
    ):
        from .prefill_backtest import report

        rows = list(report())
        history = [
            r for r in rows if r["mode"] == "transfer" and r["policy"] == "adaptive"
        ]
        self.assertEqual(len(history), 9)
        for kind in ("short", "long", "extended"):
            sample = [r for r in history if r["kind"] == kind]
            self.assertEqual(sum(r["requests"] - r["windows"] for r in sample), 695)
            self.assertTrue(all(r["tokens"] <= r["full_tokens"] for r in sample))
        self.assertTrue(
            any(
                r["compact"] > 0
                for r in rows
                if r["mode"] == "cold" and r["policy"] == "adaptive"
            )
        )

    def test_reused_plan_keeps_live_and_selected_text_and_stops_on_revoke(self):
        from .prefill_calibration import Estimate
        from .prefill_fast import Planner
        from .prefill_guard_replay import fixture, host
        from .prefill_live import SEALS, TASKS

        owner = host("long")
        planner = Planner(owner)
        estimate = Estimate(1, 30000, 0, 0)
        seen = []
        for i in (8, 10):
            raw = fixture(TASKS[i], "long", 1)
            self.assertTrue(planner.send(raw, estimate, seen.append))
            self.assertEqual(seen[-1]["input"][20]["content"], TASKS[i].prompt)
            self.assertIn(SEALS[3], seen[-1]["input"][-1]["output"][0]["text"])
            self.assertIn(SEALS[-1], seen[-1]["input"][22]["output"])
        self.assertEqual(planner.folds, 1)
        owner.authority.revoke()
        with self.assertRaises(PermissionError):
            planner.send(raw, estimate, seen.append)
        self.assertEqual(len(seen), 2)

    def test_no_compact_quote_when_even_zero_size_would_lose_or_history_is_ambiguous(
        self,
    ):
        from .prefill_calibration import trained
        from .prefill_fast import Planner
        from .prefill_guard_cases import NEW
        from .prefill_guard_replay import fixture, host
        from .prefill_live import TASKS

        p = Planner(host("long"))
        for task in (NEW[12], TASKS[8]):
            self.assertFalse(
                p.send(fixture(task, "long", 1), trained(), lambda r: None)
            )
        self.assertEqual((p.quotes, p.folds), (1, 0))
        raw = fixture(TASKS[8], "long", 1)
        raw["input"][-1]["output"] += " fresh edition"
        with self.assertRaises(ValueError):
            p.send(raw, trained(), lambda _: None)

    def test_two_paths_agree_even_when_compaction_is_active(self):
        from .prefill_calibration import Estimate
        from .prefill_guard_cases import REGRESSION
        from .prefill_timing import compare

        rows = compare("long", 1, REGRESSION[:4], Estimate(1, 30000, 0, 0), [0] * 3)
        self.assertEqual(rows["compact"], 4)
        self.assertEqual(rows["reuse_folds"], 1)
        self.assertEqual(rows["fresh_folds"], 4)
        self.assertLess(rows["reuse_quotes"], rows["fresh_quotes"])

    def test_hindsight_bound_counts_switch_loss_and_full_only_questions(self):
        from .prefill_backtest import best_cost

        a = {
            "q": 1,
            "full_in": 100,
            "new_in": 70,
            "full_block": 0,
            "new_block": 0,
            "unresolved": 0,
            "answer": 10,
        }
        b = dict(a, q=2, full_block=90, new_block=40)
        c = dict(b, q=3, unresolved=1, new_in=0)
        # In hindsight all full costs 100+19+19 input equivalents.
        self.assertAlmostEqual(best_cost([a, b, c]), (138 * 5 + 30 * 30) / 1e6)
        # A fresh archive cannot inherit the previous discount.
        self.assertAlmostEqual(best_cost([a, b, c, a]), (208 * 5 + 40 * 30) / 1e6)

    def test_rounded_prefix_sensitivity_uses_same_shares_and_separate_block_sizes(self):
        from .prefill_backtest import route
        from .prefill_calibration import Estimate

        row = {
            "full_prefix": 6000,
            "new_prefix": 2200,
            "unresolved": 0,
            "full_in": 8000,
            "new_in": 4000,
        }
        trial = route(
            [row, row], [0.5], Estimate(5000, 30000, 0.5, 0), "adaptive", rounded=True
        )
        self.assertEqual(trial[1]["full_block"], 1920)
        self.assertEqual(trial[1]["new_block"], 896)
        self.assertNotIn("full_block", row)
