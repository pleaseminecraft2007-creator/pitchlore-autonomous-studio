"""Publishing gatekeeper. Separate from production. Never publishes without mode + approval + quality + quota, and never twice."""
import os, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import studio_state as S
class Uncertain(Exception): "the platform may or may not have published; reconcile before any retry"
class Retryable(Exception): "definitely not published; safe to retry"
class AuthExpired(Exception): "credentials need renewing"
def adapter(name):
    if name == "meta": from publishing.meta import Meta; return Meta()
    if name == "buffer": raise KeyError("none: Buffer posts go through the Claude connector; see CLAUDE.md, Posting with Buffer")
    if name == "upload_post": from publishing.upload_post import UploadPost; return UploadPost()
    raise ValueError(name)
def blockers(E, cf):
    w = []; q = E.get("qc", {})
    if cf["paused"]: w.append("studio is paused")
    if cf["mode"] == "DRY_RUN": w.append("DRY_RUN never publishes")
    if not q.get("publishable"): w += q.get("reasons") or ["quality not verified"]
    if E["approval"] == "rejected": w.append("rejected")
    elif cf["mode"] == "REVIEW" and E["approval"] != "approved": w.append("waiting for approval")
    elif cf["mode"] == "AUTOPILOT" and not cf.get("autopilot_approved"): w.append("AUTOPILOT not approved by owner")
    if E["approval"] == "approved" and E.get("approved_sha256") != E.get("video_sha256"): w.append("video changed after approval")
    return w
def last_publish(): return max((p["at"] for e in S.episodes() for p in e["publications"].values() if p["status"] in ("published", "publishing")), default=None)
def due_slot(cf, now=None):
    """Local-time slots (DST-safe). Late runs catch up inside the grace window; at most one slot, and never two posts close together."""
    tz = ZoneInfo(cf["timezone"]); n = (now or datetime.now(timezone.utc)).astimezone(tz); done = S.read(S.DATA/"slots.json", {}); lp = last_publish()
    if lp and n - datetime.fromisoformat(lp).astimezone(tz) < timedelta(minutes=cf["min_gap_minutes"]): return None
    for s in cf["active_slots"]:
        h, m = map(int, cf["slots"][s].split(":")); t = n.replace(hour=h, minute=m, second=0, microsecond=0); k = f"{n.date()}:{s}"
        if t <= n <= t + timedelta(minutes=cf["grace_minutes"]) and k not in done: return k
    return None
def publish_episode(E, cf, ad, platform="instagram", sleep=time.sleep):
    w = blockers(E, cf)
    if w: return {"id": E["id"], "published": False, "why": w}
    P = E["publications"].get(platform); b = S.ROOT/f"build/{E['id']}"; video = b/f"{E['id']}.mp4"; cap = E["package"]["caption"]
    if P and P["status"] == "published": return {"id": E["id"], "published": False, "why": ["already published"], "permalink": P.get("permalink")}
    if P and P["status"] == "publishing":   # a previous run died mid-flight: look before leaping
        f = ad.find(cap, P["at"])
        if f: E["publications"][platform] = {**P, **f, "status": "published"}; E["status"] = "published"; S.save(E); return {"id": E["id"], "published": True, "reconciled": True, **f}
        if not P.get("confirmed_absent"): return {"id": E["id"], "published": False, "why": ["earlier attempt unresolved; check the account, then clear it by hand"]}
    for e in S.episodes():
        if e["id"] != E["id"] and e.get("video_sha256") == E["video_sha256"] and platform in e["publications"]: return {"id": E["id"], "published": False, "why": ["identical video already used by " + e["id"]]}
    from quality_control.inspect_video import sha
    if sha(video) != E["video_sha256"]: return {"id": E["id"], "published": False, "why": ["file on disk is not the reviewed file"]}
    left = ad.remaining()
    if left is not None and left <= (cf["budget"]["upload_post_reserve"] if ad.name == "upload_post" else 0): return {"id": E["id"], "published": False, "why": [f"upload allowance too low ({left} left)"]}
    for n in range(3):
        E["publications"][platform] = {"status": "publishing", "at": S.now(), "adapter": ad.name, "attempt": n + 1}; S.save(E)   # intent is saved BEFORE the network call
        try: r = ad.publish(video, b/"cover.jpg", cap, ai=True)
        except Retryable as x: E["publications"].pop(platform); S.save(E); S.log("publish_retry", episode=E["id"], error=str(x)[:300]); sleep(30 * 2 ** n); continue
        except AuthExpired as x: E["publications"].pop(platform); S.save(E); S.log("auth_expired", error=str(x)[:200]); return {"id": E["id"], "published": False, "why": ["credentials expired: renew access"]}
        except Exception as x:
            f = ad.find(cap, E["publications"][platform]["at"])
            if not f: S.log("publish_uncertain", episode=E["id"], error=str(x)[:300]); return {"id": E["id"], "published": False, "why": ["result unknown; will reconcile, not repost"]}
            r = f
        v = ad.verify(r); E["publications"][platform].update(r, status="published", verified=v); E["status"] = "published"; S.save(E); S.log("published", episode=E["id"], **r); return {"id": E["id"], "published": True, "verified": v, **r}
    return {"id": E["id"], "published": False, "why": ["temporary errors, retry next slot"]}
def run(only=None, now=None, ad=None):
    cf = S.config(); slot = None
    if cf["paused"]: return {"published": False, "why": ["studio is paused"]}
    if not only:
        slot = due_slot(cf, now)
        if not slot: return {"published": False, "why": ["no slot due"]}
    todo = [e for e in S.episodes() if (not only or e["id"] == only) and not (e["publications"].get("instagram") or {}).get("status") == "published"]; skipped = []
    for E in todo:
        w = blockers(E, cf)   # decide before touching credentials or the network
        if w: skipped.append({"id": E["id"], "published": False, "why": w}); continue
        try: a = ad or adapter(cf["publisher"])
        except KeyError as x: return {"published": False, "why": [x.args[0][6:] if x.args[0].startswith("none: ") else f"missing secret {x.args[0]}"]}
        r = publish_episode(E, cf, a)
        if r["published"]:
            if slot: d = S.read(S.DATA/"slots.json", {}); d[slot] = E["id"]; S.write(S.DATA/"slots.json", d)
            return r
        skipped.append(r)
    return {"published": False, "why": ["nothing publishable"], "skipped": skipped}
