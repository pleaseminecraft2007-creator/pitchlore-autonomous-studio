"""Exit non-zero (so GitHub emails the owner) when something needs attention."""
import os, sys
from datetime import datetime, timedelta, timezone
import studio_state as S
def check(now=None):
    n = now or datetime.now(timezone.utc); w = []; cf = S.config()
    for e in S.episodes():
        for k, s in e["stages"].items():
            if s["status"] == "failed": w.append(f"{e['id']}: {k} failed: {s['error'][:120]}")
        for p, q in e["publications"].items():
            if q["status"] == "publishing" and n - datetime.fromisoformat(q["at"]) > timedelta(hours=1): w.append(f"{e['id']}: {p} publish unresolved")
    if cf["budget"]["monthly_usd"] != 0: w.append("budget is not $0")
    sz = sum(f.stat().st_size for f in S.DATA.rglob("*") if f.is_file()); w += ["data/ over 20 MB"] if sz > 20e6 else []
    return w
if __name__ == "__main__": w = check(); print("\n".join(w) or "healthy"); sys.exit(bool(w))
