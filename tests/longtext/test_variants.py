import unittest

from .variants import sample


class Samples(unittest.TestCase):
    def test_timestamp_and_revision_are_independent(self):
        a = sample("web_clock", 1, 1)
        b = sample("web_clock", 1, 2)
        self.assertNotEqual(a, b)
        self.assertIn("713", a)
        self.assertIn("713", b)
        self.assertIn("835", sample("web_clock", 1, 5))
        self.assertIn("713", sample("web_clock", 1, 9))
        self.assertNotEqual(a, sample("web_clock", 2, 1))

    def test_current_ocr_body_not_decimal_digits_in_boxes(self):
        from .variants import verify

        data = {
            "full_text": "Field notes 713. Archive note 924.",
            "bbox": {"min_x": 0.01835},
        }
        verify("json_revision", 1, data)
        with self.assertRaises(ValueError):
            verify("json_revision", 5, data)
        with self.assertRaises(ValueError):
            verify("web_clock", 2, "Field notes 713. Bulletin 301. Archive note 924.")

    def test_delta_cases_are_distinct(self):
        from .variants import sample, verify

        self.assertEqual(sample("json_shift", 1, 1), sample("json_shift", 1, 7))
        self.assertIn("🧭", sample("web_unicode", 1, 2))
        self.assertNotEqual(sample("web_whole", 1, 1), sample("web_whole", 1, 2))
        verify("web_unicode", 2, sample("web_unicode", 1, 2))
        with self.assertRaises(ValueError):
            verify("web_unicode", 3, sample("web_unicode", 1, 2))
