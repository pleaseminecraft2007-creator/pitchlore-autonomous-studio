"""Download the newest rendered artifact for an episode into build/<id>/."""
import json, os, re, subprocess, sys
i = sys.argv[1]
if not re.fullmatch(r"[a-z0-9_]{1,60}", i): sys.exit("bad id")
r = os.environ["GITHUB_REPOSITORY"]; a = json.loads(subprocess.check_output(["gh", "api", f"repos/{r}/actions/artifacts?name=episode-{i}&per_page=20"]))["artifacts"]; a = [x for x in a if not x["expired"]]
if not a: sys.exit("no rendered file available; run the produce workflow again")
n = max(a, key=lambda x: x["created_at"]); subprocess.check_call(["gh", "run", "download", str(n["workflow_run"]["id"]), "-R", r, "-n", f"episode-{i}", "-D", f"build/{i}"])
