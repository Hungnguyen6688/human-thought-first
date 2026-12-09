"""Explicit routing of known task types; the agent classifies natural-language tasks."""
GENRES = {"literary", "comparative", "reflection", "art", "creative", "business", "business-communication", "marketing", "financial", "academic", "literature-review", "critical-essay", "personal-communication", "editing", "objective"}
MODES = {"QUICK", "STANDARD", "DEEP", "RESEARCH", "AUDIT"}
def route(genre, mode=None, personal=False, ready=False):
    if genre not in GENRES:
        raise ValueError("Unknown genre")
    mode = mode or ("RESEARCH" if genre in {"academic", "literature-review"} else "STANDARD")
    if mode not in MODES:
        raise ValueError("Unknown mode")
    objective = genre == "objective"
    audit = mode == "AUDIT"
    return {"genre": genre, "mode": mode, "interview": personal and not objective and not audit and not ready, "source_first": True, "write": not audit, "profile": not objective, "review": "audit" if audit else ("minimal" if objective or mode == "QUICK" else "substantive")}
def readiness(source_required, source_available, personal, view_confirmed, reason_ready, evidence_ready):
    if source_required and not source_available:
        return "SOURCE_PENDING"
    if personal and not view_confirmed:
        return "USER_VIEW_UNKNOWN"
    if personal and not reason_ready:
        return "REASONING_INCOMPLETE"
    if not evidence_ready:
        return "EVIDENCE_INCOMPLETE"
    return "DRAFT_READY"
