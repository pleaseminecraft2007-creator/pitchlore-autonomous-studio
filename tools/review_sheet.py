"""Sheets from the FINISHED mp4 for the reviewer: 3 frames/s plus a dense strip for the fastest shots. python tools/review_sheet.py <id>"""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
import io
i = sys.argv[1]; b = Path("build")/i; v = b/f"{i}.mp4"; W, H, C, R = 216, 384, 9, 4
def sheet(ts, out):
    o = Image.new("RGB", (W*C, H*((len(ts)+C-1)//C)))
    for k, t in enumerate(ts):
        im = Image.open(io.BytesIO(subprocess.check_output(["ffmpeg","-v","error","-ss",f"{t:.3f}","-i",v,"-frames:v","1","-vf",f"scale={W}:{H}","-f","image2pipe","-c:v","mjpeg","-q:v","3","-"]))); ImageDraw.Draw(im).text((4, 2), f"{t:.2f}", fill="yellow"); o.paste(im, (k%C*W, k//C*H))
    o.save(out, quality=88); print(out)
d = json.load(open(b/"episode.json"))["duration"]; n = C*R
if len(sys.argv) > 3: a, z = float(sys.argv[2]), float(sys.argv[3]); sheet([a+(z-a)*k/(n-1) for k in range(n)], b/"review_zoom.jpg")
else:
    ts = [k/3+.05 for k in range(int(d*3))]
    for p in range(0, len(ts), n): sheet(ts[p:p+n], b/f"review_{p//n}.jpg")
