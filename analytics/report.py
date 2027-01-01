"""Compare published Reels by feature. Missing numbers stay missing; small samples are labelled, never over-read."""
import statistics as st, sys
import studio_state as S
def report():
    P = S.read(S.DATA/"analytics/posts.json", {"posts": []})["posts"]; out = ["# PitchLore performance", "", f"{len(P)} published Reels."]
    if len(P) < 20: out.append("Small sample: treat every difference below as a hint, not a finding.")
    key = lambda p: p["metrics"].get("views") or -1; out += ["", "| Reel | Animation | Views | Avg watch | Skip rate |", "|---|---|---|---|---|"] + [f'| {p["title"]} | {p["animation"]} | {p["metrics"].get("views", "n/a")} | {p["metrics"].get("avg_watch_s", "n/a")} s | {p["metrics"].get("skip_rate", "n/a")}% |' for p in sorted(P, key=key, reverse=True)]
    for f in ("animation", "topic", "hook"):
        g = {}; [g.setdefault(p.get(f) or "unknown", []).append(p) for p in P]; out += ["", f"## By {f}"]
        for k, v in sorted(g.items()): w = [p["metrics"]["views"] for p in v if p["metrics"].get("views") is not None]; s = [p["metrics"]["skip_rate"] for p in v if p["metrics"].get("skip_rate") is not None]; out.append(f"- {k} (n={len(v)}): median views {st.median(w) if w else 'n/a'}, median skip rate {round(st.median(s), 1) if s else 'n/a'}%")
    return "\n".join(out) + "\n"
def collect():
    from publishing.meta import Meta
    ad = Meta(); d = S.read(S.DATA/"analytics/posts.json", {"posts": []}); by = {p["id"]: p for p in d["posts"]}
    for e in S.episodes():
        p = e["publications"].get("instagram")
        if p and p["status"] == "published" and p.get("media_id"): m = ad.insights(p["media_id"]); w = m.get("ig_reels_avg_watch_time"); q = by.setdefault(p["media_id"], {"id": p["media_id"], "title": e["title"], "animation": "3d_rig", "published": p["at"], "history": []}); q["metrics"] = {**m, "avg_watch_s": w / 1000 if w else None}; q["history"].append({"at": S.now(), **q["metrics"]})
    d["posts"] = list(by.values()); d["as_of"] = S.now(); S.write(S.DATA/"analytics/posts.json", d)
if __name__ == "__main__":
    if "collect" in sys.argv: collect()
    r = report(); (S.DATA/"analytics/report.md").write_text(r); print(r)
