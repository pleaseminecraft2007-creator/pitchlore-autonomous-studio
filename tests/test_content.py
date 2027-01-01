import copy, json, re
from pathlib import Path
import pytest
from audio.tts import align, norm
from editing.captions import chunks
from editing.compile import compile_episode
from quality_control.inspect_video import verdict, CFG
from research.ideas import repeat, queue, ranked
from scripts.validate import validate
R = Path(__file__).resolve().parent.parent; ST = json.load(open(R/"storyboards/glass_1999.json"))
def fake_speech(s):
    w, t = [], .1
    for i, l in enumerate(s["script"]):
        for j, x in enumerate(l["text"].split()): w.append({"l": i, "w": j, "text": x, "start": round(t, 3), "end": t + .3}); t += .6
    return {"words": w, "duration": t, "visemes": []}
def test_story_valid(): assert validate(ST) > 55
@pytest.mark.parametrize("mut,msg", [(lambda s: s["script"][0].update(text="Hey guys welcome back"), "greeting"), (lambda s: s.update(sources=[]), "sources"), (lambda s: s["shots"][1].update(cue="99.0"), "bad cue"), (lambda s: s["shots"][0]["actors"][0].update(char="nobody"), "unknown character")])
def test_bad_story(mut, msg):
    s = copy.deepcopy(ST); mut(s)
    with pytest.raises(ValueError, match=msg): validate(s)
def test_compile_is_gapless():
    e = compile_episode(ST, fake_speech(ST), {}); t = 0
    for s in e["shots"]: assert abs(s["start"] - t) < 1e-3 and s["dur"] > 0; t = s["start"] + s["dur"]
    assert abs(t - e["duration"]) < 1e-3 and "@" not in json.dumps([s["ball"] for s in e["shots"] if "ball" in s])
def test_align_fills_gaps(): t, c = align(["Ten", "odd", "left."], [("ten", .1), ("left", .9)], 1.2); assert t[0] == .1 and .1 < t[1] < .9 and t[2] == .9
def test_numbers(): assert norm("10 1-1") == ["ten", "one", "one"]
def test_captions_short(): assert all(len(" ".join(x["text"] for x in c)) <= 26 for c in chunks(fake_speech(ST)["words"], ST["script"]))
def rev(p): return {"video_sha256": "a", "scores": {k: {"points": round(v * p), "evidence": "specific observation from the rendered frames"} for k, v in CFG["weights"].items()}}
OK = {"video_sha256": "a", "gates": [{"gate": "x", "pass": True}]}
def test_verdict():
    assert verdict(OK, rev(1))["publishable"]; assert not verdict(OK, rev(.8))["publishable"]; assert not verdict(OK, None)["publishable"]; assert not verdict({**OK, "gates": [{"gate": "x", "pass": False}]}, rev(1))["publishable"]; assert not verdict({**OK, "video_sha256": "b"}, rev(1))["publishable"]
    r = rev(1); r["scores"]["hook"]["evidence"] = ""; assert not verdict(OK, r)["publishable"]
def test_no_repeat_topics(): assert repeat("Barbados scores an own goal against Grenada", ["Barbados Grenada 1994 own goal"]); assert queue() and ranked()
def test_no_secrets():
    pat = re.compile(r"(EAA[A-Za-z0-9]{30,}|ghp_[A-Za-z0-9]{30,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|-----BEGIN)")
    for p in R.rglob("*"):
        if p.is_file() and p.suffix in {".py", ".js", ".mjs", ".json", ".md", ".yml", ".html", ".example"} and not {"node_modules", "build"} & set(p.parts) and p.name != "test_content.py": assert not pat.search(p.read_text(errors="ignore")), p
def test_captions_never_overlap():
    from editing.captions import build
    s = json.loads(json.dumps(ST)); ev = [l.split(",") for l in build(s, fake_speech(ST)).splitlines() if l.startswith("Dialogue: 1")]; p = lambda t: sum(float(x) * m for x, m in zip(t.split(":"), (3600, 60, 1))); iv = [(p(e[1]), p(e[2])) for e in ev]
    assert all(b[0] >= a[1] - .011 for a, b in zip(iv, iv[1:]))
def test_scheduled_episode_cannot_be_rebuilt(monkeypatch):
    import pipeline, studio_state as S
    monkeypatch.delenv("PITCHLORE_TRIAL", raising=False); monkeypatch.setattr(S, "episode", lambda i: {"id": i, "status": "scheduled", "stages": {}})
    with pytest.raises(SystemExit, match="scheduled"): pipeline.produce("glass_1999")
