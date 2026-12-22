import unittest
from collections import Counter


class Stability(unittest.TestCase):
    def test_schedule_balances_every_slot_and_rotates_each_pair(self):
        from .stability import TASKS, ARMS, schedule

        runs = list(schedule())
        self.assertEqual(len(TASKS), 12)
        self.assertEqual(len(runs), 144)
        self.assertEqual(len(set(runs)), 144)
        for r in range(1, 4):
            group = [(t, p) for i, t, p in runs if i == r]
            for j in range(4):
                self.assertEqual(Counter(p for _, p in group[j::4]), dict.fromkeys(ARMS, 3))
        for task in TASKS:
            for arm in ARMS:
                self.assertEqual(len({i % 4 for i, (_, t, p) in enumerate(runs)
                                      if (t, p) == (task, arm)}), 3)

    def test_only_the_catalog_and_local_preview_policy_change(self):
        from .stability import ARMS, TASKS
        from .stability_run import invocation

        for name, task in TASKS.items():
            eager, auto, stable, aware = [invocation(name, arm) for arm in ARMS]
            self.assertTrue(all(item[:2] == eager[:2] for item in (auto, stable, aware)))
            self.assertEqual(stable[2], dict(auto[2], stableReader=True))
            self.assertEqual(aware[2], {**{k:v for k,v in auto[2].items() if k != "autoPreview"},
                                        "cacheAwarePreview":[task["tool"]]})
            self.assertNotIn("onDemand", eager[2])
            self.assertNotIn("previewReads", auto[2])
            self.assertNotIn("_mcpOutput", auto[1])

    def test_capture_reports_reader_presence_and_full_catalog_not_just_names(self):
        from .stability_run import instrument
        from .demand import READER

        trace = []
        seen = []
        record = instrument(seen.append, trace)
        body = {"tools":[{"name":READER,"type":"function","description":"a"}]}
        record(body)
        record(body)
        record({"tools":[dict(body["tools"][0], description="b")]})
        self.assertEqual(seen[:2],[body,body])
        self.assertTrue(all(entry["reader"] for entry in trace))
        self.assertEqual(trace[0]["catalog"],trace[1]["catalog"])
        self.assertNotEqual(trace[0]["catalog"],trace[2]["catalog"])

    def test_local_source_messages_control_the_real_route_without_a_hint(self):
        from .stability_run import scripted
        from .picks_run import source_tool

        body = dict(tool_choice={"type":"function", "name":"open_source"},
                    tools=[source_tool("pdf-three", "auto", [])])
        for hot, expected in [(False,0),(True,10000)]:
            reply = scripted(hot)(body)
            self.assertEqual(reply["usage"]["input_tokens_details"]["cached_tokens"],expected)
            self.assertEqual(reply["output"][0]["arguments"],"{}")

    def test_resume_refuses_a_missing_ledger_and_unordered_or_simulated_trials(self):
        from .stability_run import remaining, schedule
        from pathlib import Path
        from tempfile import TemporaryDirectory
        import json

        with TemporaryDirectory() as folder:
            root = Path(folder)
            output, ledger = root/"data", root/"state"
            with self.assertRaises(ValueError):
                remaining(output, ledger, True)
            output.touch()
            ledger.write_text('{"attempt":2,"state":"complete","committed":0.03}\n')
            key = ".".join(map(str, next(iter(schedule()))))
            row = dict(live=True, attempt=2, committed=0.03, steps=[{},{}])
            output.write_text(json.dumps([key,row])+"\n")
            self.assertEqual(len(remaining(output, ledger, True)),143)
            for pair in [["unrelated", row], [key, dict(row, live=False)], [key,dict(row,attempt=3)]]:
                output.write_text(json.dumps(pair)+"\n")
                with self.assertRaises(ValueError):
                    remaining(output, ledger, True)

    def test_docx_waits_for_imports_and_reports_failure_before_model_use(self):
        from .stability_run import wait_import
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as d:
            marker = Path(d)/"ready"
            with self.assertRaisesRegex(RuntimeError, "MarkItDown"):
                wait_import(marker, timeout=0)
            marker.touch()
            wait_import(marker, timeout=0)

    def test_cache_policy_counts_visible_bytes_and_only_the_actual_source_signal(self):
        from .stability import preview

        # 30 KiB potentially saved. At 2/3 reuse the charge-equivalent saving is exactly 12 KiB.
        self.assertTrue(preview("aware", "pdf-audit", 32768, 2048, 2/3))
        self.assertFalse(preview("aware", "pdf-audit", 32768, 2048, 0.67))
        self.assertTrue(preview("stable", "pdf-audit", 32768, 2048, 0.99))
        self.assertFalse(preview("aware", "pdf-limited", 32768, 512, 0))
        self.assertFalse(preview("eager", "pdf-late", 120000, 2048, 0))
        self.assertFalse(preview("auto", "pdf-late", 16384, 4097, 0))

    def test_only_identical_blocks_can_be_referenced(self):
        from .stability import pack, expand

        raw = {"1.ocr-zh.auto":{"initial":"[1]"}, "1.ocr-zh.stable":{"initial":"[1]"},
               "2.ocr-zh.eager":{"initial":"[1 ]"}}
        packed = pack(raw)
        self.assertEqual(packed["1.ocr-zh.stable"]["initial"], {"sameAs":"1.ocr-zh.auto"})
        self.assertEqual(packed["2.ocr-zh.eager"]["initial"], "[1 ]")
        self.assertEqual(expand(packed),raw)
        with self.assertRaises(ValueError):
            expand(dict(reversed(packed.items())))

    def test_catalog_consistency_measures_every_step_and_reader_visibility(self):
        from .stability import check_catalog
        from .feedback import digest

        a = {"catalog":digest([]), "reader":False}
        b = {"catalog":digest([{"name":"mcp_output_read"}]), "reader":True}
        check_catalog("stable", [b,b,b], True)
        check_catalog("auto", [a,b], True)
        check_catalog("eager", [a,a], False)
        for arm, steps in [("stable",[a,b]), ("auto",[b,b]), ("aware",[b,b,dict(b,catalog="0"*64)]),
                           ("auto",[a,b,a]), ("aware",[a,a])]:
            with self.assertRaises(ValueError):
                check_catalog(arm, steps, True)

    def test_new_page_validation_recovers_an_exact_reference_and_checks_any_followup(self):
        from .records import read_records
        from .stability import restored
        from .picks import audit

        captures = read_records("auto")
        data = captures["pdf-open.eager"]["initial"]
        doc = restored(data)
        self.assertEqual(doc, read_records("feedback")["pdf-open.eager"]["source"])
        row = captures["pdf-open.auto"]
        self.assertEqual(audit("auto",row,doc,data,page=0),"preview")
        with self.assertRaises(ValueError):
            audit("auto",row,doc,data,page=1)
        with self.assertRaises(ValueError):
            restored(data.replace("Dispatch", "D1spatch", 1))

    def test_budget_holds_include_interrupted_attempts_and_cannot_shrink(self):
        from .stability import accounting
        from .choice import metrics

        a = dict(steps=[dict(input=3000, cached=1000, output=100, ms=100)], ms=130)
        charge = metrics([a])["usd"]
        first = dict(a, attempt=1, committed=charge)
        second = dict(a, attempt=3, committed=2*charge+0.1)
        self.assertAlmostEqual(accounting([first,second]),0.1)
        for update in [dict(attempt=1), dict(attempt=2), dict(committed=charge), dict(committed=21),
                       dict(attempt=433)]:
            with self.assertRaises(ValueError):
                accounting([first,dict(second,**update)])

    def test_offline_replay_rejects_an_incorrect_route_and_missing_usage(self):
        from copy import deepcopy
        from .records import read_records
        from .stability import validate_pair
        data = read_records("auto")
        baseline = data["pdf-open.eager"]["initial"]
        source = read_records("feedback")["pdf-open.eager"]["source"]
        row = deepcopy(data["pdf-open.auto"])
        for s in row["steps"]:
            s.update(catalog="f"*64, reader=True)
        def hit(cached):
            s = row["steps"][0]
            s["cached"] = cached
            row["signal"] = dict(ms=100, input=s["input"]-cached, cache=dict(read=cached, write=0))

        hit(0)
        validate_pair("pdf-open", "aware", row, source, baseline, row["initial"])
        hit(row["steps"][0]["input"])
        with self.assertRaises(ValueError):
            validate_pair("pdf-open", "aware", row, source, baseline, row["initial"])
        row["signal"]["input"] = 1
        with self.assertRaises(ValueError):
            validate_pair("pdf-open", "stable", row, source, baseline, row["initial"])

    def test_complete_schedule_required_and_identity_is_checked_against_controls(self):
        from .stability import verify, controls
        from .records import read_records
        from .feedback import digest

        with self.assertRaisesRegex(ValueError,"schedule"):
            verify({})
        first = read_records("auto")
        data = {"1.pdf-open.eager":first["pdf-open.eager"]}
        doc, _ = controls(data,"pdf-open",read_records("feedback"),read_records("first"))
        self.assertEqual(digest(doc), data["1.pdf-open.eager"]["sourceHash"])
        with self.assertRaises(ValueError):
            controls({"1.word-stock.eager":dict(initial='{"result":"unrelated"}')},"word-stock",{}, {})

    def test_controls_cannot_hide_a_missing_page_or_a_different_reader(self):
        from .stability import expand, read_records, verify

        data = expand(read_records("stability"))
        auto = data["1.pdf-open.auto"]
        after = auto["steps"][1]
        after["catalog"] = "f"*64
        with self.assertRaisesRegex(ValueError, "catalog"):
            verify(data)
        # If both controls incorrectly sent the full text, using its size
        # as the candidate size would explain away the missing preview.
        auto["initial"] = data["1.pdf-open.eager"]["initial"]
        after.update(catalog=auto["steps"][0]["catalog"], reader=False)
        data["1.pdf-open.stable"]["initial"] = auto["initial"]
        data["1.pdf-open.aware"]["initial"] = auto["initial"]
        with self.assertRaisesRegex(ValueError, "page control"):
            verify(data)

    def test_summary_includes_last_request_and_time_after_a_read(self):
        from .stability import stats
        s = dict(input=2000,cached=1000,output=50,status="completed",ms=100)
        row = dict(steps=[s,dict(s,read={}),s], answer='{"total":18,"dispatch":3969}',ms=500,afterReadMs=165)
        result = stats({"1.pdf-open.stable":row})
        self.assertEqual(result["exact"],1)
        self.assertEqual(result["tokens"],6150)
        self.assertEqual(result["wall"],500)
        self.assertEqual(result["reads"],1)
        self.assertEqual(result["tail"],2050)
        self.assertAlmostEqual(result["usd"],0.021)
        self.assertAlmostEqual(result["tail_usd"],0.007)
        self.assertEqual(result["tail_ms"],165)
        self.assertEqual(result["later_hit"],0.5)

    def test_pairing_respects_task_and_round_and_includes_an_incorrect_session(self):
        from .stability import contrast
        s = dict(input=2000,cached=1000,output=50,status="completed",ms=100)
        row = dict(steps=[s,s], answer='{"total":18,"dispatch":3969}',ms=500,afterReadMs=0)
        pairs = {"1.pdf-open.stable":row,"2.pdf-open.auto":row,"2.pdf-open.stable":dict(row,ms=350),
                 "1.pdf-open.auto":dict(row,answer="{}")}
        result = contrast(pairs,"stable","auto")
        self.assertEqual(result, {"exact":1,"tokens":0,"usd":0,"ms":-150,"wins":0,"faster":1,"both":0,"n":2})
        del pairs["2.pdf-open.stable"]
        with self.assertRaises(ValueError):
            contrast(pairs,"stable","auto")

    def test_veto_subgroup_keeps_entire_pairs_excludes_ineligible_cases(self):
        from .stability import vetoed, ARMS
        from .demand import READER, wire

        rows = {f"{r}.pdf-open.{p}":dict(initial="{}") for r in (1,2) for p in ARMS}
        rows["2.pdf-open.aware"] = dict(initial=wire({"$mcpOutput":READER}))
        rows["1.ocr-en.aware"] = dict(initial="{}")
        self.assertEqual(set(vetoed(rows)), {"1.pdf-open."+arm for arm in ARMS})
