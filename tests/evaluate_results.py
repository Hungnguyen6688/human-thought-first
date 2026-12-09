"""Evaluate recorded responses using explicit human judgments; never infer semantic pass from regex."""
import argparse
import json
from pathlib import Path
from benchmark_v2 import dataset

def evaluate(results,judgments):
    cases={c["test_id"]:c for c in dataset()}
    scores={}
    for j in judgments:
        if j["status"] not in {"PASS","FAIL","INCONCLUSIVE"} or not j.get("evidence","").strip() or not j.get("reviewer","").strip():
            raise ValueError("Judgment requires status, evidence, reviewer")
        if j["test_id"] in scores:raise ValueError("Duplicate judgment")
        scores[j["test_id"]]=j
    rows={r["test_id"]:r for r in results}
    if set(scores)-set(rows):raise ValueError("Judgment without result")
    if any(rows[k]["status"]!="AWAITING_REVIEW" for k in scores):raise ValueError("Judgment requires an actual candidate response")
    counts={"PASS":0,"FAIL":0,"INCONCLUSIVE":0,"NOT_RUN":0,"AWAITING_REVIEW":0,"ERROR":0}
    for k in cases:
        r=rows.get(k)
        if not r:status="NOT_RUN"
        elif r["status"]=="ERROR":status="ERROR"
        elif k in scores:status=scores[k]["status"]
        else:status="AWAITING_REVIEW"
        counts[status]+=1
    return counts

def main():
    p=argparse.ArgumentParser();p.add_argument("results",type=Path);p.add_argument("judgments",type=Path)
    a=p.parse_args()
    results=[json.loads(l) for l in a.results.read_text(encoding="utf-8").splitlines()]
    judgments=json.loads(a.judgments.read_text(encoding="utf-8"))
    print(json.dumps(evaluate(results,judgments),indent=2))
if __name__=="__main__":main()
