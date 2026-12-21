import json
import unittest
from pathlib import Path

from .cost import compare, measure


class TokenAccounting(unittest.TestCase):
    def test_exact_string_values_only(self):
        payload = json.dumps({"nested": ["abc", {"text": 'she said "yes"'}]})
        fields = ["abc", "ab", "text", 'she said "yes"', payload]
        # One unit per character isolates the matching rule from the tokenizer.
        self.assertEqual(measure(fields, len), (sum(map(len, fields)), 17))

    def test_non_json_and_standalone_repeats(self):
        self.assertEqual(measure(["Hello", "Hello", "{"], len), (11, 0))

    def test_real_pairs_are_complete_and_comparable(self):
        path = Path(__file__).resolve().parents[1] / "evidence/real-tools.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(compare(rows, len)), 13)
        with self.assertRaises(ValueError):
            compare(rows[:-1], len)
        with self.assertRaises(ValueError):
            compare(rows + [rows[0]], len)
        rows[0]["replies"][0]["result"]["content"][0]["text"] = "different"
        with self.assertRaises(ValueError):
            compare(rows, len)

    def test_deduplication_records_and_unexpected_changes(self):
        from .cost import savings

        root = Path(__file__).resolve().parents[1] / "evidence"
        rows = json.loads((root / "real-tools.json").read_text(encoding="utf-8"))
        records = json.loads((root / "deduplication.json").read_text(encoding="utf-8"))
        results = savings(rows, records, len)
        self.assertEqual(len(results), 13)
        self.assertEqual(sum(saved > 0 for _, _, _, _, saved in results), 5)
        self.assertEqual(sum(saved == 0 for _, _, _, _, saved in results), 8)
        for invalid in (records[:-1], records + [records[0]]):
            with self.assertRaises(ValueError):
                savings(rows, invalid, len)
        for field in ("replies_sha256", "before_sha256", "after_sha256", "removed"):
            bad = {**records[0], field: [1] if field == "removed" else "changed"}
            with self.subTest(field=field), self.assertRaises(ValueError):
                savings(rows, [bad, *records[1:]], len)
