"""Optional Upload-Post adapter (api.upload-post.com). Free plan: 10 uploads per 30 days."""
import os, time
from datetime import datetime, timedelta
import requests
from publishing.publisher import AuthExpired, Retryable, Uncertain
import studio_state as S
API = "https://api.upload-post.com/api"
class UploadPost:
    name = "upload_post"
    def __init__(self, s=None, sleep=time.sleep): self.s = s or requests.Session(); self.h = {"Authorization": "Apikey " + os.environ["UPLOAD_POST_API_KEY"]}; self.user = S.config()["upload_post_profile"]; self.sleep = sleep
    def _get(self, p, **q):
        r = self.s.get(f"{API}/{p}", headers=self.h, params=q, timeout=60)
        if r.status_code in (401, 403): raise AuthExpired(str(r.status_code))
        r.raise_for_status(); return r.json()
    def remaining(self):
        u = self._get("uploadposts/me").get("api_usage")
        if not u: raise RuntimeError("cannot read upload allowance, refusing to guess")
        return None if u.get("unlimited") else u["limit"] - u["used"]
    def publish(self, video, cover, caption, ai=True):
        d = [("user", self.user), ("platform[]", "instagram"), ("title", caption), ("media_type", "REELS"), ("async_upload", "true"), ("is_ai_generated", str(ai).lower())]
        with open(video, "rb") as f:
            try: r = self.s.post(f"{API}/upload", headers=self.h, data=d, files={"video": (os.path.basename(video), f, "video/mp4")}, timeout=900)
            except requests.ConnectionError as x: raise Uncertain(type(x).__name__)
        if r.status_code in (401, 403): raise AuthExpired(str(r.status_code))
        if r.status_code == 429: raise RuntimeError("upload allowance used up")
        if r.status_code >= 500: raise Uncertain(f"server {r.status_code}")
        r.raise_for_status(); rid = r.json().get("request_id")
        for _ in range(90):
            j = self._get("uploadposts/status", request_id=rid)
            if j.get("status") == "completed":
                q = j.get("results") or {}; q = q.get("instagram", {}) if isinstance(q, dict) else next((z for z in q if z.get("platform") == "instagram"), {})
                if q.get("success") is False: raise RuntimeError(str(q.get("error") or q.get("message"))[:200])
                return {"media_id": q.get("platform_post_id") or q.get("post_id"), "permalink": q.get("post_url") or q.get("url"), "request_id": rid}
            if j.get("status") == "failed": raise RuntimeError("upload failed")
            self.sleep(10)
        raise Uncertain("status polling timed out")
    def _media(self): return self._get("uploadposts/media", platform="instagram", user=self.user).get("media", [])
    def find(self, caption, since):
        t = datetime.fromisoformat(since) - timedelta(minutes=2)
        for m in self._media():
            if (m.get("caption") or "")[:80] == caption[:80] and datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z") >= t: return {"media_id": m["id"], "permalink": m["permalink"]}
    def verify(self, r): return any(m.get("id") == r["media_id"] or m.get("permalink") == r["permalink"] for m in self._media())
