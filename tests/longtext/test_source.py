import unittest


class SourceTests(unittest.TestCase):
    def test_source_change_can_first_occur_after_a_stable_run(self):
        from .source_cases import task

        for t, start in enumerate((6, 9, 12), 1):
            for q in range(1, 17):
                item = task("source_defer", t, q)
                self.assertEqual(item[0], task("source_steadyid", t, q)[0])
                self.assertEqual(item[1:3], (int(q >= start), 0))

    def test_new_sentences_are_distinct_and_include_historical_controls(self):
        from .blind_bank import BANK as blind
        from .owner_cases import BANK
        from .scope_bank import BANK as scope
        from .source_cases import LANG, task
        from .split_bank import BANK as split

        seen = {
            s.casefold()
            for block in (BANK, *blind.values(), *split.values(), *scope.values())
            for part in block
            for _, zh, en in part
            for s in (zh, en)
        }
        for arm in LANG:
            for t in (1, 2, 3):
                labels = set()
                for q in range(3, 17):
                    text, b, a, group = task(arm, t, q)
                    self.assertNotIn(text.casefold(), seen)
                    seen.add(text.casefold())
                    self.assertEqual(bool(b or a), group in ("D", "O"))
                    labels.add(group)
                self.assertTrue({"C", "F", "O" if arm.endswith("i") else "D"} <= labels)

    def test_permission_fixture_names_actual_target_for_each_resource(self):
        from .source_cases import task

        for q in range(1, 10):
            expected = "two" if q in (4, 5, 6, 8) else "one"
            self.assertIn(expected, task("source_access", 1, q)[0])

    def test_only_known_or_stable_sources_get_both_phases(self):
        from .source_table import simulate

        row = {"q": 3}
        for i in ("1", "2"):
            for k, v in {
                "level": "high",
                "argsOK": 1,
                "source": "unknown",
                "format": 1,
                "simple": 0,
                "standing": 0,
                "contract": 0,
                "f": 1000,
                "g": 100,
                "r": 1011,
                "need": 0,
            }.items():
                row[k + i] = v
        self.assertEqual(simulate([row], "source")[0]["pair"], "01")
        stable = dict(row, source1="stable")
        self.assertEqual(simulate([stable], "source")[0]["pair"], "11")
        self.assertEqual(simulate([stable], "explicit")[0]["pair"], "01")
        self.assertEqual(simulate([stable], "noformat")[0]["pair"], "00")
        self.assertEqual(
            simulate([dict(stable, contract2=1)], "source")[0]["pair"], "10"
        )

    def test_archive_separates_formatting_and_unseen_standing_rules(self):
        from .source_transfer import evidence

        flags = evidence(
            [
                [
                    "Put the current ID in parentheses.",
                    "A house rule for short answers.",
                    "Current ID.",
                ]
            ]
        )
        self.assertEqual(
            flags,
            [
                [
                    [False, False, True, False],
                    [False, False, False, False],
                    [True, False, False, True],
                ]
            ],
        )
