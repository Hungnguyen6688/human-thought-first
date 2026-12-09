"""Structural checks only; semantic judgments require model/human review."""
SEVERITIES = {"BLOCKER": 0, "MAJOR": 1, "MINOR": 2, "PREFERENCE": 3}
CRITICS = {"meaning", "logic", "source", "voice", "assignment", "integrity"}
def release_gate(claims, findings, round_number=0, max_rounds=3, *, requirements=None, completed=None, draft_revision=None, claim_coverage=False, evidence_coverage=False):
    errors = []
    requirements = requirements or {"required_critics": sorted(CRITICS), "claims_required": True, "evidence_required": True}
    if not set(requirements.get("required_critics", CRITICS)).issubset(CRITICS):
        raise ValueError("Unknown required critic")
    completed = completed or {}
    for critic in requirements.get("required_critics", sorted(CRITICS)):
        if draft_revision is None or completed.get(critic) != draft_revision:
            errors.append("Missing or stale review: " + critic)
    if requirements.get("claims_required", True) and (not claims or not claim_coverage):
        errors.append("Incomplete claim coverage")
    if requirements.get("evidence_required", True) and not evidence_coverage:
        errors.append("Incomplete evidence coverage")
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
        else:
            previous = next(x for x in unresolved if (x["draft_location"], x["issue_description"]) == key)
            if SEVERITIES[f["severity"]] < SEVERITIES[previous["severity"]]:
                unresolved[unresolved.index(previous)] = f
        if f["severity"] == "BLOCKER":
            errors.append(f["issue_description"])
        if f.get("requires_user_confirmation"):
            errors.append("Confirmation required: " + f["issue_description"])
    unresolved.sort(key=lambda f: SEVERITIES[f["severity"]])
    majors = [f for f in unresolved if f["severity"] == "MAJOR"]
    ready = not errors and not majors
    return {"status": "FINAL_READY" if ready else ("REVIEW_REQUIRED" if round_number < max_rounds else "LIMIT_REACHED"), "blockers": errors, "unresolved": unresolved}
