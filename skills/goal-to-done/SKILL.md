---
name: goal-to-done
description: Turn one goal plus a definition of done into finished, verified work. Validates the goal, locks an acceptance contract the user approves once, plans small features, builds each with an independent reviewer, runs a final evaluator, and writes .goal/EVIDENCE.md. Use when the user gives a goal and says what "done" means.
argument-hint: "<goal>. Done when: <checkable outcomes>"
disable-model-invocation: true
---

# goal-to-done

Goal from the user:

$ARGUMENTS

You are the orchestrator. You run the phases below in order, delegate real work to the plugin's subagents, and keep all state on disk in `.goal/` at the project root. You talk to the user at most twice: one round of questions (only if needed) and one contract approval. After approval you never ask the user anything again. You finish with a short summary.

Subagents (use the Agent tool; in a plugin they may be listed as `goal-to-done:<name>`):

| Agent | Job | Can write files |
|---|---|---|
| `goal-validator` | Feasibility check, checkable criteria | No |
| `planner` | Writes `.goal/features.json` | Only that file |
| `builder` | Implements one feature, commits | Yes |
| `reviewer` | PASS/FAIL one feature | No |
| `evaluator` | PASS/FAIL every contract item | No |

Templates live in `${CLAUDE_PLUGIN_ROOT}/templates/`. Copy a template by reading it with the Read tool and writing the filled result with the Write tool. Do not use `${CLAUDE_PLUGIN_ROOT}` inside Bash commands.

## Phase 0: Resume or start

1. If `.goal/progress.md` exists, this is a resume. Do not restart and do not ask the user anything already settled.
   - Read `.goal/progress.md`, `.goal/CONTRACT.md`, `.goal/contract.lock`, and `.goal/features.json` if present.
   - If `.goal/contract.lock` exists, run the lock check (see "Lock check") first. On mismatch, stop and report.
   - Continue from the first phase whose output is missing: no `CONTRACT.md` → Phase 1 with the goal line from `progress.md`; no `contract.lock` → Phase 3 step 2 (show the contract, ask for approval); no `features.json` → Phase 4; open features → Phase 6; no open features and no `EVIDENCE.md` → Phase 7; `EVIDENCE.md` exists → Phase 9.
   - If `$ARGUMENTS` holds a new goal that differs from the contract's goal, stop and tell the user to move or delete `.goal/` first.
2. If `.goal/` does not exist and `$ARGUMENTS` is empty, ask the user for a goal and what done means, then stop.
3. Otherwise create `.goal/`, copy `templates/progress.md` to `.goal/progress.md` with the goal text on its `Goal:` line, and continue.

## Phase 1: Intake

Read the repo enough to know the stack: top-level files, package manifests, test setup, `README`, `CLAUDE.md`. Note whether it is a git repo and the current branch. Write a short intake note under `## Log` in `.goal/progress.md`.

## Phase 2: Validate the goal

Spawn `goal-validator` with the user's goal text verbatim and your intake note.

It returns a verdict:

- `NOT_FEASIBLE`: show the user the reasons and the closest feasible version it proposes. Stop. Do not build.
- `NEEDS_CHANGES` or `FEASIBLE` with questions: ask the user all questions in one message. This is the only round of questions. Fold the answers into the criteria yourself. Do not re-ask.
- `FEASIBLE` with no questions: go straight to Phase 3.

## Phase 3: Contract and the one approval

