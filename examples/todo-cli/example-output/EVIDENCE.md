# Evidence Report

Goal: Build a todo CLI in Node that stores items in todos.json, with a passing test suite.
Contract sha256: 0998c236b6c83cafb6533fb17b0b5ecc1f19600388a08a4372ee613a25b4d3ca (matches .goal/contract.lock: yes)
Result: 7 of 7 items DONE

## Scope

- Branch: `goal/todo-cli`
- Commits: `3a1f0c2..e84b9d7` (26 commits)
- Changed: 8 files changed, 331 insertions(+)
- Features: 10 passing, 0 blocked, 10 total
- Iterations used: 11 of 60

## Contract items

| # | Criterion | Status | Proof |
|---|-----------|--------|-------|
| 1 | `add` creates an item and prints its id | DONE | `node todo.js add "buy milk"` -> exit 0: `Added #1` |
| 2 | `list` prints id, text, and done state | DONE | `node todo.js list` -> exit 0: `#1 [ ] buy milk` |
| 3 | `done <id>` marks that item done | DONE | `node todo.js done 1 && node todo.js list` -> exit 0: `Done #1`, `#1 [x] buy milk` |
| 4 | `delete <id>` removes that item | DONE | `node todo.js add "walk dog" && node todo.js delete 2 && node todo.js list` -> exit 0: `Added #2`, `Deleted #2`, `#1 [x] buy milk` |
| 5 | Items persist in `todos.json` | DONE | `cat todos.json` -> `[{"id": 1, "text": "buy milk", "done": true}]` (reformatted to one line); new `node todo.js list` -> `#1 [x] buy milk` |
| 6 | Unknown id errors and exits non-zero | DONE | `node todo.js done 99; echo $?` -> `No todo with id 99`, `1` |
| 7 | `npm test` passes and covers all commands | DONE | `npm test` -> exit 0: `# tests 5`, `# pass 5`, `# fail 0` |

DONE means the final evaluator ran the command on a clean copy of the committed code and saw that output. NOT VERIFIED means it did not, for the reason given.

## Blocked features

- None

## Waiting for human

- Merge branch `goal/todo-cli` into `main`
