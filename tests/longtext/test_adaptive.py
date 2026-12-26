import unittest

from .adaptive import Gate


class GateTests(unittest.TestCase):
    def test_observed_misses_change_the_choice(self):
        gate = Gate("auto")
        # Savings of 32,000 cover one extra request but not two.
        self.assertTrue(gate.choose(36000, 20000))
        gate.observe(1800, True, 2, 48500, -16500)
        self.assertFalse(gate.choose(36000, 20000))
        for _ in range(12):
            gate.observe(1800, False, 0, 0, 0)
        self.assertFalse(gate.choose(36000, 20000))
        self.assertTrue(gate.choose(88000, 20000))
        self.assertFalse(Gate("protected").choose(36000, 20000))

    def test_replay_counts_an_error_then_the_correction(self):
        from .brief_cli import NAME
        from .brief_meter import plan

        host = {"tools": [{"name": NAME}], "input": []}
        result = {"type": "function_call_output", "output": "raw", "call_id": "a"}
        pair = [host, dict(host, input=[result])]
        request, reads = plan(
            pair,
            3,
            0,
            {},
            [result],
            {"a": '{"snapshot":true,"ref":"ABC"}'},
            False,
            wanted=[-1, 1],
        )
        self.assertEqual(reads, [-1, 1])
        self.assertEqual(request[2]["input"][-1]["output"], "Snapshot unavailable")
        self.assertEqual(request[3]["input"][-1]["output"], "raw")
        self.assertEqual(len(request), 4)

    def test_optional_third_reserve_is_not_free(self):
        self.assertTrue(Gate("protected").choose(46000, 20000))
        self.assertFalse(Gate("three").choose(46000, 20000))
