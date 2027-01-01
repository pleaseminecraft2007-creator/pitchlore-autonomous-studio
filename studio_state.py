"""Atomic JSON state. One file per episode, so a crashed run resumes at the first unfinished stage."""
import json, os, time
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(os.environ.get("PITCHLORE_ROOT", Path(__file__).resolve().parent)); DATA = ROOT/"data"
now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
def read(p, default=None): p = Path(p); return json.loads(p.read_text()) if p.exists() else default
def write(p, o): p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix(p.suffix + ".tmp"); t.write_text(json.dumps(o, indent=1, ensure_ascii=False)); os.replace(t, p)
def config(): return read(ROOT/"config/studio.json")
def episode(i): return read(DATA/f"episodes/{i}.json", {"id": i, "stages": {}, "publications": {}, "revisions": 0, "approval": "pending"})
def save(e): e["updated"] = now(); write(DATA/f"episodes/{e['id']}.json", e)
def episodes(): return [read(p) for p in sorted((DATA/"episodes").glob("*.json"))]
def log(kind, **k):
    (DATA/"logs").mkdir(parents=True, exist_ok=True)
    with open(DATA/f"logs/{now()[:7]}.jsonl", "a") as f: f.write(json.dumps({"at": now(), "kind": kind, **k}, ensure_ascii=False) + "\n")
