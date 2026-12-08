#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage (run from your project root):
  run-loop.sh [--approve] [cap]   Lock the contract (with --approve), then plan, build, evaluate, and
                                  write .goal/EVIDENCE.md. cap = total iterations (default 60)
  run-loop.sh --check             Print lock status and progress, then exit

Inside Claude Code, /goal-to-done starts this for you after you approve the contract.

Advanced overrides:
  GTD_PERMISSION_MODE   Permission mode for each run (default: acceptEdits)
  GTD_CLAUDE_FLAGS      Extra claude flags, split on spaces
  GTD_GUARD=off         Turn off the safety hook

Exit codes: 0 done, 1 setup error, 2 contract changed, 3 over half blocked, 4 stalled,
5 cap reached, 6 no evidence report written
EOF
}

GOAL_DIR=".goal"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_ROOT="$(dirname "$SCRIPT_DIR")"
SKILL="$PLUGIN_ROOT/skills/goal-to-done/SKILL.md"
# Git Bash paths like /c/... mean nothing to Claude's file tools, so give them C:/...
if command -v cygpath >/dev/null 2>&1; then
  SKILL="$(cygpath -m "$SKILL")"
fi
EVIDENCE="$GOAL_DIR/EVIDENCE.md"
PROGRESS="$GOAL_DIR/progress.md"

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d' ' -f1
  else
    shasum -a 256 "$1" | cut -d' ' -f1
  fi
}

need() {
  command -v "$1" >/dev/null 2>&1 || { echo "$1 not found on PATH. $2"; exit 1; }
}

# On Windows, python3 is often a Microsoft Store stub that exists but cannot run.
find_python() {
  local c
  for c in python3 python; do
    if "$c" -c 'import sys; sys.exit(sys.version_info[0] != 3)' >/dev/null 2>&1; then
      PYTHON="$c"
      return 0
    fi
  done
  echo "Python 3 not found on PATH. Install Python 3."
  exit 1
}

# Windows Python prints CRLF and defaults to a legacy code page.
export PYTHONUTF8=1
py() {
  "$PYTHON" "$@" | tr -d '\r'
}

count_heading() {
  if [ -f "$PROGRESS" ]; then
    grep -c "^### $1" "$PROGRESS" || true
  else
    echo 0
  fi
}

counts() {
  py - "$GOAL_DIR/features.json" <<'PY'
import json, sys
try:
    f = json.load(open(sys.argv[1]))["features"]
except Exception:
    print("0 0 0 0")
    sys.exit()
p = sum(1 for x in f if x.get("passes") is True)
b = sum(1 for x in f if x.get("blocked") is True and x.get("passes") is not True)
print(len(f), p, b, len(f) - p - b)
PY
}

refresh() {
  read -r TOTAL PASSING BLOCKED OPEN < <(counts)
  ITER="$(count_heading Iteration)"
  EVALS="$(count_heading Evaluation)"
}

status() {
  refresh
  echo "Features: $TOTAL total, $PASSING passing, $BLOCKED blocked, $OPEN open. Iterations: $ITER of $CAP. Evaluations: $EVALS of 3."
}

