import unittest


class TermsTests(unittest.TestCase):
    def test_explicit_source_and_active_fields_both_limit_early_sharing(self):
        from .terms_table import simulate

        row = {"q": 3}
        for i in "12":
            for k, v in {
                "level": "high",
                "source": "stable",
                "argsOK": 1,
                "format": 0,
                "simple": 1,
                "standing": 1,
                "contract": 1,
                "held": 0,
                "ever": 1,
                "f": 1000,
                "g": 300,
                "r": 1011,
                "need": 0,
            }.items():
                row[k + i] = v
        named = dict(row, source1="named")
        self.assertEqual(simulate([row], "terms")[0]["pair"], "01")
        self.assertEqual(simulate([named], "terms")[0]["pair"], "11")
        self.assertEqual(simulate([named], "sticky")[0]["pair"], "00")
        self.assertEqual(
            simulate([dict(named, held1=1, held2=1)], "terms")[0]["pair"], "00"
        )
        self.assertEqual(simulate([named], "post_terms")[0]["pair"], "01")

    def test_paired_field_tasks_include_active_changes_and_recovery(self):
        from .source_cases import LANG
        from .source_cases import task as previous
        from .terms_cases import NEW, task

        seen = {
            previous(a, t, q)[0].casefold()
            for a in LANG
            for t in (1, 2, 3)
            for q in range(3, 17)
        }
        for a in NEW:
            for t in (1, 2, 3):
                session = [task(a, t, q) for q in range(3, 17)]
                labels = {r[3] for r in session}
                self.assertTrue({"cancel", "resumed", "held"} <= labels)
                for q, (text, front, after, label) in enumerate(session, 3):
                    self.assertNotIn(text.casefold(), seen)
                    seen.add(text.casefold())
                    self.assertEqual(
                        (front, after), task(a.replace("_z", "_e"), t, q)[1:3]
                    )
                    self.assertEqual(front, 0)
                    if label == "resumed":
                        self.assertEqual(after, 0)
