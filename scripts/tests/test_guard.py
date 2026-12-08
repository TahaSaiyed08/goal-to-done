#!/usr/bin/env python3
"""
test_guard.py -- Tests for scripts/guard.py (the safety hook)

Checks:
  Allow cases:
    1. GTD_GUARD=off bypasses all checks
    2. Normal bash command (git status) is allowed
    3. git commit is allowed
    4. Reading a .goal file with a read-only command (cat / python) is allowed
    5. Write to a non-protected path is allowed
    6. Unknown tool name is allowed
    7. Missing goal dir (no contract.lock) allows all commands

  Block cases:
    8. git push is blocked (exit 2)
    9. vercel deploy is blocked
    10. npm publish is blocked
    11. Writing to .goal/CONTRACT.md via redirect is blocked
    12. Using a write tool on .goal/CONTRACT.md when contract.lock exists is blocked
    13. eval with git push inside is blocked
    14. bash -c with git push inside is blocked

Run: python scripts/tests/test_guard.py
"""

import io
import json
import os
import sys
import tempfile
import textwrap

# Resolve repo root so we can import guard.py from anywhere
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_HERE))
sys.path.insert(0, os.path.join(_REPO_ROOT, "scripts"))

import guard  # noqa: E402

PASS = 0
FAIL = 0


def _pass(name):
    global PASS
    print(f"[PASS] {name}")
    PASS += 1


def _fail(name, detail=""):
    global FAIL
    msg = f"[FAIL] {name}"
    if detail:
        msg += f"\n       {detail}"
    print(msg, file=sys.stderr)
    FAIL += 1


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_goal_dir():
    """Create a temp directory with a minimal .goal/contract.lock and return (tmpdir, goal_dir)."""
    tmpdir = tempfile.mkdtemp()
    goal_dir = os.path.join(tmpdir, ".goal")
    os.makedirs(goal_dir)
    contract_path = os.path.join(goal_dir, "CONTRACT.md")
    lock_path = os.path.join(goal_dir, "contract.lock")
    with open(contract_path, "w") as f:
        f.write("# Test Contract\n")
    with open(lock_path, "w") as f:
        f.write("abc123\n")
    return tmpdir, goal_dir


def _run_guard(tool_name, tool_input, goal_dir=None, cwd=None, gtd_guard=None,
               clear_project_dir=False):
    """
    Run guard.main() with the given parameters and return the exit code.

    Returns 0 if allowed, 2 if blocked, or other non-zero on unexpected exit.
    Uses subprocess to avoid modifying our own process environment/stdin.

    clear_project_dir: if True, unset CLAUDE_PROJECT_DIR and run the subprocess
    from a temp dir so the fallback lookup in guard.py (which uses os.getcwd()
    when CLAUDE_PROJECT_DIR is unset) does not find the real project's
    contract.lock.
    """
    import subprocess

    effective_cwd = cwd or (os.path.dirname(goal_dir) if goal_dir else os.getcwd())

    payload = {
        "tool_name": tool_name,
        "tool_input": tool_input,
        "cwd": effective_cwd,
    }

    env = os.environ.copy()
    if gtd_guard is not None:
        env["GTD_GUARD"] = gtd_guard
    elif "GTD_GUARD" in env:
        del env["GTD_GUARD"]

    if clear_project_dir:
        env.pop("CLAUDE_PROJECT_DIR", None)

    # subprocess_cwd: the working directory of the guard.py process itself.
    # When clear_project_dir is True we run guard.py from effective_cwd so
    # that os.getcwd() inside guard.py (used as the CLAUDE_PROJECT_DIR fallback)
    # also points to the isolated temp dir with no .goal/contract.lock.
    subprocess_cwd = effective_cwd if clear_project_dir else None

    result = subprocess.run(
        [sys.executable, os.path.join(_REPO_ROOT, "scripts", "guard.py")],
        input=json.dumps(payload).encode(),
        capture_output=True,
        env=env,
        cwd=subprocess_cwd,
    )
    return result.returncode


