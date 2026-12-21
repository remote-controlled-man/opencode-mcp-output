import unittest
from .account import cost


class Accounting(unittest.TestCase):
    def test_returned_history_schema_and_generated_calls_are_all_charged(self):
        # Each serialized item and generated string costs one unit.
        sample = {"context": [{"x": 10}, {"x": 11}, {"x": 12}], "reader": [{}],
                  "calls": [{"name": "execute", "input": "program"}, {"output": "view"},
                            {"name": "read", "arguments": "{}"}, {"output": "page"}]}
        self.assertEqual(cost(sample, "x", lambda _: 1),
                         (2, 2, 6, 4, 33, 45))  # Outputs are already inside history.
        self.assertEqual(cost(sample, "x", lambda _: 1, preview=True),
                         (1, 1, 2, 2, 21, 26))

    def test_records_cannot_drop_warnings_or_change_the_requested_page(self):
        from copy import deepcopy
        from .account import verify
        from .records import read_records

        rows = read_records("demand")
        verify(deepcopy(rows))
        for key, index, attr in (("pdf-limited.code.page.json", 1, "output"),
                                 ("pdf-one.direct.page.json", 2, "arguments"),
                                 ("ocr-en.direct.full.json", 3, "output"),
                                 ("ocr-zh.code.known-field.json", 1, "output")):
            bad = deepcopy(rows)
            bad[key]["calls"][index][attr] = "{}"
            with self.assertRaises(ValueError):
                verify(bad)

    def test_cli_uses_supplied_records_instead_of_the_published_run(self):
        import subprocess
        import sys
        import tempfile

        with tempfile.NamedTemporaryFile() as empty:
            proc = subprocess.run([sys.executable, "-B", "-m", "tests.longtext.account", empty.name],
                                  capture_output=True, text=True, timeout=30)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ocr-en.code.baseline.json", proc.stderr)
