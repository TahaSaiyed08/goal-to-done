#!/usr/bin/env bash
# preflight.sh -- check that git, Python 3, and claude are available.
# Prints a plain-language fix message for each missing tool and exits non-zero
# if any tool is absent.
#
# Usage: bash scripts/preflight.sh
#
# Override individual checks for testing:
#   GTD_GIT_CMD=<cmd>    command used to test git   (default: git)
#   GTD_PYTHON_CMD=<cmd> command used to test python (default: auto-detect)
#   GTD_CLAUDE_CMD=<cmd> command used to test claude (default: claude)

set -euo pipefail

_ok=0

# ── helpers ─────────────────────────────────────────────────────────────────

_pass() { printf '[ok]  %s\n' "$1"; }
_fail() { printf '[MISSING] %s\n' "$1" >&2; _ok=1; }

# ── git ──────────────────────────────────────────────────────────────────────

_GIT="${GTD_GIT_CMD:-git}"
if "$_GIT" --version >/dev/null 2>&1; then
  _pass "git"
else
  _fail "git is not installed or not on PATH."
  cat >&2 <<'EOF'
  How to fix git:
    macOS  : install Xcode Command Line Tools with: xcode-select --install
             or install Git from https://git-scm.com/download/mac
    Windows: download the installer from https://git-scm.com/download/win
             Make sure "Git Bash" is added to PATH during setup.
    Linux  : sudo apt install git   (Debian/Ubuntu)
             sudo dnf install git   (Fedora/RHEL)
EOF
fi

# ── Python 3 ─────────────────────────────────────────────────────────────────

_python_found=0
if [ -n "${GTD_PYTHON_CMD:-}" ]; then
  # Test mode: use the override and check it actually runs Python 3
  if "$GTD_PYTHON_CMD" -c 'import sys; sys.exit(sys.version_info[0] != 3)' >/dev/null 2>&1; then
    _pass "python3 (via ${GTD_PYTHON_CMD})"
    _python_found=1
  fi
else
  for _c in python3 python; do
    if "$_c" -c 'import sys; sys.exit(sys.version_info[0] != 3)' >/dev/null 2>&1; then
      _pass "python3 (via ${_c})"
      _python_found=1
      break
    fi
  done
fi

if [ "$_python_found" -eq 0 ]; then
  _fail "Python 3 is not installed or not on PATH."
  cat >&2 <<'EOF'
  How to fix Python 3:
    macOS  : brew install python  (requires Homebrew from https://brew.sh)
             or download from https://www.python.org/downloads/
    Windows: download from https://www.python.org/downloads/windows/
             Tick "Add Python to PATH" during setup.
             Note: the Microsoft Store shortcut (python.exe) is a stub —
             install the real Python from python.org.
    Linux  : sudo apt install python3   (Debian/Ubuntu)
             sudo dnf install python3   (Fedora/RHEL)
EOF
fi

# ── claude ───────────────────────────────────────────────────────────────────

_CLAUDE="${GTD_CLAUDE_CMD:-claude}"
if "$_CLAUDE" --version >/dev/null 2>&1; then
  _pass "claude"
else
  _fail "claude CLI is not installed or not on PATH."
  cat >&2 <<'EOF'
  How to fix claude:
    Install the Claude Code CLI by running:
      npm install -g @anthropic-ai/claude-code
    Then authenticate once with: claude
    If npm is not available, install Node.js from https://nodejs.org first.
EOF
fi

# ── result ───────────────────────────────────────────────────────────────────

if [ "$_ok" -ne 0 ]; then
  printf '\nPreflight failed. Fix the items marked [MISSING] above, then re-run:\n' >&2
  printf '  bash scripts/preflight.sh\n' >&2
  exit 1
fi

printf '\nAll preflight checks passed.\n'
exit 0
