# goal-to-done: Claude Code plugin for autonomous coding with a locked definition of done

goal-to-done is a **Claude Code plugin** that runs an **autonomous coding agent** loop, built on **loop engineering**: it checks your goal before building, turns your **definition of done** into hash-locked **acceptance criteria**, and proves every item in `.goal/EVIDENCE.md`.

`1 Validate the goal (before any build tokens)` → `2 You approve one contract, sha256-locked and hook-enforced` → `3 EVIDENCE.md: a command and its output for every item`

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757.svg)](https://code.claude.com/docs/en/plugins)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

> **Status: early (v0.1.0), one live run so far.** The todo CLI example passed all 7 contract items against a live model on Windows. See [what is tested and what is not](#status-what-is-tested-and-what-is-not-verified-yet).

## Example output: proof for every acceptance criterion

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

## Install the Claude Code plugin

Inside Claude Code:

```
/plugin marketplace add TahaSaiyed08/goal-to-done
/plugin install goal-to-done@goal-to-done
/reload-plugins
```

You need Claude Code, git, and Python 3. Your project's own tools (Node, Python, Gradle, and so on) must be installed for the agents to run them.

## Usage: one goal, one approval

In your project folder (an empty folder works):

```
/goal-to-done Build a todo CLI in Node. Done when: add/list/done/delete work, data saved to todos.json, npm test passes.
```

1. The validator checks the goal. If something is vague or impossible, it asks you one round of questions.
2. You see the contract: numbered checks, a never-touch list, and the commands the run may use. Choose **Approve and start**. That one approval also approves those commands, so the run does not stop for permission prompts.
3. The run builds in the background on a `goal/...` branch. Keep the chat open; Claude summarizes when it ends.
4. Read `.goal/EVIDENCE.md`.

To resume a stopped run, or see progress: `/goal-to-done:run` or `/goal-to-done:run status`.

## Demo: what a run looks like

An illustrative transcript of the flow, shortened. It is not a recorded run.

```text
> /goal-to-done Build a todo CLI in Node. Done when: add/list/done/delete work, data saved to todos.json, npm test passes.

Validator: FEASIBLE. 7 checkable criteria. One question:
  Should an unknown id exit non-zero? > yes

Contract (.goal/CONTRACT.md)
  1. `node todo.js add "buy milk"` adds an item and prints its id
  ...
  7. `npm test` exits 0 and covers add, list, done, delete
  Never touch: main on any remote, production, real secrets, billing
  Commands the run may use: Bash(npm test *), Bash(node *), Bash(git commit *), ...

Approve this contract? It also approves the listed commands.
  > Approve and start

Run started on branch goal/todo-cli. A hook blocks pushes and deploys.
  ... planner: 10 features ... F001 PASS ... F002 FAIL, retry ... F002 PASS ...
  ... evaluator round 1: 7 of 7 PASS ...

7 of 7 items DONE. Branch goal/todo-cli. 0 blocked. Nothing waiting for a human.
Read .goal/EVIDENCE.md
```

The real files from this example are in [examples/todo-cli/example-output](examples/todo-cli/example-output/).

## How it works: validate, lock, build, review, evaluate, prove

```mermaid
flowchart TD
    A[You: goal + what done means] --> B[Goal validator<br/>research, feasibility, one round of questions]
    B --> C[Acceptance contract<br/>you approve once, locked by sha256]
    C --> D[Planner<br/>up to 40 small features in features.json]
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

## Safety: hook-enforced guard rails

While a contract is locked in a folder, a `PreToolUse` hook in this plugin blocks:

- `git push` (any form it can parse, such as `git -C . push`)
- Common deploy and publish commands: `vercel`, `netlify deploy`, `fly deploy`, `firebase deploy`, `npm publish`, and similar
- Any write, edit, move, or delete of `.goal/CONTRACT.md`, `.goal/contract.lock`, or `.goal/allow`

The runner also re-hashes the contract before every step. If it changed, the run stops and `EVIDENCE.md` says so instead of reporting results.

The agents are also instructed not to use real keys, payments, or anything on the never-touch list; those go to "Waiting for human" in the report. That part is instruction, not enforcement. The hook matches commands as written, so a determined workaround (a script that pushes, a variable holding the path) can get past it. It is a guard rail, not a sandbox.

## How it compares to Ralph loops, Spec Kit, and other agent harnesses

None of the pieces is new, and the closest projects below do a lot of it well. The combination here is: a validator that runs before building, a user-approved contract locked by hash and guarded by a hook, and one evidence row per contract item.

| | Checks the goal before building | Finish line locked by hash | Hook guard rails | Proof per item |
|---|---|---|---|---|
| goal-to-done | Yes, a separate validator with one round of questions | Yes, sha256 re-checked before every step | Blocks push, deploy, and contract edits | Per contract item, in `EVIDENCE.md` |
| [completely](https://github.com/23ag1/completely) | Partly: a plan step adds must-haves and lints the worker contract | No | Guard hook blocks dangerous commands | Per task, graded by a read-only default-FAIL evaluator |
| [claude-code-harness](https://github.com/Chachamaru127/claude-code-harness) | You approve a spec and plan before code | Approved plan, not hash-locked | Guardrail engine blocks pushes to `main`, force pushes, protected paths | Per task, with a separate review |
| [Spec Kit](https://github.com/github/spec-kit) | Spec and clarify steps | Spec file, editable | Not its focus | Not its focus |
| Plain Ralph loop | No separate feasibility check | Agent decides when it's done | Whatever the prompt allows | Tests as backpressure |

If you only need one of these pieces, those projects may suit you better.

## Advanced: runner, environment variables, and exit codes

The runner is `scripts/run-loop.sh` in the plugin folder; `/goal-to-done:run` calls it for you. It prints why it stopped. Overrides, for people who want them:

- `GTD_PERMISSION_MODE` (default `acceptEdits`) and `GTD_CLAUDE_FLAGS` (extra `claude` flags, split on spaces)
- `GTD_GUARD=off` turns the safety hook off
- Exit codes: 0 done, 1 setup error, 2 contract changed, 3 over half blocked, 4 stalled, 5 cap reached, 6 no report written

## Credits: prior work this builds on

- Anthropic, [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents): initializer plus coding agent, a JSON feature list, a progress file.
- Geoffrey Huntley, [the Ralph loop](https://ghuntley.com/ralph/): keep a fresh agent working until the job is done.
- Addy Osmani, [Loop Engineering](https://oreilly.com/radar/loop-engineering): designing the loop, not just the prompt.
- [Proof of Done](https://gist.github.com/sshlg/5aa710ee253cb109ea82bb482a699b8f): the DONE / PROOF / SCOPE / NOT VERIFIED completion format.

## Status: what is tested and what is not verified yet

Tested here: JSON manifests parse, `bash -n` and shellcheck are clean, `claude plugin validate .` passes, a local marketplace install works, the safety hook passes 36 allow/block cases, and the runner passes 10 scenarios (finish, over half blocked, tampered contract, compact JSON, missing report, iteration cap, stall, plugin already installed, no lock, status) against a stubbed `claude`.

Live run on Windows 11 with Git Bash (todo CLI example, contract approved in chat, runner started from a terminal): 10 features in 11 iterations, 7/7 contract items PASS, about 27 minutes of model time. A separate live call confirmed the hook blocks `git push`. The planner, builder, and reviewer prompts were tightened after that run and have not been re-run.

Not verified yet:

- That picking "Approve and start" keeps the skill's `allowed-tools` grant, so the runner starts without a prompt.
- That `${CLAUDE_PLUGIN_ROOT}` is substituted inside `allowed-tools` rules in practice.
- A live run on macOS or Linux.

If you run it, please [open an issue](https://github.com/TahaSaiyed08/goal-to-done/issues) with your `.goal/progress.md` and `.goal/EVIDENCE.md`, good or bad.

## FAQ

Full list: [docs/faq.md](docs/faq.md).

### How do I make Claude Code finish a whole project autonomously?

Install goal-to-done, run `/goal-to-done <goal>. Done when: <checks>`, approve the contract once, and the runner builds and verifies in the background. Each feature gets a fresh builder session and a separate reviewer, then a final evaluator checks every contract item and writes `.goal/EVIDENCE.md`. It stops at 60 iterations unless your goal sets another cap.

### How is goal-to-done different from a Ralph loop?

A Ralph loop reruns an agent until it decides it is done; goal-to-done stops only when an independent evaluator proves each item of a contract you approved. It borrows Ralph's fresh session per step, and adds a goal check before building, a sha256 lock on the finish line, a reviewer per feature, and a per-item evidence report.

### How do I stop an AI coding agent from saying done too early?

Write "done" as checkable acceptance criteria, lock them, and have a separate agent with no write access verify each one by running commands. goal-to-done does this: the reviewer and evaluator have no Write or Edit tools, the evaluator checks a clean copy of the committed code, and any item without a command and its output is reported as `NOT VERIFIED`.

### Does it work with my stack?

Yes, if "done" can be proven by commands on your machine: web, backend, CLI, library, or data projects in any language. The validator lists your stack's install, build, and test commands for the contract. UI and mobile goals work only as far as commands prove them (unit tests, a Gradle build, a screenshot tool); other items come back `NOT VERIFIED`.

### Is it safe to leave running?

It is built for it: work stays on a `goal/...` branch, and a hook blocks pushes, deploys, and contract edits, but it is a guard rail, not a sandbox. Sessions only get the commands you approved in the contract, and the run stops at its iteration cap, on a stall, or when over half the features are blocked. Real keys and payments are kept out by instruction, not enforcement. Use a repo you can reset and review the branch before you merge.

## Roadmap

1. A recorded demo, and live runs on macOS and Linux.
2. Confirm or fix each item in [not verified yet](#status-what-is-tested-and-what-is-not-verified-yet).
3. Ship the hook and runner tests in the repo, with CI running them on every PR.
4. Worked examples for a Python backend and an Android (Gradle) project.
5. A plugin icon for the plugin directory listing.

## More

- [FAQ](docs/faq.md)
- [Worked example: todo CLI](examples/todo-cli/GOAL.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [Security policy](SECURITY.md)
- [Code of conduct](CODE_OF_CONDUCT.md)
- [Citation](CITATION.cff)

## License

[MIT](LICENSE) © 2026 Taha Saiyed

If goal-to-done saves you a run that said "done" too early, a star helps other people find it.
