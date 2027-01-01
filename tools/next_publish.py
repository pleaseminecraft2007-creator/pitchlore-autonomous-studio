import sys; sys.path.insert(0, ".")
import studio_state as S
from publishing.publisher import blockers, due_slot
c = S.config(); ok = [e["id"] for e in S.episodes() if not blockers(e, c) and (e["publications"].get("instagram") or {}).get("status") != "published"] if due_slot(c) else []
print("id=" + (ok[0] if ok else ""))
