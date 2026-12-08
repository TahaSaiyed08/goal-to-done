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

## Good first issues

Look for the `good first issue` label. Good starting points:

- **Report a live run.** Run the [todo CLI example](examples/todo-cli/GOAL.md) with a logged-in Claude Code and open an issue with your `.goal/progress.md` and `.goal/EVIDENCE.md`. This is the most useful contribution right now.
- **Check one unverified item.** Pick one bullet from the README's "not verified yet" list, test it, and report what happened.
- **Add a guard case.** Find a push or deploy command the hook misses, and add a block rule to `scripts/guard.py` with a matching fallback in `scripts/guard.sh`.
- **Add an example.** A small Python or Gradle goal under `examples/`, in the same shape as `examples/todo-cli`.
- **Tighten a doc.** Fix anything in the README or `docs/` that does not match what the code does.

By contributing you agree to follow the [code of conduct](CODE_OF_CONDUCT.md). Report security issues as described in [SECURITY.md](SECURITY.md), not in public issues.

## Issues

Use the bug or feature templates. For bugs, attach `.goal/progress.md` and `.goal/EVIDENCE.md` if you have them.
