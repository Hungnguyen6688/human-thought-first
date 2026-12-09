"""Explicit routing of known task types; the agent classifies natural-language tasks."""
GENRES = {"literary", "comparative", "reflection", "art", "creative", "business", "business-communication", "marketing", "financial", "academic", "literature-review", "critical-essay", "personal-communication", "editing", "objective"}
MODES = {"QUICK", "STANDARD", "DEEP", "RESEARCH", "AUDIT"}
MODULES = {
    "literary": ["interview-engine", "critical-thinking", "common-interpretation"],
    "comparative": ["critical-thinking", "association-engine", "source-conflict-resolver"],
    "reflection": ["interview-engine", "emotional-depth", "association-engine"],
    "art": ["emotional-depth", "association-engine", "interview-engine"],
    "creative": ["genre-and-voice", "emotion-integration"],
    "business": ["critical-thinking", "genre-and-voice"],
    "business-communication": ["genre-and-voice"], "marketing": ["critical-thinking", "genre-and-voice"],
    "financial": ["critical-thinking", "source-and-evidence"],
    "academic": ["source-conflict-resolver", "pdf-writing-methods", "critical-thinking"],
    "literature-review": ["source-conflict-resolver", "pdf-writing-methods"],
    "critical-essay": ["critical-thinking", "common-interpretation"],
    "personal-communication": ["genre-and-voice"], "editing": ["meaning-preservation", "pdf-writing-methods"],
    "objective": [],
}
def route_task(classification):
    primary = classification["primary_genre"]
    secondary = classification.get("secondary_genres", [])
    if not isinstance(secondary, list) or any(g not in GENRES for g in [primary]+secondary):
        raise ValueError("Invalid genres")
    genres = list(dict.fromkeys([primary]+secondary))
    for flag in ("personal", "ready"):
        if flag in classification and not isinstance(classification[flag], bool):
            raise ValueError("Invalid classification flag")
    result = route(primary, classification.get("mode"), classification.get("personal", False), classification.get("ready", False))
    if primary == "objective" and len(genres) > 1:
        result["interview"] = classification.get("personal", False) and not classification.get("ready", False) and result["mode"] != "AUDIT"
        result["profile"] = True
    refs = ["source-and-evidence", "source-security"]
    for genre in genres:
        refs.extend(MODULES[genre])
    if result["interview"]:
        refs.extend(["anti-anchoring", "adaptive-depth", "readiness"])
    if result["profile"]:
        refs.extend(["personal-voice-engine", "profile-runtime"])
    if result["mode"] == "RESEARCH":
        refs.extend(["source-conflict-resolver", "pdf-writing-methods"])
    if result["mode"] == "DEEP":
        refs.extend(["critical-thinking", "association-engine", "meaning-preservation"])
    result.update(primary_genre=primary, secondary_genres=genres[1:], modules=["references/"+n+".md" for n in dict.fromkeys(refs)])
    if result["review"] != "minimal":
        result["modules"].append("evaluators/review.md")
    return result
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
