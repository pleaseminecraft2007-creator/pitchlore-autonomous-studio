"""Word-synced animated captions (ASS): short chunks, active word highlighted, inside the mobile safe zone."""
import json, re, sys
from pathlib import Path
def chunks(words, lines):
    out, cur = [], []
    for w in words:
        if cur and (w["l"] != cur[0]["l"] or len(cur) >= 4 or sum(len(x["text"]) + 1 for x in cur) + len(w["text"]) > 21 or re.search(r"[.!?,…]$", cur[-1]["text"])): out.append(cur); cur = []
        cur.append(w)
    if cur: out.append(cur)
    res = [] # fold a trailing single short word back into its sentence
    for c in out:
        if res and len(c) == 1 and len(c[0]["text"]) < 6 and res[-1][0]["l"] == c[0]["l"] and len(res[-1]) < 4 and not re.search(r"[.!?,…]$", res[-1][-1]["text"]): res[-1] += c
        else: res.append(c)
    return res
ts = lambda t: f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
def build(story, speech, y=1400, size=126):
    emph = {(i, e) for i, l in enumerate(story["script"]) for e in l.get("emph", [])}; C = chunks(speech["words"], story["script"]); ev = []
    clean = lambda s: re.sub(r"[.…,]+$", "", s).upper()
    for n, c in enumerate(C):
        nxt = C[n+1][0]["start"] if n + 1 < len(C) else speech["duration"] + .2; end = min(nxt - .045, c[-1]["end"] + .45)
        fs = min(size, int(900 / (.43 * sum(len(x["text"]) + 1 for x in c))))
        for k, w in enumerate(c):
            a = c[0]["start"] - .04 if k == 0 else w["start"]; z = c[k+1]["start"] if k + 1 < len(c) else end; parts = []
            for j, q in enumerate(c):
                em = (q["l"], q["text"]) in emph; t = clean(q["text"])
                if j == k: parts.append(r"{\1c&H%s&\fscx108\fscy108\t(0,90,\fscx114\fscy114)\t(90,190,\fscx106\fscy106)}%s{\r\fs%d}" % ("3A5BFF" if em else "3FD2FF", t, fs))
                else: parts.append(r"{\1c&H3A5BFF&}%s{\r\fs%d}" % (t, fs) if em and j < k else t)
            pop = r"{\an5\pos(540,%d)\fs%d%s}" % (y, fs, r"\fscx82\fscy82\t(0,110,\fscx100\fscy100)" if k == 0 else ""); ev.append(f"Dialogue: 1,{ts(max(0,a))},{ts(z)},Cap,,0,0,0,,{pop}{' '.join(parts)}")
    if story.get("label"): ev.append(f"Dialogue: 0,{ts(3.4)},{ts(7.3)},Small,,0,0,0,,{{\\an5\\pos(540,1535)\\fad(200,200)}}{story['label']}")
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Anton,{size},&H00FFFFFF,&H00FFFFFF,&H00221426,&H90140E22,0,0,0,0,100,100,1,0,1,9,5,5,60,60,0,1
Style: Small,Anton,42,&H00FFFFFF,&H00FFFFFF,&H00221426,&H90140E22,0,0,0,0,100,100,1,0,1,3,1,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
if __name__ == "__main__": b = Path(sys.argv[2]); (b/"captions.ass").write_text(build(json.load(open(sys.argv[1])), json.load(open(b/"speech.json"))))
