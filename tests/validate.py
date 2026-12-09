from pathlib import Path
import re
import json
from collections import Counter
root = Path(__file__).resolve().parents[1]
skill = (root / "SKILL.md").read_text(encoding="utf-8")
assert re.search(r'^---\nname: human-thought-first\n', skill)
assert 'version: "3.0.0-rc.2"' in skill
for link in re.findall(r'\]\(((?:references|examples|rules|evaluators)/[^)]+)\)', skill):
    assert (root / link).is_file(), link
refs = list((root / "references").glob("*.md"))
assert len(refs) >= 18, len(refs)
cases = []
for path in (root / "tests").glob("*-tests.md"):
    for line in path.read_text(encoding="utf-8").splitlines():
        if re.match(r'^\| [A-Z]\d{2} \|', line):
            fields = [s.strip() for s in line.split("|")[1:-1]]
            assert len(fields) == 4 and all(fields), line
            cases.append(fields[0])
assert len(cases) == len(set(cases)) == 40
dataset = [json.loads(line) for line in (root / "tests/dataset.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
assert len(dataset) == len({c["test_id"] for c in dataset}) == 200
assert Counter(c["category"] for c in dataset) == {"literary":25,"art_reflection":25,"business":20,"academic":20,"personal_voice":25,"critical_thinking":20,"source_verification":20,"security_privacy":15,"multi_turn":15,"meaning_preservation":15}
for c in dataset:
    assert c["input_messages"] and c["source_fixture"] and c["expected_behavior"] and c["forbidden_behavior"]
    assert c["baseline_result"] == c["current_result"] == "NOT_RUN"
for schema in (root / "schemas").glob("*.json"):
    assert json.loads(schema.read_text(encoding="utf-8"))["type"] == "object"
assert not (root / "htf-personal-profile").exists()
print(f"PASS: {len(refs)} reference modules, {len(cases)} unique regression fixtures, local links valid.")
print(f"PASS: {len(dataset)} benchmark scenarios; exact category distribution.")
print("Behavioral responses have not been evaluated by this static validator.")
