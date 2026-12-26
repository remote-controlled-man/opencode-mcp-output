import unittest


class ScopeTests(unittest.TestCase):
    def test_prior_and_current_parameters_are_distinct(self):
        from .scope_cases import task

        self.assertEqual(
            [task("scope_turn", 1, q)[1:3] for q in range(4, 9)],
            [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)],
        )

    def test_new_prompts_are_disjoint_and_cover_roles(self):
        from .blind_bank import BANK as old
        from .owner_cases import BANK
        from .scope_cases import LANG, task
        from .split_bank import BANK as last

        seen = {
            text.casefold()
            for block in (BANK, *old.values(), *last.values())
            for part in block
            for _, zh, en in part
            for text in (zh, en)
        }
        n = 0
        for arm in LANG:
            for trial in range(1, 4):
                roles = set()
                for q in range(3, 17):
                    text, before, after, group = task(arm, trial, q)
                    self.assertNotIn(text.casefold(), seen)
                    seen.add(text.casefold())
                    roles.add(group)
                    self.assertEqual(bool(before or after), group != "C")
                    n += 1
                self.assertEqual(roles, set("RFOC"))
        self.assertEqual(n, 168)

    def test_replay_cannot_read_future_options_or_escape_a_persistent_rule(self):
        from .scope_table import simulate

        row = {
            "q": 3,
            "level1": "high",
            "level2": "high",
            "f1": 500,
            "f2": 600,
            "g1": 80,
            "g2": 100,
            "r1": 511,
            "r2": 611,
            "need1": 0,
            "need2": 1,
            "taskOK1": 1,
            "taskOK2": 1,
            "standing1": 0,
            "standing2": 0,
            "argsOK1": 1,
            "argsOK2": 0,
        }
        self.assertEqual(simulate([row], "scope")[0]["pair"], "10")
        self.assertEqual(simulate([row], "split")[0]["net"], -431)
        self.assertEqual(
            simulate([dict(row, standing1=1, standing2=1)], "scope")[0]["pair"], "00"
        )

    def test_filter_and_output_field_depend_on_prior_rows(self):
        from .scope_work import project

        old = "Coastal transit report. At pier A, the departure record lists 12 units. At pier B, the departure record lists 18 units."
        now = "At pier J, the departure record lists 15 units. At pier K, the departure record lists 17 units."
        self.assertEqual(project(old, now, 1), (True, 15, "id", ["K"]))
        self.assertEqual(project(old, now, 2), (False, 15, "units", [17]))

    def test_prior_ledger_only_uses_visible_instructions(self):
        from .scope_transfer import evidence

        self.assertEqual(
            evidence([["Current ID.", "From now on use the first ID.", "Current ID."]]),
            [[[True, False], [False, False], [True, True]]],
        )
