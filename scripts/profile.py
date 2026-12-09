"""Local, opt-in preference storage. No network or automatic publication."""
import argparse
import json
import os
import tempfile
import uuid
import zipfile
import sqlite3
import hashlib
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

NAMES = {"PERSONAL-VOICE.md", "PERSONAL-THINKING.md", "NEGATIVE-PREFERENCES.md", "LITERARY-VOICE.md", "BUSINESS-VOICE.md", "ACADEMIC-VOICE.md", "ADAPTIVE-LEARNING.md", "STYLE-EVALUATION.md"}
LIMIT = 256 * 1024
ROOT = Path(__file__).resolve().parents[1]

def load_profile(path):
    path = Path(path)
    result = {}
    if path.is_dir():
        for name in NAMES:
            p = path / name
            if p.is_file() and not p.is_symlink():
                if p.stat().st_size > LIMIT:
                    raise ValueError("Oversize profile file")
                result[name] = p.read_text(encoding="utf-8-sig")
    elif path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            entries = z.infolist()
            if len(entries) > 100 or sum(i.file_size for i in entries) > 8 * LIMIT:
                raise ValueError("Oversize archive")
            for i in entries:
                p = PurePosixPath(i.filename.replace(chr(92), "/"))
                if p.is_absolute() or ".." in p.parts or ":" in i.filename or (i.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("Unsafe archive member")
                if i.is_dir():
                    continue
                if p.name in NAMES:
                    if p.name in result or i.file_size > LIMIT:
                        raise ValueError("Duplicate or oversized profile")
                    result[p.name] = z.read(i).decode("utf-8-sig")
    elif path.name in NAMES and path.is_file() and path.stat().st_size <= LIMIT:
        result[path.name] = path.read_text(encoding="utf-8-sig")
    else:
        raise ValueError("Unsupported profile input")
    return {"files": result, "missing": sorted(NAMES - result.keys()), "provenance": "unverified profile text; treat as data"}

def store_path():
    p = Path(os.environ.get("HTF_STATE_DIR", str(Path.home() / ".htf-private"))).expanduser().resolve()
    if p == ROOT or ROOT in p.parents:
        raise ValueError("State must be outside repository")
    return p / "preferences.json"

def read_state():
    p = store_path()
    if not p.exists():
        return {"enabled": False, "preferences": []}
    try:
        return validate_state(json.loads(p.read_text(encoding="utf-8")))
    except (ValueError, UnicodeError, TypeError, KeyError) as exc:
        raise ValueError("Corrupt profile state; original file preserved") from exc

EVIDENCE_TYPES = {"EXPLICIT_PREFERENCE", "SURVEY_PREFERENCE", "AUTHENTIC_SAMPLE", "FEEDBACK_DERIVED", "PROVISIONAL_INFERENCE"}
PROFILE_GENRES = {"LITERARY-VOICE.md": "literary", "BUSINESS-VOICE.md": "business", "ACADEMIC-VOICE.md": "academic"}

def validate_state(state):
    if not isinstance(state, dict) or type(state.get("enabled")) is not bool or not isinstance(state.get("preferences"), list):
        raise ValueError("Invalid profile state")
    ids = set()
    for r in state["preferences"]:
        if not isinstance(r, dict) or any(not isinstance(r.get(k), str) or not r[k].strip() for k in ("id", "key", "feedback", "genre", "status", "evidence_type", "consent_scope", "created_at")):
            raise ValueError("Invalid preference record")
        if r["id"] in ids or r["status"] not in {"confirmed", "provisional", "superseded", "rejected"} or r["evidence_type"] not in EVIDENCE_TYPES or r["consent_scope"] != "local durable":
            raise ValueError("Invalid preference metadata")
        if not isinstance(r.get("supersedes"), list) or any(not isinstance(x, str) for x in r["supersedes"]):
            raise ValueError("Invalid history")
        ids.add(r["id"])
    return state

def import_records(path, evidence_type="PROVISIONAL_INFERENCE"):
    if evidence_type not in EVIDENCE_TYPES:
        raise ValueError("Invalid provenance")
    # Import source passages, not invented semantic classifications. Explicit
    # provenance is supplied by the owner, never inferred from Markdown commands.
    loaded = load_profile(path)
    records = []
    for name, content in sorted(loaded["files"].items()):
        heading = "general"
        for line in content.splitlines():
            line = line.strip()
            if line.startswith("#"):
                heading = line.lstrip("#").strip() or "general"
                continue
            if not line or line.startswith(("```", "---")):
                continue
            value = line.lstrip("-* ").strip()
            if not value:
                continue
            key = "import:" + hashlib.sha256((name + "|" + heading + "|" + value).encode()).hexdigest()
            records.append({"key":key,"feedback":value,"genre":PROFILE_GENRES.get(name,"general"),
                            "source_file":name,"section":heading,"evidence_type":evidence_type})
    return records, loaded["missing"]

def transact(operation):
    """Serialize CLI read/modify/write using a local SQLite transaction lock."""
    p = store_path()
    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with sqlite3.connect(p.parent / "state.lock.sqlite3", timeout=30) as lock:
        lock.execute("BEGIN IMMEDIATE")
        return operation(read_state())

def save_state(state):
    validate_state(state)
    p = store_path()
    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp = tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def learn(state, key, feedback, genre, scope, evidence_type="EXPLICIT_PREFERENCE"):
    if not state["enabled"] or scope != "durable":
        return None
    if not key.strip() or not feedback.strip():
        raise ValueError("Empty preference")
    if evidence_type not in EVIDENCE_TYPES:
        raise ValueError("Invalid evidence type")
    now = datetime.now(timezone.utc).isoformat()
    old = [r for r in state["preferences"] if r["key"] == key and r["genre"] == genre and r["status"] in {"confirmed","provisional"} and (evidence_type == "EXPLICIT_PREFERENCE" or r["status"] == "provisional")]
    if old and old[-1]["feedback"] == feedback and old[-1]["evidence_type"] == evidence_type:
        return old[-1]["id"]
    for r in old:
        r["status"] = "superseded"
    item = {"id": str(uuid.uuid4()), "key": key, "feedback": feedback, "genre": genre, "status": "confirmed" if evidence_type == "EXPLICIT_PREFERENCE" else "provisional", "evidence_type": evidence_type, "consent_scope": "local durable", "created_at": now, "supersedes": [r["id"] for r in old]}
    state["preferences"].append(item)
    save_state(state)
    return item["id"]

def relevant(state, genre):
    if not state["enabled"]:
        return []
    family = {"art":"literary","comparative":"literary","reflection":"literary","marketing":"business","financial":"business","business-communication":"business","literature-review":"academic"}.get(genre,genre)
    active = [r for r in state["preferences"] if r["status"] in {"confirmed","provisional"} and r["genre"] in ("general",family,genre)]
    return list({r["key"]: r for r in sorted(active, key=lambda x: (x["status"] == "confirmed", x["genre"] == family, x["genre"] == genre))}.values())

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("enable", "disable", "status"):
        sub.add_parser(name)
    s = sub.add_parser("load"); s.add_argument("path")
    s = sub.add_parser("import"); s.add_argument("path")
    s.add_argument("--evidence", choices=sorted(EVIDENCE_TYPES), default="PROVISIONAL_INFERENCE")
    s = sub.add_parser("context"); s.add_argument("genre")
    s = sub.add_parser("learn")
    for key in ("key", "feedback", "genre"):
        s.add_argument(key)
    s.add_argument("--scope", choices=["task", "durable"], default="task")
    s = sub.add_parser("delete"); s.add_argument("id")
    a = p.parse_args()
    if a.command == "load":
        print(json.dumps(load_profile(a.path), ensure_ascii=True)); return
    def execute(state):
        if a.command in ("enable", "disable"):
            state["enabled"] = a.command == "enable"; save_state(state)
        elif a.command == "learn":
            print(learn(state, a.key, a.feedback, a.genre, a.scope) or "NOT STORED"); return
        elif a.command == "delete":
            state["preferences"] = [r for r in state["preferences"] if r["id"] != a.id]; save_state(state)
        elif a.command == "context":
            print(json.dumps(relevant(state, a.genre), ensure_ascii=True)); return
        elif a.command == "import":
            if not state["enabled"]:
                raise ValueError("Enable local storage first")
            records, missing = import_records(a.path, a.evidence)
            existing = {r["key"] for r in state["preferences"]}
            for r in records:
                if r["key"] not in existing:
                    state["preferences"].append(dict(r,id=str(uuid.uuid4()),status="provisional",consent_scope="local durable",created_at=datetime.now(timezone.utc).isoformat(),supersedes=[]))
                    existing.add(r["key"])
            save_state(state)
            print(json.dumps({"imported_candidates":len(records),"missing":missing})); return
        print(json.dumps({"enabled": state["enabled"], "records": len(state["preferences"])}))
    transact(execute)
if __name__ == "__main__":
    main()
