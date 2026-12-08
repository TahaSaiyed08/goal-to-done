#!/usr/bin/env bash
dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for c in python3 python; do
  # Run it, don't just look it up: the Windows Store stub exists but cannot run.
  if "$c" -c 'import sys; sys.exit(sys.version_info[0] != 3)' >/dev/null 2>&1; then
    PYTHONUTF8=1 exec "$c" "$dir/guard.py"
  fi
done
input="$(cat)"
[ "${GTD_GUARD:-}" = "off" ] && exit 0
d="$PWD"
while [ "$d" != "/" ] && [ ! -f "$d/.goal/contract.lock" ]; do d="$(dirname "$d")"; done
[ -f "$d/.goal/contract.lock" ] || exit 0
if printf '%s' "$input" | grep -Eq 'git[^"]*[[:space:]]push|(npm|pnpm|yarn|cargo) publish|(netlify|fly|flyctl|firebase|wrangler) deploy|"vercel'; then
  echo "goal-to-done guard: blocked a push, deploy, or publish command (python3 not found, so matching is coarse)." >&2
  exit 2
fi
if printf '%s' "$input" | grep -Eq '"tool_name"[[:space:]]*:[[:space:]]*"(Write|Edit|MultiEdit|NotebookEdit)"' && printf '%s' "$input" | grep -Eq '\.goal(/|\\\\)(CONTRACT\.md|contract\.lock|allow)"'; then
  echo "goal-to-done guard: blocked an edit to the locked contract files." >&2
  exit 2
fi
exit 0