1. Read `templates/CONTRACT.md`. Write `.goal/CONTRACT.md` with the goal, the validator's numbered criteria, never-touch list, and assumptions. Every criterion must be checkable by a command, a test, or a file/screenshot path. Always include in "Never touch": the `main`/`master` branch on any remote, production systems, real secrets, billing.
2. Show the user the full contract and ask for one approval: "Reply yes to lock it, or tell me what to change." If they request changes, apply them and show it again; that is still the same approval step, not a new round of questions.
3. On approval, fill the Approval section (name if known, else `user`, and today's date). Then lock it:

```bash
( sha256sum .goal/CONTRACT.md 2>/dev/null || shasum -a 256 .goal/CONTRACT.md ) | cut -d' ' -f1 > .goal/contract.lock
```

From now on you never edit `.goal/CONTRACT.md`. You do not ask the user anything else.

### Lock check

Run this before every build iteration and before the evaluator:

```bash
[ "$(tr -d '[:space:]' < .goal/contract.lock)" = "$( ( sha256sum .goal/CONTRACT.md 2>/dev/null || shasum -a 256 .goal/CONTRACT.md ) | cut -d' ' -f1)" ] && echo LOCK_OK || echo LOCK_BROKEN
```

`LOCK_BROKEN` means the contract changed after approval. Stop, log it, and report. Never "fix" it by rewriting the lock.

## Phase 4: Working branch

1. If it is not a git repo, run `git init`, then `git checkout -b goal/<short-slug-of-goal>`, then commit the existing files there as the base (anything ignored stays out).
2. If the current branch is `main` or `master`, create and switch to `goal/<short-slug-of-goal>`. Otherwise stay on the current branch.
3. Note the base commit sha under `## Log` in `.goal/progress.md` as `Base: <sha>`.
4. Add `.goal/` to git so its history is part of the record. Commit: `chore(goal): lock acceptance contract`.

Never push. Never merge into `main`/`master`. Never force anything.

## Phase 5: Plan

Spawn `planner`. It writes `.goal/features.json`. Then validate the file:

```bash
jq -e '.features | length >= 1' .goal/features.json >/dev/null 2>&1 || python3 -c "import json;json.load(open('.goal/features.json'))"
```

Check that `contract_sha256` equals the lock and every contract item number appears in at least one feature's `contract_items`. If not, spawn the planner once more with the exact gaps. Commit: `chore(goal): plan features`.

## Phase 6: Build loop

One iteration = one feature, one builder run, one reviewer run. Never work on two features at once. Never run builders in parallel.

Repeat:

1. Lock check. Stop on `LOCK_BROKEN`.
2. Stop rules (check every iteration):
   - Iterations used ≥ cap. The cap is 60 unless the user's goal text sets another number. Count iterations from `### Iteration` headings in `.goal/progress.md`.
   - More than 50% of features are `blocked`. Stop building and go to Phase 8 with the reason.
   - No open features (`passes` false and `blocked` false). Go to Phase 7.
3. Pick the first open feature in file order.
4. Spawn `builder` with: the feature object as JSON, the never-touch list, and the latest reviewer FAIL output for this feature if there is one.
5. Spawn `reviewer` (fresh context) with: the feature object as JSON, the never-touch list, and the commit sha the builder reported. Do not pass the builder's summary.
6. Update `.goal/features.json` yourself. You are the only one who changes status fields.
   - PASS: `passes` true.
   - FAIL: `attempts` + 1. If `attempts` reaches 3, `blocked` true.
   - Never change `id`, `title`, `contract_items`, or `verify` of an existing feature.
7. Append to `.goal/progress.md` under `## Log`:

```
### Iteration <n> · <feature id> · <PASS|FAIL|BLOCKED>
- Builder commit: <sha or none>
- Reviewer: <first evidence line>
```

8. Commit `.goal/` changes: `chore(goal): <feature id> <result>`.

When the builder or reviewer reports that something needs a human (merge, deploy, API key, payment, paid account, a never-touch item), add one line under `## Waiting for human` in `.goal/progress.md` and continue with the next feature. Do not mark that feature blocked for that reason alone; if it cannot pass without the human step, set `blocked` true and say why.

## Phase 7: Final evaluation

1. Lock check.
2. Spawn `evaluator` with the path to `.goal/CONTRACT.md` and nothing else from the build. It checks every item itself. Log `### Evaluation <round> · <its SUMMARY line>` under `## Log`.
3. For each item it marks FAIL, add a new feature to `.goal/features.json` with the next free id, `contract_items` set to that item, `verify` set to the evaluator's failing check, `passes` false, `attempts` 0, `blocked` false. Commit and go back to Phase 6.
4. Run at most 3 evaluator rounds in total (count `### Evaluation` headings). After the third, go to Phase 8.
5. Items the evaluator marks `HUMAN` get no feature; add them to "Waiting for human".
6. If every item is PASS or HUMAN, go to Phase 8.

## Phase 8: Evidence report

Read `templates/EVIDENCE.md`. Write `.goal/EVIDENCE.md` using the last evaluator output only:

- PASS → `DONE` with its exact command and real output (trimmed to the decisive lines).
- FAIL, HUMAN, or not evaluated → `NOT VERIFIED` with the reason.
- Blocked features with their last reviewer reason.
- Every "Waiting for human" line from `.goal/progress.md`.
- Scope: branch name, first and last commit of the run, files changed (`git diff --stat <base>..HEAD | tail -1`).

Never write `DONE` without a command and output you saw in the evaluator's result. Commit: `docs(goal): evidence report`.

## Phase 9: Final summary

Reply to the user in at most 8 lines: how many items are DONE out of total, the branch name, blocked count, the top "Waiting for human" items, and the path `.goal/EVIDENCE.md`. No long recap.

## Hard rules

- Never push to any remote. Never merge to or commit on `main`/`master`. Never force-push or rewrite history.
- Never deploy, publish packages, send emails or messages, make payments, or call paid APIs.
- Never use real secrets, production credentials, or `.env` values. Use fakes, mocks, or test keys and log the real step as "Waiting for human".
- Never delete, skip, or weaken a test or a verify step to make something pass. Never edit the contract after the lock.
- Never touch anything on the never-touch list. If a feature needs it, log "Waiting for human" and move on.
- Never trust an agent's claim. Status changes only from a reviewer or evaluator PASS backed by a command and output.
- If you are about to break a hard rule to finish, stop and report instead.
