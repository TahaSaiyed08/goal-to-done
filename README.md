# goal-to-done

**A Claude Code plugin that checks your goal before it builds, locks your definition of done by hash, and proves every item in `.goal/EVIDENCE.md`.**

`1 Validate the goal (before any build tokens)` → `2 You approve one contract, sha256-locked and hook-enforced` → `3 EVIDENCE.md: a command and its output for every item`

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757.svg)](https://code.claude.com/docs/en/plugins)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

## What you get back

An excerpt of the [`EVIDENCE.md`](examples/todo-cli/example-output/EVIDENCE.md) from the [todo CLI example](examples/todo-cli/GOAL.md). It is illustrative: the outputs come from a reference build, the shas and counts are made up.

```markdown
Contract sha256: 3c4230b3...f3d0 (matches .goal/contract.lock: yes)

| # | Criterion                               | Status       | Proof |
|---|-----------------------------------------|--------------|-------|
| 1 | `add` creates an item and prints its id | DONE         | `node todo.js add "buy milk"` -> exit 0: `Added #1` |
| 6 | Unknown id errors and exits non-zero    | DONE         | `node todo.js done 99; echo $?` -> `No todo with id 99`, `1` |
| 7 | `npm test` passes and covers all commands | DONE       | `npm test` -> exit 0: `# pass 5`, `# fail 0` |
| 8 | Works offline (example row)             | NOT VERIFIED | Evaluator had no check that proves it |
```

An item the evaluator could not prove is `NOT VERIFIED` with the reason. It is never marked `DONE` without a command and output.

## Install

Inside Claude Code:

```
/plugin marketplace add TahaSaiyed08/goal-to-done
/plugin install goal-to-done@goal-to-done
/reload-plugins
```

You need Claude Code, git, and Python 3. Your project's own tools (Node, Python, Gradle, and so on) must be installed for the agents to run them.

## Use

In your project folder (an empty folder works):

```
/goal-to-done Build a todo CLI in Node. Done when: add/list/done/delete work, data saved to todos.json, npm test passes.
```

1. The validator checks the goal. If something is vague or impossible, it asks you one round of questions.
2. You see the contract: numbered checks, a never-touch list, and the commands the run may use. Choose **Approve and start**. That one approval also approves those commands, so the run does not stop for permission prompts.
3. The run builds in the background on a `goal/...` branch. Keep the chat open; Claude summarizes when it ends.
4. Read `.goal/EVIDENCE.md`.

To resume a stopped run, or see progress: `/goal-to-done:run` or `/goal-to-done:run status`.

## How it works

```mermaid
flowchart TD
    A[You: goal + what done means] --> B[Goal validator<br/>research, feasibility, one round of questions]
    B --> C[Acceptance contract<br/>you approve once, locked by sha256]
    C --> D[Planner<br/>10 to 40 small features in features.json]
    D --> E[Builder<br/>one feature, fresh session]
    E --> F{Reviewer<br/>fresh context}
    F -- FAIL, under 3 tries --> E
    F -- FAIL 3 times --> G[Mark blocked, move on]
    F -- PASS --> H{More features?}
    G --> H
    H -- yes --> E
    H -- no --> I{Final evaluator<br/>checks every contract item on a clean copy}
    I -- items fail --> J[New features] --> E
    I -- all checked --> K[Evidence report<br/>.goal/EVIDENCE.md]
```

Everything lives in `.goal/` in your repo: `CONTRACT.md`, `contract.lock`, `allow`, `features.json`, `progress.md`, `EVIDENCE.md`. Git history is the rest of the memory. If the run stops early (cap, stall, too many blocked features), it still writes `EVIDENCE.md` and says why at the top.

More detail: [docs/how-it-works.md](docs/how-it-works.md).

## Safety

While a contract is locked in a folder, a `PreToolUse` hook in this plugin blocks:

- `git push` (any form it can parse, such as `git -C . push`)
- Common deploy and publish commands: `vercel`, `netlify deploy`, `fly deploy`, `firebase deploy`, `npm publish`, and similar
- Any write, edit, move, or delete of `.goal/CONTRACT.md`, `.goal/contract.lock`, or `.goal/allow`

The runner also re-hashes the contract before every step. If it changed, the run stops and `EVIDENCE.md` says so instead of reporting results.

The agents are also instructed not to use real keys, payments, or anything on the never-touch list; those go to "Waiting for human" in the report. That part is instruction, not enforcement. The hook matches commands as written, so a determined workaround (a script that pushes, a variable holding the path) can get past it. It is a guard rail, not a sandbox.

## How it compares

None of the pieces is new, and the closest projects below do a lot of it well. The combination here is: a validator that runs before building, a user-approved contract locked by hash and guarded by a hook, and one evidence row per contract item.

| | Checks the goal before building | Finish line locked by hash | Hook guard rails | Proof per item |
|---|---|---|---|---|
| goal-to-done | Yes, a separate validator with one round of questions | Yes, sha256 re-checked before every step | Blocks push, deploy, and contract edits | Per contract item, in `EVIDENCE.md` |
| [completely](https://github.com/23ag1/completely) | Partly: a plan step adds must-haves and lints the worker contract | No | Guard hook blocks dangerous commands | Per task, graded by a read-only default-FAIL evaluator |
| [claude-code-harness](https://github.com/Chachamaru127/claude-code-harness) | You approve a spec and plan before code | Approved plan, not hash-locked | Guardrail engine blocks pushes to `main`, force pushes, protected paths | Per task, with a separate review |
| [Spec Kit](https://github.com/github/spec-kit) | Spec and clarify steps | Spec file, editable | Not its focus | Not its focus |
| Plain Ralph loop | No separate feasibility check | Agent decides when it's done | Whatever the prompt allows | Tests as backpressure |

If you only need one of these pieces, those projects may suit you better.

## Advanced

The runner is `scripts/run-loop.sh` in the plugin folder; `/goal-to-done:run` calls it for you. It prints why it stopped. Overrides, for people who want them:

- `GTD_PERMISSION_MODE` (default `acceptEdits`) and `GTD_CLAUDE_FLAGS` (extra `claude` flags, split on spaces)
- `GTD_GUARD=off` turns the safety hook off
- Exit codes: 0 done, 1 setup error, 2 contract changed, 3 over half blocked, 4 stalled, 5 cap reached, 6 no report written

## Standing on the shoulders of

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