tamper_note() {
  cat > "$EVIDENCE" <<EOF
# Evidence Report

Result: NOT VERIFIED. The run stopped because .goal/CONTRACT.md changed after you approved it.

- Approved sha256 (.goal/contract.lock): $1
- Current sha256 of .goal/CONTRACT.md: $2

No item is reported as DONE, because the finish line moved. Restore the approved contract
(see \`git log -- .goal/CONTRACT.md\`), or move .goal/ away and start a new run.
EOF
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
    echo "Stopped: the contract changed after approval. Verification is invalid."
    tamper_note "$expected" "$actual"
    echo "Wrote a short note to $EVIDENCE."
    exit 2
  fi
  LOCK="$actual"
}

approve() {
  [ -f "$GOAL_DIR/contract.lock" ] && return
  if [ ! -f "$GOAL_DIR/CONTRACT.md" ]; then
    echo "No $GOAL_DIR/CONTRACT.md to approve. Run /goal-to-done first."
    exit 1
  fi
  py - "$GOAL_DIR/CONTRACT.md" "$(date +%Y-%m-%d)" <<'PY'
import sys
p, today = sys.argv[1], sys.argv[2]
lines = open(p).read().split("\n")
for i, l in enumerate(lines):
    if l.startswith("Approved by:") and "<" in l:
        lines[i] = "Approved by: user"
    if l.startswith("Date:") and "<" in l:
        lines[i] = "Date: " + today
open(p, "w", newline="\n").write("\n".join(lines))
PY
  sha256 "$GOAL_DIR/CONTRACT.md" > "$GOAL_DIR/contract.lock"
  echo "Contract approved and locked."
}

setup_git() {
  if [ -f "$PROGRESS" ] && grep -q '^- Base: ' "$PROGRESS"; then
    return
  fi
  if [ -z "$(git config user.email 2>/dev/null || true)" ]; then
    export GIT_AUTHOR_NAME="goal-to-done" GIT_AUTHOR_EMAIL="goal-to-done@localhost"
    export GIT_COMMITTER_NAME="goal-to-done" GIT_COMMITTER_EMAIL="goal-to-done@localhost"
  fi
  git rev-parse --git-dir >/dev/null 2>&1 || git init -q
  local fresh=0 branch slug
  git rev-parse -q --verify HEAD >/dev/null 2>&1 || fresh=1
  branch="$(git symbolic-ref --short -q HEAD || true)"
  if [ "$branch" = "main" ] || [ "$branch" = "master" ] || [ -z "$branch" ]; then
    slug="$(sed -n 's/^Goal:[[:space:]]*//p' "$GOAL_DIR/CONTRACT.md" | head -1 | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | cut -d- -f1-5 | sed 's/^-*//; s/-*$//')"
    branch="goal/${slug:-run}"
    git checkout -q -b "$branch" 2>/dev/null || git checkout -q "$branch"
  fi
  printf '.eval/\n' > "$GOAL_DIR/.gitignore"
  # Keep the contract byte-for-byte, so autocrlf cannot change its hash.
  printf '* -text\n' > "$GOAL_DIR/.gitattributes"
  if [ ! -f "$PROGRESS" ]; then
    printf '# Progress\n\n## Waiting for human\n\n- none\n\n## Log\n' > "$PROGRESS"
  fi
  if [ "$fresh" = 1 ]; then git add -A; else git add "$GOAL_DIR"; fi
  git commit -q -m "chore(goal): lock acceptance contract" || true
  printf '\n### Setup\n- Branch: %s\n- Base: %s\n' "$branch" "$(git rev-parse --short HEAD)" >> "$PROGRESS"
  git add "$GOAL_DIR" && git commit -q -m "chore(goal): record base commit" || true
}

load_allow() {
  ALLOW=("Read(/$PLUGIN_ROOT/**)")
  if [ ! -f "$GOAL_DIR/allow" ]; then
    echo "Warning: no $GOAL_DIR/allow. Builders cannot run commands without it."
    return
  fi
  local rule
  while IFS= read -r rule; do
    [ -n "$rule" ] && ALLOW+=("$rule")
  done < <(py - "$GOAL_DIR/allow" "$GOAL_DIR/CONTRACT.md" <<'PY'
import re, sys
rules = [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
contract = open(sys.argv[2]).read()
bad = re.compile(r"push|deploy|publish|sudo|^Bash$|^Bash\((\*|git \*|git:\*)\)$", re.I)
for r in rules:
    if r not in contract:
        sys.stderr.write("Skipped (not in the approved contract): " + r + "\n")
    elif bad.search(r):
        sys.stderr.write("Skipped (never allowed): " + r + "\n")
    else:
        print(r)
PY
)
}

plugin_flags() {
  PLUGIN_FLAGS=(--plugin-dir "$PLUGIN_ROOT")
  if claude plugin list --json 2>/dev/null | "$PYTHON" -c '
import json, sys
try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(1)
sys.exit(0 if any(p.get("id", "").startswith("goal-to-done@") and p.get("enabled") for p in d) else 1)
'; then
    PLUGIN_FLAGS=()
  fi
}

run_claude() {
  claude -p "$1" \
    --permission-mode "${GTD_PERMISSION_MODE:-acceptEdits}" \
    --allowedTools "${ALLOW[@]}" \
    --disallowedTools "Bash(git push *)" \
    ${PLUGIN_FLAGS[@]+"${PLUGIN_FLAGS[@]}"} \
    ${EXTRA[@]+"${EXTRA[@]}"} || echo "claude exited with an error; continuing."
}

evidence_fresh() {
  [ -f "$EVIDENCE" ] && [ "$EVIDENCE" -nt "$MARK" ]
}

finish() {
  local code="$1" reason="$2"
  if ! evidence_fresh; then
    echo "== Writing the evidence report ($reason)"
    run_claude "You are running the goal-to-done report phase headlessly. Never ask the user anything. The run stopped: $reason. Read $SKILL. Do not build and do not add features. Spawn goal-to-done:evaluator once (Phase 7 steps 1 and 2 only) and log it, then follow Phase 8. Put the line 'Stopped: $reason' under the Result line. Commit and stop."
  fi
  check_lock
  status
  # Write a human-readable HTML proof page regardless of evidence freshness.
  echo "== Writing HTML report"
  "$PYTHON" "$SCRIPT_DIR/report.py" \
    "$GOAL_DIR/CONTRACT.md" \
    "$GOAL_DIR/BASELINE.md" \
    "$GOAL_DIR/EVIDENCE.md" \
    "$GOAL_DIR/REPORT.html" || true
  if evidence_fresh; then
    if [ "$code" = 0 ]; then
      echo "Done. Read $EVIDENCE"
    else
      echo "Stopped: $reason. Read $EVIDENCE"
    fi
    exit "$code"
  fi
  echo "Stopped: $reason. No $EVIDENCE was written; see $PROGRESS."
  [ "$code" = 0 ] && code=6
  exit "$code"
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  usage
  exit 0
fi

find_python
CAP=60

if [ "${1:-}" = "--check" ]; then
  check_lock
  echo "Contract lock OK ($LOCK)"
  status
  exit 0
fi

APPROVE=0
if [ "${1:-}" = "--approve" ]; then
  APPROVE=1
  shift
fi
CAP="${1:-60}"
case "$CAP" in
  ''|*[!0-9]*) usage; exit 1 ;;
esac

need git "Install git."
[ "$APPROVE" = 1 ] && approve
check_lock
echo "Contract lock OK ($LOCK)"
setup_git
load_allow

# Preflight: verify all required tools are present before any model call.
echo "== Running preflight checks"
if ! bash "$SCRIPT_DIR/preflight.sh"; then
  echo "Stopped: preflight failed. Fix the items above and re-run."
  exit 1
fi

plugin_flags
read -r -a EXTRA <<< "${GTD_CLAUDE_FLAGS:-}"
MARK="$(mktemp)"
trap 'rm -f "$MARK"' EXIT
sleep 1

ITERATION_PROMPT="You are running ONE headless iteration of the goal-to-done build loop. Never ask the user anything. The runner already checked the contract lock. Read $SKILL, then follow its Phase 6 and Hard rules for exactly one feature: the first feature in $GOAL_DIR/features.json with passes false and blocked false. Spawn goal-to-done:builder, then goal-to-done:reviewer, update features.json, append the iteration heading to progress.md, commit $GOAL_DIR, and stop. Do not start a second feature."

refresh
if [ "$TOTAL" -eq 0 ]; then
  echo "== Planning features"
  run_claude "You are running the goal-to-done planning phase headlessly. Never ask the user anything. The contract is locked and the working branch is ready. Read $SKILL and follow Phase 5 only: spawn goal-to-done:planner, validate $GOAL_DIR/features.json, commit $GOAL_DIR, and stop."
  check_lock
  refresh
  if [ "$TOTAL" -eq 0 ]; then
    echo "Stopped: planning did not produce a valid $GOAL_DIR/features.json. See $PROGRESS."
    exit 1
  fi
fi
status

# Capture baseline (once, before the first builder call).
# Runs the evaluator on the untouched code and saves the result to BASELINE.md.
if [ ! -f "$GOAL_DIR/BASELINE.md" ]; then
  echo "== Capturing baseline (evaluating untouched code before first build)"
  run_claude "You are running the goal-to-done baseline phase headlessly. Never ask the user anything. The runner already checked the contract lock. Read $SKILL and follow Phase 7 steps 1 and 2 only (run the evaluator once on the current code, do not build anything, do not change features.json). Write the evaluator output to $GOAL_DIR/BASELINE.md instead of EVIDENCE.md. Log it in progress.md as '### Baseline', never as '### Evaluation', so it does not use up a final evaluation round. Then commit $GOAL_DIR and stop."
  check_lock
  # If the model did not write BASELINE.md, say so and keep building. Never
  # claim a baseline that was not taken.
  if [ ! -f "$GOAL_DIR/BASELINE.md" ]; then
    printf '# Baseline\n\nResult: not captured. The evaluator did not run on the untouched code.\n' > "$GOAL_DIR/BASELINE.md"
  fi
fi

STALLS=0
while true; do
  check_lock
  refresh

  if [ "$TOTAL" -eq 0 ]; then
    finish 1 "$GOAL_DIR/features.json is missing or not valid JSON"
  fi
  if [ $((BLOCKED * 2)) -gt "$TOTAL" ]; then
    finish 3 "over half the features are blocked ($BLOCKED of $TOTAL)"
  fi

  before="$(sha256 "$GOAL_DIR/features.json")|$ITER|$EVALS"
  if [ "$OPEN" -eq 0 ]; then
    if [ "$EVALS" -ge 3 ]; then
      finish 0 "3 evaluation rounds used"
    fi
    echo "== No open features. Final evaluation round $((EVALS + 1)) of 3."
    run_claude "You are running the goal-to-done final phases headlessly. Never ask the user anything. The runner already checked the contract lock. Read $SKILL, then follow Phase 7 for exactly one evaluator round; this is round $((EVALS + 1)) of 3. If it added new features, commit and stop. Otherwise follow Phase 8, commit, and stop."
    check_lock
    refresh
    if [ "$OPEN" -eq 0 ] && evidence_fresh; then
      finish 0 "all features done and evaluated"
    fi
  else
    if [ "$ITER" -ge "$CAP" ]; then
      finish 5 "iteration cap reached ($ITER of $CAP logged in $PROGRESS; run again with a higher cap to continue)"
    fi
    echo "== Iteration $((ITER + 1)) of $CAP ($OPEN open)"
    run_claude "$ITERATION_PROMPT"
    refresh
  fi

  after="$(sha256 "$GOAL_DIR/features.json")|$ITER|$EVALS"
  if [ "$before" = "$after" ]; then
    STALLS=$((STALLS + 1))
    echo "No progress: features.json and progress.md headings unchanged ($STALLS in a row)."
    if [ "$STALLS" -ge 3 ]; then
      finish 4 "stalled, 3 runs in a row made no progress"
    fi
  else
    STALLS=0
  fi
done
