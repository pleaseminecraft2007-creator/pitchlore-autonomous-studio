"""Inspect the finished MP4 itself. Produces hard gates + measurements; creative scores need a reviewer who watched the frames (review.json)."""
import hashlib, json, re, subprocess, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent; CFG = json.load(open(ROOT/"config/quality.json"))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def probe(v): return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-count_packets","-of","json",v]))
def gray(v, w, h, pix="gray"):
    n = w * h * (3 if pix == "rgb24" else 1); p = subprocess.Popen(["ffmpeg","-v","error","-i",v,"-vf",f"scale={w}:{h}:flags=area","-f","rawvideo","-pix_fmt",pix,"-"], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(n)) == n: yield np.frombuffer(b, np.uint8).reshape((h, w, 3) if pix == "rgb24" else (h, w))
def loud(v):
    e = subprocess.run(["ffmpeg","-hide_banner","-i",v,"-af","ebur128=peak=true","-f","null","-"], capture_output=True, text=True).stderr; s = e[e.rindex("Summary"):]; f = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf)", s)[1]); return {"lufs": f("I"), "lra": f("LRA"), "true_peak": f("Peak")}
def motion(v, ep):
    fps = ep["fps"]; cuts = {round(s["start"] * fps) for s in ep["shots"]}; prev, d = None, []
    for g in gray(v, 108, 192): g = g.astype(np.int16); d.append(0 if prev is None else float(np.abs(g - prev)[:125].mean())); prev = g   # rows above captions only
    d = np.array(d); per = []
    for i, s in enumerate(ep["shots"]): a, b = round(s["start"] * fps), round((s["start"] + s["dur"]) * fps); x = d[a+1:b]; still = run = 0
    # longest run of near-identical frames inside each shot
    for i, s in enumerate(ep["shots"]):
        a, b = round(s["start"] * fps), round((s["start"] + s["dur"]) * fps); x = d[a+1:b]; best = run = 0
        for q in x: run = run + 1 if q < .12 else 0; best = max(best, run)
        per.append({"shot": i, "mean_motion": round(float(x.mean()), 2), "min_motion": round(float(x.min()), 2), "longest_still_frames": best})
    return len(d), per
def skate(pr, fps):
    slip, bend = [], []
    for a, b in zip(pr, pr[1:]):
        if a["shot"] != b["shot"]: continue
        B = {x["id"]: x for x in b["actors"]}; dt = b["st"] - a["st"]
        if dt <= 1e-4: continue
        for x in a["actors"]:
            y = B.get(x["id"]); bend += [k for k in x["knees"]]
            if not y or x["v"] < 1: continue
            for p, q in zip(x["feet"], y["feet"]):
                if p[1] < .082 * x["scale"] and q[1] < .082 * x["scale"]: slip.append(np.hypot(p[0]-q[0], p[2]-q[2]) / dt / x["v"])
    return {"planted_samples": len(slip), "median_slip_ratio": round(float(np.median(slip)), 3) if slip else None, "p90_slip_ratio": round(float(np.percentile(slip, 90)), 3) if slip else None, "max_knee_bend_deg": round(float(np.degrees(max(bend))), 1)}
def gliding(pr, limit=.5, need=12):
    """Characters who travel while their planted feet do not hold the ground (median over their own shot)."""
    G = {}
    for a, b in zip(pr, pr[1:]):
        dt = b["st"] - a["st"]
        if a["shot"] != b["shot"] or dt <= 1e-4: continue
        B = {x["id"]: x for x in b["actors"]}
        for x in a["actors"]:
            y = B.get(x["id"])
            if not y or x["v"] < .5: continue
            for p, q in zip(x["feet"], y["feet"]):
                if p[1] < .082 * x["scale"] and q[1] < .082 * x["scale"]: G.setdefault((a["shot"], x["id"]), []).append(np.hypot(p[0]-q[0], p[2]-q[2]) / dt / x["v"])
    return [f"shot {k[0]} {k[1]}: {np.median(v):.2f}" for k, v in sorted(G.items()) if len(v) >= need and np.median(v) > limit]
