import json
from datetime import datetime, timezone
import pytest
import studio_state as S
from publishing import publisher as P
class Fake:
    name = "meta"
    def __init__(s, fail=None, appears=False, left=50): s.calls = 0; s.fail = list(fail or []); s.appears = appears; s.left = left
    def remaining(s): return s.left
    def publish(s, *a, ai): 
        assert ai; s.calls += 1
        if s.fail: raise s.fail.pop(0)
        return {"media_id": "1", "permalink": "https://x/1"}
    def find(s, c, t): return {"media_id": "9", "permalink": "https://x/9"} if s.appears else None
    def verify(s, r): return True
go = lambda e, ad: P.publish_episode(e, S.config(), ad, sleep=lambda x: None)
def setmode(**k): c = S.config(); c.update(k); S.write(S.ROOT/"config/studio.json", c)
def test_publishes_once(studio):
    e = studio(); a = Fake(); assert go(e, a)["published"]; assert not go(S.episode("ep"), a)["published"]; assert a.calls == 1
def test_crash_after_post_is_reconciled_not_reposted(studio):
    e = studio(publications={"instagram": {"status": "publishing", "at": S.now()}}); a = Fake(appears=True); r = go(e, a); assert r["reconciled"] and a.calls == 0
def test_unresolved_attempt_blocks_repost(studio):
    e = studio(publications={"instagram": {"status": "publishing", "at": S.now()}}); a = Fake(); assert not go(e, a)["published"]; assert a.calls == 0
def test_timeout_is_not_retried(studio):
    e = studio(); a = Fake(fail=[P.Uncertain("t")]); assert not go(e, a)["published"]; assert a.calls == 1; assert S.episode("ep")["publications"]["instagram"]["status"] == "publishing"
def test_temporary_error_retries(studio): e = studio(); a = Fake(fail=[P.Retryable("x")]); assert go(e, a)["published"]; assert a.calls == 2
def test_expired_token_stops(studio): r = go(studio(), Fake(fail=[P.AuthExpired("190")])); assert "expired" in r["why"][0]
def test_same_bytes_under_new_name(studio):
    a = studio("a"); go(a, Fake()); b = studio("b"); (S.ROOT/"build/b/b.mp4").write_bytes(b"a"); b["video_sha256"] = a["video_sha256"]; S.save(b); assert "identical" in go(b, Fake())["why"][0]
def test_swapped_file_refused(studio): e = studio(); (S.ROOT/"build/ep/ep.mp4").write_bytes(b"other"); assert "not the reviewed" in go(e, Fake())["why"][0]
def test_quota_reserve(studio): f = Fake(left=1); f.name = "upload_post"; assert "allowance" in go(studio(), f)["why"][0]
@pytest.mark.parametrize("cfg,ep,why", [({"mode": "DRY_RUN"}, {}, "DRY_RUN"), ({"mode": "REVIEW"}, {}, "approval"), ({"paused": True}, {}, "paused"), ({}, {"qc": {"publishable": False, "reasons": ["score 80 < 90"]}}, "score"), ({"autopilot_approved": False}, {}, "AUTOPILOT"), ({}, {"approval": "rejected"}, "rejected")])
def test_blockers(studio, cfg, ep, why): e = studio(**ep); setmode(**cfg); a = Fake(); assert why in " ".join(go(e, a)["why"]); assert a.calls == 0
def test_edit_after_approval(studio): e = studio(approval="approved", approved_sha256="old"); setmode(mode="REVIEW"); assert "changed" in " ".join(go(e, Fake())["why"])
U = lambda *a: datetime(*a, tzinfo=timezone.utc)
def test_dst(studio):  # 11:30 Los Angeles is 19:30 UTC in winter, 18:30 UTC in summer
    c = S.config(); assert P.due_slot(c, U(2027, 1, 5, 19, 35)) and not P.due_slot(c, U(2027, 1, 5, 18, 35)); assert P.due_slot(c, U(2027, 7, 5, 18, 35))
def test_late_run_recovers_then_expires(studio): c = S.config(); assert P.due_slot(c, U(2027, 1, 5, 21, 30)); assert not P.due_slot(c, U(2027, 1, 5, 23, 0))
def test_slot_used_once(studio):
    studio("a"); studio("b"); n = U(2027, 1, 5, 19, 35); assert P.run(now=n, ad=Fake())["published"]; assert not P.run(now=n, ad=Fake())["published"]
class Resp:
    def __init__(s, j, c=200): s.j = j; s.status_code = c; s.ok = c < 400; s.content = b"1"
    def json(s): return s.j
def test_meta_flow(studio, monkeypatch, tmp_path):
    monkeypatch.setenv("META_ACCESS_TOKEN", "SECRET"); monkeypatch.setenv("INSTAGRAM_ACCOUNT_ID", "42"); from publishing.meta import Meta; v = tmp_path/"v.mp4"; v.write_bytes(b"123"); log = []
    class Sess:
        n = 0
        def request(s, m, u, **k):
            log.append((m, u, k.get("data") or k.get("params")))
            if u.endswith("/42/media"): return Resp({"id": "c1"})
            if u.endswith("/c1"): s.n += 1; return Resp({"status_code": "FINISHED" if s.n > 1 else "IN_PROGRESS"})
            if u.endswith("media_publish"): return Resp({"id": "m1"})
            return Resp({"permalink": "https://i/r"})
        def post(s, u, headers, data, timeout): log.append(("UP", u, headers["file_size"])); return Resp({"success": True})
    r = Meta(Sess(), sleep=lambda x: None).publish(v, None, "cap"); assert r["media_id"] == "m1"; assert log[0][2]["media_type"] == "REELS" and log[0][2]["is_ai_generated"] == "true"; assert log[1][0] == "UP" and log[1][2] == "3"; assert "SECRET" not in json.dumps([x[1] for x in log])
def test_meta_expired(studio, monkeypatch):
    monkeypatch.setenv("META_ACCESS_TOKEN", "S"); monkeypatch.setenv("INSTAGRAM_ACCOUNT_ID", "42"); from publishing.meta import Meta
    with pytest.raises(P.AuthExpired): Meta(type("X", (), {"request": lambda *a, **k: Resp({"error": {"code": 190, "message": "expired"}}, 400)})()).remaining()
def test_missing_secret_is_reported_not_crashed(studio, monkeypatch):
    studio(); setmode(publisher="upload_post"); monkeypatch.delenv("UPLOAD_POST_API_KEY", raising=False); assert "missing secret" in P.run("ep")["why"][0]
def test_blocked_episode_never_needs_credentials(studio, monkeypatch):
    studio(qc={"publishable": False, "reasons": ["score 89 < 90"]}); monkeypatch.delenv("UPLOAD_POST_API_KEY", raising=False); assert "score 89 < 90" in P.run("ep")["skipped"][0]["why"]
