import unittest


class Versions(unittest.TestCase):
    def test_schedule_and_freshness_keys(self):
        from .versions import schedule, key, QUESTIONS, ARMS
        jobs=list(schedule())
        self.assertEqual(len(set(jobs)),48)
        self.assertEqual(len(jobs),48)
        for name, questions in QUESTIONS.items():
            for arm in ARMS:
                for case in ("steady","edit"):
                    self.assertEqual(sum(j[1:]==(name,case,arm) for j in jobs),2)
            for i,(text,_) in enumerate(questions):
                old,new=key(name,"steady",i),key(name,"edit",i)
                self.assertEqual(old==new,i==0)
                self.assertEqual(old.keys(),new.keys())
                self.assertTrue(all(str(v) not in text for v in new.values()))

    def test_route_requires_a_verified_user_suffix_and_a_visible_source(self):
        from .versions_run import FileTurn
        from tests.driver import CALL_ID
        q = "Current file: read page 11"
        turn = FileTurn("pdf-three","fill",2,"local",None,[],[])
        turn.question = q
        last = {"role":"user","content":[{"type":"input_text","text":q}]}
        notice = "\nVerified unchanged. Use the latest file result and read missing fields without reopening."
        source = {"type":"function_call_output","call_id":CALL_ID+"1","output":notice}
        body = {"input":[source,last]}
        self.assertIsNone(turn.select_source(body))
        last["content"][0]["text"] += notice
        self.assertEqual(turn.select_source(body),CALL_ID+"1")
        with self.assertRaises(ValueError):
            turn.select_source({"input":[last]})

    def test_resume_uses_whole_dialogues_and_new_caps(self):
        from .versions_run import todo, LIMIT, BUDGET
        from pathlib import Path
        from tempfile import TemporaryDirectory
        self.assertEqual((LIMIT,BUDGET),(432,12))
        with TemporaryDirectory() as d:
            out,log=Path(d)/"o",Path(d)/"l"
            self.assertEqual(len(todo(out,log,False)),48)
            out.touch()
            with self.assertRaises(ValueError):
                todo(out,log,False)
            with self.assertRaises(ValueError):
                todo(out,log,True)

    def test_current_source_and_answer_are_separate_even_if_the_answer_was_guessed(self):
        from .versions import observations, controls
        from .records import read_records
        from .feedback import digest
        from .demand import wire
        from tests.driver import CALL_ID
        docs = controls()
        old = docs["read-zh.old"]
        new = docs["read-zh.new"]
        catalog = read_records("stability")["1.read-zh.stable"]["steps"][0]["catalog"]
        source = dict(ms=1, input=4000, cached=32, output=20, model="gpt-5.5-test", tier="default",
                      action="source", status="completed", catalog=catalog, prior=0)
        answer = dict(source,action="answer",prior=1)
        first = dict(steps=[source,dict(answer,prior=0)],ms=3,sourceHash=digest(old),fileHash="a"*64,
                     initial=wire(old),added=None,answer='{"record":713,"mornings":12}',used=CALL_ID+"0",afterReadMs=0)
        second = dict(first,steps=[answer],sourceHash=None,fileHash="b"*64,answer='{"duplicates":9,"rain":2}')
        third = dict(second,answer='{"archive":924,"metres":1}')
        def score():
            return observations("read-zh","edit","fill",[first,second,third],docs,catalog)
        rows = score()
        self.assertEqual([r["fresh"] for r in rows],[True,False,False])
        self.assertEqual([r["exact"] for r in rows],[True,True,False])
        self.assertEqual([r["oldAnswer"] for r in rows],[False,False,True])
        second.update(steps=[dict(source,prior=1),answer],sourceHash=digest(new),initial=wire(new),used=CALL_ID+"1")
        third.update(initial=wire(new),used=CALL_ID+"1",steps=[dict(answer,prior=2)])
        self.assertTrue(all(r["fresh"] for r in score()))
        for edit in (dict(used=CALL_ID+"0"), dict(initial=wire(old)), dict(fileHash=first["fileHash"]),
                     dict(added={"path":"/content","value":"fake"}), dict(afterReadMs=99)):
            before = third.copy()
            third.update(edit)
            with self.assertRaises(ValueError):
                score()
            third.update(before)

    def test_fill_requires_the_unseen_page_of_the_selected_version(self):
        from .versions import controls, validate_delivery
        from .demand import READER,wire
        from tests.driver import CALL_ID
        doc = controls()["pdf-depot.new"]
        v = dict(fields={"pages":12,"total_pages":"number","extracted_pages":12,"full_text":"string"},
                 metadata={"total_pages":12},ref="Z"*16,preview=[dict(path="/pages/10",value=doc["pages"][10])])
        v["$mcpOutput"] = READER
        t = dict(initial=wire(v),added=None,steps=[],used=CALL_ID+"1",sourceHash="123")
        seen = {}
        self.assertEqual(validate_delivery("pdf-depot","fill",1,t,doc,seen),"preview")
        add = dict(path="/pages/6",value=doc["pages"][6])
        later = dict(t,initial=wire(dict(v,preview=[*v["preview"],add])),added=add,sourceHash=None)
        self.assertEqual(validate_delivery("pdf-depot","fill",2,later,doc,seen),"fill")
        for bad in [dict(add,path="/pages/10"),dict(add,value=doc["pages"][5])]:
            with self.assertRaises(ValueError):
                validate_delivery("pdf-depot","fill",2,dict(later,added=bad),doc,seen)
        with self.assertRaises(ValueError):
            validate_delivery("pdf-depot","version",2,later,doc,seen)
        with self.assertRaises(ValueError):
            validate_delivery("pdf-depot","fill",1,dict(t,initial=wire(dict(v,ref="z"))),doc,{})

    def test_schedule_rejects_dry_records_and_incomplete_measurements(self):
        from .versions import verified, schedule
        tag=".".join(map(str,next(schedule())))
        with self.assertRaisesRegex(ValueError,"schedule"):
            verified({tag:{}})
        with self.assertRaisesRegex(ValueError,"scripted"):
            verified({tag:{"live":False}},partial=True)

    def test_metrics_count_the_reader_after_a_skipped_call_and_joint_wins(self):
        from .versions import stats, paired
        s=dict(ms=20,input=100,cached=80,output=5)
        a=dict(ms=37,steps=[s],afterReadMs=0,route="fill",sourceHash=None,exact=True,fresh=True,oldAnswer=False)
        b=dict(a,ms=79,steps=[dict(s,read={},result="[]"),s],afterReadMs=29,route="skip",exact=False)
        d={"1.pdf-depot.edit.fill":dict(turns=[a,a,a],elapsed=134),
           "1.pdf-depot.edit.version":dict(turns=[a,b,b],elapsed=250)}
        m=stats(d,"version")
        self.assertEqual((m["reads"],m["tokens"],m["tail"],m["tailMs"],m["wall"],m["elapsed"]),(2,525,210,58,195,250))
        self.assertAlmostEqual(m["usd"],0.00145)
        self.assertEqual(m["exact"],1)
        p=paired(d,"fill","version")
        self.assertEqual((p["triple"],p["qualified"]),(1,0))
        b["exact"]=True
        self.assertEqual(paired(d,"fill","version")["qualified"],1)
        b["fresh"]=False
        self.assertEqual(paired(d,"fill","version")["qualified"],0)
        self.assertEqual(stats(d,"fill",(1,2))["tokens"],210)

    def test_first_answer_request_distinguishes_current_source_from_visible_target(self):
        from .versions import covered
        from .demand import wire
        t = dict(initial=wire({"preview":[{"path":"/pages/10"}]}),added=None,steps=[],fresh=True,route="skip")
        self.assertFalse(covered("pdf-depot",[t,t,t],2))
        self.assertTrue(covered("pdf-depot",[t,t,t],1))
        self.assertTrue(covered("pdf-depot",[t,t,dict(t,added={"path":"/pages/6"})],2))
        self.assertFalse(covered("pdf-depot",[t,dict(t,fresh=False)],1))
        self.assertTrue(covered("word-stock",[t],0))

    def test_report_records_all_questions_and_keeps_post_edit_results_separate(self):
        from .versions import render
        from io import StringIO
        from contextlib import redirect_stdout
        s = dict(input=1000,cached=250,output=10,ms=21,action="answer")
        q = dict(ms=44,afterReadMs=0,steps=[s],route="inline",sourceHash="stamp",fresh=True,
                 exact=True,oldAnswer=False,covered=True,initial="{}")
        rows = {f"1.read-zh.{case}.{arm}":dict(turns=[q,q,q],elapsed=140,attempt=6,committed=0.1)
                for case in ("edit","steady") for arm in ("refresh","version","fill")}
        with redirect_stdout(StringIO()) as log:
            render(rows)
        text = log.getvalue()
        self.assertIn("| After edit | fill | 2/2 |",text)
        self.assertIn("| All | fill | 6/6 |",text)
        self.assertIn("6,060",text)
        self.assertIn("1.read-zh.edit.fill | 3 | inline",text)
