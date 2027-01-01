"""Rank ideas; refuse repeats. python research/ideas.py"""
import json, re
import studio_state as S
W = {"hook": .2, "emotion": .15, "curiosity": .15, "visual": .15, "originality": .1, "relevance": .1, "shareability": .1, "evidence": .05}
def score(i): return round(sum(i["scores"][k] * w for k, w in W.items()) * 10, 1)
def ranked(db=None): d = db or S.read(S.DATA/"ideas.json"); return sorted([{**i, "total": score(i)} for i in d["ideas"]], key=lambda i: -i["total"])
def repeat(t, used):
    k = lambda s: {w for w in re.findall(r"[a-z0-9]{4,}", s.lower())} - {"goal", "goalkeeper", "football", "match", "team", "that", "with", "from"}
    return next((u for u in used if len(k(t) & k(u)) >= 2), None)
def queue(): d = S.read(S.DATA/"ideas.json"); return [i for i in ranked(d) if i["status"] == "idea" and not repeat(i["title"] + " " + i["premise"], d["already_used"])]
if __name__ == "__main__":
    for i in ranked(): print(i["total"], i["status"], "|", i["title"])
