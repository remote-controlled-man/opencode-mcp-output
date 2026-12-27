import unittest

from .dependency_frames import instruction
from .dependency_table import replay


class DependencyTests(unittest.TestCase):
    def test_prompt_never_contains_hidden_need(self):
        for arm in ("source_front", "source_wrong"):
            for q in range(1, 29):
                self.assertEqual(
                    instruction(arm, 1, q, "base"),
                    instruction("source_clear", 1, q, "base"),
                )
        self.assertIn("最近2条", instruction("source_clear", 2, 12, "listed"))

    @staticmethod
    def row(**kw):
        return dict(
            {
                "q": 18,
                "stage": 1,
                "f": 1000,
                "first": 355,
                "one": 450,
                "two": 580,
                "links": 5,
                "ask": 14,
                "pair": 24,
                "next": 14,
                "added": 2,
                "why": "known",
                "expansion": 80,
                "guide": 25,
                "title": 22,
                "output": 10,
            },
            **kw,
        )

    def test_budget_equality_and_extra_send(self):
        a = replay([self.row()], "pair", {(18, 1)}, "together")
        self.assertEqual(
            (a["net"], a["extra"], a["control"], a["prefills"]), (40, 605, 24, 2)
        )
        self.assertEqual(a["actual"], 970)
        b = replay([self.row(first=356)], "pair", {(18, 1)}, "together")
        self.assertEqual((b["net"], b["retries"], b["shared"]), (0, 0, 0))

    def test_split_and_full_fallback_are_not_free(self):
        for pattern, second in [("split", 580), ("overflow", 1000)]:
            r = replay([self.row()], "pair", {(18, 1)}, pattern)
            expense = (
                450 + 15 + second + 15 if pattern == "split" else 580 + 25 + second + 15
            )
            self.assertEqual(
                (r["net"], r["extra"], r["retries"]), (645 - expense, expense, 2)
            )
            self.assertLess(r["low"], 0)
            safe = replay([self.row()], "insured", {(18, 1)}, pattern)
            self.assertEqual((safe["shared"], safe["net"]), (0, 0))

    def test_uncertainty_never_spends_credit(self):
        r = replay([self.row(), self.row(q=19, why="task")], "pair", set(), "together")
        self.assertEqual((r["shared"], r["net"], r["prefills"]), (1, 645, 2))

    def test_unexpected_demand_is_independent_of_planner_output(self):
        from .dependency_table import challenges

        rows = [self.row(q=q, stage=2, added=0) for q in (8, 10, 17, 27)]
        self.assertEqual(challenges(rows, "listed", 2), {(8, 2), (17, 2)})
        self.assertEqual(len(challenges(rows, "base", 2)), 4)

    def test_recompute_actual_worst_batch_or_full_return(self):
        from .dependency_table import ceilings

        self.assertEqual(ceilings(1000, 355, 2, [22, 95, 48, 130]), (485, 580))
        self.assertEqual(ceilings(1000, 355, 2, [22, 95]), (450, 1000))
        self.assertEqual(ceilings(1000, 355, 5, [22, 95, 48]), (450, 1000))
        with self.assertRaises(ValueError):
            ceilings(1000, 355, 1, [22, -95])
