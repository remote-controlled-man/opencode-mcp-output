import unittest


class GuardTests(unittest.TestCase):
    def test_relative_question_supplies_the_predecessor_instead_of_the_landmark(self):
        from .prefill_guard import retain
        from .prefill_live import TASKS

        self.assertEqual(retain(TASKS[8].prompt, range(401, 406)), (4,))
        self.assertEqual(retain(TASKS[8].prompt, range(601, 608)), (4,))

    def test_relative_positions_shift_with_history_and_unresolved_scopes_keep_all(self):
        from .prefill_guard import retain
        from .prefill_live import TASKS

        for i, expected in enumerate(
            [
                (4, 5),
                (3, 4),
                (3,),
                (),
                (4, 5),
                (3, 4),
                (2,),
                (5,),
                (4,),
                (2, 4),
                (4,),
                (3,),
            ]
        ):
            self.assertEqual(
                retain(TASKS[i].prompt, range(401, 406)), expected, TASKS[i].label
            )
        self.assertEqual(retain(TASKS[-1].prompt, range(401, 408)), (5,))
        for q in (
            "来源 one，沿用上次的筛选。",
            "From one, give the seal for record 2 and the current seal, as usual.",
            "来源 one，给出第402版和当前版的封签。",
            "来源 one，给出第1份和它前面紧邻的那一份的封签，最后加上今天的。",
            "来源 one，取距离本次零期的那份封签，另加本期。",
        ):
            self.assertIsNone(retain(q, (401, 402, 402, 404, 405)))
        with self.assertRaises(PermissionError):
            retain("From two, show today's seal.", (401, 402))

    def test_charges_for_warming_the_prefix_again_when_returning_to_full(self):
        from .prefill_guard import eligible, prefer_compact

        self.assertEqual(
            [eligible(i) for i in (0, 1500, 2047, 2048, 4200)], [0, 0, 0, 1792, 3840]
        )
        # Short prefix loses its one full-history discount.
        self.assertFalse(prefer_compact(2600, 1600, 1792, 0, 0.9, None))
        self.assertTrue(prefer_compact(2600, 1600, 1792, 0, 0, None))
        # A switch out and back would cost 2 * .9 * .5 * 3840.
        self.assertFalse(prefer_compact(6000, 3000, 3840, 1792, 0.5, "full"))
        self.assertTrue(prefer_compact(6000, 3000, 3840, 1792, 0.5, "compact"))
        self.assertTrue(prefer_compact(6000, 2000, 3840, 1792, 0.5, "full"))
        with self.assertRaises(ValueError):
            prefer_compact(6000, 3000, 3840, 1792, 1.1, None)

    def test_indirect_is_covered_before_the_answer_and_old_policy_pays_for_repair(self):
        from .prefill_guard_replay import fixture, replay
        from .prefill_live import TASKS, grant

        raw = fixture(TASKS[8], "short", 1)
        row = replay(grant(), raw, lambda: (4,))
        self.assertEqual(row["old_early"], "5")
        self.assertEqual(row["new_early"], "4")
        self.assertEqual(row["old_missed"], "4")
        self.assertEqual(row["new_missed"], "")
        self.assertGreater(row["old_repair"], row["old_in"])
        self.assertGreater(row["old_reset"], 0)
        self.assertTrue(row["full_block"] and not row["new_block"])
        owner = grant()
        owner.authority.revoke()
        with self.assertRaises(PermissionError):
            replay(owner, raw, lambda: (4,))

    def test_fresh_long_fetch_bytes_and_unresolved_questions_go_through_authority(self):
        from .prefill_guard_replay import fixture, host, replay
        from .prefill_live import Task

        task = Task("unresolved", "来源 one，沿用上次的筛选。", (2,))
        raw = fixture(task, "extended", 2)
        owner = host("extended")
        r = replay(owner, raw, lambda: task.wanted)
        self.assertGreater(r["doc"], 9000)
        self.assertTrue(r["unresolved"])
        self.assertGreater(r["ipc_bytes"], r["full_bytes"])
        self.assertTrue(r["old_missed"])
        raw["input"][1]["arguments"] = "{}"
        with self.assertRaises(PermissionError):
            replay(owner, raw, lambda: task.wanted)

    def test_mismatched_fetch_revision_is_not_accepted_for_replay(self):
        from .prefill_guard_cases import canonical
        from .prefill_guard_replay import body
        from .prefill_live import PREFIX, URL

        url = "http://127.0.0.1:8123/one.html"
        text = PREFIX + url + ":\n" + body("long", 3, 5)
        self.assertEqual(canonical("long", 3, 5, url, text), text.replace(url, URL))
        with self.assertRaises(ValueError):
            canonical("long", 3, 6, url, text)

    def test_chooses_before_grading_and_prices_unnecessary_read_and_full_restart(self):
        from .prefill_guard_replay import fixture, host, replay
        from .prefill_live import TASKS

        state = {}

        def grade():
            self.assertEqual(state[0], "compact")
            self.assertEqual(state[90], "full")
            return (4,)

        row = replay(host("short"), fixture(TASKS[8], "short", 2), grade, state)
        self.assertEqual(row["new_missed"], "")
        self.assertGreater(row["new_repair"], row["new_in"])
        self.assertGreater(row["new_reset"], row["full_in"])
        self.assertEqual(row["choose90"], 0)
        self.assertEqual(row["choose0"], 1)

    def test_repricing_includes_repeated_inputs_and_lost_discount_after_fallback(self):
        from .prefill_guard_replay import fixture, host, replay
        from .prefill_guard_table import total
        from .prefill_live import TASKS

        s = {}
        owner = host("short")
        a, b, c = [
            replay(owner, fixture(TASKS[8], "short", 1), lambda: (4,), s)
            for _ in range(3)
        ]
        b["choose0"] = c["choose0"] = 0
        stream = [
            dict(r, q=i, trial=1, kind="short") for i, r in enumerate([a, b, c], 1)
        ]
        policy = total(stream, "guard", 0, 100)
        self.assertEqual(policy["cached"], a["full_block"])
        self.assertEqual(policy["calls"], 3)
        self.assertEqual(
            policy["tokens"], a["new_in"] + 2 * a["full_in"] + 3 * a["answer"]
        )
        self.assertEqual(policy["switches"], 1)
        old = total(stream, "old", 0, 0)
        self.assertEqual(old["calls"], 6)
        self.assertEqual(
            old["tokens"],
            3 * (a["old_in"] + a["old_repair"] + a["old_call"] + a["answer"]),
        )
        worst = total(stream, "guard", 0, 0, stress=1)
        self.assertEqual(worst["calls"], 5)
        self.assertEqual(
            worst["tokens"] - policy["tokens"],
            a["new_repair"] + a["new_call"] + a["new_reset"] + a["answer"],
        )

    def test_no_credit_for_fabricated_cache_blocks_or_tampered_choice(self):
        from .prefill_guard_replay import fixture, host, replay
        from .prefill_guard_table import audit
        from .prefill_live import TASKS

        sample = replay(host("short"), fixture(TASKS[8], "short", 2), lambda: (4,))
        row = dict(sample, q=1, trial=1, kind="short")
        audit([row])
        for patch in ({"full_block": 3000}, {"choose90": 1}, {"old_missed": ""}):
            with self.assertRaises(ValueError):
                audit([{**row, **patch}])

    def test_equal_length_history_change_or_different_owner_cannot_borrow_warm_state(
        self,
    ):
        from .prefill_guard_replay import fixture, host, replay
        from .prefill_live import TASKS

        state = {}
        raw = fixture(TASKS[8], "short", 1)
        owner = host("short")
        replay(owner, raw, lambda: (4,), state)
        with self.assertRaises(PermissionError):
            replay(host("short"), raw, lambda: (4,), state)
        raw["input"][0]["content"] = "From one, archive that return."
        with self.assertRaises(ValueError):
            replay(owner, raw, lambda: (4,), state)

    def test_saved_model_answers_with_wrong_or_extra_seals_are_detectable(self):
        import json
        from pathlib import Path

        from .prefill_guard import check_observed
        from .prefill_live import TASKS

        log = Path(__file__).resolve().parents[2] / "docs/live-prefill/answers.jsonl"
        prompts = {t.label: t.prompt for t in TASKS if not t.pointer}
        blocked = []
        for line in log.read_text().splitlines():
            row = json.loads(line)
            if row["label"] not in prompts:
                continue
            ok = check_observed(prompts[row["label"]], range(401, 406), row["observed"])
            self.assertEqual(ok, row["correct"])
            if not ok:
                blocked.append((row["label"], row["arm"]))
        self.assertCountEqual(
            blocked,
            [("current", "full"), ("current", "selective"), ("indirect", "selective")],
        )
        self.assertIsNone(
            check_observed("来源 one，沿用前面的筛法。", range(401, 406), [3, 6])
        )

    def test_cold_restart_removes_next_compact_prefix_credit(self):
        from .prefill_guard_replay import fixture, host, replay
        from .prefill_guard_table import total
        from .prefill_live import TASKS

        sample = replay(host("long"), fixture(TASKS[8], "long", 1), lambda: (4,))
        rows = [dict(sample, q=i) for i in (1, 2)]
        self.assertGreater(sample["new_block"], 0)
        self.assertEqual(
            total(rows, "guard", 0, 100, stress=1)["cached"],
            2 * sample["new_repair_block"],
        )
        self.assertEqual(
            total(rows, "guard", 0, 100, stress=0.1)["cached"],
            round(0.9 * sample["new_block"] + 0.2 * sample["new_repair_block"], 2),
        )
