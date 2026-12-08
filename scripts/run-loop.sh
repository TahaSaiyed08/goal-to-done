#!/usr/bin/env bash
set -euo pipefail

GOAL_DIR="${1:-.goal}"

if [ ! -f "$GOAL_DIR/CONTRACT.md" ] || [ ! -f "$GOAL_DIR/contract.lock" ]; then
  echo "No locked contract in $GOAL_DIR. Run /goal-to-done first."
  exit 1
fi

expected="$(tr -d '[:space:]' < "$GOAL_DIR/contract.lock")"
actual="$(sha256sum "$GOAL_DIR/CONTRACT.md" | cut -d' ' -f1)"
if [ "$expected" != "$actual" ]; then
  echo "Contract changed after approval. Verification is invalid."
  exit 2
fi
echo "Contract lock OK ($actual)"

if [ -f "$GOAL_DIR/features.json" ]; then
  python3 - "$GOAL_DIR/features.json" <<'PY'
import json, sys
features = json.load(open(sys.argv[1])).get("features", [])
done = sum(1 for f in features if f.get("passes"))
blocked = sum(1 for f in features if f.get("blocked"))
todo = len(features) - done - blocked
print(f"Features: {len(features)} total, {done} passing, {blocked} blocked, {todo} remaining")
PY
fi
