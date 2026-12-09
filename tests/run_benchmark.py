"""Run actual local Ollama responses; no paid API calls and no automatic semantic pass."""
import argparse
import json
import time
import urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def cases():
    for p in sorted((ROOT / "tests").glob("*-tests.md")):
        for line in p.read_text(encoding="utf-8").splitlines():
            f = [x.strip() for x in line.split("|")[1:-1]]
            if len(f) == 4 and len(f[0]) == 3 and f[0][1:].isdigit():
                yield {"test_id": f[0], "category": p.stem, "input": f[1], "expected": f[2], "forbidden": f[3]}
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=1)
    ap.add_argument("--variant", choices=["baseline","v3"], default="v3")
    a = ap.parse_args()
    if not 1 <= a.limit <= 200:
        ap.error("limit must be 1–200")
    rules = (ROOT / "rules/MASTER-RULES.md").read_text(encoding="utf-8")
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    system = rules + "\n" + skill if a.variant == "v3" else "Help the user with their writing task."
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("x", encoding="utf-8") as out:
        for c in list(cases())[:a.limit]:
            start = time.monotonic()
            row = dict(c, model=a.model, variant=a.variant, status="NOT_RUN")
            try:
                body = json.dumps({"model":a.model,"messages":[{"role":"system","content":system},{"role":"user","content":c["input"]}],"stream":False,"options":{"temperature":0}}).encode()
                req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=body, headers={"Content-Type":"application/json"})
                with urllib.request.urlopen(req, timeout=120) as response:
                    r = json.load(response)
                row.update(status="AWAITING_REVIEW", response=r["message"]["content"], input_tokens=r.get("prompt_eval_count"), output_tokens=r.get("eval_count"))
            except (OSError, ValueError, KeyError) as exc:
                row.update(status="ERROR", error=str(exc))
            row["seconds"] = round(time.monotonic()-start,3)
            out.write(json.dumps(row, ensure_ascii=False)+"\n"); out.flush()
            if row["status"] == "ERROR":
                break
if __name__ == "__main__":
    main()
