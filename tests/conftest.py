import json, sys
from pathlib import Path
import pytest
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R))
import studio_state as S
@pytest.fixture
def studio(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "ROOT", tmp_path); monkeypatch.setattr(S, "DATA", tmp_path/"data"); cf = json.load(open(R/"config/studio.json")); cf.update(mode="AUTOPILOT", autopilot_approved=True); S.write(tmp_path/"config/studio.json", cf)
    def make(i="ep", **k):
        b = tmp_path/f"build/{i}"; b.mkdir(parents=True, exist_ok=True); (b/f"{i}.mp4").write_bytes(i.encode()); (b/"cover.jpg").write_bytes(b"x")
        from quality_control.inspect_video import sha
        e = {**S.episode(i), "title": i, "video_sha256": sha(b/f"{i}.mp4"), "qc": {"publishable": True, "reasons": []}, "package": {"caption": f"caption for {i}"}, **k}; S.save(e); return e
    return make