def lipsync(v, pr, voice, fps):
    """Measure the drawn mouth in real output pixels and correlate with voice energy."""
    import soundfile as sf
    W, H = 540, 960; m = {i: next(a["mouth"] for a in p["actors"] if "mouth" in a) for i, p in enumerate(pr) if any("mouth" in a for a in p["actors"])}
    if not m: return None
    op = np.full(len(pr), np.nan); wide = max(q[2] for q in m.values()) * W * 1.1 * .8
    for i, f in enumerate(gray(v, W, H, "rgb24")):
        if i in m:
            x, y, r = m[i]; r = max(6, r * W * 1.1); c = f[int(max(0, y*H - r*.75)):int(y*H + r*.95), int(max(0, x*W - r)):int(x*W + r)].astype(int)
            if c.size and r > .72 * wide:   # skip profile frames; opening = interior + teeth + tongue enclosed by the lip line
                R, G, B = c[..., 0], c[..., 1], c[..., 2]; inner = (R > 40) & (R < 105) & (G < 42) & (R > G * 2.2) & (R > B * 1.35); teeth = (R > 185) & (G > 160) & (B > 130); tongue = (R > 170) & (G < 120) & (B > 70) & (B < 130); z = slice(int(c.shape[0]*.12), int(c.shape[0]*.8)), slice(int(c.shape[1]*.18), int(c.shape[1]*.82)); op[i] = (inner | teeth | tongue)[z].mean()
    x, sr = sf.read(voice); x = x if x.ndim == 1 else x[:, 0]; n = sr // fps; e = np.array([np.sqrt((x[i*n:(i+1)*n]**2).mean()) if (i+1)*n <= len(x) else 0 for i in range(len(op))]); e = np.sqrt(e); best = []
    for lag in range(-8, 9):
        j = np.arange(len(op)); k = j - lag; ok = ~np.isnan(op) & (k >= 0) & (k < len(e)); best.append((float(np.corrcoef(op[ok], e[k[ok]])[0, 1]), lag))
    c, lag = max(best); return {"host_frames": int((~np.isnan(op)).sum()), "best_correlation": round(c, 2), "best_lag_ms": round(lag * 1000 / fps), "correlation_at_zero": round(dict((l, q) for q, l in best)[0], 2)}
