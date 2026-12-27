import unittest


class Reserve(unittest.TestCase):
    def test_worst_batch_is_by_cost_not_by_position(self):
        from .batch_restore import worst

        self.assertEqual(worst([10, 400, 5, 90], 2), [1, 3])
        self.assertEqual(worst([10, 400, 5, 90], 4), [1, 3, 0, 2])
        for size in (0, -1, 7, True):
            with self.assertRaises(ValueError):
                worst([2] * 8, size)


class BatchCosts(unittest.TestCase):
    def setUp(self):
        self.row = {
            "f": 1000,
            "compact": 360,
            "repaired": 410,
            "maximum": 420,
            "guide": 0,
            "control": 10,
            "second": 10,
            "b2": 510,
            "max2": 575,
            "ask2": 16,
            "more2": 10,
            "maxask2": 16,
        }

    def test_a_terminal_pair_includes_the_entire_repeat_and_one_extra_reply(self):
        from .batch_restore import expense

        self.assertEqual(expense(self.row, 2, "batch", True), (360, 527, 16, 1))
        self.assertEqual(expense(self.row, 2, "batch", False), (360, 0, 0, 0))
        self.assertEqual(expense(self.row, 2, "local", True), (510, 0, 0, 0))
        self.assertEqual(expense(self.row, 2, "serial", True), (360, 1432, 20, 2))
        self.assertEqual(expense(self.row, 2, "spill", True), (360, 1538, 26, 2))
        self.assertEqual(expense(self.row, 2, "stress", False), (360, 592, 16, 1))

    def test_maximum_includes_the_control_budget_and_cannot_use_future_savings(self):
        from .batch_restore import replay

        row = dict(
            self.row,
            stage=1,
            q=1,
            output=1,
            title=0,
            history="none",
            source="named",
            level="high",
            blocked=0,
            held=0,
            argsOK=1,
            simple=1,
        )
        budget = replay([row], 2, "batch", {(1, 1)})
        self.assertEqual(
            (budget["net"], budget["actual"], budget["shared"]), (113, 888, 1)
        )
        self.assertEqual(replay([dict(row, max2=576)], 2, "batch", set())["shared"], 0)
        self.assertEqual(replay([row], 2, "insured", {(1, 1)})["shared"], 0)
        self.assertEqual(replay([dict(row, held=1)], 2, "batch", set())["shared"], 0)
        self.assertEqual(replay([row], 2, "spill", {(1, 1)})["net"], -898)

    def test_batch_guide_is_paid_on_every_compact_send_even_without_a_miss(self):
        from .batch_restore import expense

        row = dict(self.row, guide=12)
        self.assertEqual(expense(row, 2, "batch", False), (372, 0, 0, 0))
        self.assertEqual(expense(row, 2, "batch", True), (372, 539, 16, 1))
        self.assertEqual(expense(row, 2, "serial", True), (360, 1432, 20, 2))
        self.assertEqual(expense(row, 2, "local", True), (510, 0, 0, 0))

    def test_full_fallback_is_billed_once_and_drops_the_guide(self):
        from .batch_restore import expense

        row = dict(self.row, guide=15, b2=990)
        self.assertEqual(expense(row, 2, "spill", True), (375, 1017, 16, 1))

    def test_hidden_need_cannot_change_admission_or_charge_unshared_requests(self):
        from .batch_restore import replay

        row = dict(
            self.row,
            stage=1,
            q=1,
            output=1,
            title=0,
            history="none",
            source="named",
            level="high",
            blocked=0,
            held=0,
            argsOK=1,
            simple=1,
            guide=1,
        )
        for policy in ("batch", "stress", "spill"):
            result = replay([row], 2, policy, {(1, 1)})
            self.assertEqual(
                (result["shared"], result["actual"], result["extra"]), (0, 1001, 0)
            )

    def test_ledger_rejects_a_cheap_batch_labeled_as_the_worst(self):
        from .batch_restore import validate

        row = dict(
            self.row,
            arm="source_clear",
            trial=1,
            q=14,
            history="none",
            guide=25,
            links=7,
            deltas="10-20-30-40-50-60-70",
            maximum=430,
            repaired=370,
        )
        for k in (2, 4, 6):
            row.update(
                {
                    f"positions{k}": "-".join(map(str, range(k))),
                    f"largest{k}": "-".join(map(str, range(6, 6 - k, -1))),
                    f"b{k}": 360 + sum(range(10, 10 + 10 * k, 10)),
                    f"max{k}": 360 + sum(range(70, 70 - 10 * k, -10)),
                    f"ask{k}": 9,
                    f"maxask{k}": 9,
                    f"more{k}": 9,
                }
            )

        def parse(r):
            return validate({k: str(v) for k, v in r.items()})

        self.assertEqual(parse(row)["max2"], 490)
        with self.assertRaises(ValueError):
            parse(dict(row, largest2="0-1", max2=390))

        # The reported four-slot price is correct, but the second
        # historical slot selected by the earlier pair disappeared.
        with self.assertRaises(ValueError):
            parse(dict(row, positions4="0-2-3-4", b4=490))

    def test_two_partial_notices_bill_both_packets_even_within_the_cap(self):
        from .batch_restore import expense, replay

        row = dict(
            self.row,
            stage=1,
            q=1,
            output=1,
            title=0,
            history="none",
            source="named",
            level="high",
            blocked=0,
            held=0,
            argsOK=1,
            simple=1,
        )
        self.assertEqual(expense(row, 2, "split", True), (360, 942, 20, 2))
        self.assertEqual(replay([row], 2, "split", {(1, 1)})["net"], -302)
        self.assertEqual(replay([row], 2, "split_guard", {(1, 1)})["shared"], 0)
        four = dict(row, b4=600, ask4=30)
        self.assertEqual(expense(four, 4, "split", True), (360, 1144, 32, 2))
