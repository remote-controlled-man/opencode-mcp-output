import unittest


class RecoveryTests(unittest.TestCase):
    def test_first_loss_spends_part_of_the_reserved_retries(self):
        from .recovery_table import simulate

        row = {"q": 1}
        for stage in "12":
            row.update(
                {
                    k + stage: v
                    for k, v in {
                        "level": "high",
                        "source": "named",
                        "simple": 1,
                        "format": 0,
                        "standing": 0,
                        "contract": 0,
                        "argsOK": 1,
                        "held": 0,
                        "blocked": 0,
                        "released": 0,
                        "need": 0,
                        "f": 967,
                        "g": 0,
                        "r": 978,
                    }.items()
                }
            )
        first = dict(row, g1=100)
        later = dict(
            row, q=2, released1=1, released2=1, f1=2467, g1=500, need1=1, r1=2478
        )
        self.assertEqual(simulate([first, later], "fixed")[-1]["pair"], "00")
        decision = simulate([first, later], "recovery")[-1]
        self.assertEqual(
            (decision["pair"], decision["reserve1"], decision["credit1"]),
            ("10", 1122, -1878),
        )

    def test_only_hidden_dependency_differs_in_the_stress_task(self):
        from .recovery_cases import task

        for t in (1, 2, 3):
            clean = [task("source_clear", t, q) for q in range(1, 29)]
            stress = [task("source_hidden", t, q) for q in range(1, 29)]
            self.assertEqual([x[0] for x in clean], [x[0] for x in stress])
            self.assertGreater(sum(x[2] for x in stress), sum(x[2] for x in clean))

    def test_both_cancellations_must_have_observable_recovery_lags(self):
        from .recovery_cases import task
        from .recovery_table import lag

        rows = [{"group": task("source_clear", 1, q)[3]} for q in range(1, 29)]
        steps = [{"pair": "01" if q == 16 else "00"} for q in range(1, 29)]
        self.assertEqual(lag(rows, steps, "first"), 2)
        self.assertEqual(lag(rows, steps, "second"), -1)

    def test_declarations_do_not_encode_the_oracle(self):
        from .recovery_cases import independent_task

        for t in (1, 2, 3):
            for normal, pressure in (("clear", "wrong"), ("missing", "hidden")):
                a, b = [
                    [independent_task("source_" + k, t, q) for q in range(1, 29)]
                    for k in (normal, pressure)
                ]
                self.assertEqual([x[0] for x in a], [x[0] for x in b])
                self.assertGreater(sum(x[2] for x in b), sum(x[2] for x in a))
                self.assertEqual(
                    a[25][0].startswith("history=none\n"), normal == "clear"
                )
                self.assertEqual(a[24][0], "fields@6 = -")

    def test_undeclared_history_costs_are_counted_even_on_fallback(self):
        from .independent_table import evaluate

        r = {"q": 1, "full": 2000, "group": "first"}
        for i in "12":
            for k, v in {
                "level": "high",
                "source": "named",
                "simple": 1,
                "argsOK": 1,
                "held": 0,
                "blocked": 0,
                "released": 1,
                "need": 0,
                "f": 990,
                "g": 500,
                "r": 1001,
                "history": "unknown",
                "bare": 10,
                "thin": 10,
            }.items():
                r[k + i] = v
        trace = evaluate([r], "independent")
        self.assertEqual((trace[0]["pair"], trace[0]["net"]), ("00", -20))
        self.assertEqual(evaluate([r], "thin")[0]["net"], 0)
        self.assertEqual(evaluate([r], "prior")[0]["net"], 1000)
        bad = dict(r, history1="none", history2="none", need2=1)
        step = evaluate([bad], "independent")[0]
        self.assertEqual((step["net"], step["extra"], step["replays"]), (-21, 1001, 1))

    def test_thin_replay_keeps_only_post_clear_user_markers(self):
        from .independent_table import strip_markers

        tool = {"type": "function_call_output", "output": "history=none\nCurrent ID."}
        msg = {
            "role": "user",
            "content": [{"type": "input_text", "text": "history=none\nCurrent ID."}],
        }
        packet = {"input": [msg, tool, msg]}
        thin = strip_markers(packet, {2})
        self.assertEqual(thin["input"][0]["content"][0]["text"], "Current ID.")
        self.assertEqual(thin["input"][1:], [tool, msg])
        self.assertTrue(msg["content"][0]["text"].startswith("history=none"))

    def test_optional_markers_can_be_limited_to_post_clear_tasks(self):
        from .recovery_cases import task, thin_task

        for q in range(1, 29):
            self.assertEqual(
                thin_task("source_hidden", 3, q), task("source_hidden", 3, q)
            )
        self.assertFalse(thin_task("source_clear", 3, 3)[0].startswith("history="))
        self.assertTrue(
            thin_task("source_clear", 3, 20)[0].startswith("history=none\n")
        )
        self.assertEqual(
            thin_task("source_clear", 3, 20)[0], thin_task("source_wrong", 3, 20)[0]
        )

    def test_a_clear_never_implies_history_none_in_the_audit(self):
        from .independent_table import validate
        from .recovery_cases import independent_task

        text, front, back, group = independent_task("source_hidden", 3, 20)
        row = {
            "q": 20,
            "arm": "source_hidden",
            "trial": 3,
            "group": group,
            "prompt": text,
            "need1": front,
            "need2": back,
            "full": 201,
            "actual": 201,
            "f1": 100,
            "f2": 100,
            "output": 1,
            "requests": 2,
            "replays": 0,
            "extra": 0,
            "blocked": 0,
            "pair": "00",
        }
        for i in "12":
            for key, value in {
                "source": "named",
                "revision": 4,
                "released": 1,
                "blocked": 0,
                "fields": "",
                "history": "unknown",
                "level": "high",
                "cue": "eligible",
                "g": 50,
                "paid": 0,
                "r": 111,
            }.items():
                row[key + i] = value
        validate(row)
        with self.assertRaises(ValueError):
            validate(dict(row, history2="none"))


class CappedCases(unittest.TestCase):
    def test_pre_tool_pressure_is_invisible_to_the_picker(self):
        from .recovery_cases import capped_task, thin_task

        for q in range(1, 29):
            prompt, front, back, _ = capped_task("source_front", 1, q)
            clean = thin_task("source_clear", 1, q)
            self.assertEqual(prompt, clean[0])
            self.assertEqual(front, int(14 <= q <= 20 or q >= 26))
            self.assertEqual(back, clean[2])
