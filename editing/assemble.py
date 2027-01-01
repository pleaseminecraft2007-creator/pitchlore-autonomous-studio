"""Join rendered shots, burn captions, attach audio, export the Instagram master + cover."""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def font_dir():
    d = ROOT/"build/fonts"; f = d/"Anton.ttf"
    if not f.exists():
        from fontTools.ttLib import TTFont
        d.mkdir(parents=True, exist_ok=True); t = TTFont(ROOT/"node_modules/@fontsource/anton/files/anton-latin-400-normal.woff2"); t.flavor = None; t.save(f)
    return d
def assemble(b, out, cover_t=None):
    b = Path(b); ep = json.load(open(b/"episode.json")); shots = json.load(open(b/"shots/shots.json")); lst = b/"concat.txt"; lst.write_text("".join(f"file '{p}'\n" for p in shots)); tmp = Path(out).with_suffix(".part.mp4")
    subprocess.check_call(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",lst,"-i",b/"mix.wav","-vf",f"ass={b/'captions.ass'}:fontsdir={font_dir()}","-map","0:v","-map","1:a","-c:v","libx264","-profile:v","high","-crf","20","-maxrate","9M","-bufsize","14M","-preset","medium","-pix_fmt","yuv420p","-g","60","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","-t",str(ep["duration"]),tmp]); tmp.replace(out)
if __name__ == "__main__": assemble(sys.argv[1], sys.argv[2])
