import unittest

from tests import driver


class Decisions(unittest.TestCase):
    def turn(self, reply, suffix="", arm="fill", *, prior=True, turn_class=None):
        from .decisions_run import DecisionTurn
        question = "Current file: Give the lot on page 11."
        calls = [{"call_id":driver.CALL_ID+"0","name":"reader_read_pdf_as_text","arguments":"{}"},
                 {"call_id":driver.CALL_ID+"0","output":'{"$mcpOutput":"mcp_output_read","ref":"latest","preview":[]}'}] if prior else []
        body = {"model":driver.MODEL, "tools":[{"type":"function","name":"mcp_output_read"}],
                "input":calls+[{"role":"user","content":question+suffix}]}
        sent = []
        turn = (turn_class or DecisionTurn)("pdf-three",arm,int(prior),"local",lambda data: sent.append(data) or reply,calls,[])
        turn.question = question
        chosen = turn.select_source(body)
        result = turn(body)
        self.assertEqual(len(sent),1)
        return turn, sent[0]["tool_choice"], chosen, result

    def test_choice_can_ignore_either_instruction(self):
        from .test_choice import Choice
        refresh = "\nReopen the configured file before answering."
        same = "\nVerified unchanged. Use the latest file result and read missing fields without reopening."
        reply = Choice.response(answer='{"lot":1}')
        t, choice, chosen, result = self.turn(reply, refresh)
        self.assertEqual(choice["mode"],"auto")
        self.assertEqual([f["name"] for f in choice["tools"]],["open_source","mcp_output_read"])
        self.assertEqual((t.hint,chosen,result),("reopen",driver.CALL_ID+"0",'{"lot":1}'))
        reply = Choice.response(call={"something":1})
        reply["output"][0].update(name="open_source",arguments="{}")
        t, again, chosen, result = self.turn(reply,same)
        self.assertEqual(again,choice)
        self.assertEqual((t.hint,t.source_id,chosen,result),("same",driver.CALL_ID+"1",None,None))
        self.assertFalse(t.snapshot)

    def test_direct_answer_without_any_source_is_recorded_not_overridden(self):
        from .test_choice import Choice
        t, choice, chosen, answer = self.turn(Choice.response(answer='{}'),arm="plain",prior=False)
        self.assertEqual(choice,{"type":"allowed_tools","mode":"auto","tools":[{"type":"function","name":"open_source"}]})
        self.assertIs(chosen,driver.NO_SOURCE)
        self.assertTrue(t.snapshot)
        self.assertIsNone(t.source_id)
        self.assertIsNone(t.initial)
        self.assertEqual(answer,'{}')

    def test_schedule_covers_each_arm_in_each_position_evenly_and_caps_attempts(self):
        from .decisions import schedule, LIMIT, BUDGET, ARMS
        from .decisions_run import todo
        from tempfile import TemporaryDirectory
        from pathlib import Path
        jobs = list(schedule())
        self.assertEqual((LIMIT,BUDGET,len(jobs),len(set(jobs))),(864,18,96,96))
        self.assertEqual(set(ARMS),{"refresh","plain","version","fill"})
        for r in range(1,4):
            for case in ("steady","edit"):
                for i in range(4):
                    position = [a for n,_,c,a in jobs[i::4] if n==r and c==case]
                    self.assertCountEqual(position,ARMS)
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"choices"
            self.assertEqual(todo(out,out.with_suffix(".ledger"),False),jobs)
            out.touch()
            with self.assertRaises(ValueError):
                todo(out,out.with_suffix(".ledger"),False)

    def test_scripted_reader_and_opening_use_the_same_route_as_model_actions(self):
        from .decisions_run import simulate
        from .test_choice import Choice
        same = "\nVerified unchanged. Use the latest file result and read missing fields without reopening."
        t, choice, chosen, read = self.turn(Choice.response(call={"ref":"latest","path":"/pages/10"}),same)
        self.assertEqual((chosen,read),(driver.CALL_ID+"0",{"ref":"latest","path":"/pages/10"}))
        with self.assertRaisesRegex(ValueError,"outside"):
            self.turn(Choice.response(call={"ref":"old","path":""}),same)
        with self.assertRaisesRegex(ValueError,"Unexpected source"):
            self.turn(Choice.response(answer="{}"),arm="refresh")
        reply = simulate({"input":[{"role":"user","content":"Current file: read"}],"tools":[{"parameters":{"properties":{}}}],"tool_choice":choice})
        self.assertEqual(reply["output"][0]["name"],"open_source")

    def trial(self, arm="plain"):
        from .versions import controls, key
        from .feedback import digest
        from .demand import wire
        from .records import read_records
        from .choice import metrics
        name = "read-zh"
        catalog = read_records("stability")["1.read-zh.stable"]["steps"][0]["catalog"]
        step = dict(ms=15, input=6000, cached=1000, output=20, model="gpt-5.5-test", tier="default",
                    action="answer", status="completed", catalog=catalog, prior=0)
        src = controls()[name+".old"]
        first = dict(steps=[dict(step,action="source"),step], ms=55, sourceHash=digest(src),
                     fileHash="a"*64, used=driver.CALL_ID+"0", initial=wire(src), added=None,
                     hint="none",answer=wire(key(name,"edit",0)),afterReadMs=0)
        second = dict(first,steps=[dict(step,prior=1)],ms=32,sourceHash=None,fileHash="b"*64,
                      answer=wire(key(name,"edit",1)))
        third = dict(second,answer=wire(key(name,"steady",2)))
        turns=[first,second,third]
        return dict(turns=turns,live=True,elapsed=150,attempt=4,committed=metrics(turns)["usd"])

    def test_no_source_and_stale_guesses_cannot_earn_current_credit(self):
        from .decisions import audit
        sample = self.trial()
        def score():
            return audit("read-zh","edit","plain",sample["turns"])
        rows = score()
        self.assertEqual([t["exact"] for t in rows],[True,True,False])
        self.assertEqual([t["fresh"] for t in rows],[True,False,False])
        self.assertEqual([t["oldAnswer"] for t in rows],[False,False,True])
        self.assertEqual([t["supported"] for t in rows],[True,False,False])
        for t in sample["turns"]:
            t.update(used=None,sourceHash=None,initial=None,steps=[dict(t["steps"][-1],prior=0)])
        self.assertFalse(any(t["fresh"] or t["supported"] for t in score()))
        sample["turns"][0]["used"]=driver.CALL_ID+"0"
        with self.assertRaises(ValueError):
            score()

    def test_reading_the_missing_page_can_recover_a_supported_answer(self):
        from .decisions import audit
        from .versions import controls, history, read_records, parse, wire
        ts=history.blocks(read_records("versions"))["1.pdf-depot.steady.version"]["turns"]
        for i,t in enumerate(ts):
            t["hint"] = "same" if i else "reopen"
        second = ts[1]
        second["answer"]='{"lot":1357}'
        def score():
            return audit("pdf-depot","steady","version",ts)[1]
        self.assertFalse(score()["supported"])
        answer = second["steps"][0]
        ref = parse(second["initial"])["ref"]
        page = controls()["pdf-depot.old"]["pages"][10]
        read = dict(answer,ms=10,action="read",read={"ref":ref,"path":"/pages/10"},result=wire(page))
        second["steps"].insert(0,read)
        second["ms"] += 100
        second["afterReadMs"] = answer["ms"]+1
        ts[2]["steps"][0]["prior"] += 1
        self.assertTrue(score()["supported"])
        self.assertFalse(score()["covered"])
        read["result"] = wire(controls()["pdf-depot.new"]["pages"][10])
        with self.assertRaises(ValueError):
            score()

    def test_a_positive_hint_can_be_followed_by_refresh_after_a_transient_fill(self):
        from .decisions import audit
        from .versions import history, read_records
        data=history.blocks(read_records("versions"))
        ts=data["1.pdf-depot.edit.refresh"]["turns"]
        for t,h in zip(ts,["reopen","reopen","same"]):
            t["hint"]=h
        ts[2]["added"]=data["1.pdf-depot.edit.fill"]["turns"][2]["added"]
        def score():
            return audit("pdf-depot","edit","fill",ts)[2]
        self.assertTrue(score()["supported"])
        self.assertEqual(score()["route"],"preview")
        ts[2]["hint"]="reopen"
        with self.assertRaisesRegex(ValueError,"expansion"):
            score()

    def test_decision_records_validate_hints_order_cost_and_live_flag(self):
        from .decisions import verified
        from .versions import history, read_records
        from .choice import metrics
        first="1.ocr-en.steady.refresh"
        row=history.blocks(read_records("versions"))[first]
        for t in row["turns"]:
            t["hint"]="none"
        row.update(attempt=6,committed=metrics(row["turns"])["usd"])
        def score():
            return verified({first:row},partial=True)
        self.assertEqual(len(score()[first]["turns"]),3)
        with self.assertRaisesRegex(ValueError,"schedule"):
            verified({first:row})
        for k,v in [("live",False),("attempt",7),("attempt",865),("committed",19),("committed",0.03)]:
            old=row[k]
            row[k]=v
            with self.assertRaises(ValueError):
                score()
            row[k]=old
        row["turns"][1]["hint"]="same"
        with self.assertRaisesRegex(ValueError,"hint"):
            score()

    def test_hints_no_source_and_ignored_refresh_costs_remain_in_the_denominator(self):
        from .decisions import summary, audit
        t=self.trial()["turns"]
        for row in t:
            row["hint"]="reopen"
        rows=audit("read-zh","edit","fill",t)
        m=summary({"1.read-zh.edit.fill":{"turns":rows,"elapsed":150}},"fill")
        self.assertEqual((m["exact"],m["supported"],m["oldAnswer"],m["stale"],m["absent"]),(2,1,1,2,0))
        self.assertEqual((m["sources"],m["reopen"],m["ignored"],m["same"],m["answers"]),(1,3,2,0,2))
        self.assertEqual((m["tokens"],m["wall"],m["calls"],m["cached"]),(24080,119,4,4000))
        self.assertAlmostEqual(m["usd"],0.1044)
        self.assertEqual(m["complete"],0)

    def test_economy_requires_both_dialogues_to_succeed(self):
        from .decisions import paired
        row=dict(steps=[dict(action="answer",input=10,cached=2,output=1,ms=1)],ms=2,supported=True,fresh=True)
        fast=dict(row,supported=False)
        slow=dict(row,ms=4,steps=[dict(row["steps"][0],input=20)])
        d={"one.fill":dict(turns=[row,fast,row]),"one.refresh":dict(turns=[slow,slow,slow])}
        self.assertEqual(paired(d,"fill"),(1,1,1,1,1,0,0))
        fast["supported"]=True
        self.assertEqual(paired(d,"fill"),(1,1,1,1,1,1,1))

    def test_tables_include_every_question_and_the_third_round(self):
        from .decisions import render, ARMS, audit
        from contextlib import redirect_stdout
        from io import StringIO
        out = StringIO()
        sample = self.trial()
        sample["turns"] = audit("read-zh","edit","plain",sample["turns"])
        with redirect_stdout(out):
            render({"3.read-zh.edit."+a:sample for a in ARMS})
        table=out.getvalue()
        self.assertIn("| Round 3 | plain | 2/3 | 1 | 1 |",table)
        self.assertIn("| First changed question | plain | 1/1 | 0 | 0 |",table)
        self.assertIn("| 3.read-zh.edit.plain | 3 | none | answer |",table)
        self.assertIn("24,080",table)
        self.assertIn("0.104400",table)

    def test_reusing_a_repeat_reference_reconstructs_previous_visible_pages(self):
        from .decisions import audit
        from .versions import history, read_records, wire, parse
        ts=history.blocks(read_records("versions"))["1.pdf-depot.steady.refresh"]["turns"]
        for t in ts:
            t["hint"]="none"
        # First response also read page 11. Opening for Q2 can now show only its reference.
        s=ts[0]["steps"][0]
        first=parse(ts[0]["initial"])
        second=parse(ts[1]["initial"])
        page=second.pop("preview")[0]
        ts[0]["steps"].insert(1,dict(s,action="read",ms=2,read={"ref":first["ref"],"path":page["path"]},result=wire(page["value"])))
        ts[0]["afterReadMs"]=ts[0]["steps"][-1]["ms"]
        ts[0]["ms"]+=5
        second.update(sameAsCall="read_3_0",paths=[page["path"]])
        ts[1]["initial"]=wire(second)
        for step in ts[1]["steps"]:
            step["prior"]=2
        ts[2].update(used=ts[1]["used"],sourceHash=None,initial=ts[1]["initial"],steps=[dict(ts[2]["steps"][-1],prior=3)])
        rows=audit("pdf-depot","steady","plain",ts)
        self.assertTrue(rows[-1]["supported"])

    def test_unchanged_notices_are_audited_against_prior_version_even_when_model_opens(self):
        from .decisions import audit, summary
        from .versions import history, read_records
        ts=history.blocks(read_records("versions"))["1.read-zh.edit.refresh"]["turns"]
        for t,notice in zip(ts,["reopen","same","reopen"]):
            t["hint"]=notice
        rows=audit("read-zh","edit","version",ts)
        d={"1.read-zh.edit.version":dict(turns=rows,elapsed=45000)}
        m=summary(d,"version")
        self.assertEqual((m["bad_same"],m["reopened"],m["fresh"]),(1,1,3))
        self.assertEqual(m["ignored"],0)
