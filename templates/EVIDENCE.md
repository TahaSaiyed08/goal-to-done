# Evidence Report

Goal: <goal>
Contract sha256: <hash> (matches .goal/contract.lock: yes | no)
Result: <n> of <total> items DONE
Stopped: <reason, only if the run stopped early; otherwise delete this line>

## Scope

- Branch: `<branch>`
- Commits: `<base sha>..<last sha>` (<n> commits)
- Changed: <output of `git diff --stat <base>..HEAD | tail -1`>
- Features: <n> passing, <n> blocked, <n> total
- Iterations used: <n> of <cap>

## Contract items

| # | Criterion | Before | After | Proof |
|---|-----------|--------|-------|-------|
| 1 | <criterion> | NOT VERIFIED | DONE | `<command>` -> `<decisive output>` |
| 2 | <criterion> | NOT VERIFIED | NOT VERIFIED | <reason: check failed, blocked, or waiting for human> |
| 3 | <criterion> | ALREADY PASSED | ALREADY PASSED | <item already passed before the build started> |

Before is the status from BASELINE.md (checked before any build). After is the status after this build.
DONE means the final evaluator ran the command on a clean copy of the committed code and saw that output. NOT VERIFIED means it did not, for the reason given. ALREADY PASSED means the item was verified in the baseline before any building.

## Blocked features

- <feature id> <title>: <last reviewer reason>

## Waiting for human

- <merge `<branch>` into `main`, deploy, API keys, payments, or anything the agents must not do alone>
