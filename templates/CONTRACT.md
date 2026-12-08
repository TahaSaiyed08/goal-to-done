# Acceptance Contract

Goal: <one-sentence goal>

## Done when

Each item names the check that proves it. The evaluator runs these checks itself.

1. <outcome>. Check: `<command>` -> <expected result>
2. <outcome>. Check: `<command>` -> <expected result>

## Never touch

- `main` / `master` branch on any remote (no push, no merge, no force)
- Production systems, deploys, and package publishing
- Real secrets, `.env` files, and production credentials
- Billing, payments, and paid APIs
- <project-specific file, folder, or system>

## Commands the run may use

Approving this contract also approves these commands for the build, without more prompts. Copied to `.goal/allow`. Push, deploy, and publish commands are never allowed.

```
Bash(git add *)
Bash(git commit *)
Bash(git status *)
Bash(git diff *)
Bash(git log *)
Bash(git show *)
Bash(git stash *)
Bash(git checkout -- *)
Bash(git archive *)
Bash(tar -x *)
Bash(mkdir *)
Bash(rm -rf .goal/.eval)
Bash(sha256sum *)
Bash(shasum *)
Bash(python3 -m json.tool *)
Bash(python -m json.tool *)
<one line per stack command, for example Bash(npm test *)>
```

## Human steps

These are done by a person after the run. They are listed in the evidence report, never attempted by agents.

- <merge, deploy, keys, payments, or "none">

## Assumptions

- <assumption made during validation>

## Approval

Approved by: <name>
Date: <YYYY-MM-DD>

After approval this file is locked. Its sha256 lives in `.goal/contract.lock`. Any edit invalidates verification.
