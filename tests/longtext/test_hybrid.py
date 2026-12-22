import unittest

from tests import driver
from . import test_decisions


class Hybrid(unittest.TestCase):
    def turn(self, reply, suffix="", **kwargs):
        from .hybrid_run import HybridTurn
        return test_decisions.Decisions.turn(self,reply,suffix,turn_class=HybridTurn,**kwargs)

    def test_only_verified_history_unlocks_choice(self):
        from .test_choice import Choice as Responses
        same = "\nVerified unchanged. Use the latest file result and read missing fields without reopening."
        reopen = "\nReopen the configured file before answering."
        answer = Responses.response(answer="{}")
        read = Responses.response(call={"ref":"latest","path":"/pages/10"})
        opening = Responses.response(call={"unused":1})
        opening["output"][0].update(name="open_source",arguments="{}")
        for prior, suffix in ((False,reopen),(True,reopen),(True,""),(False,same)):
            with self.subTest(prior=prior,suffix=suffix):
                for reply in (answer,read):
                    with self.assertRaisesRegex(ValueError,"Unexpected source"):
                        self.turn(reply,suffix,arm="hybrid",prior=prior)
                t,choice,chosen,result = self.turn(opening,suffix,arm="hybrid",prior=prior)
                self.assertTrue(t.forced)
                self.assertEqual(choice,{"type":"function","name":"open_source"})
                self.assertEqual((t.snapshot,chosen,result),(False,None,None))
        for reply, action in ((answer,"answer"),(read,"read"),(opening,"source")):
            t,choice,chosen,_ = self.turn(reply,same,arm="hybrid")
            self.assertFalse(t.forced)
            self.assertEqual(choice["mode"],"auto")
            self.assertEqual(t.steps[0]["action"],action)
            self.assertEqual(chosen,None if action=="source" else driver.CALL_ID+"0")
        with self.assertRaisesRegex(ValueError,"Unexpected question"):
            self.turn(answer,reopen+same,arm="hybrid")
        t,_,_,_ = self.turn(answer,reopen,arm="fill")
        self.assertFalse(t.forced)
        self.assertTrue(self.turn(opening,arm="refresh")[0].forced)

    def test_each_pair_occurs_in_each_position_once(self):
        from .hybrid import schedule, LIMIT, BUDGET, ARMS
        from .hybrid_run import todo
        from .versions import QUESTIONS
        from tempfile import TemporaryDirectory
        from pathlib import Path
        jobs = list(schedule())
        self.assertEqual((LIMIT,BUDGET,len(jobs),len(set(jobs))),(648,15,72,72))
        self.assertEqual(set(ARMS),{"refresh","fill","hybrid"})
        for name in QUESTIONS:
            for case in ("steady","edit"):
                block = [(r,a) for r,n,c,a in jobs if n==name and c==case]
                for i in range(3):
                    self.assertCountEqual([a for r,a in block if r==i+1],ARMS)
                    self.assertCountEqual([a for _,a in block[i::3]],ARMS)
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"hybrid"
            self.assertEqual(todo(out,out.with_suffix(".ledger"),False),jobs)

    def test_recorded_constraint_and_source_are_both_required(self):
        from .hybrid import audit
        from .versions import history, read_records
        ts=history.blocks(read_records("versions"))["1.pdf-depot.edit.fill"]["turns"]
        for t,h in zip(ts,["reopen","reopen","same"]):
            t.update(hint=h,forced=h!="same")
        def score():
            return audit("pdf-depot","edit","hybrid",ts)
        self.assertTrue(all(t["supported"] for t in score()))
        self.assertIsNotNone(ts[2]["added"])
        ts[1]["forced"]=False
        with self.assertRaisesRegex(ValueError,"constraint"):
            score()
        ts[1]["forced"]=True
        ts[1]["sourceHash"]=None
        with self.assertRaisesRegex(ValueError,"receipt"):
            score()

    def test_untrusted_same_is_a_measured_failure_even_if_answer_matches(self):
        from .hybrid import audit
        ts=test_decisions.Decisions().trial()["turns"]
        for t,h in zip(ts,["reopen","same","same"]):
            t.update(hint=h,forced=h!="same")
        rows=audit("read-zh","edit","hybrid",ts)
        self.assertTrue(rows[1]["exact"])
        self.assertFalse(rows[1]["fresh"] or rows[1]["supported"] or rows[1]["prior_current"])

    def test_tables_keep_forced_and_voluntary_calls_distinct(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from .hybrid import ARMS, audit, render
        from .versions import history, read_records
        sample = history.blocks(read_records("versions"))["1.read-zh.steady.refresh"]
        data = {}
        for arm in ARMS:
            ts = [dict(t,hint="none" if arm=="refresh" else ("same" if i else "reopen"),
                       forced=arm=="refresh" or (arm=="hybrid" and not i))
                  for i,t in enumerate(sample["turns"])]
            data["3.read-zh.steady."+arm] = dict(sample,turns=audit("read-zh","steady",arm,ts))
        out = StringIO()
        with redirect_stdout(out):
            render(data)
        table = out.getvalue()
        self.assertIn("| All | hybrid | 1 | 2 | 2 | 0.00% | 0.00% | 0.00% | 0.00% |",table)
        self.assertIn("| Round 3 | hybrid | 3/3 | 3 | 3 |",table)
        self.assertIn("| 3.read-zh.steady.hybrid | 1 | reopen | forced | source",table)
        self.assertIn("| 3.read-zh.steady.hybrid | 2 | same | auto | source",table)

    def test_missing_history_aborts_before_inference(self):
        from .hybrid_run import HybridTurn
        prior = [{"call_id":driver.CALL_ID+"0","output":"{}"}]
        turn = HybridTurn("pdf-three","hybrid",1,"local",self.fail,prior,[])
        turn.question = "Current file: Give the lot on page 11."
        same = "\nVerified unchanged. Use the latest file result and read missing fields without reopening."
        request = {"model":driver.MODEL, "tools":[{"type":"function","name":"mcp_output_read"}],
                   "input":[{"role":"user","content":turn.question+same}]}
        with self.assertRaisesRegex(ValueError,"Lost dialogue history"):
            turn.select_source(request)

    def test_missing_notice_needs_an_open_even_after_a_valid_receipt(self):
        from .hybrid import audit
        from .versions import history, read_records
        ts=history.blocks(read_records("versions"))["1.read-zh.steady.refresh"]["turns"]
        for t in ts:
            t.update(hint="none",forced=True)
        self.assertTrue(all(t["fresh"] for t in audit("read-zh","steady","hybrid",ts)))
        ts[-1]["forced"]=False
        with self.assertRaisesRegex(ValueError,"constraint"):
            audit("read-zh","steady","hybrid",ts)

    def test_thirty_percent_requires_all_three_and_six_supported_answers(self):
        from .hybrid import at_target
        base = dict(steps=[dict(input=100,cached=0,output=0,ms=1)],ms=100,supported=True)
        fast = dict(steps=[dict(input=70,cached=0,output=0,ms=1)],ms=70,supported=True)
        data = {"one.refresh":{"turns":[base]*3},"one.hybrid":{"turns":[fast]*3}}
        self.assertEqual(at_target(data,"hybrid"),(1,1,1,1))
        fast["ms"] = 71
        self.assertEqual(at_target(data,"hybrid"),(1,1,0,0))
        fast.update(ms=60,supported=False)
        self.assertEqual(at_target(data,"hybrid"),(1,1,1,0))
        base["steps"][0]["cached"] = 50
        self.assertEqual(at_target(data,"hybrid"),(1,0,1,0))
