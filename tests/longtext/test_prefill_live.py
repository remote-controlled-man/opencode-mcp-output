import json
import unittest


def response(item):
    return {
        "status": "completed",
        "model": "gpt-5.5",
        "usage": {
            "input_tokens": 2100,
            "input_tokens_details": {"cached_tokens": 1024},
            "output_tokens": 26,
        },
        "output": [item],
    }


def action(ids):
    return response(
        {
            "type": "function_call",
            "name": "historical_originals",
            "arguments": json.dumps({"ids": ids}),
            "call_id": "call_fixture",
        }
    )


def answer(seals):
    return response(
        {
            "type": "message",
            "content": [{"type": "output_text", "text": json.dumps({"seals": seals})}],
        }
    )


class LiveTests(unittest.TestCase):
    def test_accepts_only_the_exact_synthetic_fetch_output_and_current_revision(self):
        from .prefill_live import PREFIX, accept, page

        url = "http://127.0.0.1:8223/one.html"
        text = f"{PREFIX}{url}:\n" + page(3)
        result = accept(url, 3, text)
        self.assertNotIn("127.0.0.1", result)
        self.assertIn("Edition 403", result)
        with self.assertRaises(ValueError):
            accept(url, 4, text)
        with self.assertRaises(ValueError):
            accept(url, 3, text + "hidden")

    def test_different_questions_reuse_the_same_six_scoped_sources(self):
        from .prefill_live import TASKS, frame

        full = frame(TASKS[0])
        other = frame(TASKS[1])
        self.assertEqual(full["input"][:-3], other["input"][:-3])
        self.assertEqual(
            [
                x["call_id"]
                for x in full["input"]
                if x["type"] == "function_call_output"
            ],
            [f"call_r{i}" for i in range(1, 7)],
        )
        self.assertIn("Edition 406", full["input"][-1]["output"])
        self.assertIs(full["store"], False)

    def test_no_target_values_in_opaque_packet_then_one_scoped_read(self):
        from .delivery import Authority, BoundOwner, GrantSource
        from .demand import wire
        from .prefill_live import SEALS, SOURCE, TASKS, run

        issuer = Authority([SOURCE])
        owner = BoundOwner(issuer, GrantSource(issuer))
        calls = []

        def send(pkt):
            calls.append(pkt)
            if len(calls) == 1:
                self.assertEqual(pkt["tool_choice"], "auto")
                self.assertNotIn(SEALS[3], wire(pkt))
                self.assertNotIn(SEALS[4], wire(pkt))
                return action(["call_r4", "call_r5"])
            self.assertIn(SEALS[3], wire(pkt))
            self.assertIn(SEALS[4], wire(pkt))
            self.assertEqual(pkt["tool_choice"], "none")
            return answer(SEALS[3:])

        result = run(TASKS[4], "selective", "group", owner, send)
        self.assertTrue(result["correct"])
        self.assertEqual(result["read"], [4, 5])
        self.assertEqual(len(calls), 2)

    def test_bad_tool_and_silent_revoke_cannot_dispatch_supplements(self):
        from .prefill_live import SOURCE, TASKS, Authority, BoundOwner, GrantSource, run

        for bad in (["call_r2", "call_r6"], ["call_r3", "call_r3"], ["foreign"]):
            issuer = Authority([SOURCE])
            owner = BoundOwner(issuer, GrantSource(issuer))
            calls = []

            def send(pkt, bad=bad, calls=calls):
                calls.append(pkt)
                return action(bad)

            result = run(TASKS[0], "selective", "test", owner, send)
            self.assertTrue(result["denied"])
            self.assertEqual(len(calls), 1)
        issuer.revoke()
        for mode in ("full", "selective"):
            with self.assertRaises(PermissionError):
                run(TASKS[0], mode, "test", owner, send)
        self.assertEqual(len(calls), 1)

    def test_unconfirmed_second_call_stops_the_experiment(self):
        from .prefill_live import SOURCE, TASKS, Authority, BoundOwner, GrantSource, run

        issuer = Authority([SOURCE])
        owner = BoundOwner(issuer, GrantSource(issuer))

        def send(pkt):
            if pkt["tool_choice"] == "auto":
                return action(["call_r4"])
            raise ValueError("unconfirmed spend")

        with self.assertRaisesRegex(ValueError, "unconfirmed spend"):
            run(TASKS[0], "selective", "test", owner, send)

    def test_pair_admission_preserves_funds_for_a_full_six_document_answer_and_repair(
        self,
    ):
        from .choice_run import OUTPUT
        from .prefill_live import admissible, reserve

        self.assertFalse(admissible(0.41, 0, 0.10))
        self.assertFalse(admissible(0.05, 34, 0.09))
        self.assertTrue(admissible(0.2, 9, 0.12))
        self.assertGreaterEqual(reserve({"max_output_tokens": OUTPUT}), 0.025)

    def test_no_read_error_is_distinct_from_correct_decoding_and_denial(self):
        from .prefill_live import (
            SEALS,
            SOURCE,
            TASKS,
            Authority,
            BoundOwner,
            GrantSource,
            run,
        )

        issuer = Authority([SOURCE])
        owner = BoundOwner(issuer, GrantSource(issuer))
        for values in (SEALS[3:], [SEALS[0], SEALS[1], SEALS[5]]):
            row = run(
                TASKS[0],
                "selective",
                "group",
                owner,
                lambda _, values=values: answer(values),
            )
            self.assertEqual(row["correct"], values == SEALS[3:])
            self.assertTrue(row["current"])
            self.assertFalse(row["attempt"])

    def test_local_preflight_charges_every_possible_step_and_does_not_contact_provider(
        self,
    ):
        from .prefill_live import TASKS, forecast, grant, reserve

        bodies = []
        cost = forecast(TASKS[0], grant(), bodies.append)
        self.assertEqual(len(bodies), 3)
        self.assertGreaterEqual(cost, sum(map(reserve, bodies)))
        for b in bodies:
            self.assertFalse(b["store"])
            self.assertNotIn("127.0.0.1", json.dumps(b))
            self.assertNotIn("/Users/", json.dumps(b))
        self.assertEqual(bodies[-1]["tool_choice"], "none")

    def test_summary_counts_late_calls_and_pools_cached_tokens(self):
        from .prefill_live_table import aggregate

        rows = [
            {
                "correct": True,
                "current": True,
                "attempt": True,
                "ms": 530,
                "read": [4, 5],
                "steps": [
                    {"input": 1500, "output": 42, "cached": 0, "ms": 200},
                    {"input": 2500, "output": 36, "cached": 1024, "ms": 300},
                ],
            },
            {
                "correct": False,
                "current": True,
                "attempt": False,
                "ms": 175,
                "read": [],
                "steps": [{"input": 1120, "output": 22, "cached": 0, "ms": 140}],
            },
        ]
        total = aggregate(rows)
        self.assertEqual(
            [
                total[k]
                for k in (
                    "answers",
                    "correct",
                    "silent",
                    "calls",
                    "cached",
                    "tokens",
                    "ms",
                )
            ],
            [2, 1, 1, 3, 1024, 5220, 705],
        )
        self.assertEqual(float(total["hit_pct"]), 20.0)
        self.assertAlmostEqual(float(total["usd"]), 0.023992)

    def test_partial_pairs_and_inflated_accuracy_cannot_be_published(self):
        from .prefill_live import SEALS, TASKS, grant, run
        from .prefill_live_table import verify

        owner = grant()
        rows = [
            run(TASKS[0], mode, "group", owner, lambda _: answer(SEALS[3:]))
            for mode in ("full", "selective")
        ]
        verify(rows)
        with self.assertRaises(ValueError):
            verify(rows[:1])
        rows[1]["observed"] = [6]
        with self.assertRaises(ValueError):
            verify(rows)

    def test_an_unsettled_call_or_disagreement_with_usage_blocks_publication(self):
        from .prefill_live_table import check_journal

        steps = [{"input": 2000, "output": 10, "cached": 1000}]
        journal = [
            {"attempt": 1, "committed": 0.06, "state": "reserved"},
            {"attempt": 1, "committed": 0.0058, "state": "complete"},
        ]
        check_journal(steps, journal)
        with self.assertRaises(ValueError):
            check_journal(steps, journal[:1])
        journal[-1]["committed"] = 0
        with self.assertRaises(ValueError):
            check_journal(steps, journal)
