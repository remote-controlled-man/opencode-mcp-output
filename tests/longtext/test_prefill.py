import unittest


class PrefillTests(unittest.TestCase):
    def test_independent_sources_have_a_fresh_edition_every_turn(self):
        from .prefill_capture import sample

        titles = set()
        for case in ("web_long", "json_long", "json_spaced"):
            for trial in range(1, 4):
                text = sample(case, trial, 1)
                self.assertIn("Edition 401.", text)
                self.assertEqual(
                    sample(case, trial, 28)
                    .replace("428", "401", 1)
                    .replace("Bulletin 328", "Bulletin 301"),
                    text,
                )
                titles.add(text.splitlines()[1])
        self.assertEqual(len(titles), 9)

    def test_plan_resolves_one_based_ranges_and_prior_turns_before_the_live_call(self):
        from .prefill import select

        self.assertEqual(
            select("From one, append records 2-4 and the previous 2.", "one", 5),
            (2, 3, 4, 5),
        )
        self.assertEqual(
            select("来源 one，附上第3、6条，另加最近2条。", "one", 7), (3, 6, 7)
        )
        self.assertEqual(select("From one, report today's count.", "one", 6), ())

    def test_guard_covers_unresolved_and_excessive_references_without_aliasing_sources(
        self,
    ):
        from .prefill import select

        with self.assertRaises(PermissionError):
            select("From another, show record 3.", "one", 5)
        self.assertIsNone(
            select("From one, use the same sample as before.", "one", 5, cautious=True)
        )
        self.assertIsNone(select("来源 one，给出第8条。", "one", 7))
        self.assertIsNone(select("From one, merge records 1 through 9.", "one", 9))
        self.assertEqual(
            select("From one, compare with the previous report.", "one", 8), (8,)
        )
        self.assertEqual(select("来源 one，首条和上一条都附上。", "one", 8), (1, 8))

    def test_fixed_schedule_is_bilingual_and_keeps_labels_out_of_prompts(self):
        from .prefill_cases import schedule

        questions = [schedule(s) for s in range(9)]
        self.assertGreater(len({q.text for seq in questions for q in seq[2:]}), 100)
        ids = set()
        for seq in questions:
            self.assertEqual(len(seq), 28)
            for n, q in enumerate(seq):
                self.assertTrue(q.text.startswith(("来源 one，", "From one, ")))
                self.assertTrue(all(1 <= i <= n for i in q.need))
                if n >= 2:
                    ids.add(q.template)
        self.assertEqual(ids, set(range(64)))

    def test_first_packet_is_frozen_before_audit_and_carries_corrections(
        self,
    ):
        from .prefill_replay import recover, submit
        from .stable_batch import Archive, Stage
        from .test_continuation import candidate, fixture

        owner, _, raw = fixture()
        raw.update(store=False, tools=[{"type": "function", "name": "fetch_fetch"}])
        stage = Stage(owner, raw, candidate(raw), ["b", "c"])
        frame = submit(stage, ["b"], Archive())
        self.assertEqual([p["text"] for p in frame["input"][-1]["output"]], ["原文b"])
        repair, restart = recover(stage, ["c"])
        self.assertEqual(repair["input"][:-2], frame["input"])
        self.assertEqual(repair["input"][-1]["output"][0]["text"], "原文c")
        self.assertEqual(restart["input"], raw["input"])
        next_stage = Stage(owner, raw, candidate(raw), ["b", "c"])
        body = submit(next_stage, ["b", "c"], Archive())
        self.assertEqual(len(body["input"][-1]["output"]), 2)
        self.assertEqual(recover(next_stage, []), (None, None))

    def test_late_batch_is_charged_once_and_changes_the_post_tool_prefix(self):
        from .prefill_replay import meter

        def msg(text):
            return {"type": "message", "role": "user", "content": text}

        def packet(*items):
            return {"model": "t", "tools": [], "input": list(items)}

        start = packet(msg("test"))
        tail = packet(msg("test"), msg("post"))
        call = {
            "type": "function_call",
            "name": "history",
            "call_id": "h",
            "arguments": "{}",
        }
        repair = packet(msg("test"), call, msg("data"))
        reset = packet(msg("other"))
        no = meter(None, start, tail, None, None)
        late = meter(None, start, tail, repair, reset)
        self.assertEqual(no["extra_in"], 0)
        self.assertGreater(late["extra_in"], late["front"])
        self.assertGreater(late["extra_out"], 0)
        self.assertGreater(late["reset_out"], 0)
        self.assertLess(late["back_match_reset"], late["back_match"])
        self.assertEqual(late["extra_match"], late["front"] - 2)

    def test_replay_counts_missing_excess_and_fallback_separately(self):
        from .prefill_replay import paired
        from .stable_batch import Archive
        from .test_continuation import candidate, fixture

        owner, _, raw = fixture()
        raw.update(
            store=False,
            tools=[{"type": "function", "name": "fetch_fetch"}],
            model="test",
        )
        packet = {"compact": candidate(raw), "ids": ["b", "c"]}

        # Pretend the same bound packet was requested twice to isolate the price of the supplement.
        def run(guess):
            row, _tail = paired(
                owner,
                [raw, raw],
                [packet, packet],
                ["a", "b", "c"],
                guess,
                lambda: (3,),
                Archive(),
                None,
            )
            return row

        row = run((2,))
        self.assertEqual(
            [row[k] for k in ("eligible", "miss", "waste", "brought", "needed")],
            [1, 1, 1, 1, 1],
        )
        self.assertGreater(row["extra_in"], 0)
        self.assertEqual(run((3,))["miss"], 0)
        self.assertEqual(run(None)["eligible"], 0)
        self.assertEqual(run(None)["fallback"], 1)

    def test_audit_fails_on_stale_current_and_mismatched_history(self):
        from .prefill_replay import validate

        output = lambda s: {"type": "function_call_output", "output": s}
        history = ["Edition 401."]
        current = "Edition 402."
        validate([output(history[0]), output(current)], history)
        for items in (
            [output(history[0]), output(history[0])],
            [output("wrong"), output(current)],
        ):
            with self.assertRaises(ValueError):
                validate(items, history)

    def test_pricing_keeps_failed_replays_inside_the_unexpected_read_rate(self):
        from .prefill_table import total

        sample = {
            "front": 100,
            "back": 150,
            "front_match": 10,
            "back_match": 70,
            "back_match_reset": 20,
            "output": 8,
            "upload": 650,
            "down": 100,
            "extra_in": 200,
            "extra_match": 98,
            "extra_out": 20,
            "extra_up": 400,
            "extra_down": 150,
            "reset_in": 300,
            "reset_match": 50,
            "reset_out": 10,
            "reset_up": 800,
            "reset_down": 300,
        }
        self.assertEqual(total(sample, 0)["inputs"], 450)
        result = total(sample, 10)
        self.assertEqual(
            [result[k] for k in ("inputs", "prefix", "outputs", "upload", "down")],
            [480, 178, 29, 1130, 280],
        )

    def test_metadata_lookup_uses_verified_editions_and_visible_checkpoint(self):
        from .prefill_lookup import lookup

        texts = [
            "From one, read.",
            "From one, read again.",
            "来源 one，把本次定为验收基准。",
            "From one, read.",
        ]
        editions = [923, 714, 612, 977]
        self.assertEqual(
            lookup(
                "From one, include edition 714 and the checkpoint.", texts, editions
            ),
            (2, 3),
        )
        self.assertEqual(
            lookup("来源 one，版本 923 和最近两次。", texts, editions), (1, 3, 4)
        )
        self.assertIsNone(
            lookup("From one, add edition 714.", texts, [923, 714, 714, 977])
        )
        self.assertIsNone(lookup("From one, add edition 333.", texts, editions))
        self.assertEqual(
            lookup("From one, add record 2 and its successor.", texts, editions), (2, 3)
        )
        self.assertEqual(lookup("来源 one，倒数第二条也需要。", texts, editions), (3,))

    def test_limited_backup_uses_history_cues_and_never_reads_other_sources(self):
        from .prefill_lookup import lookup

        texts = ["From one, read."] * 7
        versions = [51, 52, 53, 54, 55, 56, 57]
        self.assertEqual(
            lookup(
                "From one, include the earlier readings.", texts, versions, backup=True
            ),
            (6, 7),
        )
        self.assertEqual(lookup("来源 one，只发第52版的原文。", texts, versions), (2,))
        self.assertEqual(
            lookup("From one, current manifest only.", texts, versions, backup=True), ()
        )
        with self.assertRaises(PermissionError):
            lookup(
                "From two, attach the earlier readings.", texts, versions, backup=True
            )
        with self.assertRaises(PermissionError):
            lookup("From one, show edition 53.", texts, versions[:-1])

    def test_second_bank_has_no_reused_probe_prompts(self):
        from .prefill_cases import schedule
        from .prefill_holdout import held_out

        original = {q.text for i in range(9) for q in schedule(i)[2:]}
        new = [q for i in range(9) for q in held_out(i)[2:]]
        self.assertEqual(len(new), 234)
        self.assertTrue(original.isdisjoint({q.text for q in new}))
        self.assertEqual({q.template for q in new}, set(range(48)))
        for s in range(9):
            for n, q in enumerate(held_out(s)):
                self.assertTrue(all(1 <= i <= n for i in q.need))

    def test_silent_revocation_before_first_supplement_blocks_any_write(self):
        from .stable_batch import Stage
        from .test_continuation import candidate, fixture

        owner, _, raw = fixture()
        raw.update(store=False, tools=[{"type": "function", "name": "fetch_fetch"}])
        stage = Stage(owner, raw, candidate(raw), ["b", "c"])
        owner.authority.revoke()
        sent = []
        with self.assertRaises(PermissionError):
            stage.send(["b", "c"], sent.append)
        with self.assertRaises(PermissionError):
            stage.restart(sent.append)
        self.assertEqual(sent, [])

    def test_eligibility_shrinks_after_a_successful_first_correction(self):
        from .prefill_table import opportunities

        self.assertEqual(
            opportunities({"changes": 3, "brought": 1, "missing": 2}), (1, 1)
        )
        self.assertEqual(
            opportunities({"changes": 3, "brought": 1, "missing": 1}), (1, 2)
        )
        self.assertEqual(
            opportunities({"changes": 3, "brought": 3, "missing": 0}), (0, 0)
        )

    def test_cache_comparison_uses_same_coverage_and_full_baseline(self):
        from collections import Counter

        from .prefill_table import metrics

        full = Counter(inputs=100, prefix=80, outputs=10, upload=1000, down=100)
        alternate = Counter(inputs=80, prefix=30, outputs=10, upload=800, down=100)
        result = metrics(full, alternate)
        self.assertAlmostEqual(
            float(result["token_saved"]), 100 * (1 - 90 / 110), places=4
        )
        self.assertAlmostEqual(
            float(result["cost90"]),
            100 * (1 - (140 - 0.81 * 30) / (160 - 0.81 * 80)),
            places=4,
        )

    def test_selective_backup_checks_adjacent_history_without_blanket_extras(self):
        from .prefill_lookup import selective

        texts = ["From one, read."] * 8
        editions = list(range(80, 88))
        self.assertEqual(
            selective("来源 one，第3条及紧随其后的原件。", texts, editions), (3, 4)
        )
        self.assertEqual(selective("From one, attach entry 6.", texts, editions), (6,))
        self.assertEqual(
            selective("来源 one，请把刚过去的两次放一起。", texts, editions), (7, 8)
        )
        self.assertEqual(
            selective("From one, attach the preceding copy.", texts, editions), (8,)
        )
        self.assertEqual(
            selective("来源 one，上一个版本的原件也要。", texts, editions), (8,)
        )
        self.assertEqual(
            selective(
                "From one, give the last two digits of today's ID.", texts, editions
            ),
            (),
        )

    def test_final_bank_is_disjoint_and_every_question_is_scored(self):
        from .prefill_cases import schedule
        from .prefill_holdout import final_set, held_out

        earlier = {
            q.text
            for bank in (schedule, held_out)
            for i in range(9)
            for q in bank(i)[2:]
        }
        new = [q for i in range(9) for q in final_set(i)[2:]]
        self.assertEqual(len(new), 234)
        self.assertTrue(earlier.isdisjoint({q.text for q in new}))
        self.assertEqual({q.template for q in new}, set(range(48)))

    def test_summary_does_not_drop_abstentions_or_count_recoveries_twice(self):
        from .prefill_table import summarize

        row = {
            "changes": 3,
            "brought": 1,
            "missing": 2,
            "eligible": 1,
            "miss": 1,
            "needed": 2,
            "fallback": 0,
            "waste": 1,
            "front": 200,
            "back": 300,
            "front_match": 70,
            "back_match": 80,
            "back_match_reset": 60,
            "output": 8,
            "upload": 500,
            "down": 100,
            "full_up": 800,
            "full_in": 700,
            "full_match": 450,
            "extra_in": 250,
            "extra_match": 198,
            "extra_out": 10,
            "extra_up": 400,
            "extra_down": 150,
            "reset_in": 300,
            "reset_match": 50,
            "reset_out": 10,
            "reset_up": 800,
            "reset_down": 300,
        }
        abstain = dict(
            row,
            miss=0,
            eligible=0,
            fallback=1,
            missing=0,
            brought=3,
            **{k: 0 for k in row if k.startswith(("extra_", "reset_"))},
        )
        abstain["back_match_reset"] = row["back_match"]
        result = summarize([row, abstain], 10)
        self.assertEqual(
            (result["eligible"], result["stages"], result["miss"], result["fallback"]),
            (1, 1, 1, 1),
        )
        self.assertEqual(result["inputs"], 1280)

    def test_offline_validation_rejects_inconsistent_meter_and_template(self):
        from .prefill_table import validate_row

        r = {
            "template": 5,
            "q": 5,
            "edition": 405,
            "changes": 3,
            "eligible": 1,
            "brought": 1,
            "missing": 1,
            "needed": 2,
            "waste": 0,
            "miss": 1,
            "extra_in": 450,
            "reset_in": 630,
            "front": 300,
            "front_match": 200,
            "back": 350,
            "back_match": 230,
            "back_match_reset": 100,
            "extra_match": 298,
            "reset_match": 100,
            "full_in": 850,
            "full_match": 150,
        }
        validate_row(r, 5)
        for k, v in (
            ("template", 8),
            ("missing", 0),
            ("front_match", 400),
            ("edition", 404),
            ("extra_in", 0),
        ):
            with self.assertRaises(ValueError):
                validate_row(dict(r, **{k: v}), 5)
