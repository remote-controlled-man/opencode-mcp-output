import unittest


class Prefix(unittest.TestCase):
    def test_coverage_and_cost_guards(self):
        from .prefix_run import jobs, LIMIT, BUDGET
        from .versions import QUESTIONS
        self.assertEqual((BUDGET,LIMIT),(.50,20))
        self.assertCountEqual(jobs(False),[(r,n,c) for r in (1,2) for n in QUESTIONS for c in ("steady","edit")])
        self.assertCountEqual(jobs(True),[(1,n,"edit") for n in QUESTIONS]+[(1,"word-stock","steady")])

    def test_request_cannot_rewrite_prior_input_or_change_catalog_or_key(self):
        from .prefix_run import Monitor
        sent=[]
        m=Monitor(lambda d: sent.append(d) or True)
        body = dict(input=[{"role":"user","content":"first"}],tools=[{"type":"function","name":"X"}],
                    prompt_cache_key="mcp-output-"+"1"*32)
        m.begin("x")
        m(body)
        self.assertEqual(sent[0]["prompt_cache_key"],"mcp-picks-"+"1"*32)
        self.assertEqual(body["prompt_cache_key"],"mcp-output-"+"1"*32)
        for delta in [dict(input=[{"role":"user","content":"other"}]),dict(tools=[]),
                      dict(prompt_cache_key="mcp-output-"+"2"*32)]:
            with self.assertRaises(ValueError):
                m({**body,**delta})
        self.assertTrue(m(dict(body,input=body["input"]+[{"role":"user","content":"next"}])))
        m.begin("x")
        with self.assertRaises(ValueError):
            m(dict(body,prompt_cache_key="mcp-output-"+"2"*32))
        m.begin("y")
        with self.assertRaises(ValueError):
            m(body)

    def test_append_requires_an_intact_source_and_a_current_page(self):
        from .prefix import audit
        from .native import catalogs
        from .history import blocks,read_records
        from copy import deepcopy
        rows=blocks(read_records("native"))["1.pdf-depot.edit.native"]["turns"]
        for t in rows:
            t["hint"]="none"
            t["steps"][0]["catalog"]=catalogs["pdf-depot",True]
        def score(ts):
            return audit("pdf-depot","edit","prefix",ts)
        with self.assertRaises(ValueError):
            score(rows)
        rows[2]["initial"]=rows[1]["initial"]
        self.assertTrue(all(t["supported"] for t in score(rows)))
        for field,invalid in [("added",None),("reader",True),("initial",rows[0]["initial"])]:
            bad=deepcopy(rows)
            bad[2][field]=invalid
            with self.assertRaises(ValueError):
                score(bad)
        rows[2]["added"]["value"]["text"]="stale"
        with self.assertRaises(ValueError):
            score(rows)

    def test_live_and_local_results_are_not_interchangeable(self):
        from .prefix import verified, check_offline
        from .records import read_records
        data=read_records("native")
        with self.assertRaises(ValueError):
            check_offline(data)
        with self.assertRaises(ValueError):
            verified(dict(example={"live":False,"scope":"a"*64}))

    def test_matching_controls_and_wrong_answer_key(self):
        from .history import blocks, read_records
        from .prefix import compare, verified
        from .versions import key
        from json import loads
        pilot = verified(blocks(read_records("prefix")))
        rows = compare(pilot)
        self.assertEqual(list(rows), ["Scoped","native R1","native R2","hybrid R1","hybrid R2"])
        for subset in rows.values():
            self.assertEqual(list(subset), list(pilot))
            for label,row in subset.items():
                # Generated PDF and DOCX containers vary across runs. Compare
                # the actual extraction and check byte changes within each run.
                self.assertEqual([t["sourceHash"] for t in row["turns"]],
                                 [t["sourceHash"] for t in pilot[label]["turns"]])
                a,b,c = [t["fileHash"] for t in row["turns"]]
                self.assertEqual((a!=b,b==c),(".edit." in label,True))
        answer = pilot["1.word-stock.steady.prefix"]["turns"][0]
        self.assertTrue(answer["fresh"] and answer["visible"])
        self.assertFalse(answer["exact"] or answer["supported"])
        self.assertEqual(list(loads(answer["answer"]).values()),list(key("word-stock","steady",0).values()))
