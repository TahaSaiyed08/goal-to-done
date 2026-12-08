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

- `.goal/CONTRACT.md`, `.goal/contract.lock`, and `.goal/allow`
- `.goal/features.json` with every feature passing
- `.goal/progress.md` with one entry per iteration
- `.goal/EVIDENCE.md` with a command and its output for each item above

## Example output

[`example-output/`](example-output/) shows what these files look like after a run. It is example output for reading, not a live run: the command outputs come from a reference build of this CLI, while commit shas and counts are illustrative.

- [`CONTRACT.md`](example-output/CONTRACT.md): the approved contract
- [`contract.lock`](example-output/contract.lock): its sha256 (`sha256sum CONTRACT.md` matches)
- [`allow`](example-output/allow): the commands approved with the contract
- [`features.json`](example-output/features.json): 10 features, all passing; F006 failed review once before passing
- [`EVIDENCE.md`](example-output/EVIDENCE.md): the final report
