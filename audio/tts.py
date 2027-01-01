"""Narration: Kokoro-82M (Apache-2.0) per line -> voice.wav + word timings (Parakeet ASR) + mouth shapes (Rhubarb)."""
import difflib, json, os, re, subprocess, sys
from pathlib import Path
import numpy as np
MODELS = Path(os.environ.get("PITCHLORE_MODELS", Path.home() / "models")); SR = 24000
NUM = {"0":"zero","1":"one","2":"two","3":"three","4":"four","5":"five","6":"six","7":"seven","8":"eight","9":"nine","10":"ten"}
def norm(s): return [NUM.get(w, w) for w in re.sub(r"[^a-z0-9' ]", " ", s.lower()).split()]
def _asr():
    import sherpa_onnx
    d = str(next(MODELS.glob("sherpa-onnx-nemo-parakeet*"))) + "/"
    return sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+"encoder.int8.onnx", decoder=d+"decoder.int8.onnx", joiner=d+"joiner.int8.onnx", tokens=d+"tokens.txt", num_threads=2, model_type="nemo_transducer")
def transcribe(rec, x, sr=SR):
    st = rec.create_stream(); st.accept_waveform(sr, x.astype(np.float32)); rec.decode_stream(st); words = []
    for tok, t in zip(st.result.tokens, st.result.timestamps):
        if tok.startswith(" ") or not words: words.append([tok.strip(), float(t)])
        else: words[-1][0] += tok
    return st.result.text, [(n, t) for w, t in words for n in norm(w)]
def align(words, heard, dur):
    """Map script words to recognised word times; interpolate the rest."""
    a = [(" ".join(norm(w)) or "-") for w in words]; b = [h[0] for h in heard]; t = [None] * len(a)
    for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for i in range(m.size): t[m.a + i] = heard[m.b + i][1]
    if t and t[0] is None: t[0] = .02
    last = 0.0
    for i in range(len(t)):
        if t[i] is None:
            j = next((k for k in range(i, len(t)) if t[k] is not None), None); end = t[j] if j is not None else dur - .1; n = (j or len(t)) - i + 1; t[i] = last + (end - last) / n
        t[i] = max(t[i], last + (.04 if i else 0)); last = t[i]
    return t, sum(x in b for x in a) / max(1, len(a))
def synth(ep, out):
    import kokoro_onnx, soundfile as sf
    out = Path(out); out.mkdir(parents=True, exist_ok=True); V = ep["voice"]; k = kokoro_onnx.Kokoro(str(MODELS/"kokoro-v1.0.onnx"), str(MODELS/"voices-v1.0.bin")); rec = _asr(); chunks, lines, words, t = [], [], [], ep.get("lead_in", .12); chunks.append(np.zeros(int(t * SR), np.float32))
    for i, L in enumerate(ep["script"]):
        say = L.get("say", L["text"])
        for a, b in ep.get("pronounce", {}).items(): say = say.replace(a, b)
        x, _ = k.create(say, voice=V["id"], speed=V.get("speed", 1.05) * L.get("speed", 1), lang=V.get("lang", "en-us"))
        e = np.sqrt(np.convolve(x**2, np.ones(480)/480, "same")); on = np.where(e > .006)[0]; x = x[max(0, on[0]-500): on[-1]+1900].copy(); x[-900:] *= np.linspace(1, 0, 900)
        x *= .09 / max(1e-4, np.sqrt((x[np.abs(x) > .01]**2).mean())) * L.get("gain", 1); dur = len(x) / SR; ws = L["text"].split(); ws = [w for w in ws if norm(w)]
        _, heard = transcribe(rec, x); tt, cov = align(ws, heard, dur); lines.append({"i": i, "start": round(t, 3), "end": round(t + dur, 3), "match": round(cov, 2), "text": L["text"]})
        for j, w in enumerate(ws): words.append({"l": i, "w": j, "text": w, "start": round(t + tt[j], 3), "end": round(t + (tt[j+1] if j+1 < len(ws) else dur - .06), 3)})
        gap = L.get("pause", .16); chunks += [x, np.zeros(int(gap * SR), np.float32)]; t += dur + gap
    y = np.concatenate(chunks); raw = out/"voice_raw.wav"; sf.write(raw, y, SR, subtype="PCM_16"); voice = out/"voice.wav"
    subprocess.check_call(["ffmpeg","-y","-v","error","-i",raw,"-af","highpass=f=75,equalizer=f=220:t=q:w=1:g=-1.5,equalizer=f=3400:t=q:w=1.1:g=2.5,equalizer=f=9500:t=q:w=1:g=1.5,acompressor=threshold=-20dB:ratio=3:attack=6:release=120:makeup=2,aresample=48000","-ar","48000",voice])
    dlg = out/"dialog.txt"; dlg.write_text(" ".join(l["text"] for l in lines)); rh = next(MODELS.glob("Rhubarb*"))/"rhubarb"; sf.write(out/"v16.wav", y, SR, subtype="PCM_16"); vis = json.loads(subprocess.check_output([rh, "-f", "json", "-q", "-d", dlg, out/"v16.wav"]))["mouthCues"]
    full, _ = transcribe(rec, y); S = norm(" ".join(l["text"] for l in lines)); acc = difflib.SequenceMatcher(None, S, norm(full), autojunk=False).ratio()
    res = {"duration": round(len(y)/SR, 3), "lines": lines, "words": words, "visemes": [[round(v["start"], 3), v["value"]] for v in vis], "asr_text": full, "asr_match": round(acc, 3)}; (out/"speech.json").write_text(json.dumps(res, indent=1)); return res
if __name__ == "__main__":
    r = synth(json.load(open(sys.argv[1])), sys.argv[2]); print(r["duration"], r["asr_match"]); [print(l["i"], l["start"], l["end"], l["match"], l["text"]) for l in r["lines"]]
