"""Resolve spoken-word cues ("line.word+offset") into a frame-accurate episode the renderer can play."""
import json, re, sys
from pathlib import Path
CUE = re.compile(r"^@?(\d+)\.(\d+)([+-][\d.]+)?$")
def energy(wav, hz=60):
    """Loudness envelope 0-1 of the narration: drives how far the jaw opens."""
    import numpy as np, soundfile as sf
    x, sr = sf.read(wav); x = x if x.ndim == 1 else x[:, 0]; n = sr // hz; e = np.sqrt(np.array([(x[i*n:(i+1)*n]**2).mean() for i in range(len(x)//n)])); e = np.convolve(e, [.2, .6, .2], "same"); return [round(float(v), 3) for v in np.clip(e / np.percentile(e[e > .01], 88), 0, 1)]
def compile_episode(story, speech, cast):
    W = {(w["l"], w["w"]): w["start"] for w in speech["words"]}; fps = story["fps"]
    def cue(c):
        m = CUE.match(c)
        if not m or (int(m[1]), int(m[2])) not in W: raise ValueError(f"bad cue {c}")
        return W[int(m[1]), int(m[2])] + float(m[3] or 0)
    total = speech["duration"] + story.get("tail", .3); q = lambda t: round(round(t * fps) / fps, 5); shots = story["shots"]
    st = [q(max(0, cue(s["cue"]))) for s in shots]; st[0] = 0.0
    if any(b <= a for a, b in zip(st, st[1:])): raise ValueError("shots must be in time order")
    def conv(x, t0):
        if isinstance(x, str) and x.startswith("@"): return round(cue(x) - t0, 4)
        if isinstance(x, list): return [conv(i, t0) for i in x]
        if isinstance(x, dict): return {k: conv(v, t0) for k, v in x.items()}
        return x
    out = []
    for s, a, b in zip(shots, st, st[1:] + [q(total)]): out.append({**conv({k: v for k, v in s.items() if k != "cue"}, a), "start": a, "dur": q(b - a)})
    mus = {k: round(cue(v), 3) for k, v in story.get("music", {}).items()}
    return {"id": story["id"], "fps": fps, "duration": q(total), "characters": cast, "world": story.get("world", {}), "visemes": speech["visemes"], "shots": out, "music": mus}
if __name__ == "__main__":
    b = Path(sys.argv[2]); e = compile_episode(json.load(open(sys.argv[1])), json.load(open(b/"speech.json")), json.load(open("characters/cast.json"))); e["energy"] = energy(b/"voice.wav"); (b/"episode.json").write_text(json.dumps(e)); print(e["duration"], len(e["shots"])); [print(i, s["start"], s["dur"]) for i, s in enumerate(e["shots"])]
