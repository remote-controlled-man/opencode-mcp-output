import unittest

from .test_continuation import candidate, fixture


class StableTests(unittest.TestCase):
    def test_batch_at_tail_preserves_archive_and_live_result(self):
        from .stable_batch import Stage

        owner, _, raw = fixture()
        raw.update(store=False, tools=[{"type": "function", "name": "fetch_fetch"}])
        packet = candidate(raw)
        stage = Stage(owner, raw, packet, ["b", "c"])
        sent = []
        stage.send([], sent.append)
        Stage(owner, raw, packet, ["b", "c"]).send(["c", "b"], sent.append)
        before, after = sent
        self.assertEqual(before["tools"], after["tools"])
        self.assertEqual(before["input"], packet["input"])
        self.assertEqual(after["input"][:-2], before["input"])
        self.assertEqual(after["input"][-3]["output"], "原文now")
        self.assertEqual(
            [x["text"] for x in after["input"][-1]["output"]], ["原文c", "原文b"]
        )
        self.assertEqual(after["input"][-1]["call_id"], after["input"][-2]["call_id"])

    def test_late_batch_is_atomic_and_scoped_to_one_open_stage(self):
        from .stable_batch import Stage

        owner, source, raw = fixture()
        raw.update(store=False, tools=[{"type": "function", "name": "fetch_fetch"}])
        stage = Stage(owner, raw, candidate(raw), ["b", "c"])
        sent = []
        ticket = stage.send(["b"], sent.append)
        for key, ids in (
            ("foreign", ["c"]),
            (ticket, ["c", "now"]),
            (ticket, ["b"]),
            (ticket, ["c", "c"]),
            (ticket, ["c", "unknown"]),
            (ticket, []),
        ):
            with self.assertRaises(PermissionError):
                stage.repair(key, ids, sent.append)
        self.assertEqual(len(sent), 1)
        stage.repair(ticket, ["c"], sent.append)
        self.assertEqual(sent[1]["input"][:-2], sent[0]["input"])
        with self.assertRaises(PermissionError):
            stage.repair(ticket, ["c"], sent.append)
        other = Stage(owner, raw, candidate(raw), ["b", "c"])
        key = other.send([], sent.append)
        source.replace(None)
        with self.assertRaises(PermissionError):
            other.repair(key, ["c"], sent.append)
        with self.assertRaises(PermissionError):
            other.restart(sent.append)
        self.assertEqual(len(sent), 3)

    def test_archive_rejects_rewritten_history_and_tool_drift(self):
        from copy import deepcopy

        from .stable_batch import Archive

        _, _, raw = fixture()
        previous = candidate(raw)
        archive = Archive()
        archive.accept(previous)
        later = deepcopy(previous)
        later["input"].append({"type": "message", "role": "user", "content": "next"})
        archive.accept(later)
        for field in ("tools", "input"):
            bad = deepcopy(later)
            if field == "tools":
                bad["tools"].append({"name": "foreign"})
            else:
                bad["input"][2]["output"] = "stale"
            with self.assertRaises(ValueError):
                archive.accept(bad)
        archive.accept(later)

    def test_a_sequential_retry_replays_the_previous_body(self):
        from .brief_meter import charge
        from .inline_capture import LABEL
        from .stable_batch import Stage
        from .stable_frames import prices

        owner, _, raw = fixture()
        raw.update(
            store=False,
            model="fixture",
            tools=[{"type": "function", "name": "fetch_fetch"}],
        )
        stage = Stage(owner, raw, candidate(raw), ["b", "c"])
        packets = []
        key = stage.send([], packets.append)
        stage.repair(key, ["b", "c"], packets.append)
        totals = prices(packets[0], ["b", "c"], stage.window.outputs, packets[1])
        self.assertEqual(totals["batch"][0], charge(packets[-1], LABEL))
        self.assertGreater(
            totals["serial"][0], totals["batch"][0] + charge(packets[0], LABEL)
        )
        self.assertGreater(totals["serial"][2], totals["batch"][2])
        self.assertGreater(totals["serial"][3], totals["batch"][3])

    def test_check_archive_before_dispatch_and_never_reuse_after_regrant(self):
        from .stable_batch import Archive, Stage

        owner, source, raw = fixture()
        raw.update(store=False, tools=[{"type": "function", "name": "fetch_fetch"}])
        archive = Archive()
        sent = []
        stage = Stage(owner, raw, candidate(raw), ["b", "c"])
        stage.send([], sent.append, archive=archive)
        source.replace(fixture()[0].authority)
        with self.assertRaises(PermissionError):
            stage.repair(stage.window.ident, ["b"], sent.append)
        owner = fixture()[0]
        raw["input"][0]["content"] = "changed"
        later = Stage(owner, raw, candidate(raw), ["b", "c"])
        with self.assertRaises(ValueError):
            later.send([], sent.append, archive=archive)
        self.assertEqual(len(sent), 1)

    def test_equal_cache_coverage_and_recovery_count_every_call(self):
        from .stable_table import price, replay

        row = {
            "output": 10,
            "width": 6,
            "eligible": 1,
            "sealed": (400, 300, 900, 200),
            "batch": (700, 398, 25, 1500, 110),
            "restart": (1000, 100, 7, 2000, 50),
        }
        result = replay(row, "sealed", "miss")
        self.assertEqual(
            (result["inputs"], result["prefix"], result["outputs"]), (2100, 698, 42)
        )
        self.assertEqual(
            (result["upload"], result["down"], result["steps"]), (4400, 160, 2)
        )
        self.assertAlmostEqual(price(result, 50), 2100 - 0.45 * 698 + 6 * 42)

    def test_native_plan_checks_page_order_and_never_reuses_a_previous_ref(self):
        from .stable_native import selection

        pages = [{"text": "a"}, {"text": "b"}]
        self.assertEqual(
            selection("batch", pages, [{"ref": "new"}]),
            {"ref": "new", "path": [{"path": "/pages/0"}, {"path": "/pages/1"}]},
        )
        self.assertIsNone(selection("batch", pages, [{"ref": "new"}, pages]))
        with self.assertRaises(ValueError):
            selection("batch", pages, [{"ref": "new"}, pages[::-1]])

    def test_sparse_misses_are_a_subset_of_late_batches(self):
        from .stable_table import mixture

        # Of 100 possible batches, 90 never happen, 9 finish and 1 needs a replay.
        self.assertEqual(mixture(100, 200, 500, 10, 10), 113)
        self.assertEqual(mixture(100, 200, 500, 0, 100), 100)
        with self.assertRaises(ValueError):
            mixture(100, 200, 500, 101, 10)
