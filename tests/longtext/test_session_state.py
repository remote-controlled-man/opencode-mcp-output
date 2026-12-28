import unittest

from .session_probe import Transcript


class SessionTests(unittest.TestCase):
    def test_rebuild_delta_and_expire_the_previous_id(self):
        history = [{"role": "user", "content": "Current document"}]
        call = {"type": "function_call", "call_id": "c1", "arguments": "{}"}
        result = {"type": "function_call_output", "call_id": "c1", "output": "甲"}
        trace = Transcript()
        trace.accept({"input": history}, "a", call)
        packet = {"input": [result], "previous_response_id": "a"}
        self.assertEqual(trace.accept(packet, "b", {}), history + [call, result])
        with self.assertRaises(ValueError):
            trace.accept(packet, "c", {})
        with self.assertRaises(ValueError):
            Transcript().accept(packet, "d", {})

    def test_continuation_charges_the_entire_context_even_on_a_hit(self):
        from .session_table import net

        # Baseline 1000 input, 10 output. Compact 400, then 500 + 600.
        # New calls add 20 output. The 900 repeated inputs can get 90% off.
        r = {
            "full": 1000,
            "output": 10,
            "initial": 400,
            "extra": 20,
            "inputs": 1100,
            "prefix": 900,
            "baseline_match": 800,
            "initial_match": 300,
        }
        self.assertEqual(net(r, 0, False), -620)
        self.assertEqual(net(r, 100, False), 190)
        self.assertEqual(net(r, 100, True), -260)

    def test_reset_replays_verified_originals_and_rechecks_the_live_grant(self):
        from .session_frames import Lane
        from .test_continuation import candidate, fixture

        owner, source, full = fixture()
        sent = []
        lane = Lane(owner, full, candidate(full), ["b", "c"], sent.append)
        with self.assertRaises(PermissionError):
            lane.read("foreign", "b")
        lane.read(lane.parent, "b")
        self.assertEqual(len(sent[-1]["input"]), 1)
        lane.read(lane.parent, "c", reconnect=True)
        self.assertNotIn("previous_response_id", sent[-1])
        self.assertEqual(len(sent[-1]["input"]), len(full["input"]) + 4)
        self.assertEqual(sent[-1]["input"][-1]["output"], "原文c")
        for reconnect in (True, False):
            owner, source, full = fixture()
            lane = Lane(owner, full, candidate(full), ["b", "c"], sent.append)
            lane.read(lane.parent, "b")
            source.replace(None)
            count = len(sent)
            with self.assertRaises(PermissionError):
                lane.read(lane.parent, "c", reconnect=reconnect)
            self.assertEqual(len(sent), count)

    def test_missing_response_counts_failed_upload_and_complete_retry(self):
        from .session_table import replay

        row = {
            "full": 1000,
            "initial": 400,
            "baseline_match": 0,
            "initial_match": 0,
            "first_bytes": 1200,
            "base_bytes": 2800,
            "output": 10,
            "title": 0,
            "reads": [(500, 10, 110, 1500, 50), (600, 10, 120, 1800, 60)],
        }
        cold = replay(row, 2, False)
        lost = replay(row, 2, True)
        self.assertEqual(cold["inputs"], 1100)
        self.assertEqual(cold["upload"], 1430)
        self.assertEqual(cold["prefix"], 900)
        self.assertEqual(lost["prefix"], 400)
        self.assertEqual(lost["upload"], 3230)
        self.assertEqual(lost["down"], 258)
        self.assertEqual(lost["steps"], 3)

    def test_later_variant_edits_cannot_change_previous_prefix(self):
        from copy import deepcopy

        from .session_frames import measure

        def sample():
            return {
                "input": [
                    {"role": "user", "content": [{"text": "one stable request"}]}
                ],
                "tools": [],
                "store": False,
            }

        previous = {}
        row = {"f": 100, "arm": "a", "trial": 1, "series": "base"}
        raw = sample()
        measure(row, raw, None, [], None, previous)
        raw["input"][0]["content"][0]["text"] = "other task"
        # A new capture has the original content in both policies.
        second = deepcopy(row)
        measure(second, sample(), None, [], None, previous)
        self.assertEqual(second["baseline_match"], row["initial"] - 2)
        self.assertEqual(second["initial_match"], row["initial"] - 2)
