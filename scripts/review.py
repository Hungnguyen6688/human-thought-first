"""Structural checks only; semantic judgments require model/human review."""
SEVERITIES = {"BLOCKER": 0, "MAJOR": 1, "MINOR": 2, "PREFERENCE": 3}
CRITICS = {"meaning", "logic", "source", "voice", "assignment", "integrity"}
def release_gate(claims, findings, round_number=0, max_rounds=3):
    errors = []
    ids = set()
    for c in claims:
        cid = c["claim_id"]
        if cid in ids:
            errors.append("Duplicate claim: " + cid)
        ids.add(cid)
        if c.get("first_person") and c.get("adoption_status") != "USER_CONFIRMED":
            errors.append("Unconfirmed personal claim: " + cid)
        if c.get("adoption_status") == "REJECTED" and c.get("draft_location"):
            errors.append("Rejected claim in draft: " + cid)
        if c.get("verification_status") in {"NEEDS_SOURCE", "CONTRADICTED", "UNCONFIRMED"} and c.get("presented_as_fact"):
            errors.append("Unsupported fact: " + cid)
    unresolved = []
    seen = set()
    for f in findings:
        if f["critic_type"] not in CRITICS or f["severity"] not in SEVERITIES:
            raise ValueError("Invalid finding")
        if f["resolution_status"] == "RESOLVED":
            continue
        key = (f["draft_location"], f["issue_description"])
        if key not in seen:
            seen.add(key); unresolved.append(f)
        if f["severity"] == "BLOCKER":
            errors.append(f["issue_description"])
        if f.get("requires_user_confirmation"):
            errors.append("Confirmation required: " + f["issue_description"])
    unresolved.sort(key=lambda f: SEVERITIES[f["severity"]])
    majors = [f for f in unresolved if f["severity"] == "MAJOR"]
    ready = not errors and not majors
    return {"status": "FINAL_READY" if ready else ("REVIEW_REQUIRED" if round_number < max_rounds else "LIMIT_REACHED"), "blockers": errors, "unresolved": unresolved}
