from pathlib import Path
import re
root = Path(__file__).resolve().parents[1]
skill = (root / "SKILL.md").read_text(encoding="utf-8")
assert re.search(r'^---\nname: human-thought-first\n', skill)
assert 'version: "3.0.0-rc.1"' in skill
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
assert not (root / "htf-personal-profile").exists()
print(f"PASS: {len(refs)} reference modules, {len(cases)} unique regression fixtures, local links valid.")
print("Behavioral responses have not been evaluated by this static validator.")
