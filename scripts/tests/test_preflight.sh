#!/usr/bin/env bash
# test_preflight.sh -- tests for scripts/preflight.sh
#
# Uses GTD_GIT_CMD / GTD_PYTHON_CMD / GTD_CLAUDE_CMD env vars to stub out the
# real tool checks so the suite passes regardless of what is installed.
#
# Run: bash scripts/tests/test_preflight.sh

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PREFLIGHT="$REPO_ROOT/scripts/preflight.sh"
PASS=0
FAIL=0

# ── stub helpers ─────────────────────────────────────────────────────────────

# A tiny stub that exits 0 for any invocation (simulates a present tool).
_good_stub() {
  local t
  t="$(mktemp /tmp/stub_good_XXXXXX.sh)"
  printf '#!/usr/bin/env bash\nexit 0\n' > "$t"
  chmod +x "$t"
  printf '%s' "$t"
}

# A stub that always exits 1 (simulates a missing / broken tool).
_bad_stub() {
  local t
  t="$(mktemp /tmp/stub_bad_XXXXXX.sh)"
  printf '#!/usr/bin/env bash\nexit 1\n' > "$t"
  chmod +x "$t"
  printf '%s' "$t"
}

cleanup() { rm -f /tmp/stub_good_*.sh /tmp/stub_bad_*.sh 2>/dev/null || true; }
trap cleanup EXIT

# ── test runner ──────────────────────────────────────────────────────────────

_run() {
  local desc="$1"; shift
  local expected_exit="$1"; shift
  # remaining args: env assignments  key=value ...
  local env_args=()
  while [ $# -gt 0 ]; do env_args+=("$1"); shift; done

  local actual_exit=0
  local output
  output="$(env "${env_args[@]}" bash "$PREFLIGHT" 2>&1)" || actual_exit=$?

  if [ "$actual_exit" -eq "$expected_exit" ]; then
    printf '[PASS] %s\n' "$desc"
    PASS=$((PASS + 1))
  else
    printf '[FAIL] %s  (expected exit %d, got %d)\n' "$desc" "$expected_exit" "$actual_exit" >&2
    printf '       output: %s\n' "$output" >&2
    FAIL=$((FAIL + 1))
  fi
  printf '%s' "$output"   # return for content checks
}

_assert_contains() {
  local desc="$1" needle="$2" haystack="$3"
  if printf '%s' "$haystack" | grep -qF "$needle"; then
    printf '[PASS] %s\n' "$desc"
    PASS=$((PASS + 1))
  else
    printf '[FAIL] %s  (expected to find: %s)\n' "$desc" "$needle" >&2
    printf '       in: %s\n' "$haystack" >&2
    FAIL=$((FAIL + 1))
  fi
}

# ── tests ────────────────────────────────────────────────────────────────────

GOOD=$(  _good_stub)
BAD=$(   _bad_stub)

# 1. All tools present -> exit 0
out1=$( GTD_GIT_CMD="$GOOD" GTD_PYTHON_CMD="$GOOD" GTD_CLAUDE_CMD="$GOOD" \
        bash "$PREFLIGHT" 2>&1 ) && exit1=0 || exit1=$?
if [ "$exit1" -eq 0 ]; then
  printf '[PASS] all present -> exit 0\n'; PASS=$((PASS+1))
else
  printf '[FAIL] all present -> expected exit 0, got %d\n' "$exit1" >&2; FAIL=$((FAIL+1))
fi
_assert_contains "all-present output says passed" "All preflight checks passed" "$out1"

# 2. git missing -> exit non-zero
out2=$( GTD_GIT_CMD="$BAD" GTD_PYTHON_CMD="$GOOD" GTD_CLAUDE_CMD="$GOOD" \
        bash "$PREFLIGHT" 2>&1 ) && exit2=0 || exit2=$?
if [ "$exit2" -ne 0 ]; then
  printf '[PASS] git missing -> exit non-zero\n'; PASS=$((PASS+1))
else
  printf '[FAIL] git missing -> expected non-zero exit, got 0\n' >&2; FAIL=$((FAIL+1))
fi
_assert_contains "git-missing output says MISSING" "[MISSING]" "$out2"
_assert_contains "git-missing output has fix hint" "git-scm.com" "$out2"

# 3. python missing -> exit non-zero
out3=$( GTD_GIT_CMD="$GOOD" GTD_PYTHON_CMD="$BAD" GTD_CLAUDE_CMD="$GOOD" \
        bash "$PREFLIGHT" 2>&1 ) && exit3=0 || exit3=$?
if [ "$exit3" -ne 0 ]; then
  printf '[PASS] python missing -> exit non-zero\n'; PASS=$((PASS+1))
else
  printf '[FAIL] python missing -> expected non-zero exit, got 0\n' >&2; FAIL=$((FAIL+1))
fi
_assert_contains "python-missing output says MISSING" "[MISSING]" "$out3"
_assert_contains "python-missing output has fix hint" "python.org" "$out3"

# 4. claude missing -> exit non-zero
out4=$( GTD_GIT_CMD="$GOOD" GTD_PYTHON_CMD="$GOOD" GTD_CLAUDE_CMD="$BAD" \
        bash "$PREFLIGHT" 2>&1 ) && exit4=0 || exit4=$?
if [ "$exit4" -ne 0 ]; then
  printf '[PASS] claude missing -> exit non-zero\n'; PASS=$((PASS+1))
else
  printf '[FAIL] claude missing -> expected non-zero exit, got 0\n' >&2; FAIL=$((FAIL+1))
fi
_assert_contains "claude-missing output says MISSING" "[MISSING]" "$out4"
_assert_contains "claude-missing output has fix hint" "claude-code" "$out4"

# 5. multiple tools missing -> reports all, exits non-zero
out5=$( GTD_GIT_CMD="$BAD" GTD_PYTHON_CMD="$BAD" GTD_CLAUDE_CMD="$GOOD" \
        bash "$PREFLIGHT" 2>&1 ) && exit5=0 || exit5=$?
if [ "$exit5" -ne 0 ]; then
  printf '[PASS] two tools missing -> exit non-zero\n'; PASS=$((PASS+1))
else
  printf '[FAIL] two tools missing -> expected non-zero exit, got 0\n' >&2; FAIL=$((FAIL+1))
fi
# Both fix messages must appear
_assert_contains "multi-miss output mentions git fix" "git-scm.com" "$out5"
_assert_contains "multi-miss output mentions python fix" "python.org" "$out5"

# ── summary ──────────────────────────────────────────────────────────────────

printf '\n%d passed, %d failed\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
