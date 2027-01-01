"""Prints id=<episode> for the next storyboard that still needs a finished video."""
import sys; sys.path.insert(0, ".")
import studio_state as S
w = sys.argv[1] if len(sys.argv) > 1 else ""
ids = [p.stem for p in sorted((S.ROOT/"storyboards").glob("*.json"))]
if w and w not in ids: sys.exit("unknown episode")
print("id=" + (w or next((i for i in ids if S.episode(i).get("status") not in ("ready_for_review", "scheduled", "published") and S.episode(i)["approval"] != "rejected"), "")))
