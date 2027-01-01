"""Editorial + structural lint for an episode file, before any compute is spent."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; BAD = re.compile(r"^(hey|hi|hello|welcome|what'?s up|in this video|today we)", re.I)
def validate(s):
    e = []; n = sum(len(l["text"].split()) for l in s["script"]); cast = json.load(open(ROOT/"characters/cast.json")); src = (ROOT/"animation/src/pose.js").read_text(); clips = set(re.findall(r"^  (\w+): \{ ", src, re.M)); last = (-1, -1)
    if not 55 <= n <= 170: e.append(f"script is {n} words; 25-60 s needs about 55-170")
    if BAD.match(s["script"][0]["text"]): e.append("opens with a greeting/intro")
    if len(s["script"][0]["text"].split()) > 14: e.append("hook line longer than 14 words")
    if s["kind"] not in ("true_story", "fiction"): e.append("kind must be true_story or fiction")
    if s["kind"] == "true_story" and len({x["url"] for x in s.get("sources", [])}) < 2: e.append("true story needs 2+ independent sources")
    if s["kind"] == "fiction" and "fiction" not in s.get("label", "").lower(): e.append("fiction must be labelled")
    if not s.get("label") or not s.get("meta", {}).get("caption"): e.append("label and meta.caption required")
    for k, sh in enumerate(s["shots"]):
        m = re.match(r"^(\d+)\.(\d+)", sh["cue"]); c = (int(m[1]), int(m[2])) if m else None
        if not c or c[0] >= len(s["script"]) or c[1] >= len(s["script"][c[0]]["text"].split()): e.append(f"shot {k}: bad cue {sh['cue']}")
        elif c < last: e.append(f"shot {k}: cues out of order")
        else: last = c
        if not sh.get("actors") and not sh.get("groups"): e.append(f"shot {k}: nobody on screen")
        for a in sh.get("actors", []):
            if a["char"] not in cast: e.append(f"shot {k}: unknown character {a['char']}")
            e += [f"shot {k}: unknown clip {q[1]}" for q in a.get("acts", []) if q[1] not in clips]
    if e: raise ValueError("; ".join(e))
    return n
if __name__ == "__main__": print("ok,", validate(json.load(open(sys.argv[1]))), "words")
