#!/usr/bin/env bash
# test_runner.sh -- integration tests for scripts/run-loop.sh
#
# Tests:
#   1. preflight-fail scenario: when a required tool (claude) is missing,
#      the runner exits non-zero before making any model call.
#   2. happy-path scenario: when all tools are present (stubbed) and all
#      features already pass, the runner exits 0 after one eval round.
#
# Neither test calls a real model. Both use stub scripts on PATH.
#
# Run: bash scripts/tests/test_runner.sh

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
RUNNER="$REPO_ROOT/scripts/run-loop.sh"

PASS=0
FAIL=0

# ── cleanup registry ─────────────────────────────────────────────────────────

_TMPDIRS=()
_cleanup() {
  for d in "${_TMPDIRS[@]+"${_TMPDIRS[@]}"}"; do
    rm -rf "$d"
  done
}
trap _cleanup EXIT

# ── helpers ───────────────────────────────────────────────────────────────────

_pass() { printf '[PASS] %s\n' "$1"; PASS=$((PASS + 1)); }
_fail() { printf '[FAIL] %s\n' "$1" >&2; FAIL=$((FAIL + 1)); }

# Create a minimal .goal/ directory in a temp project dir.
# Writes CONTRACT.md, contract.lock, features.json, progress.md, allow.
# All given features are already marked as passing.
_make_project() {
  local dir
  dir="$(mktemp -d /tmp/gtd_test_XXXXXX)"
  _TMPDIRS+=("$dir")

  mkdir -p "$dir/.goal"

  # Minimal contract (content doesn't need to be a real contract, just locked)
  cat > "$dir/.goal/CONTRACT.md" <<'CONTRACT'
# Acceptance Contract

Goal: test run

## Done when

1. Everything works. Check: true -> exit 0.

## Commands the run may use

Bash(git add *)
Bash(git commit *)
Bash(git status *)
Bash(git diff *)
Bash(git log *)
Bash(bash scripts/tests/*)
Bash(bash scripts/preflight.sh)

## Assumptions

- Tests must pass on a clean copy of the committed code and must not call a real model.

## Approval

Approved by: user
Date: 2026-12-08
CONTRACT

  # Lock it
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$dir/.goal/CONTRACT.md" | cut -d' ' -f1 > "$dir/.goal/contract.lock"
  else
    shasum -a 256 "$dir/.goal/CONTRACT.md" | cut -d' ' -f1 > "$dir/.goal/contract.lock"
  fi

  # features.json — one feature, already passing (OPEN=0)
  cat > "$dir/.goal/features.json" <<'FEATURES'
{
  "features": [
    {
      "id": "F001",
      "title": "stub feature",
      "contract_items": [1],
      "verify": ["true"],
      "passes": true,
      "attempts": 1,
      "blocked": false
    }
  ]
}
FEATURES

  # progress.md
  cat > "$dir/.goal/progress.md" <<'PROGRESS'
# Progress

## Waiting for human

- none

## Log

### Setup
- Branch: goal/test-run
- Base: abc1234
PROGRESS

  # allow file (mirrors the contracts allowed commands)
  cat > "$dir/.goal/allow" <<'ALLOW'
Bash(git add *)
Bash(git commit *)
Bash(git status *)
Bash(git diff *)
Bash(git log *)
Bash(bash scripts/tests/*)
Bash(bash scripts/preflight.sh)
ALLOW

  printf '%s' "$dir"
}

# Create a stub claude script in a temp bin dir and return its path.
# $1 = "good" | "bad" | "eval"
# good: exits 0 immediately (no output changes)
# bad:  exits 1 (simulates missing tool -- used via GTD_CLAUDE_CMD in preflight)
# eval: writes the evidence file and progress heading to simulate an eval round
_make_stub_bin() {
  local mode="$1"
  local bindir
  bindir="$(mktemp -d /tmp/gtd_bin_XXXXXX)"
  _TMPDIRS+=("$bindir")

  case "$mode" in
    good)
      cat > "$bindir/claude" <<'STUB'
#!/usr/bin/env bash
# stub claude: exits 0 without doing anything
exit 0
STUB
      ;;
    bad)
      cat > "$bindir/claude" <<'STUB'
#!/usr/bin/env bash
# stub claude: always fails (simulates missing tool)
exit 1
STUB
      ;;
    eval)
      # This stub simulates an eval round:
      # - appends "### Evaluation 1" heading to progress.md
      # - writes EVIDENCE.md so evidence_fresh becomes true
      cat > "$bindir/claude" <<'STUB'
#!/usr/bin/env bash
# stub claude: simulates one successful evaluation round
# The runner calls us from the project dir, so .goal/ is relative to CWD.
printf '\n### Evaluation 1 · all features pass\n' >> .goal/progress.md
cat > .goal/EVIDENCE.md <<'EOF'
# Evidence Report

Result: DONE. All contract items verified.
EOF
exit 0
STUB
      ;;
    *)
      printf 'Unknown mode: %s\n' "$mode" >&2
      return 1
      ;;
  esac

  chmod +x "$bindir/claude"
  printf '%s' "$bindir"
}

# Initialise a git repo in $dir so run-loop.sh's setup_git is happy.
_init_git() {
  local dir="$1"
  (
    cd "$dir"
    git init -q
    git config user.email "test@test.local"
    git config user.name "Test"
    git checkout -q -b "goal/test-run" 2>/dev/null || true
    git add -A
    git commit -q -m "init" || true
  )
}

# ── Scenario 1: missing-tool (preflight fails) ────────────────────────────────
#
# When GTD_CLAUDE_CMD points to a bad stub (exit 1), preflight.sh reports claude
# as missing and exits 1. The runner must stop immediately — the main claude stub
# must NOT be called.

scenario_missing_tool() {
  local proj
  proj="$(_make_project)"
  _init_git "$proj"

  # A counter file: the eval stub writes here each time it is invoked.
  local call_log="$proj/.claude_calls"

  # Main stub records every call but should never be reached.
  local main_bindir
  main_bindir="$(mktemp -d /tmp/gtd_bin_XXXXXX)"
  _TMPDIRS+=("$main_bindir")
  cat > "$main_bindir/claude" <<STUB
#!/usr/bin/env bash
printf 'claude called\n' >> "$call_log"
exit 0
STUB
  chmod +x "$main_bindir/claude"

  # Bad preflight stub (makes preflight think claude is absent)
  local bad_bindir
  bad_bindir="$(mktemp -d /tmp/gtd_bin_XXXXXX)"
  _TMPDIRS+=("$bad_bindir")
  cat > "$bad_bindir/claude" <<'STUB'
#!/usr/bin/env bash
exit 1
STUB
  chmod +x "$bad_bindir/claude"

  # Run the runner with:
  # - main claude stub on PATH (should NOT be called)
  # - preflight forced to see a bad claude via GTD_CLAUDE_CMD
  local output exit_code=0
  output="$(
    cd "$proj"
    PATH="$main_bindir:$PATH" \
    GTD_CLAUDE_CMD="$bad_bindir/claude" \
    bash "$RUNNER" 2>&1
  )" || exit_code=$?

  # Runner must exit non-zero
  if [ "$exit_code" -ne 0 ]; then
    _pass "missing-tool: runner exits non-zero when preflight fails"
  else
    _fail "missing-tool: runner should exit non-zero but exited 0"
  fi

  # Output must mention preflight
  if printf '%s' "$output" | grep -qi 'preflight'; then
    _pass "missing-tool: output mentions preflight"
  else
    _fail "missing-tool: output does not mention preflight"
    printf '       output was: %s\n' "$output" >&2
  fi

  # Main claude stub must NOT have been called
  if [ ! -f "$call_log" ]; then
    _pass "missing-tool: zero model calls made (claude stub never invoked)"
  else
    _fail "missing-tool: model was called even though preflight failed"
    printf '       call log: %s\n' "$(cat "$call_log")" >&2
  fi
}

# ── Scenario 2: happy-path (all tools present, all features done) ─────────────
#
# When preflight passes, all features already pass (OPEN=0), and the eval stub
# writes EVIDENCE.md, the runner should exit 0.

scenario_happy_path() {
  local proj
  proj="$(_make_project)"
  _init_git "$proj"

  # eval stub: simulates a successful evaluation round
  local bindir
  bindir="$(_make_stub_bin eval)"

  local output exit_code=0
  output="$(
    cd "$proj"
    PATH="$bindir:$PATH" \
    bash "$RUNNER" 2>&1
  )" || exit_code=$?

  # Runner must exit 0
  if [ "$exit_code" -eq 0 ]; then
    _pass "happy-path: runner exits 0"
  else
    _fail "happy-path: runner should exit 0 but exited $exit_code"
    printf '       output: %s\n' "$output" >&2
  fi

  # Output must mention preflight
  if printf '%s' "$output" | grep -qi 'preflight'; then
    _pass "happy-path: output mentions preflight"
  else
    _fail "happy-path: output does not mention preflight"
    printf '       output was: %s\n' "$output" >&2
  fi

  # EVIDENCE.md must exist after the run
  if [ -f "$proj/.goal/EVIDENCE.md" ]; then
    _pass "happy-path: EVIDENCE.md written after run"
  else
    _fail "happy-path: EVIDENCE.md not found after run"
  fi

  # REPORT.html must exist after the run
  if [ -f "$proj/.goal/REPORT.html" ]; then
    _pass "happy-path: REPORT.html written after run"
  else
    _fail "happy-path: REPORT.html not found after run"
  fi
}

# ── Scenario 3: baseline captured before first builder call ───────────────────
#
# The runner must write .goal/BASELINE.md after planning and before the first
# call to the builder (iteration) phase.  We use a stub claude that:
#   - detects which phase it is being called for by scanning its prompt argument
#   - for the baseline phase: writes BASELINE.md and appends "baseline" to call_log
#   - for the builder/iteration phase: appends "builder" to call_log and marks
#     the feature as done (so the loop can proceed to the final eval)
#   - for the eval/finish phase: writes EVIDENCE.md and appends "eval" to call_log
#
# After the run we verify:
#   1. BASELINE.md exists
#   2. The first entry in call_log is "baseline" (baseline captured first)
#   3. No "builder" entry appears before the "baseline" entry

scenario_baseline_before_builder() {
  local proj
  proj="$(_make_project)"
  _init_git "$proj"

  # Override features.json so there is one OPEN feature (passes: false)
  cat > "$proj/.goal/features.json" <<'FEATURES'
{
  "features": [
    {
      "id": "F001",
      "title": "stub feature",
      "contract_items": [1],
      "verify": ["true"],
      "passes": false,
      "attempts": 0,
      "blocked": false
    }
  ]
}
FEATURES

  local call_log="$proj/.goal/call_log"

  local bindir
  bindir="$(mktemp -d /tmp/gtd_bin_XXXXXX)"
  _TMPDIRS+=("$bindir")

  # Stub detects phase via prompt text passed as the first positional arg to claude.
  # run_claude calls: claude -p "<prompt>" --permission-mode ...
  # The prompt is $2 (after -p flag).
  cat > "$bindir/claude" <<STUB
#!/usr/bin/env bash
# stub claude: detects phase and simulates it
# run_claude calls: claude -p "<prompt>" --permission-mode ...
# plugin_flags calls: claude plugin list --json  (not a prompt call; ignore it)
if [ "\$1" != "-p" ]; then
  exit 0
fi
prompt="\$2"

if printf '%s' "\$prompt" | grep -q 'BASELINE.md'; then
  # Baseline phase: write BASELINE.md and record call
  printf '# Baseline\n\nBaseline captured before first build.\n' > .goal/BASELINE.md
  printf 'baseline\n' >> "$call_log"
  exit 0
fi

if printf '%s' "\$prompt" | grep -q 'Phase 6'; then
  # Builder/iteration phase: record call, mark feature done
  printf 'builder\n' >> "$call_log"
  python3 -c "
import json
path = '.goal/features.json'
d = json.load(open(path))
for f in d['features']:
    f['passes'] = True
    f['attempts'] = 1
open(path, 'w').write(json.dumps(d, indent=2))
" 2>/dev/null || python -c "
import json
path = '.goal/features.json'
d = json.load(open(path))
for f in d['features']:
    f['passes'] = True
    f['attempts'] = 1
open(path, 'w').write(json.dumps(d, indent=2))
"
  printf '\n### Iteration 1 · F001 · PASS\n' >> .goal/progress.md
  exit 0
fi

# Eval / finish phase: write EVIDENCE.md and record call
printf 'eval\n' >> "$call_log"
printf '\n### Evaluation 1 · all features pass\n' >> .goal/progress.md
cat > .goal/EVIDENCE.md <<'EOF'
# Evidence Report

Result: DONE. All contract items verified.
EOF
exit 0
STUB
  chmod +x "$bindir/claude"

  local output exit_code=0
  output="$(
    cd "$proj"
    PATH="$bindir:$PATH" \
    bash "$RUNNER" 2>&1
  )" || exit_code=$?

  # Runner must exit 0
  if [ "$exit_code" -eq 0 ]; then
    _pass "baseline: runner exits 0"
  else
    _fail "baseline: runner should exit 0 but exited $exit_code"
    printf '       output: %s\n' "$output" >&2
  fi

  # BASELINE.md must exist
  if [ -f "$proj/.goal/BASELINE.md" ]; then
    _pass "baseline: BASELINE.md written"
  else
    _fail "baseline: BASELINE.md not found after run"
    printf '       output: %s\n' "$output" >&2
  fi

  # call_log must exist and start with "baseline"
  if [ -f "$call_log" ]; then
    local first_call
    first_call="$(head -1 "$call_log")"
    if [ "$first_call" = "baseline" ]; then
      _pass "baseline: first claude call was for baseline (not builder)"
    else
      _fail "baseline: first claude call was '$first_call', expected 'baseline'"
      printf '       call_log: %s\n' "$(cat "$call_log")" >&2
    fi

    # Verify no builder call precedes the baseline call
    local baseline_line builder_line
    baseline_line="$(grep -n '^baseline$' "$call_log" | head -1 | cut -d: -f1)"
    builder_line="$(grep -n '^builder$' "$call_log" | head -1 | cut -d: -f1 || echo '')"
    if [ -z "$builder_line" ] || [ "${baseline_line:-0}" -lt "${builder_line:-9999}" ]; then
      _pass "baseline: no builder call happened before the baseline was captured"
    else
      _fail "baseline: builder (line $builder_line) called before baseline (line $baseline_line)"
      printf '       call_log:\n'; cat "$call_log" >&2
    fi
  else
    _fail "baseline: call_log not found (stub was not invoked at all)"
    printf '       output: %s\n' "$output" >&2
  fi

  # REPORT.html must exist after the run
  if [ -f "$proj/.goal/REPORT.html" ]; then
    _pass "baseline: REPORT.html written after run"
  else
    _fail "baseline: REPORT.html not found after run"
    printf '       output: %s\n' "$output" >&2
  fi
}

# ── run scenarios ─────────────────────────────────────────────────────────────

printf '=== scenario: missing tool (preflight blocks runner) ===\n'
scenario_missing_tool

printf '\n=== scenario: happy path (preflight passes, eval stub runs) ===\n'
scenario_happy_path

printf '\n=== scenario: baseline captured before first builder call ===\n'
scenario_baseline_before_builder

# ── summary ───────────────────────────────────────────────────────────────────

printf '\n%d passed, %d failed\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
