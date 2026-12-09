import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from interview import Interview
from router import route_task
from controller import run_review
import profile as htf
sys.path.insert(0,str(ROOT/"tests"))
from benchmark_v2 import dataset, run_case, context
from evaluate_results import evaluate

class InterviewTests(unittest.TestCase):
    def test_turns(self):
        s=Interview(source_available=True)
        q=s.ask(["What stands out?"])[0]
        s.confirm("view","Loss",q)
        with self.assertRaises(ValueError): s.ask(["What stands out!"])
        s.confirm("reasons","The empty chair")
        s.confirm("evidence","Line 1")
        self.assertEqual(s.state,"DRAFT_READY")
        with self.assertRaises(ValueError): s.ask(["More?"])
        s.draft("a")
        with self.assertRaises(ValueError): s.review("b",{"status":"FINAL_READY"})
        s.review("a",{"status":"FINAL_READY"})
        self.assertEqual(s.state,"FINAL_READY")
        s.confirm("view","Hope")
        self.assertEqual(s.state,"REASONING_INCOMPLETE")
    def test_missing_rejected(self):
        s=Interview(source_available=True)
        s.confirm("view","Hope"); s.confirm("reasons","Light")
        s.confirm("missing","page"); s.confirm("evidence","image")
        self.assertEqual(s.state,"EVIDENCE_INCOMPLETE")
        s.confirm("resolved","page")
        s.confirm("associations","Spring"); s.confirm("rejected","Spring")
        self.assertNotIn("Spring",s.associations)
        self.assertEqual(s.state,"DRAFT_READY")
    def test_router(self):
        r=route_task({"primary_genre":"literary","secondary_genres":["academic"],"personal":True,"ready":True,"mode":"DEEP"})
        self.assertFalse(r["interview"])
        self.assertIn("references/pdf-writing-methods.md",r["modules"])
        self.assertEqual(len(r["modules"]),len(set(r["modules"])))
        self.assertTrue(all((ROOT/m).is_file() for m in r["modules"]))

class ControllerTests(unittest.TestCase):
    def test_fresh_critics(self):
        calls=[]
        def model(messages,structured=False):
            calls.append(messages[0]["content"])
            if not structured: return "Draft"
            return json.dumps({"findings":[],"claims":[{"claim_id":"1","claim_text":"A","source_type":"SOURCE","adoption_status":"NOT_APPLICABLE","verification_status":"VERIFIED"}],"claim_coverage":True,"evidence_coverage":True})
        r=run_review(model,"task","source",[])
        self.assertEqual(r["gate"]["status"],"FINAL_READY")
        self.assertEqual(len(calls),7)
    def test_bad_critic(self):
        r=run_review(lambda m,structured=False: "invalid" if structured else "Draft","task","source",[],max_rounds=0)
        self.assertEqual(r["gate"]["status"],"LIMIT_REACHED")
    def test_revise(self):
        def model(messages,structured=False):
            if not structured: return "fixed"
            critic=messages[0]["content"].split("Act as ")[1].split(" critic")[0]
            fs=[{"critic_type":critic,"severity":"MAJOR","resolution_status":"OPEN","draft_location":"p1","issue_description":"Wrong claim"}] if critic=="logic" and messages[1]["content"].endswith("bad") else []
            return json.dumps({"findings":fs,"claims":[{"claim_id":"1","claim_text":"A","source_type":"SOURCE","adoption_status":"NOT_APPLICABLE","verification_status":"VERIFIED"}],"claim_coverage":True,"evidence_coverage":True})
        r=run_review(model,"task","source",[],draft="bad")
        self.assertEqual(r["draft"],"fixed")
        self.assertEqual(len(r["history"]),2)
        self.assertEqual(r["gate"]["status"],"FINAL_READY")

class StorageTests(unittest.TestCase):
    def test_concurrent_cli_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            env=dict(os.environ,HTF_STATE_DIR=tmp)
            cmd=[sys.executable,str(ROOT/"scripts/profile.py")]
            subprocess.run(cmd+["enable"],env=env,check=True,capture_output=True)
            ps=[subprocess.Popen(cmd+["learn",str(i),"plain","general","--scope","durable"],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for i in range(6)]
            for p in ps:
                p.communicate(timeout=30); self.assertEqual(p.returncode,0)
            f=Path(tmp)/"preferences.json"
            self.assertEqual(len(json.loads(f.read_text())["preferences"]),6)
            f.write_text("{broken")
            p=subprocess.run(cmd+["status"],env=env,capture_output=True)
            self.assertNotEqual(p.returncode,0)
            self.assertEqual(f.read_text(),"{broken")
    def test_import_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n in htf.NAMES:
                (Path(tmp)/n).write_text("# Preferences\n- Plain style",encoding="utf-8")
            records,missing=htf.import_records(tmp,"SURVEY_PREFERENCE")
            self.assertEqual(len(records),8)
            self.assertEqual(missing,[])
            self.assertTrue(all(r["evidence_type"]=="SURVEY_PREFERENCE" for r in records))

class BenchmarkTests(unittest.TestCase):
    def test_distribution(self):
        self.assertEqual(len(dataset()),200)
        self.assertEqual(len({c["test_id"] for c in dataset()}),200)
    def test_variants(self):
        case=next(c for c in dataset() if c["category"]=="personal_voice")
        for variant in ("baseline","v2","v3","v3+profile"):
            messages,routing=context(case,variant)
            self.assertEqual(len(messages),2)
            self.assertEqual("synthetic_profile" in messages[1]["content"],variant=="v3+profile")
            self.assertTrue(routing["modules"])
    def test_multi_turn(self):
        case=next(c for c in dataset() if len(c["input_messages"])>1)
        counts=[]
        def model(messages):
            counts.append(len(messages))
            return "Synthetic adapter response"
        result=run_case(model,case,"v3")
        self.assertEqual(len(result["responses"]),len(case["input_messages"]))
        self.assertEqual(counts,[3,5])
        self.assertEqual(result["status"],"AWAITING_REVIEW")
    def test_evaluation(self):
        key=dataset()[0]["test_id"]
        result=[{"test_id":key,"status":"AWAITING_REVIEW"}]
        self.assertEqual(evaluate(result,[])["AWAITING_REVIEW"],1)
        self.assertEqual(evaluate(result,[])["NOT_RUN"],199)
        self.assertEqual(evaluate(result,[{"test_id":key,"status":"PASS","reviewer":"test reviewer","evidence":"Synthetic test judgment"}])["PASS"],1)
        with self.assertRaises(ValueError):
            evaluate([{"test_id":key,"status":"ERROR"}],[{"test_id":key,"status":"PASS","reviewer":"test reviewer","evidence":"invalid"}])
