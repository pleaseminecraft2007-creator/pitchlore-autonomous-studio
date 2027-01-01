"""Original, fully synthesised sound: crowd, foley, music. No samples, so nothing to license."""
import json, sys, subprocess
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
SR = 48000; R = np.random.default_rng(7)
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=SR, output="sos"), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, "high", fs=SR, output="sos"), x)
def tt(d): return np.arange(int(d * SR)) / SR
def nz(d): return R.standard_normal(int(d * SR))
def n1(x, p=.9): return x / (np.abs(x).max() + 1e-9) * p
def smooth(d, rate): k = int(d * rate) + 3; return np.interp(tt(d), np.arange(k) / rate, R.random(k))
def voices(d, n, f0, vowel, glide=0, spread=.35):
    """many detuned glottal-ish voices through vowel formants = a shouting crowd"""
    t = tt(d); x = np.zeros(len(t))
    for _ in range(n):
        f = f0 * 2 ** (R.normal(0, spread)) * (1 + glide * t / d) * (1 + .02 * np.sin(2*np.pi*R.uniform(3, 6)*t + R.uniform(0, 6))); p = np.cumsum(f) / SR + R.random(); x += (2 * (p % 1) - 1) * R.uniform(.4, 1) * np.clip((t - R.uniform(0, .18)) * 9, 0, 1) * (.6 + .4 * smooth(d, 3))
    return sum(g * bp(x, f * .82, f * 1.2) for f, g in vowel)
