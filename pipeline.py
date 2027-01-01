"""python pipeline.py produce <id> | review <id> review.json | approve <id> | reject <id> why | publish [id] | status | pause | resume | mode <MODE>"""
import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
import studio_state as S
ROOT = S.ROOT; PY = sys.executable; sha = lambda *a: hashlib.sha1("".join(a).encode()).hexdigest()[:16]
def files(*g): return "".join(p.read_text() for x in g for p in sorted(ROOT.glob(x)))
def produce(i):
    sf = ROOT/f"storyboards/{i}.json"; st = S.read(sf); b = ROOT/f"build/{i}"; b.mkdir(parents=True, exist_ok=True); E = S.episode(i)
    if E.get("status") in ("scheduled", "published") and not os.environ.get("PITCHLORE_TRIAL"): raise SystemExit(f"{i} is {E['status']}: make a new episode id instead of rebuilding it")
    E["title"] = st["title"]; final = b/f"{i}.mp4"; py = lambda *a: [PY, *map(str, a)]
    from scripts.validate import validate
    def qc():
        from quality_control.inspect_video import inspect, verdict
        r = inspect(b, str(final), st); S.write(b/"qc.json", r); v = verdict(r, S.read(b/"review.json")); E["qc"] = {"technical_pass": r["technical_pass"], **v, "failed": [g for g in r["gates"] if not g["pass"]]}; E["video_sha256"] = r["video_sha256"]
        if not r["technical_pass"]: raise RuntimeError("quality gates failed: " + ", ".join(g["gate"] for g in r["gates"] if not g["pass"]))
    def package():
        from editing.package import package as pk; E["package"] = pk(st, b, final)
    story = json.dumps([st["script"], st["voice"], st.get("lead_in")]); cast = files("characters/*.json"); eng = files("animation/src/*.js", "animation/render.mjs")
    stages = [("validate", sf.read_text(), lambda: validate(st), []), ("voice", story + files("audio/tts.py"), lambda: subprocess.check_call(py("audio/tts.py", sf, b)), ["voice.wav", "speech.json"]), ("compile", sf.read_text() + story + cast + files("editing/compile.py"), lambda: subprocess.check_call(py("editing/compile.py", sf, b)), ["episode.json"]), ("render", sf.read_text() + cast + eng, lambda: subprocess.check_call(["node", "animation/render.mjs", str(b/"episode.json"), "--out", str(b/"shots")]), ["shots/shots.json"]), ("sound", sf.read_text() + files("audio/sound.py"), lambda: subprocess.check_call(py("audio/sound.py", b/"episode.json", b)), ["mix.wav"]), ("captions", story + files("editing/captions.py"), lambda: subprocess.check_call(py("editing/captions.py", sf, b)), ["captions.ass"]), ("assemble", sf.read_text() + cast + eng + files("audio/*.py", "editing/*.py"), lambda: subprocess.check_call(py("editing/assemble.py", b, final)), [f"{i}.mp4"]), ("quality", "", qc, ["qc.json"]), ("package", "", package, ["cover.jpg", "caption.txt"])]
    dirty = False
    for name, key, fn, outs in stages:
        h = sha(key); d = E["stages"].get(name, {})
        if not dirty and d.get("status") == "ok" and d.get("hash") == h and all((b/o).exists() for o in outs): print(f"· {name}: cached"); continue
        dirty = dirty or name != "validate"; t = time.time(); print(f"▶ {name}", flush=True)
        try: fn()
        except Exception as x: E["stages"][name] = {"status": "failed", "error": str(x)[:400], "at": S.now()}; S.save(E); S.log("stage_failed", episode=i, stage=name, error=str(x)[:400]); raise
        E["stages"][name] = {"status": "ok", "hash": h, "seconds": round(time.time() - t, 1), "at": S.now()}; S.save(E); S.log("stage_ok", episode=i, stage=name, seconds=round(time.time() - t, 1))
    E["status"] = "ready_for_review" if E["approval"] == "pending" else E.get("status"); S.save(E); return E
def review(i, f):
    from quality_control.inspect_video import verdict
    b = ROOT/f"build/{i}"; shutil.copy(f, b/"review.json"); E = S.episode(i); r = S.read(b/"qc.json"); R = S.read(b/"review.json"); v = verdict(r, R); E["qc"].update(v); E["review"] = R; E["qc"]["failed"] = [g for g in r["gates"] if not g["pass"]]; S.write(ROOT/f"data/qc/{i}.json", {**r, "review": R, "verdict": v}); S.save(E); return v
def main(a):
    c = a[0] if a else "status"; cf = S.config()
    if c == "produce": E = produce(a[1]); print(json.dumps({k: E.get(k) for k in ("id", "status", "qc")}, indent=1))
    elif c == "review": print(json.dumps(review(a[1], a[2]), indent=1))
    elif c in ("approve", "reject"): E = S.episode(a[1]); E["approval"] = {"approve": "approved", "reject": "rejected"}[c]; E["approved_sha256"] = E.get("video_sha256") if c == "approve" else None; E["decision_note"] = " ".join(a[2:]); S.save(E)
    elif c in ("pause", "resume"): cf["paused"] = c == "pause"; S.write(ROOT/"config/studio.json", cf)
    elif c == "mode":
        if a[1] not in ("DRY_RUN", "REVIEW", "AUTOPILOT"): raise SystemExit("bad mode")
        cf["mode"] = a[1]; cf["autopilot_approved"] = a[1] == "AUTOPILOT"; S.write(ROOT/"config/studio.json", cf)
    elif c == "publish": from publishing.publisher import run; print(json.dumps(run(a[1] if len(a) > 1 else None), indent=1))
    else: print(json.dumps({"mode": cf["mode"], "paused": cf["paused"], "episodes": [{k: e.get(k) for k in ("id", "status", "approval", "qc")} for e in S.episodes()]}, indent=1))
if __name__ == "__main__": main(sys.argv[1:])
