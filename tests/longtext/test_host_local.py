import unittest


class HostTests(unittest.TestCase):
    def test_delivery_gets_only_the_plain_task_not_the_demand(self):
        from .recovery_cases import host_order, host_task

        clean = host_order("source_clear", 1, 14)
        self.assertEqual(clean, host_order("source_front", 1, 14))
        self.assertEqual(clean, host_order("source_wrong", 1, 14))
        self.assertEqual(clean["history"], "none")
        self.assertEqual(set(clean), {"turn", "task", "history"})
        self.assertEqual(clean["turn"], 14)
        self.assertEqual(clean["task"], "From one, Extract the current document code.")
        self.assertEqual(host_order("source_hidden", 1, 14)["history"], "unknown")
        self.assertEqual(
            host_task("source_front", 1, 14), (clean["task"], 1, 0, "first")
        )

    def test_new_documents_are_longer_and_still_reach_the_archive_marker(self):
        from .variants import sample, verify

        for t in (1, 2, 3):
            for old, new in (("web_clock", "web_long"), ("json_shift", "json_long")):
                text = sample(new, t, 6)
                self.assertGreater(len(text), len(sample(old, 3, 6)))
                self.assertNotEqual(
                    text.splitlines()[0], sample(old, t, 6).splitlines()[0]
                )
                self.assertLess(len(text), 4800)
                verify(new, 6, text if new == "web_long" else {"full_text": text})
            with self.assertRaises(ValueError):
                verify("web_long", 7, sample("web_long", t, 6))

    def test_replaying_markers_prices_the_retry_and_preserves_the_input(self):
        from .ceiling_table import cost, with_markers

        row = {"q": 1, "full": 2020}
        for i in "12":
            for key, value in {
                "history": "none",
                "source": "named",
                "level": "high",
                "blocked": 0,
                "held": 0,
                "argsOK": 1,
                "simple": 1,
                "format": 0,
                "f": 1000,
                "g": 300,
                "need": int(i == "1"),
                "r": 1011,
                "bare": 0,
                "marker": 4,
            }.items():
                row[key + i] = value
        base = cost([row], "cap5")[0]
        marked = cost(with_markers([row]), "cap5")[0]
        self.assertEqual(base["actual"], 2731)
        self.assertEqual(marked["actual"], 2743)
        self.assertEqual(marked["tags"], 8)
        self.assertEqual(marked["extra"], 1015)
        self.assertEqual(marked["full"], base["full"])
        self.assertEqual(row["r1"], 1011)

    def test_local_accounting_restores_only_the_expected_prefix_to_a_copy(self):
        from .host_local import marked_view

        msg = {
            "role": "user",
            "content": [{"type": "input_text", "text": "Same question"}],
        }
        original = {"input": [msg, {"type": "message", "role": "assistant"}, msg]}
        marked = marked_view(original, ["Same question", "history=none\nSame question"])
        self.assertEqual(marked["input"][0], msg)
        self.assertEqual(
            marked["input"][2]["content"][0]["text"], "history=none\nSame question"
        )
        self.assertEqual(original["input"][2]["content"][0]["text"], "Same question")
        with self.assertRaises(ValueError):
            marked_view(original, ["Another task", "Same question"])

    def test_wide_layout_uses_the_same_text_and_fresh_coordinates(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from .variants import make, sample

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for t in (1, 2, 3):
                self.assertEqual(sample("json_wide", t, 6), sample("json_long", t, 6))

            def picture(case, q):
                make(root, case, 3, q)
                return (root / "one.png").read_bytes()

            import fitz

            self.assertGreater(fitz.Pixmap(picture("json_long", 28)).width, 696 * 2.5)
            a = picture("json_wide", 1)
            self.assertNotEqual(a, picture("json_wide", 2))
            self.assertNotEqual(a, picture("json_long", 1))
            self.assertEqual(sample("json_spaced", 2, 20), sample("json_wide", 2, 20))
            self.assertNotEqual(picture("json_spaced", 20), picture("json_wide", 20))

    def test_new_profiles_keep_the_follow_up_separate(self):
        from .ceiling_table import groups, validate_local
        from .recovery_cases import host_task

        self.assertEqual(len(list(groups("local"))), 39)
        self.assertEqual(len(list(groups("wide"))), 6)
        self.assertTrue(all(k == "json_spaced" for _, k, _ in groups("wide")))
        row = {
            "arm": "source_clear",
            "q": "14",
            "trial": "1",
            "prompt": host_task("source_clear", 1, 14)[0],
        }
        for i in "12":
            row.update(
                {"bare" + i: 0, "history" + i: "none", "toll" + i: 0, "marker" + i: 4}
            )
        validate_local(row)
        for key, bad in [
            ("history2", "unknown"),
            ("toll1", 4),
            ("marker2", 0),
            ("prompt", "history=none\n" + row["prompt"]),
        ]:
            with self.assertRaises(ValueError):
                validate_local(dict(row, **{key: bad}))

    def test_recognition_is_separate_from_byte_exact_transport(self):
        from .host_local import recognition
        from .variants import sample

        source = sample("json_long", 1, 1)

        def result(text):
            return recognition("json_long", 1, 1, text)

        self.assertEqual(result(source.replace("24 units", "24\nunits")), (1, 1))
        self.assertEqual(result(source.replace("24 units", "21 units")), (0, 0))
        self.assertEqual(
            result(source.replace("Keep the original", "Copy the original")), (0, 1)
        )