# ---------------------------------------------------------------------------
# Allow cases
# ---------------------------------------------------------------------------

def test_guard_off_bypasses():
    """GTD_GUARD=off makes the guard exit 0 for any command including git push."""
    code = _run_guard(
        "Bash",
        {"command": "git push origin main"},
        gtd_guard="off",
    )
    if code == 0:
        _pass("guard_off_bypasses: GTD_GUARD=off allows git push (exit 0)")
    else:
        _fail("guard_off_bypasses: expected exit 0 with GTD_GUARD=off", f"got exit {code}")


def test_allow_git_status():
    """A plain git status command is allowed (exit 0)."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "Bash",
        {"command": "git status"},
        goal_dir=goal_dir,
    )
    if code == 0:
        _pass("allow_git_status: git status exits 0")
    else:
        _fail("allow_git_status: expected exit 0", f"got exit {code}")


def test_allow_git_commit():
    """git commit is allowed (exit 0)."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "Bash",
        {"command": 'git commit -m "feat: add thing"'},
        goal_dir=goal_dir,
    )
    if code == 0:
        _pass("allow_git_commit: git commit exits 0")
    else:
        _fail("allow_git_commit: expected exit 0", f"got exit {code}")


def test_allow_read_only_on_goal_file():
    """cat may read the contract; python may not, because it can also write it."""
    _tmpdir, goal_dir = _make_goal_dir()
    for command, want in (("cat .goal/CONTRACT.md", 0), ("python edit.py .goal/CONTRACT.md", 2)):
        code = _run_guard(
            "Bash",
            {"command": command},
            goal_dir=goal_dir,
            cwd=os.path.dirname(goal_dir),
        )
        if code == want:
            _pass(f"read_only_on_goal_file: `{command}` exits {want}")
        else:
            _fail(f"read_only_on_goal_file: `{command}` expected exit {want}", f"got exit {code}")


def test_allow_write_to_non_protected():
    """Writing to a non-protected path using the Write tool is allowed."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "Write",
        {"file_path": os.path.join(_tmpdir, "output.txt")},
        goal_dir=goal_dir,
    )
    if code == 0:
        _pass("allow_write_to_non_protected: Write to non-protected path exits 0")
    else:
        _fail("allow_write_to_non_protected: expected exit 0", f"got exit {code}")


def test_allow_unknown_tool():
    """An unknown tool name is allowed (guard only acts on known tools)."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "UnknownTool",
        {"command": "git push"},
        goal_dir=goal_dir,
    )
    if code == 0:
        _pass("allow_unknown_tool: unknown tool exits 0")
    else:
        _fail("allow_unknown_tool: expected exit 0", f"got exit {code}")


def test_allow_no_goal_dir():
    """When there is no .goal/contract.lock, the guard allows everything."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # No .goal dir at all; also clear CLAUDE_PROJECT_DIR so the fallback
        # lookup does not find the real project's contract.lock.
        code = _run_guard(
            "Bash",
            {"command": "git push origin main"},
            cwd=tmpdir,
            clear_project_dir=True,
        )
        if code == 0:
            _pass("allow_no_goal_dir: no contract.lock means guard exits 0 for git push")
        else:
            _fail("allow_no_goal_dir: expected exit 0 when no contract.lock", f"got exit {code}")


# ---------------------------------------------------------------------------
# Block cases
# ---------------------------------------------------------------------------

def test_block_git_push():
    """git push is blocked (exit 2)."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "Bash",
        {"command": "git push origin main"},
        goal_dir=goal_dir,
    )
    if code == 2:
        _pass("block_git_push: git push exits 2 (blocked)")
    else:
        _fail("block_git_push: expected exit 2", f"got exit {code}")