AH = [(750, 1), (1200, .7), (2600, .28)]; OH = [(480, 1), (860, .6), (2400, .12)]; EH = [(560, 1), (1750, .6), (2500, .3)]
def crowd_bed(d): x = voices(d, 50, 170, OH, 0, .5); return n1(n1(x) * .7 + n1(bp(nz(d), 300, 2400, 1)) * .55 * (.7 + .3 * smooth(d, 1.5)), .5)
def excited(d): return n1(n1(voices(d, 70, 260, AH, 0, .4)) + n1(bp(nz(d), 700, 5000, 1)) * .8, .6)
def env(x, a, r): n = len(x); e = np.ones(n); A, B = int(a*SR), int(r*SR); e[:A] = np.linspace(0, 1, A); e[-B:] *= np.linspace(1, 0, B) ** 1.5; return x * e
def reverb(x, d=1.1, w=.25): h = nz(d) * np.exp(-tt(d) * 5.5 / d); h = bp(h, 250, 5200, 1); y = fftconvolve(x, h)[:len(x) + int(d*SR)]; return np.pad(x, (0, len(y) - len(x))) * (1 - w) + n1(y, np.abs(x).max()) * w
def thud(f, d, drop=.5, c=30): t = tt(d); return np.sin(2*np.pi*np.cumsum(f * (drop + (1 - drop) * np.exp(-t * c))) / SR) * np.exp(-t * 7 / d)
def click(d, lo, hi, k): return bp(nz(d), lo, hi) * np.exp(-tt(d) * k)
def pad(a, n): return np.pad(a, (0, max(0, n - len(a))))[:n]
def mixn(*xs): n = max(map(len, xs)); return sum(pad(x, n) for x in xs)
FX = {
 "kick": lambda: reverb(n1(mixn(thud(150, .22), click(.05, 900, 6000, 90) * .9)), .5, .12),
 "volley": lambda: reverb(n1(np.tanh(mixn(thud(120, .45) * 2.2, click(.07, 700, 7000, 60) * 1.6, thud(52, .7, .7) * 1.3))), .9, .2),
 "head": lambda: n1(mixn(thud(230, .14), click(.03, 400, 2500, 130) * .8), .8),
 "glove": lambda: reverb(n1(mixn(thud(170, .16), click(.06, 800, 5200, 70) * 1.3)), .5, .15),
 "clap": lambda: n1(mixn(click(.07, 500, 3500, 70), thud(190, .1) * .6), .8),
 "net": lambda: n1(hp(nz(.75), 2200) * (np.exp(-tt(.75) * 6)) * (.5 + .5 * np.abs(np.sin(2*np.pi*17*tt(.75)))) + pad(thud(95, .3), int(.75*SR)) * 1.2, .8),
 "step": lambda: n1(mixn(click(.07, 250, 2600, 70) * .6, thud(85, .09)), .5),
 "whoosh": lambda: n1(env(sum(bp(nz(.5), f, f * 1.9, 1) * np.exp(-((tt(.5) - c) / .09) ** 2) for f, c in [(400, .15), (900, .22), (1900, .28)]), .05, .1), .6),
 "boom": lambda: n1(mixn(thud(62, 1.4, .55, 9), click(.05, 200, 1800, 80) * .5)),
 "stamp": lambda: reverb(n1(mixn(thud(95, .35), click(.06, 300, 3600, 65) * 1.2)), .6, .18),
 "pop": lambda: n1(np.sin(2*np.pi*np.cumsum(380 + 900 * np.minimum(1, tt(.11) * 16)) / SR) * np.exp(-tt(.11) * 32), .6),
 "tick": lambda: n1(click(.03, 2500, 6000, 190), .5),
 "heart": lambda: n1(mixn(thud(64, .24, .7), np.concatenate([np.zeros(int(.17*SR)), thud(52, .28, .7) * .75]))),
 "riser": lambda: n1(bp(nz(1.1), 500, 7000, 1) * (tt(1.1) / 1.1) ** 2.4 + .5 * np.sin(2*np.pi*np.cumsum(180 + 600 * (tt(1.1)/1.1)**2) / SR) * (tt(1.1) / 1.1) ** 2, .6),
 "slow": lambda: n1(env(np.sin(2*np.pi*np.cumsum(150 * np.exp(-tt(1.1) * 1.7) + 34) / SR) + lp(nz(1.1), 260) * 2, .02, .5), .8),
 "whistle": lambda: n1(sum(np.sin(2*np.pi*np.cumsum(f * (1 + .012 * np.sign(np.sin(2*np.pi*31*tt(.62))))) / SR) for f in (2780, 3140)) * env(np.ones(int(.62*SR)), .015, .07) + .1 * hp(nz(.62), 3000), .35),
 "roar": lambda: n1(env(n1(voices(4.6, 130, 265, AH, .1, .38)) + n1(bp(nz(4.6), 500, 6500, 1)) * .75 + .5 * n1(voices(4.6, 45, 420, EH, 0, .3)), .07, 2.4)),
 "cheer": lambda: n1(env(n1(voices(2.6, 90, 280, AH, 0, .4)) + n1(bp(nz(2.6), 600, 6000, 1)) * .6, .12, 1.3), .8),
 "gasp": lambda: n1(env(voices(1.1, 90, 250, OH, .22, .35) + .15 * bp(nz(1.1), 700, 3000, 1), .05, .7), .8),
 "groan": lambda: n1(env(voices(1.7, 90, 190, OH, -.3, .35), .1, 1.0), .75),
 "wind": lambda: n1(env(bp(nz(2.4), 250, 900, 1) * (.4 + .6 * smooth(2.4, 2)), .5, .8), .4),
}
def note(f, d, kind):
    t = tt(d)
    if kind == "pluck": return sum(np.sin(2*np.pi*f*k*t) / k * np.exp(-t * (5 + 3*k)) for k in range(1, 6))
    if kind == "pad": return lp(sum(((t * f * q + R.random()) % 1) * 2 - 1 for q in (1, 1.004, .996, 2.003)), 900) * np.minimum(1, t * 3) * np.minimum(1, (d - t) * 3) * .35
    return np.sin(2*np.pi*f*t) * np.exp(-t * 3)
