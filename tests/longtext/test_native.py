import unittest


class Native(unittest.TestCase):
    def test_schedule_spends_only_on_new_policy_in_two_rounds(self):
        from .native import schedule, LIMIT, BUDGET
        from .versions import QUESTIONS
        jobs = list(schedule())
        self.assertEqual((LIMIT,BUDGET,len(jobs)),(144,1.50,16))
        self.assertCountEqual(jobs,[(i,name,c,"native") for i in (1,2) for name in QUESTIONS for c in ("steady","edit")])

    def test_no_model_opener_before_a_real_result(self):
        from .native_run import NativeTurn
        from tests.driver import MODEL
        turn = NativeTurn("pdf-three","native",0,"local",self.fail,[],[])
        turn.question = "Current file: give the lot on page 7."
        with self.assertRaisesRegex(ValueError,"local source"):
            turn({"model":MODEL,"tools":[],"input":[{"role":"user","content":turn.question}]})

    def test_local_calls_have_receipts_and_no_billed_opener(self):
        from .native import audit, catalogs
        from .versions import history, read_records
        ts=history.blocks(read_records("versions"))["1.pdf-depot.edit.fill"]["turns"]
        for i,t in enumerate(ts):
            t.update(used="call_mcp_refresh_"+str(min(i,1))*32,reader=i<2,hint="none" if i<2 else "same")
            t["steps"] = [dict(t["steps"][-1],catalog=catalogs[("pdf-depot",t["reader"])])]
        def score():
            return audit("pdf-depot","edit","native",ts)
        self.assertEqual(sum(t["supported"] for t in score()),3)
        ts[2]["reader"]=True
        with self.assertRaises(ValueError):
            score()
        ts[2]["reader"]=False
        ts[1]["sourceHash"]=None
        with self.assertRaises(ValueError):
            score()

    def test_historical_comparison_keeps_matching_rounds_without_extra_spend(self):
        from .native import comparisons, schedule
        new = {".".join(map(str,job)):{"turns":[{"steps":[{"model":"gpt-5.5-2026-04-23"}]}]} for job in schedule()}
        paired = comparisons(new)
        self.assertEqual(len(paired),48)
        self.assertFalse(any(k.startswith("3.") or k.endswith(".fill") for k in paired))
        new.pop(next(iter(new)))
        with self.assertRaisesRegex(ValueError,"Matched"):
            comparisons(new)

    def test_cache_threshold_holds_tokens_fixed_and_includes_output(self):
        from .native import break_even
        self.assertAlmostEqual(break_even(dict(inputs=1000000,output=100000),5.75),.5)
        self.assertGreater(break_even(dict(inputs=1000000,output=100000),3),1)
