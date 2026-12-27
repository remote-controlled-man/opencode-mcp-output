import unittest

from .delta_check import decode


class Decode(unittest.TestCase):
    def test_restoring_an_original_requires_correct_anchor_and_digest(self):
        import base64
        import hashlib

        expected = "前🧭后"
        tag = (
            base64.urlsafe_b64encode(hashlib.sha256(expected.encode()).digest())
            .decode()
            .rstrip("=")
        )
        patch = {"from": "a", "sha256": tag, "splice": [1, 1, "🧭"]}
        self.assertEqual(decode("前x后", patch), expected)
        for bad in [
            {**patch, "sha256": "corrupt"},
            {**patch, "splice": [1, -1, "🧭"]},
            {**patch, "splice": [True, 1, "🧭"]},
        ]:
            with self.assertRaises(ValueError):
                decode("前x后", bad)
        with self.assertRaises(ValueError):
            decode(None, patch)

    def test_authorization_cannot_be_inherited_from_a_different_path(self):
        from .delta_check import anchor

        bases = {"id": ("read", "one", "value")}
        self.assertEqual(anchor(bases, "id", ("read", "one")), "value")
        for tag, identity in [
            ("absent", ("read", "one")),
            ("id", ("read", "two")),
            ("id", ("other", "one")),
        ]:
            with self.assertRaises(ValueError):
                anchor(bases, tag, identity)

    def test_classify_real_layout_drift_without_ignoring_other_fields(self):
        from .delta_table import transition

        def doc(x, text="I", score=1):
            return {
                "lines": [{"bbox": {"min_x": x}, "text": text, "confidence": score}],
                "full_text": text,
            }

        first = doc(1)
        self.assertEqual(transition(None, first), "initial")
        self.assertEqual(transition(first, doc(1)), "stable")
        self.assertEqual(transition(first, doc(2)), "boxes")
        self.assertEqual(transition(first, doc(2, score=0.9)), "metadata")
        self.assertEqual(transition(first, doc(2, "l")), "text")
        self.assertEqual(first, doc(1))

    def test_receiver_reconstructs_without_raw_history_or_hidden_delta_ids(self):
        import json

        from .delta_check import unpack

        full = {}
        key = ("fetch", "one")
        self.assertEqual(unpack(full, "a", key, "abc", []), ("abc", "original"))
        patch = {
            "from": "a",
            "splice": [1, 1, "b"],
            "sha256": "ungWv48Bz-pBQUDeXa4iI7ADYaOWF3qctBD_YfIAFa0",
        }
        self.assertEqual(
            unpack(full, "b", key, json.dumps(patch), []), ("abc", "splice")
        )
        self.assertNotIn("b", full)
        for invalid in ({**patch, "from": "b"}, {**patch, "sha256": "bad"}):
            with self.assertRaises(ValueError):
                unpack(full, "c", key, json.dumps(invalid), [])
        with self.assertRaises(ValueError):
            unpack(full, "c", ("fetch", "two"), json.dumps(patch), [])

    def test_ocr_row_map_restores_repeated_rows_and_literal_text_independently(self):
        import base64
        import hashlib
        import json

        def doc(lines):
            return {
                "line_count": len(lines),
                "lines": [
                    {
                        "text": s,
                        "bbox": {"min_x": x, "min_y": 2, "width": 3, "height": 4},
                    }
                    for x, s in enumerate(lines)
                ],
                "full_text": "\n".join(lines),
            }

        base = json.dumps(doc(["old"]))
        obj = doc(["old", "新", "old"])
        target = json.dumps(obj, indent=2, ensure_ascii=False)
        patch = {
            "from": "a",
            "rows": [0, "新", 0],
            "box": {"min_x": [0, 1, 2], "min_y": 2, "width": 3, "height": 4},
            "key_order": [list(obj), ["text", "bbox"], list(obj["lines"][0]["bbox"])],
            "sha256": base64.urlsafe_b64encode(hashlib.sha256(target.encode()).digest())
            .decode()
            .rstrip("="),
        }
        self.assertEqual(decode(base, patch), target)
        for index in [False, -1, 1]:
            with self.assertRaises(ValueError):
                decode(base, dict(patch, rows=[index, "新", 0]))