HZ = lambda m: 440 * 2 ** ((m - 69) / 12)
def music(d, goal, calm):
    """original 112 bpm score: minor ostinato -> silence before the strike -> major lift -> solo"""
    y = np.zeros(int((d + 3) * SR)); b = 60 / 112; add = lambda x, t, g: y.__setitem__(slice(int(t*SR), int(t*SR) + len(x)), y[int(t*SR): int(t*SR) + len(x)] + x[:max(0, len(y) - int(t*SR))] * g) if 0 <= t < d else None
    kick, hat = n1(thud(58, .3, .6)), n1(click(.05, 6000, 12000, 90))
    hold = goal - 1.9; i = 0; t = 0.0; CH = [(45, [57, 60, 64, 60]), (41, [57, 60, 65, 60]), (43, [55, 59, 62, 59]), (40, [56, 59, 64, 59])]
    while t < hold:
        root, arp = CH[(i // 16) % 4]
        if i % 16 == 0: add(note(HZ(root), b * 8, "pad"), t, .22); add(note(HZ(root + 7), b * 8, "pad"), t, .12)
        add(note(HZ(arp[i % 4] + (12 if i % 8 == 6 else 0)), .5, "pluck"), t, .17)
        if i % 4 == 0: add(kick, t, .5)
        if i % 4 == 2 and i > 15: add(hat, t, .12)
        t += b / 2; i += 1
    t, i = goal + .42, 0; CJ = [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [60, 64, 69, 72]), (41, [60, 65, 69, 72])]
    while t < calm:
        root, arp = CJ[(i // 8) % 4]
        if i % 8 == 0: [add(note(HZ(root + k), b * 4.2, "pad"), t, .2) for k in (0, 7, 12, 16)]
        add(note(HZ(arp[i % 4] + 12), .5, "pluck"), t, .2); add(kick, t, .55) if i % 2 == 0 else add(hat, t, .18); t += b / 2; i += 1
    t, i = calm + .1, 0
    for k, m in enumerate([72, 76, 79, 83, 84, 79, 76, 79, 84, 88, 84, 79, 76, 72]): add(note(HZ(m - 12), 1.4, "pluck"), t + k * b * .75, .2)
    add(note(HZ(48), max(.5, d - calm), "pad"), calm, .2); add(note(HZ(55), max(.5, d - calm), "pad"), calm, .12)
    y = y[:int(d*SR)]; wet = fftconvolve(y, bp(nz(1.2), 300, 5000, 1) * np.exp(-tt(1.2) * 4))[:len(y)]; return y + n1(wet, np.abs(y).max()) * .22
def build(epf, build_dir):
    import soundfile as sf
    b = Path(build_dir); ep = json.load(open(epf)); d = ep["duration"]; N = int(d * SR); v, _ = sf.read(b/"voice.wav"); v = pad(v if v.ndim == 1 else v[:, 0], N); fx = np.zeros(N + 6 * SR); ev = []
    def put(name, t, g):
        x = FX[name]() * g; i = max(0, int(t * SR)); fx[i:i + len(x)] += x[:len(fx) - i]; ev.append([round(t, 3), name])
    A, B = np.zeros(N), np.zeros(N)   # calm / excited crowd automation from each shot's crowd level
    for s in ep["shots"]:
        a, z = int(s["start"] * SR), int((s["start"] + s["dur"]) * SR); c = s.get("crowd", .12); z = min(z, N); q = np.full(z - a, c, float) if isinstance(c, (int, float)) else np.interp(np.arange(z - a) / SR, [k[0] for k in c], [k[1] for k in c]); A[a:z] = .0 if s.get("palette") == "empty" else .35 + .5 * np.minimum(q, .5); B[a:z] = np.maximum(0, q - .3) / .7
        for t, n, g in s.get("sfx", []): put(n, s["start"] + t, g)
        if "steps" in s:
            t0, t1, dt, g = s["steps"]; t = t0
            while t < min(t1, s["dur"]): put("step", s["start"] + t, g * .8); t += dt
    k = np.hanning(int(.25 * SR)); k /= k.sum(); A, B = (fftconvolve(np.pad(z, (len(k),) * 2, "edge"), k, "same")[len(k):-len(k)] for z in (A, B)); bed = crowd_bed(d)[:N] * A * .3 + excited(d)[:N] * B * .32
    mu = ep.get("music", {}); m = pad(music(d, mu.get("goal_cue", d * .7), mu.get("calm_cue", d * .85)), N)
    e = np.sqrt(fftconvolve(v ** 2, np.ones(9600) / 9600, "same").clip(0)); duck = 1 - .74 * np.clip(e / .05, 0, 1); k = np.ones(7200) / 7200; duck = np.convolve(duck, k, "same")
    back = bed * duck * .8 + n1(m, .5) * (.18 + .82 * duck) * .34 + fx[:N] * (.08 + .92 * duck) * .5; f = int(.25 * SR); back[-f:] *= np.linspace(1, 0, f)
    # Haas-widened background, centred voice
    dl = int(.011 * SR); L = back + .25 * np.roll(hp(back, 400), dl); Rr = back - .25 * np.roll(hp(back, 400), dl); vg = .125 / np.sqrt((v[np.abs(v) > .01] ** 2).mean()); mixd = np.stack([L + v * vg, Rr + v * vg], 1); mixd = np.tanh(mixd * .95); raw = b/"mix_raw.wav"; sf.write(raw, mixd, SR, subtype="PCM_24")
    sf.write(b/"stem_voice.wav", v * vg, SR); sf.write(b/"stem_back.wav", back, SR); subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.84:level=false", "-ar", "48000", b/"mix.wav"]); (b/"sfx_events.json").write_text(json.dumps(sorted(ev)))
if __name__ == "__main__": build(sys.argv[1], sys.argv[2])
