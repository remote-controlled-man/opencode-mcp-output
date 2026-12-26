import unittest

from .adaptive import Gate


class DynamicReserve(unittest.TestCase):
    def test_cold_start_and_shock(self):
        g = Gate("budget_retry")
        self.assertFalse(g.choose(36000, 20000))
        self.assertEqual(g.reserve, 3)
        for expected in (3, 3, 2, 2):
            self.assertTrue(g.choose(60000, 20000))
            self.assertEqual(g.reserve, expected)
            g.observe(1000, True, 0, 0, 50000)
        self.assertTrue(g.choose(40000, 20000))
        self.assertEqual(g.reserve, 1)
        g.observe(1000, True, 2, 70000, -30000)
        self.assertTrue(g.choose(70000, 20000))
        self.assertEqual(g.reserve, 4)
        self.assertEqual(g.balance, 170000)

    def test_inline_keeps_one_matching_original_and_never_aliases_the_current_call(
        self,
    ):
        from .adaptive_run import share

        parts = []
        for n, value in enumerate(("ABC", "ABC", "ABC", "xyz", "ABC", "ABC")):
            parts.extend(
                (
                    {
                        "type": "function_call",
                        "name": "A" if n != 2 else "B",
                        "call_id": str(n),
                        "arguments": "new" if n == 4 else "old",
                    },
                    {
                        "type": "function_call_output",
                        "call_id": str(n),
                        "output": value * 500,
                    },
                )
            )
        before = {"input": parts}
        result = share(before, {str(n) for n in range(5)})
        self.assertEqual(result["input"][3]["output"], '{"identical_text_from":"0"}')
        self.assertEqual(result["input"][1], parts[1])
        self.assertEqual(result["input"][4:], parts[4:])
        self.assertEqual(parts[3]["output"], "ABC" * 500)

    def test_extra_margin_protects_the_first_large_burst(self):
        g = Gate("six_retry")
        self.assertFalse(g.choose(60000, 20000))
        self.assertEqual(g.reserve, 6)
        self.assertTrue(g.choose(90000, 20000))
