"""Cover, caption, hashtags, alt text, disclosure."""
import json, subprocess
from pathlib import Path
def package(st, b, final):
    b = Path(b); m = st["meta"]; ep = json.load(open(b/"episode.json")); raw = b/"cover_raw"; raw.mkdir(exist_ok=True); subprocess.check_call(["node", "animation/render.mjs", str(b/"episode.json"), "--out", str(raw), "--still", str(m["cover_time"])])
    from PIL import Image, ImageDraw, ImageFont
    from editing.assemble import font_dir
    im = Image.open(raw/"f_0000.jpg").convert("RGB"); d = ImageDraw.Draw(im); y = m.get("cover_y", 1180)
    for k, line in enumerate(m["cover_text"]):
        s = 210
        while (f := ImageFont.truetype(str(font_dir()/"Anton.ttf"), s)).getlength(line) > 930: s -= 6
        d.text((540, y), line, font=f, anchor="mt", fill="#ffd23f" if k == len(m["cover_text"]) - 1 else "#ffffff", stroke_width=14, stroke_fill="#171326"); y += int(s * 1.18)
    im.save(b/"cover.jpg", quality=93); cap = m["caption"].strip() + "\n\n" + st["label"] + "\n\n" + " ".join(m["hashtags"])
    if len(cap) > 2200 or len(m["hashtags"]) > 30: raise ValueError("caption exceeds Instagram limits")
    (b/"caption.txt").write_text(cap); return {"caption": cap, "cover": "cover.jpg", "duration": ep["duration"], "ai_generated": True}
