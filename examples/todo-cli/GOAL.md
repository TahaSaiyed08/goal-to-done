# Example: todo CLI

Run this in an empty folder with Node 18+ installed:

```
/goal-to-done Build a todo CLI in Node. Done when: add/list/done/delete work, data saved to todos.json, npm test passes.
```

## What the validator should turn this into

1. `node todo.js add "buy milk"` adds an item and prints its id.
2. `node todo.js list` prints every item with id, text, and done state.
3. `node todo.js done <id>` marks that item done.
4. `node todo.js delete <id>` removes that item.
5. Items persist in `todos.json` across runs.
6. An unknown id prints an error and exits with a non-zero code.
7. `npm test` exits 0 and covers add, list, done, and delete.

Never touch: anything outside this folder.

## What you should get back

- `.goal/CONTRACT.md` and `.goal/contract.lock`
- `.goal/features.json` with every feature passing
- `.goal/EVIDENCE.md` with a command and its output for each item above
