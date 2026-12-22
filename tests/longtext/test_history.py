import unittest


class History(unittest.TestCase):
    def test_paired_schedule_and_new_questions_without_answer_leaks(self):
        from .history import ARMS, QUESTIONS, schedule
        jobs = list(schedule())
        self.assertEqual(len(jobs), 48)
        self.assertEqual(len(set(jobs)), 48)
        self.assertEqual(len(QUESTIONS), 4)
        for name, questions in QUESTIONS.items():
            self.assertEqual(len(questions), 3)
            for text, key in questions:
                for value in key.values():
                    self.assertNotIn(str(value), text)
            for arm in ARMS:
                self.assertEqual(len({i%4 for i,(_,n,p) in enumerate(jobs) if n==name and p==arm}), 3)

    def test_snapshot_answers_from_prior_content_and_retains_history(self):
        from .history_run import Turn
        from .test_choice import Choice
        from .usage import MODEL
        from tests.driver import CALL_ID

        seen = []
        def send(body):
            seen.append(body)
            return Choice.response(answer='{"answer":5}')
        tool = {"type":"function", "name":"mcp_output_read"}
        past = [{"role":"user","content":"first"},
                {"type":"function_call","call_id":CALL_ID+"0","name":"files_read_text_file","arguments":"{}"},
                {"type":"function_call_output","call_id":CALL_ID+"0","output":'{"content":"5"}'},
                {"role":"assistant","content":"{}"}]
        turn = Turn("read-zh", "snapshot", 1, "local", send, past[1:3], ["{}"])
        body = dict(model=MODEL, tools=[tool], input=[*past, {"role":"user","content":"next"}])
        self.assertEqual(turn(body), '{"answer":5}')
        self.assertEqual(seen[0]["input"],body["input"])
        self.assertEqual(seen[0]["tool_choice"],"none")
        self.assertEqual(turn.steps[0]["action"],"answer")
        with self.assertRaises(ValueError):
            turn(body)
        bad = Turn("read-zh", "snapshot", 1, "local", send, past[1:3], ["{}"])
        with self.assertRaisesRegex(ValueError,"history"):
            bad(dict(body, input=body["input"][3:]))
        self.assertEqual(len(seen),1)

    def test_public_runner_resumes_only_complete_dialogues_in_order(self):
        from .history_run import todo
        from .history import schedule
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import json

        with TemporaryDirectory() as root:
            out, ledger = Path(root)/"result", Path(root)/"meter"
            self.assertEqual(todo(out,ledger,False), list(schedule()))
            ledger.write_text('{"state":"complete","attempt":6,"committed":0.12}\n')
            key = ".".join(map(str,next(schedule())))
            row = dict(live=True, attempt=6, committed=0.12, turns=[{"steps":[{},{}]}]*3)
            out.write_text(json.dumps([key,row])+"\n")
            self.assertEqual(todo(out,ledger,True),list(schedule())[1:])
            with self.assertRaises(ValueError):
                todo(out,ledger,False)
            for bad in [dict(row, live=False),dict(row,turns=[]),dict(row,attempt=5)]:
                out.write_text(json.dumps([key,bad])+"\n")
                with self.assertRaises(ValueError):
                    todo(out,ledger,True)

    def test_changed_sources_history_or_references_invalidate_reuse(self):
        from .history import audit
        from .records import read_records
        from .stability import expand
        from .demand import wire
        from tests.driver import CALL_ID

        data = expand(read_records("stability"))
        sample = data["1.word-stock.stable"]
        source = sample["initial"]
        ref = "A"*16
        link = wire({"$mcpOutput":"mcp_output_read","ref":ref,"sameAsCall":CALL_ID+"0"})
        first = dict(sample["steps"][0], action="source", prior=0)
        last = dict(sample["steps"][1], action="answer", prior=0)
        def turn(i, view):
            return dict(initial=view, sourceHash=sample["sourceHash"], answer="{}", ms=sample["ms"],
                        steps=[dict(s,prior=i) for s in (first,last)], afterReadMs=0)
        turns = [turn(0,source),turn(1,link),turn(2,link.replace(ref,"B"*16))]
        self.assertEqual(audit("word-stock", "reuse", turns, data), ["inline","repeat","repeat"])
        for bad in (dict(initial=link),dict(sourceHash=None),dict(initial=turns[2]["initial"].replace(CALL_ID+"0","unknown")),
                    dict(steps=[first,last]),dict(steps=[dict(first,prior=2),dict(last,prior=2,catalog="c"*64)])):
            with self.assertRaises(ValueError):
                audit("word-stock","reuse",[turns[0],turns[1],dict(turns[2],**bad)],data)

    def test_pdf_revisit_requires_a_real_matching_page_and_checks_snapshot_reads(self):
        from .history import audit
        from .records import read_records
        from .stability import expand
        from .demand import wire
        from tests.driver import parse, CALL_ID
        from copy import deepcopy

        data = expand(read_records("stability"))
        sample = data["1.pdf-depot.stable"]
        doc = parse(data["1.pdf-depot.eager"]["initial"])["data"]
        view = parse(sample["initial"])
        turns = []
        for i in range(3):
            row = deepcopy(sample)
            for action, s in zip(["source","answer"],row["steps"]):
                s.update(action=action,prior=i)
            turns.append(row)
        second = dict(view, ref="B"*16, preview=[{"path":"/pages/10","value":doc["pages"][10]}])
        turns[1]["initial"] = wire(second)
        repeat = dict(view, ref="C"*16, paths=["/pages/6"],sameAsCall=CALL_ID+"0")
        del repeat["preview"]
        turns[2]["initial"] = wire(repeat)
        self.assertEqual(audit("pdf-depot","reuse",turns,data),["preview","preview","repeat"])
        turns[2]["initial"] = wire(dict(repeat,paths=["/pages/10"]))
        with self.assertRaises(ValueError):
            audit("pdf-depot","reuse",turns,data)
        # A full read on the second turn takes precedence over the original page preview.
        follow = deepcopy(turns)
        question = follow[1]
        from .stability import restored
        full = restored(data["1.pdf-depot.eager"]["initial"])
        question["steps"].insert(1, dict(question["steps"][0], action="read", ms=1,
                                         read={"ref":second["ref"],"path":""}, result=wire(full)))
        question["afterReadMs"] = question["steps"][-1]["ms"]
        for s in follow[2]["steps"]:
            s["prior"] = 3
        follow[2]["initial"] = wire(dict(repeat, sameAsCall="read_2_1"))
        self.assertEqual(audit("pdf-depot","reuse",follow,data),["preview","preview","repeat"])
        follow[2]["initial"] = wire(dict(repeat, sameAsCall="read_3_1"))
        with self.assertRaisesRegex(ValueError,"page reference"):
            audit("pdf-depot","reuse",follow,data)
        for i in [1,2]:
            turns[i].update(initial=sample["initial"],sourceHash=None)
        question = turns[1]
        question["steps"][0].update(action="read",read={"ref":view["ref"],"path":"/pages/10"},
                                    result=wire(doc["pages"][10]))
        question["afterReadMs"] = question["steps"][-1]["ms"]
        turns[2]["steps"].pop(0)
        self.assertEqual(audit("pdf-depot","snapshot",turns,data), ["preview","snapshot","snapshot"])
        question["steps"][0]["result"] = wire(doc["pages"][9])
        with self.assertRaises(ValueError):
            audit("pdf-depot","snapshot",turns,data)

    def test_question_costs_include_recovery_and_paired_dialogue_wins(self):
        from .history import summarize, contrast
        step = dict(input=500,cached=200,output=10,ms=10,status="completed")
        a = dict(ms=42, steps=[step, dict(step, read={}, result='{}'),step], afterReadMs=12,
                 answer='{"notes":713,"width":1786}', sourceHash="a",initial="{}")
        b = dict(a, ms=23, steps=[step, step],afterReadMs=0, answer="{}")
        rows = {"1.ocr-en.reuse":dict(turns=[a,b,b], elapsed=120),
                "1.ocr-en.stable":dict(turns=[a,a,a], elapsed=160)}
        m = summarize(rows, "reuse")
        self.assertEqual((m["exact"],m["tokens"],m["calls"],m["reads"],m["wall"],m["elapsed"]),
                         (1,3570,7,1,88,120))
        self.assertAlmostEqual(m["usd"],.0133)
        self.assertEqual(m["tail"],510)
        self.assertEqual(summarize(rows, "reuse", (1,2))["tokens"],2040)
        wins = contrast(rows,"reuse","stable")
        self.assertEqual(wins["triple"],1)
        self.assertEqual(wins["fully_correct"],0)
        self.assertEqual(wins["qualified"],0)
        for row in rows.values():
            row["turns"][1] = dict(row["turns"][1], answer='{"harbour":184,"island":137}')
            row["turns"][2] = dict(row["turns"][2], answer='{"archive":924,"sum":321}')
        self.assertEqual(contrast(rows,"reuse","stable")["qualified"],1)
        del rows["1.ocr-en.reuse"]
        with self.assertRaises(ValueError):
            contrast(rows,"reuse","stable")

    def test_public_dialogues_require_a_complete_schedule_and_lossless_blocks(self):
        from .history import blocks, verify, schedule
        from .stability import expand
        from .records import read_records

        with self.assertRaisesRegex(ValueError, "schedule"):
            verify({})
        data = expand(read_records("stability"))
        v = data["1.ocr-en.eager"]
        raw = {"a":{"turns":[v,v,v]}, "b":{"turns":[dict(v,initial=v["initial"]+" "),v,v]}}
        compact = blocks(raw, pack=True)
        self.assertEqual(compact["b"]["turns"][-1]["initial"], {"sameAs":"a.1"})
        self.assertNotEqual(compact["b"]["turns"][0]["initial"], v["initial"])
        self.assertEqual(blocks(compact),raw)
        with self.assertRaises(ValueError):
            blocks({"b":compact["b"]})
        key = ".".join(map(str,next(schedule())))
        with self.assertRaisesRegex(ValueError, "local"):
            verify({key:dict(raw["a"],live=False)}, partial=True)

    def test_report_renders_the_snapshot_and_separates_cost_of_later_questions(self):
        from .history import table
        step = dict(input=500, cached=200, output=10, ms=10, status="completed")
        a = dict(ms=42, steps=[step,step], afterReadMs=0, initial="{}", sourceHash="a",
                 answer='{"notes":713,"width":1786}')
        b = dict(a, steps=[step], sourceHash=None)
        rows = {"1.ocr-en.snapshot":dict(turns=[a,b,b],elapsed=150)}
        line = table(rows,"snapshot","All")
        self.assertIn("1/3", line)
        self.assertIn("2,040",line)
        self.assertIn("0.007600", line)
        self.assertIn("0.150", line)
        later = table(rows,"snapshot","Later",(1,2))
        self.assertIn("1,020", later)
        self.assertIn("0.003800",later)
        self.assertNotIn("0.150",later)
        b = dict(b, steps=[dict(step, read={}, result="{}"),step], afterReadMs=11)
        rows["1.ocr-en.snapshot"]["turns"][1] = b
        from .history import summarize
        self.assertEqual(summarize(rows,"snapshot")["tail"],510)

    def test_same_path_control_rejects_stale_views_and_requires_new_content(self):
        from .history_change import verify
        from .feedback import digest
        from .demand import wire

        old, new = {"x":"a"}, {"x":"b"}
        first = (wire(old),digest(old),None)
        again = (wire({"$mcpOutput":"mcp_output_read","sameAsCall":"prior"}),digest(old),wire(old))
        last = (wire(new),digest(new),None)
        verify([first,again,last])
        with self.assertRaises(ValueError):
            verify([first,(again[0],digest(old),wire([old])),last])
        for bad in [[first,again,first],[first,first,last],[first,again,(wire(old),digest(new),None)],
                    [first,again,(again[0],digest(new),wire([new]))]]:
            with self.assertRaises(ValueError):
                verify(bad)
