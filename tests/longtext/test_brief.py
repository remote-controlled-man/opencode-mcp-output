import unittest

from .brief_cli import NAME
from .brief_meter import charge, clean
from .catalog_run import length
from .demand import ENCODERS


class Counting(unittest.TestCase):
    def test_remove_only_reader_pairs(self):
        f = {
            "input": [
                {"type": "message", "role": "user", "content": "hello"},
                {"type": "function_call", "call_id": "x", "name": NAME},
                {"type": "function_call_output", "call_id": "x", "output": "old"},
                {"type": "function_call", "call_id": "y", "name": "source"},
                {"type": "function_call_output", "call_id": "y", "output": "data"},
            ],
            "tools": [{"name": NAME}, {"name": "source"}],
        }
        result = clean(f)
        self.assertEqual(result["input"], f["input"][:1] + f["input"][3:])
        self.assertEqual(result["tools"], [{"name": "source"}])
        for key, enc in ENCODERS.items():
            self.assertEqual(charge(f, key), length(f, enc))
        self.assertEqual(len(f["input"]), 5)

    def test_unique_stress(self):
        from .brief_cli import changes

        self.assertEqual(changes(1, 1), ([], []))
        self.assertEqual(changes(12, 4), ([9, 2], []))
        self.assertEqual(changes(35, 1), ([], [NAME]))
        self.assertEqual(changes(40, 2), (["invalid-snapshot", 30], []))


class Grouping(unittest.TestCase):
    def test_known_candidates_and_serial_dependencies(self):
        from .brief_cli import partition_reads

        reads = [-1, 30, -1, 29, -1, 21]
        for width, sizes in [
            (0, [1] * 6),
            (1, [1] * 6),
            (2, [2, 2, 2]),
            (3, [3, 3]),
            (6, [6]),
            (2211, [2, 2, 1, 1]),
            (21111, [2, 1, 1, 1, 1]),
        ]:
            batches = partition_reads(reads, width)
            self.assertEqual(list(map(len, batches)), sizes)
            self.assertEqual([item for batch in batches for item in batch], reads)
            self.assertEqual(partition_reads([], width), [])
        with self.assertRaises(ValueError):
            partition_reads(reads[:4], 2211)
        with self.assertRaises(ValueError):
            partition_reads(reads, 7)
