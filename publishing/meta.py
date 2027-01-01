"""Official Instagram API. Two logins differ: Facebook Login can upload bytes (resumable); Instagram Login needs a public video_url.
Docs: developers.facebook.com/docs/instagram-platform/content-publishing (checked 2026-12-31)."""
import os, time
from datetime import datetime, timedelta
import requests
from publishing.publisher import AuthExpired, Retryable, Uncertain
class Meta:
    name = "meta"
    def __init__(self, s=None, sleep=time.sleep):
        self.login = os.environ.get("META_LOGIN", "facebook"); self.v = os.environ.get("META_API_VERSION", "v25.0"); self.id = os.environ["INSTAGRAM_ACCOUNT_ID"]; self.tok = os.environ["META_ACCESS_TOKEN"]; self.s = s or requests.Session(); self.sleep = sleep
        self.host = "https://graph.facebook.com" if self.login == "facebook" else "https://graph.instagram.com"
    def _call(self, m, path, **p):
        try: r = self.s.request(m, f"{self.host}/{self.v}/{path}", headers={"Authorization": f"Bearer {self.tok}"}, timeout=60, **({"params": p} if m == "GET" else {"data": p}))
        except requests.RequestException as x: raise Uncertain(type(x).__name__)   # never echo the request: it holds the token
        j = r.json() if r.content else {}; e = j.get("error")
        if not e: return j
        msg = f'{e.get("code")}/{e.get("error_subcode")}: {e.get("message", "")[:160]}'
        if e.get("code") in (190, 102): raise AuthExpired(msg)
        if e.get("is_transient") or e.get("code") in (1, 2, 4, 17, 32, 613) or r.status_code >= 500: raise Retryable(msg)
        raise RuntimeError(msg)
    def remaining(self):
        d = self._call("GET", f"{self.id}/content_publishing_limit", fields="quota_usage,config")["data"][0]; return d.get("config", {}).get("quota_total", 50) - d["quota_usage"]
    def publish(self, video, cover, caption, ai=True):
        k = dict(media_type="REELS", caption=caption, share_to_feed="true", thumb_offset=os.environ.get("THUMB_OFFSET_MS", "1500"))
        if ai: k["is_ai_generated"] = "true"   # changelog, Sep 2026
        try:
            if self.login == "facebook":
                c = self._call("POST", f"{self.id}/media", upload_type="resumable", **k)["id"]; n = os.path.getsize(video)
                with open(video, "rb") as f: r = self.s.post(f"https://rupload.facebook.com/ig-api-upload/{self.v}/{c}", headers={"Authorization": f"OAuth {self.tok}", "offset": "0", "file_size": str(n)}, data=f, timeout=600)
                if not (r.ok and r.json().get("success")): raise Retryable(f"upload failed {r.status_code}")
            else:
                u = os.environ.get("PUBLIC_VIDEO_URL")
                if not u: raise RuntimeError("Instagram Login needs PUBLIC_VIDEO_URL (e.g. a short-lived R2 link)")
                c = self._call("POST", f"{self.id}/media", video_url=u, **k)["id"]
            for _ in range(20):
                st = self._call("GET", c, fields="status_code")["status_code"]
                if st == "FINISHED": break
                if st in ("ERROR", "EXPIRED"): raise Retryable("container " + st)
                self.sleep(30)
            else: raise Retryable("processing timed out")
        except (Uncertain, requests.RequestException) as x: raise Retryable(f"before publish: {type(x).__name__}")   # nothing is public until media_publish
        try: mid = self._call("POST", f"{self.id}/media_publish", creation_id=c)["id"]
        except Retryable as x: raise Uncertain(str(x))
        return {"media_id": mid, "permalink": self._call("GET", mid, fields="permalink").get("permalink")}
    def find(self, caption, since):
        t = datetime.fromisoformat(since) - timedelta(minutes=2); head = caption[:80]
        for m in self._call("GET", f"{self.id}/media", fields="id,caption,permalink,timestamp", limit=15)["data"]:
            if (m.get("caption") or "")[:80] == head and datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z") >= t: return {"media_id": m["id"], "permalink": m["permalink"]}
    def verify(self, r): return self._call("GET", r["media_id"], fields="media_product_type,permalink").get("media_product_type") == "REELS"
    def insights(self, mid):
        out = {}
        for k in ("views", "reach", "likes", "comments", "shares", "saved", "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"):
            try: out[k] = self._call("GET", f"{mid}/insights", metric=k)["data"][0]["values"][0]["value"]
            except RuntimeError: out[k] = None   # unavailable is not zero
        return out
