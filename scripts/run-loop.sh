#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage:
  run-loop.sh [max_iterations]   Build headless: one feature per fresh `claude -p` run (default 60)
  run-loop.sh --check            Print contract lock status and feature counts, then exit

Run from your project root after /goal-to-done has locked the contract and planned features.

Environment:
  GOAL_DIR              State folder (default: .goal)
  GTD_PERMISSION_MODE   Permission mode for each run (default: acceptEdits)
  GTD_CLAUDE_FLAGS      Extra flags for claude, e.g. "--allowedTools Bash(npm *) Bash(git *)"

Exit codes: 0 done, 1 setup error, 2 contract changed, 3 over half blocked, 4 stalled, 5 cap reached
EOF
}

GOAL_DIR="${GOAL_DIR:-.goal}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="$(dirname "$SCRIPT_DIR")"
SKILL="$PLUGIN_ROOT/skills/goal-to-done/SKILL.md"

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d' ' -f1
  else
    shasum -a 256 "$1" | cut -d' ' -f1
  fi
}

check_lock() {
  if [ ! -f "$GOAL_DIR/CONTRACT.md" ] || [ ! -f "$GOAL_DIR/contract.lock" ]; then
    echo "No locked contract in $GOAL_DIR. Run /goal-to-done first."
    exit 1
  fi
  local expected actual
  expected="$(tr -d '[:space:]' < "$GOAL_DIR/contract.lock")"
  actual="$(sha256 "$GOAL_DIR/CONTRACT.md")"
  if [ "$expected" != "$actual" ]; then
    echo "Contract changed after approval. Verification is invalid."
    exit 2
  fi
  LOCK="$actual"
}

counts() {
  local f="$GOAL_DIR/features.json"
  if [ ! -f "$f" ]; then
    echo "0 0 0 0"
    return
  fi
  if command -v jq >/dev/null 2>&1; then
    jq -r '.features | [length,
      (map(select(.passes == true)) | length),
      (map(select(.blocked == true and .passes != true)) | length),
      (map(select(.passes != true and .blocked != true)) | length)] | @tsv' "$f" | tr '\t' ' '
  else
    local total passing blocked
    total="$(grep -c '"id"[[:space:]]*:' "$f" || true)"
    passing="$(grep -c '"passes"[[:space:]]*:[[:space:]]*true' "$f" || true)"
    blocked="$(grep -c '"blocked"[[:space:]]*:[[:space:]]*true' "$f" || true)"
    echo "$total $passing $blocked $((total - passing - blocked))"
  fi
}

status() {
  read -r TOTAL PASSING BLOCKED OPEN < <(counts)
  echo "Features: $TOTAL total, $PASSING passing, $BLOCKED blocked, $OPEN remaining"
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  usage
  exit 0
fi

if [ "${1:-}" = "--check" ]; then
  check_lock
  echo "Contract lock OK ($LOCK)"
  status
  exit 0
fi

MAX="${1:-60}"
case "$MAX" in
  ''|*[!0-9]*) usage; exit 1 ;;
esac

if ! command -v claude >/dev/null 2>&1; then
  echo "claude CLI not found on PATH."
  exit 1
fi

check_lock
echo "Contract lock OK ($LOCK)"
status
if [ "$TOTAL" -eq 0 ]; then
  echo "No features planned yet. Run /goal-to-done first."
  exit 1
fi

read -r -a EXTRA <<< "${GTD_CLAUDE_FLAGS:-}"

run_claude() {
  claude -p "$1" \
    --plugin-dir "$PLUGIN_ROOT" \
    --permission-mode "${GTD_PERMISSION_MODE:-acceptEdits}" \
    ${EXTRA[@]+"${EXTRA[@]}"}
}

ITERATION_PROMPT="You are running ONE headless iteration of the goal-to-done build loop. Never ask the user anything. Read $SKILL, then follow its Phase 6 and Hard rules for exactly one feature: the first feature in $GOAL_DIR/features.json with passes false and blocked false. Spawn the builder agent, then the reviewer agent, update features.json and progress.md, commit $GOAL_DIR, and stop. Do not start a second feature."

FINAL_PROMPT="You are running the goal-to-done final phases headlessly. Never ask the user anything. Read $SKILL, then follow Phase 7 for exactly one evaluator round. If it added new features, commit and stop. Otherwise follow Phase 8 and Phase 9 and stop."

STALLS=0
EVALUATED=0
i=0
while true; do
  check_lock
  read -r TOTAL PASSING BLOCKED OPEN < <(counts)

  if [ $((BLOCKED * 2)) -gt "$TOTAL" ]; then
    echo "Over half the features are blocked ($BLOCKED of $TOTAL). Stopping."
    exit 3
  fi

  if [ "$OPEN" -eq 0 ]; then
    if [ "$EVALUATED" -ge 3 ]; then
      break
    fi
    echo "== No open features. Running final evaluation."
    run_claude "$FINAL_PROMPT"
    EVALUATED=$((EVALUATED + 1))
    check_lock
    read -r TOTAL PASSING BLOCKED OPEN < <(counts)
    if [ "$OPEN" -eq 0 ]; then
      break
    fi
    continue
  fi

  if [ "$i" -ge "$MAX" ]; then
    break
  fi
  i=$((i + 1))
  before="$(sha256 "$GOAL_DIR/features.json")"
  echo "== Iteration $i of $MAX ($OPEN open)"
  run_claude "$ITERATION_PROMPT"
  after="$(sha256 "$GOAL_DIR/features.json")"

  if [ "$before" = "$after" ]; then
    STALLS=$((STALLS + 1))
    echo "features.json did not change ($STALLS in a row)."
    if [ "$STALLS" -ge 3 ]; then
      echo "Stalled. Check $GOAL_DIR/progress.md and your permission settings."
      exit 4
    fi
  else
    STALLS=0
  fi
done

check_lock
status
if [ "$OPEN" -gt 0 ]; then
  echo "Iteration cap reached ($MAX). Run again to continue."
  exit 5
fi
echo "Done. Read $GOAL_DIR/EVIDENCE.md"
