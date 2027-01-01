#!/usr/bin/env bash
# Commit only state files; retry if another workflow pushed first.
set -euo pipefail
git config user.name pitchlore-bot; git config user.email pitchlore-bot@users.noreply.github.com
git add data config/studio.json
git diff --cached --quiet && { echo "no state change"; exit 0; }
git commit -qm "state: $1 [skip ci]"
for i in 1 2 3 4; do git pull -q --rebase && git push -q && exit 0; sleep $((i * 5)); done; exit 1