def test_block_vercel_deploy():
    """vercel deploy is blocked (exit 2)."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "Bash",
        {"command": "vercel deploy"},
        goal_dir=goal_dir,
    )
    if code == 2:
        _pass("block_vercel_deploy: vercel deploy exits 2 (blocked)")
    else:
        _fail("block_vercel_deploy: expected exit 2", f"got exit {code}")


def test_block_npm_publish():
    """npm publish is blocked (exit 2)."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "Bash",
        {"command": "npm publish"},
        goal_dir=goal_dir,
    )
    if code == 2:
        _pass("block_npm_publish: npm publish exits 2 (blocked)")
    else:
        _fail("block_npm_publish: expected exit 2", f"got exit {code}")


def test_block_redirect_to_contract():
    """Redirecting to .goal/CONTRACT.md is blocked (exit 2)."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "Bash",
        {"command": "echo hello > .goal/CONTRACT.md"},
        goal_dir=goal_dir,
        cwd=os.path.dirname(goal_dir),
    )
    if code == 2:
        _pass("block_redirect_to_contract: redirect to .goal/CONTRACT.md exits 2 (blocked)")
    else:
        _fail("block_redirect_to_contract: expected exit 2", f"got exit {code}")


def test_block_write_tool_on_contract():
    """Write tool targeting .goal/CONTRACT.md (with contract.lock present) is blocked."""
    _tmpdir, goal_dir = _make_goal_dir()
    contract_path = os.path.join(goal_dir, "CONTRACT.md")
    code = _run_guard(
        "Write",
        {"file_path": contract_path},
        goal_dir=goal_dir,
    )
    if code == 2:
        _pass("block_write_tool_on_contract: Write to CONTRACT.md exits 2 (blocked)")
    else:
        _fail("block_write_tool_on_contract: expected exit 2", f"got exit {code}")


def test_block_edit_tool_on_contract():
    """Edit tool targeting .goal/CONTRACT.md is blocked."""
    _tmpdir, goal_dir = _make_goal_dir()
    contract_path = os.path.join(goal_dir, "CONTRACT.md")
    code = _run_guard(
        "Edit",
        {"file_path": contract_path},
        goal_dir=goal_dir,
    )
    if code == 2:
        _pass("block_edit_tool_on_contract: Edit on CONTRACT.md exits 2 (blocked)")
    else:
        _fail("block_edit_tool_on_contract: expected exit 2", f"got exit {code}")


def test_block_eval_with_git_push():
    """eval wrapping git push is blocked (exit 2)."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "Bash",
        {"command": "eval 'git push origin main'"},
        goal_dir=goal_dir,
    )
    if code == 2:
        _pass("block_eval_with_git_push: eval 'git push' exits 2 (blocked)")
    else:
        _fail("block_eval_with_git_push: expected exit 2", f"got exit {code}")


def test_block_bash_c_with_git_push():
    """bash -c 'git push ...' is blocked (exit 2)."""
    _tmpdir, goal_dir = _make_goal_dir()
    code = _run_guard(
        "Bash",
        {"command": "bash -c 'git push origin main'"},
        goal_dir=goal_dir,
    )
    if code == 2:
        _pass("block_bash_c_with_git_push: bash -c 'git push' exits 2 (blocked)")
    else:
        _fail("block_bash_c_with_git_push: expected exit 2", f"got exit {code}")


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=== test_guard.py ===\n")

    # Allow cases
    test_guard_off_bypasses()
    test_allow_git_status()
    test_allow_git_commit()
    test_allow_read_only_on_goal_file()
    test_allow_write_to_non_protected()
    test_allow_unknown_tool()
    test_allow_no_goal_dir()

    # Block cases
    test_block_git_push()
    test_block_vercel_deploy()
    test_block_npm_publish()
    test_block_redirect_to_contract()
    test_block_write_tool_on_contract()
    test_block_edit_tool_on_contract()
    test_block_eval_with_git_push()
    test_block_bash_c_with_git_push()

    print(f"\n{PASS} passed, {FAIL} failed")
    sys.exit(0 if FAIL == 0 else 1)
