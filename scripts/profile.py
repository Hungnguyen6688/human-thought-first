"""Local, opt-in preference storage. No network or automatic publication."""
import argparse
import json
import os
import tempfile
import uuid
import zipfile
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
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"enabled": False, "preferences": []}

def save_state(state):
    p = store_path()
    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp = tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def learn(state, key, feedback, genre, scope):
    if not state["enabled"] or scope != "durable":
        return None
    if not key.strip() or not feedback.strip():
        raise ValueError("Empty preference")
    now = datetime.now(timezone.utc).isoformat()
    old = [r for r in state["preferences"] if r["key"] == key and r["genre"] == genre and r["status"] == "confirmed"]
    if old and old[-1]["feedback"] == feedback:
        return old[-1]["id"]
    for r in old:
        r["status"] = "superseded"
    item = {"id": str(uuid.uuid4()), "key": key, "feedback": feedback, "genre": genre, "status": "confirmed", "evidence_type": "EXPLICIT_PREFERENCE", "consent_scope": "local durable", "created_at": now, "supersedes": [r["id"] for r in old]}
    state["preferences"].append(item)
    save_state(state)
    return item["id"]

def relevant(state, genre):
    if not state["enabled"]:
        return []
    active = [r for r in state["preferences"] if r["status"] == "confirmed" and r["genre"] in ("general", genre)]
    return list({r["key"]: r for r in sorted(active, key=lambda x: x["genre"] != "general")}.values())

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("enable", "disable", "status"):
        sub.add_parser(name)
    s = sub.add_parser("load"); s.add_argument("path")
    s = sub.add_parser("context"); s.add_argument("genre")
    s = sub.add_parser("learn")
    for key in ("key", "feedback", "genre"):
        s.add_argument(key)
    s.add_argument("--scope", choices=["task", "durable"], default="task")
    s = sub.add_parser("delete"); s.add_argument("id")
    a = p.parse_args()
    if a.command == "load":
        print(json.dumps(load_profile(a.path), ensure_ascii=True)); return
    state = read_state()
    if a.command in ("enable", "disable"):
        state["enabled"] = a.command == "enable"; save_state(state)
    elif a.command == "learn":
        print(learn(state, a.key, a.feedback, a.genre, a.scope) or "NOT STORED"); return
    elif a.command == "delete":
        state["preferences"] = [r for r in state["preferences"] if r["id"] != a.id]; save_state(state)
    elif a.command == "context":
        print(json.dumps(relevant(state, a.genre), ensure_ascii=True)); return
    print(json.dumps({"enabled": state["enabled"], "records": len(state["preferences"])}))
if __name__ == "__main__":
    main()
