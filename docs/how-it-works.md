# How it works

goal-to-done is one skill and five subagents. The skill runs the pipeline. Each subagent does one job in its own context.

## 1. Goal validator

Reads your repo and researches the goal (web search when available). It checks if the goal is possible, flags vague or conflicting parts, and rewrites "done" into numbered, checkable criteria. It asks you at most one round of questions.

## 2. Acceptance contract

The validator's output becomes `.goal/CONTRACT.md`: criteria, a never-touch list, and assumptions. You approve it once. Its sha256 is stored in `.goal/contract.lock`. If the contract changes later, the evaluator refuses to verify against it.

## 3. Planner

Splits the contract into 10 to 40 small features in `.goal/features.json`. Each has `verify` steps, `passes`, `attempts`, and `blocked`. JSON keeps agents from rewriting the plan as prose.

## 4. Build loop

For each feature:

1. A fresh **builder** implements that one feature, runs its verify steps, commits, and notes it in `.goal/progress.md`.
2. A fresh **reviewer** ignores the builder's claims, runs the verify steps itself, and returns PASS or FAIL.
3. Three FAILs mark the feature `blocked`. The loop moves on.

State lives on disk and in git, so a session can stop and resume.

## 5. Final evaluator

Checks every contract item against the running app and tests. It trusts commands and output, never what an agent said. Failed items become new features and go back to the build loop.

## 6. Evidence report

`.goal/EVIDENCE.md` lists each contract item as DONE with proof (command + output, or a screenshot path) or NOT VERIFIED with a reason. It also lists blocked features and everything waiting for a human.

## Files in `.goal/`

| File | Written by | Purpose |
|---|---|---|
| `CONTRACT.md` | validator, approved by you | The finish line |
| `contract.lock` | skill | sha256 of the approved contract |
| `features.json` | planner, updated by the loop | The plan and its status |
| `progress.md` | builder, reviewer | Run log |
| `EVIDENCE.md` | evaluator | Final proof |

`scripts/run-loop.sh` checks the contract lock and prints feature status at any time.
