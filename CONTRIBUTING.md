# Contributing

Thanks for helping. Small, focused PRs are easiest to review.

## Setup

1. Fork and clone the repo.
2. Load your copy in Claude Code: `claude --plugin-dir ./goal-to-done`
3. Check it: `claude plugin validate .`

## Guidelines

- Keep it minimal. New features need a clear reason tied to the pipeline.
- Plain English, short sentences, in prompts and docs.
- Agent prompts go in `agents/`, the pipeline in `skills/goal-to-done/SKILL.md`, file formats in `templates/`.
- Test changes on `examples/todo-cli` and include the resulting `EVIDENCE.md` excerpt in your PR.
- Never weaken the safety rules (no push to main, no deploy, no real keys, no payments).

## Issues

Use the bug or feature templates. For bugs, attach `.goal/progress.md` and `.goal/EVIDENCE.md` if you have them.
