# How it works

goal-to-done is one skill and five subagents. The skill runs the pipeline. Each subagent does one job in its own context.

## 1. Goal validator

Reads your repo and researches the goal (web search when available). It checks if the goal is possible, flags vague or conflicting parts, and rewrites "done" into numbered, checkable criteria. It asks you at most one round of questions.

## 2. Acceptance contract

The validator's output becomes `.goal/CONTRACT.md`: criteria, a never-touch list, assumptions, and the commands the run may use (also written to `.goal/allow`). You approve it once. The runner stores its sha256 in `.goal/contract.lock`, re-checks it before every step, and passes only the approved commands to each session with `--allowedTools`. A `PreToolUse` hook blocks edits to the contract, the lock, and the allow list, plus `git push` and common deploy commands, while the lock exists.

## 3. Planner

Splits the contract into at most 40 small features in `.goal/features.json`. Each has `verify` steps, `passes`, `attempts`, and `blocked`. JSON keeps agents from rewriting the plan as prose.

## 4. Build loop

For each feature:

1. A fresh **builder** implements that one feature, runs its verify steps, and commits on the working branch (`goal/<slug>` if you were on `main`).
2. A fresh **reviewer** gets the feature and the commit sha, not the builder's summary. It checks the diff for deleted or skipped tests, runs the verify steps itself, and returns PASS or FAIL.
3. The orchestrator updates `features.json` and logs the iteration in `.goal/progress.md`. Three FAILs mark the feature `blocked`. The loop moves on.

Only one feature is in progress at a time. The loop stops at 60 iterations (or the number in your goal), or when more than half the features are blocked.

State lives on disk and in git. Run `/goal-to-done` again with no goal and it resumes from `.goal/progress.md` instead of starting over.

## 5. Final evaluator

Checks every contract item on a clean copy of the committed code (`git archive HEAD` into `.goal/.eval/`, ignored by git). It runs the install and build steps there first, and runs every check as one `cd .goal/.eval && <command>` call, because shell state does not carry over between calls. It trusts commands and output, never what an agent said. Each item is PASS, FAIL, or HUMAN (needs a person). Failed items become new features and go back to the build loop, for at most 3 evaluation rounds.

## 6. Evidence report

`.goal/EVIDENCE.md` lists each contract item as DONE with proof (command + output, or a screenshot path) or NOT VERIFIED with a reason. It also gives the scope (branch, commit range, files changed), blocked features, and everything waiting for a human.

## Files in `.goal/`

| File | Written by | Purpose |
|---|---|---|
| `CONTRACT.md` | validator, approved by you | The finish line |
| `contract.lock` | runner | sha256 of the approved contract |
| `allow` | orchestrator, approved by you | Commands the run may use |
| `features.json` | planner; status fields only by the orchestrator | The plan and its status |
| `progress.md` | orchestrator | Run log and "Waiting for human" list |
| `EVIDENCE.md` | orchestrator, from the evaluator's result | Final proof |

Each feature in `features.json` has `id`, `title`, `contract_items`, `verify`, `passes`, `attempts`, and `blocked`. The file also stores `contract_sha256`.

The reviewer and evaluator have no Write or Edit tools, so they cannot fix what they judge.

## Runner

After you approve, `/goal-to-done` starts `scripts/run-loop.sh --approve` in the background. It locks the contract, creates the `goal/...` branch, then runs one fresh `claude -p` session per step: planning, each build iteration, each evaluation round, and the report. It loads the plugin with `--plugin-dir` only when the plugin is not already installed.

It counts iterations and evaluation rounds from the `### Iteration` and `### Evaluation` headings in `.goal/progress.md`, the same rule the skill uses, so the caps hold across restarts. It stops on a changed contract, over half the features blocked, three runs in a row with no progress, or the iteration cap (60 by default). Before any stop except a changed contract, it runs the report phase so `.goal/EVIDENCE.md` exists and says why it stopped. On a changed contract it writes a short note there instead. It needs `bash`, `git`, `python3`, and `claude`.
