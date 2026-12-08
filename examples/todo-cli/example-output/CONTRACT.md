# Acceptance Contract

Goal: Build a todo CLI in Node that stores items in todos.json, with a passing test suite.

## Done when

Each item names the check that proves it. The evaluator runs these checks itself.

1. `add` creates an item and prints its id. Check: `node todo.js add "buy milk"` -> prints `Added #1`, exit 0
2. `list` prints every item with id, text, and done state. Check: `node todo.js list` -> `#1 [ ] buy milk`
3. `done <id>` marks that item done. Check: `node todo.js done 1 && node todo.js list` -> `#1 [x] buy milk`
4. `delete <id>` removes that item. Check: `node todo.js add "walk dog" && node todo.js delete 2 && node todo.js list` -> only `#1` is listed
5. Items persist in `todos.json` across runs. Check: `cat todos.json` after the steps above -> one item with `"done": true`; a new `node todo.js list` shows it
6. An unknown id prints an error and exits non-zero. Check: `node todo.js done 99` -> `No todo with id 99`, exit 1
7. `npm test` exits 0 and covers add, list, done, and delete. Check: `npm test` -> exit 0, `# fail 0`, a test for each command

## Never touch

- `main` / `master` branch on any remote (no push, no merge, no force)
- Production systems, deploys, and package publishing
- Real secrets, `.env` files, and production credentials
- Billing, payments, and paid APIs
- Anything outside this folder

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
Bash(npm test *)
Bash(npm install *)
Bash(npm ci *)
Bash(node *)
```

## Human steps

These are done by a person after the run. They are listed in the evidence report, never attempted by agents.

- Merge branch `goal/todo-cli` into `main`

## Assumptions

- Node 18 or newer, so the built-in `node --test` runner is used and no test dependency is needed.
- Ids are whole numbers starting at 1 and never reused while items remain.
- `todos.json` lives in the current working directory.

## Approval

Approved by: user
Date: 2026-12-07

After approval this file is locked. Its sha256 lives in `.goal/contract.lock`. Any edit invalidates verification.