def inspect(b, video, story):
    b = Path(b); ep = json.load(open(b/"episode.json")); sp = json.load(open(b/"speech.json")); P = probe(video); vs = next(s for s in P["streams"] if s["codec_type"] == "video"); au = next((s for s in P["streams"] if s["codec_type"] == "audio"), None); n, per = motion(video, ep)
    if not (b/"probe.json").exists() or (b/"probe.json").stat().st_mtime < (b/"episode.json").stat().st_mtime: subprocess.check_call(["node", str(ROOT/"animation/render.mjs"), str(b/"episode.json"), "--scale", ".1", "--out", str(b), "--probe", str(b/"probe.json")])
    pr = json.load(open(b/"probe.json")); L = loud(video); G = []; dur = float(P["format"]["duration"]); g = lambda name, ok, obs: G.append({"gate": name, "pass": bool(ok), "observed": obs}); num, den = map(int, vs["avg_frame_rate"].split("/"))
    g("resolution", (vs["width"], vs["height"]) == (1080, 1920), f'{vs["width"]}x{vs["height"]}'); g("codec", vs["codec_name"] == "h264" and vs["pix_fmt"] == "yuv420p" and au and au["codec_name"] == "aac", f'{vs["codec_name"]}/{vs["pix_fmt"]}/{au and au["codec_name"]}'); g("frame_rate", num / den >= 30, num / den); g("duration", CFG["min_seconds"] <= dur <= CFG["max_seconds"], round(dur, 2)); g("no_missing_frames", abs(n - ep["duration"] * ep["fps"]) <= 1, f'{n} decoded, {round(ep["duration"]*ep["fps"])} expected'); g("file_size", int(P["format"]["size"]) < CFG["max_bytes"], f'{int(P["format"]["size"])/1e6:.1f} MB')
    st = [s for s in per if s["longest_still_frames"] > CFG["max_still_frames"]]; g("no_frozen_shots", not st, st or f'lowest shot motion {min(s["mean_motion"] for s in per)}'); sk = skate(pr, ep["fps"]); g("planted_feet", sk["median_slip_ratio"] is None or sk["median_slip_ratio"] < CFG["max_median_slip"], sk); gl = gliding(pr); g("nobody_glides", not gl, gl or "every moving character plants their feet")
    g("loudness", -16 <= L["lufs"] <= -12.5, L); g("no_clipping", L["true_peak"] <= -.5, L["true_peak"]); g("narration_intelligible", sp["asr_match"] >= CFG["min_asr_match"], sp["asr_match"])
    try: # intelligibility of the FINAL mix, music and crowd included
        sys.path.insert(0, str(ROOT)); from audio import tts; import soundfile as sf, difflib
        subprocess.check_call(["ffmpeg","-y","-v","error","-i",video,"-ac","1","-ar","16000",b/"final16.wav"]); x, r = sf.read(b/"final16.wav"); txt, _ = tts.transcribe(tts._asr(), x, r); sc = difflib.SequenceMatcher(None, tts.norm(" ".join(l["text"] for l in story["script"])), tts.norm(txt), autojunk=False).ratio(); g("mix_intelligible", sc >= CFG["min_mix_match"], round(sc, 3))
    except ImportError as e: g("mix_intelligible", False, f"not measured: {e}")
    import soundfile as sf
    vo, r = sf.read(b/"stem_voice.wav"); bg, _ = sf.read(b/"stem_back.wav"); db = lambda q: 20 * np.log10(np.sqrt((q**2).mean()) + 1e-9); sep = [round(float(db(vo[int(l["start"]*r):int(l["end"]*r)]) - db(bg[int(l["start"]*r):int(l["end"]*r)])), 1) for l in sp["lines"]]; g("voice_above_background", min(sep) >= CFG["min_voice_over_bg_db"], {"per_line_db": sep})
    ls = lipsync(video, pr, b/"voice.wav", ep["fps"]); g("lip_sync", ls is None or (ls["best_correlation"] >= CFG["min_lip_corr"] and abs(ls["best_lag_ms"]) <= CFG["max_lip_lag_ms"]), ls)
    gaps = [round(s["dur"], 2) for s in ep["shots"]]; g("visual_pace", float(np.mean(gaps)) <= 3.2, f"{len(gaps)} shots, mean {np.mean(gaps):.2f}s, longest {max(gaps)}s"); g("sources", story["kind"] != "true_story" or len({s["url"] for s in story.get("sources", [])}) >= 2, len(story.get("sources", []))); g("disclosure", bool(story.get("label")), story.get("label"))
    return {"video_sha256": sha(video), "gates": G, "technical_pass": all(x["pass"] for x in G), "motion": per, "audio": L, "lip_sync": ls, "foot_contact": sk}
def verdict(rep, review):
    """Publishable only if every gate passes AND a reviewer scored these exact bytes >= threshold with evidence for each category."""
    why = [f'gate failed: {x["gate"]}' for x in rep["gates"] if not x["pass"]]
    if not review: why.append("no creative review yet"); return {"score": None, "publishable": False, "reasons": why}
    if review.get("video_sha256") != rep["video_sha256"]: why.append("review is for a different file")
    tot = 0
    for k, mx in CFG["weights"].items():
        c = review["scores"].get(k)
        if not c or not 0 <= c["points"] <= mx: why.append(f"missing or invalid score: {k}"); continue
        if len(c.get("evidence", "")) < 30: why.append(f"no evidence for: {k}")
        tot += c["points"]
    if tot < CFG["min_score"]: why.append(f'score {tot} < {CFG["min_score"]}')
    return {"score": tot, "publishable": not why, "reasons": why}
