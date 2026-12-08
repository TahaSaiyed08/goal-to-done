# goal-to-done

**Type one goal and what "done" means. Approve once. Come back to proof, not promises.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757.svg)](https://code.claude.com/docs/en/plugins)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

## What it is

A Claude Code plugin that takes a goal from idea to verified work in your own repo.

- It checks the goal **before** building anything.
- It locks your definition of done so agents can't move the goalposts.
- It builds one small feature at a time, each checked by a separate reviewer.
- It ends with `.goal/EVIDENCE.md`: every item, with the command and output that proves it.

```
/goal-to-done Build a todo CLI in Node. Done when: add/list/done/delete work, data saved to todos.json, npm test passes.
```

Then: say "yes" to the contract, walk away, read `.goal/EVIDENCE.md`.

## How it works

```mermaid
flowchart TD
    A[You: goal + what done means] --> B[Goal validator<br/>research, feasibility, one round of questions]
    B --> C[Acceptance contract<br/>you approve once, locked by sha256]
    C --> D[Planner<br/>10 to 40 small features in features.json]
    D --> E[Builder<br/>one feature, fresh context]
    E --> F{Reviewer<br/>fresh context}
    F -- FAIL, under 3 tries --> E
    F -- FAIL 3 times --> G[Mark blocked, move on]
    F -- PASS --> H{More features?}
    G --> H
    H -- yes --> E
    H -- no --> I{Final evaluator<br/>checks every contract item}
    I -- items fail --> J[New features] --> E
    I -- all checked --> K[Evidence report<br/>.goal/EVIDENCE.md]
```

Everything lives in `.goal/` in your repo: `CONTRACT.md`, `contract.lock`, `features.json`, `progress.md`, `EVIDENCE.md`. Git history is the rest of the memory.

More detail: [docs/how-it-works.md](docs/how-it-works.md).

## Install in 30 seconds

Inside Claude Code:

```
/plugin marketplace add TahaSaiyed08/goal-to-done
/plugin install goal-to-done@goal-to-done
```

Nothing else to install. It runs in your repo, on any stack: web, backend, CLI, Android, data.

## Why not Lovable, Replit, or a Ralph loop?

| | Lovable / Replit | Plain Ralph loop | goal-to-done |
|---|---|---|---|
| Checks the goal before building | No, builds what you type | No | Yes, validator flags vague or impossible parts first |
| Who decides "done" | The tool | The agent's own judgment | Your contract, locked by hash |
| Can the goalposts move mid-run | n/a | Yes | No, an edited contract fails verification |
| Proof at the end | A preview | Chat says "it works" | Per-item command + output in `EVIDENCE.md` |
| Independent review per step | No | No | Yes, fresh-context reviewer |
| Where it runs | Their platform | Your repo | Your repo, any stack |
| Pushes, deploys, spends money | Can deploy | Whatever the prompt allows | Never alone, logged for you |

Lovable and Replit are great for fast app scaffolds in their stack. Ralph loops are great at persistence. This plugin adds the parts around them: validate first, a fixed finish line, and evidence.

## What you get back

The [`EVIDENCE.md`](examples/todo-cli/example-output/EVIDENCE.md) from the [todo CLI example](examples/todo-cli/GOAL.md), shortened for space:

```markdown
# Evidence Report

Goal: Build a todo CLI in Node that stores items in todos.json, with a passing test suite.
Contract sha256: 0998c236...d3ca (matches .goal/contract.lock: yes)
Result: 7 of 7 items DONE

| # | Criterion                               | Status | Proof |
|---|-----------------------------------------|--------|-------|
| 1 | `add` creates an item and prints its id | DONE   | `node todo.js add "buy milk"` -> exit 0: `Added #1` |
| 2 | `list` prints id, text, and done state  | DONE   | `node todo.js list` -> exit 0: `#1 [ ] buy milk` |
| 3 | `done <id>` marks that item done        | DONE   | `node todo.js done 1 && node todo.js list` -> `#1 [x] buy milk` |
| 6 | Unknown id errors and exits non-zero    | DONE   | `node todo.js done 99; echo $?` -> `No todo with id 99`, `1` |
| 7 | `npm test` passes and covers all commands | DONE | `npm test` -> exit 0: `# pass 5`, `# fail 0` |

## Blocked features
- None

## Waiting for human
- Merge branch `goal/todo-cli` into `main`
```

An item the evaluator could not prove is marked `NOT VERIFIED` with the reason, never `DONE`.

## Long runs without a chat open

After the contract is locked and planned, `scripts/run-loop.sh` (in the plugin folder) can keep building headless, one feature per fresh `claude -p` session:

```bash
/path/to/goal-to-done/scripts/run-loop.sh 60      # up to 60 iterations
/path/to/goal-to-done/scripts/run-loop.sh --check # lock status and feature counts
```

It checks the contract lock before every pass and stops when no features are open, when over half are blocked, or at the cap. Builders need to run your test commands, so set `GTD_PERMISSION_MODE` or `GTD_CLAUDE_FLAGS` (for example `--allowedTools "Bash(npm *) Bash(git *)"`) to what you are comfortable with.

## Safety

It will never do these on its own:

- Push to `main` or force-push anything
- Deploy to any environment
- Use real API keys, secrets, or production credentials
- Make payments or touch billing
- Edit anything on the contract's never-touch list

Each one is written to "Waiting for human" in the report. The run keeps going on everything else.

## Standing on the shoulders of

None of these pieces is new on its own. The combination is the point.

- Anthropic, [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents): initializer plus coding agent, a JSON feature list, a progress file.
- Geoffrey Huntley, [the Ralph loop](https://ghuntley.com/ralph/): keep a fresh agent working until the job is done.
- Addy Osmani, [Loop Engineering](https://oreilly.com/radar/loop-engineering): designing the loop, not just the prompt.
- [Proof of Done](https://gist.github.com/sshlg/5aa710ee253cb109ea82bb482a699b8f): the DONE / PROOF / SCOPE / NOT VERIFIED completion format.

## More

- [FAQ](docs/faq.md)
- [Worked example: todo CLI](examples/todo-cli/GOAL.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## License

[MIT](LICENSE) © 2026 Taha Saiyed
