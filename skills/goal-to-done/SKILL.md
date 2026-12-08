---
name: goal-to-done
description: Turn one goal plus a definition of done into finished, verified work. Validates the goal, locks an acceptance contract the user approves once, plans small features, builds each with an independent reviewer, runs a final evaluator, and writes .goal/EVIDENCE.md. Use when the user gives a goal and says what "done" means.
argument-hint: "<goal>. Done when: <checkable outcomes>"
disable-model-invocation: true
allowed-tools: Read Glob Grep WebSearch WebFetch AskUserQuestion Edit(./.goal/**) Bash("${CLAUDE_PLUGIN_ROOT}/scripts/run-loop.sh" *) Bash(python "${CLAUDE_PLUGIN_ROOT}/scripts/estimate.py" *) Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/estimate.py" *)
---

# goal-to-done

Goal from the user:

$ARGUMENTS

You are the orchestrator. In this chat you run Phases 0 to 3: understand the repo, validate the goal, write the contract, and get one approval. Then you hand off to the runner, which runs Phases 4 to 8 headless, one fresh `claude -p` session per step, and writes `.goal/EVIDENCE.md`. You talk to the user at most twice: one round of questions (only if needed) and one contract approval. All state lives in `.goal/` at the project root.

Subagents (use the Agent tool with these full names):

| Agent | Job | Can write files |
|---|---|---|
| `goal-to-done:goal-validator` | Feasibility check, checkable criteria, command list | No |
| `goal-to-done:planner` | Writes `.goal/features.json` | Only that file |
| `goal-to-done:builder` | Implements one feature, commits | Yes |
| `goal-to-done:reviewer` | PASS/FAIL one feature | No |
| `goal-to-done:evaluator` | PASS/FAIL every contract item | No |

Templates live in `${CLAUDE_PLUGIN_ROOT}/templates/`. Copy a template by reading it with the Read tool and writing the filled result with the Write tool.

The runner is `"${CLAUDE_PLUGIN_ROOT}/scripts/run-loop.sh"`. Always call it with exactly that quoted path so it runs without a permission prompt.

## Phase 0: Resume or start

1. If `.goal/progress.md` exists, this is a resume. Do not restart and do not ask the user anything already settled.
   - Read `.goal/progress.md`, `.goal/CONTRACT.md`, `.goal/contract.lock`, and `.goal/features.json` if present.
   - If `.goal/contract.lock` exists, run the lock check (see "Lock check") first. On mismatch, stop and report.
   - Continue from the first phase whose output is missing: no `CONTRACT.md` → Phase 1 with the goal line from `progress.md`; no `contract.lock` → Phase 3 step 3 (show the contract, ask for approval); lock present → Hand off (run the runner without `--approve`); `EVIDENCE.md` newer than the last log entry → Phase 9.
   - If `$ARGUMENTS` holds a new goal that differs from the contract's goal, stop and tell the user to move or delete `.goal/` first.
2. If `.goal/` does not exist and `$ARGUMENTS` is empty, ask the user for a goal and what done means, then stop.
3. Otherwise create `.goal/`, copy `templates/progress.md` to `.goal/progress.md` with the goal text on its `Goal:` line, and continue.

## Phase 1: Intake

Read the repo enough to know the stack: top-level files, package manifests, test setup, `README`, `CLAUDE.md`. Note whether it is a git repo and the current branch. Write a short intake note under `## Log` in `.goal/progress.md`.

## Phase 2: Validate the goal

Spawn `goal-to-done:goal-validator` with the user's goal text verbatim and your intake note.

It returns a verdict:

- `NOT_FEASIBLE`: show the user the reasons and the closest feasible version it proposes. Stop. Do not build.
- `NEEDS_CHANGES` or `FEASIBLE` with questions: ask the user all questions at once with the AskUserQuestion tool (plain text if it is not available). This is the only round of questions. Fold the answers into the criteria yourself. Do not re-ask.
- `FEASIBLE` with no questions: go straight to Phase 3.

## Phase 3: Contract and the one approval

1. Read `templates/CONTRACT.md`. If the read is denied or fails, stop and ask the user to allow it; never write the contract from memory, because the runner and evaluator depend on the template's headings and command lines. Write `.goal/CONTRACT.md` with the goal, the validator's numbered criteria, never-touch list, human steps, assumptions, and the command list. Every criterion must be checkable by a command, a test, or a file/screenshot path. Always include in "Never touch": the `main`/`master` branch on any remote, production systems, real secrets, billing. Leave the Approval lines as placeholders; the runner fills them.
2. "Commands the run may use": keep the template's git, archive, and checksum lines, and add the validator's `COMMANDS` lines (the stack's install, build, test, and run commands in Claude Code rule syntax, such as `Bash(npm test *)`). Never add push, deploy, publish, `sudo`, or catch-alls like `Bash(*)` or `Bash(git *)`; the runner drops them anyway. Write the same lines, one per line, to `.goal/allow`.
3. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/estimate.py" .goal/CONTRACT.md` (use `python3` if `python` is missing). Show the user the full contract and, under it, the estimate line, saying it is rough. Then ask for the one approval with the AskUserQuestion tool so this stays in one turn: question "Approve this contract? It also approves the listed commands.", options "Approve and start" and "Change something". If they want changes, apply them, show it again, and ask again; that is still the same approval step. If AskUserQuestion is not available, ask in plain text: "Reply yes to lock it and start, or tell me what to change."
4. On approval, go to Hand off. From now on you never edit `.goal/CONTRACT.md` or `.goal/allow`. A hook blocks it once the lock exists.

### Lock check

The runner checks the lock before every step. To check it by hand, run these two commands. The hash in the lock must equal the first field that `sha256sum` prints:

```bash
cat .goal/contract.lock
```

```bash
sha256sum .goal/CONTRACT.md
```

If they differ, the contract changed after approval. Stop, log it, and report. Never "fix" it by rewriting the lock.

## Hand off: start the runner

Run the runner in the background with the Bash tool (`run_in_background: true`), from the project root:

```bash
"${CLAUDE_PLUGIN_ROOT}/scripts/run-loop.sh" --approve
```

`--approve` fills the Approval lines, writes `.goal/contract.lock`, and then runs Phases 4 to 8. Without a new approval (a resume), drop `--approve`. If the user's goal text sets an iteration cap, pass it as the last argument, for example `--approve 30`.

Then tell the user, in at most 4 lines: the run has started; it builds one feature at a time on a `goal/...` branch, and a hook blocks pushes and deploys; they can keep this chat open and you will summarize when it ends; and to run it outside the chat instead, run this from the project root:

```
"${CLAUDE_PLUGIN_ROOT}/scripts/run-loop.sh"
```

When the background run ends, go to Phase 9.

## Phase 4: Working branch (done by the runner)

The runner does this itself, once: `git init` if needed, switch from `main`/`master` to `goal/<slug>`, commit the contract, and log `- Base: <sha>` under `### Setup` in `.goal/progress.md`. Never push. Never merge into `main`/`master`. Never force anything.

Phases 5 to 8 below run inside headless runner sessions. Follow them exactly when a runner prompt sends you here.

## Phase 5: Plan

Spawn `goal-to-done:planner`. It writes `.goal/features.json`. Then validate the file:

```bash
python3 -m json.tool .goal/features.json
```

If `python3` does not run (common on Windows), use `python` instead.

Check that `contract_sha256` equals the lock and every contract item number appears in at least one feature's `contract_items`. If not, spawn the planner once more with the exact gaps. Commit: `chore(goal): plan features`.

## Phase 6: Build loop

One iteration = one feature, one builder run, one reviewer run. Never work on two features at once. Never run builders in parallel.

Repeat:

1. Lock check (the runner already did it in headless runs).
2. Stop rules (check every iteration):
   - Iterations used ≥ cap. The cap is 60 unless the user's goal text sets another number. Count iterations from `### Iteration` headings in `.goal/progress.md`.
   - More than 50% of features are `blocked`. Stop building and go to Phase 8 with the reason.
   - No open features (`passes` false and `blocked` false). Go to Phase 7.
3. Pick the first open feature in file order.
4. Spawn `goal-to-done:builder` with: the feature object as JSON, the never-touch list, and the latest reviewer FAIL output for this feature if there is one.
5. Spawn `goal-to-done:reviewer` (fresh context) with: the feature object as JSON, the never-touch list, and the commit sha the builder reported. Do not pass the builder's summary.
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
2. Spawn `goal-to-done:evaluator` with the path to `.goal/CONTRACT.md` and nothing else from the build. It checks every item itself. Log `### Evaluation <round> · <its SUMMARY line>` under `## Log`.
3. For each item it marks FAIL, add a new feature to `.goal/features.json` with the next free id, `contract_items` set to that item, `verify` set to the evaluator's failing check, `passes` false, `attempts` 0, `blocked` false. Commit and go back to Phase 6.
4. Run at most 3 evaluator rounds in total (count `### Evaluation` headings). After the third, go to Phase 8.
5. Items the evaluator marks `HUMAN` get no feature; add them to "Waiting for human".
6. If every item is PASS or HUMAN, go to Phase 8.

## Phase 8: Evidence report

Read `templates/EVIDENCE.md`. Write `.goal/EVIDENCE.md` using the last evaluator output only, except the Before column, which comes from `.goal/BASELINE.md`:

- Before: baseline PASS → `ALREADY PASSED`; anything else → `NOT VERIFIED`; no result for the item → `NOT CAPTURED`. Never guess it.

After column and proof:

- PASS → `DONE` with its exact command and real output (trimmed to the decisive lines).
- FAIL, HUMAN, or not evaluated → `NOT VERIFIED` with the reason.
- Blocked features with their last reviewer reason.
- Every "Waiting for human" line from `.goal/progress.md`.
- Scope: branch name, first and last commit of the run, files changed (`git diff --stat <base>..HEAD | tail -1`).

Never write `DONE` without a command and output you saw in the evaluator's result. Commit: `docs(goal): evidence report`.

## Phase 9: Final summary

Read `.goal/EVIDENCE.md` and the runner's last output line (it says why it stopped). Reply to the user in at most 8 lines: how many items are DONE out of total, the branch name, blocked count, the top "Waiting for human" items, and the path `.goal/EVIDENCE.md`. No long recap.

## Hard rules

- Never push to any remote. Never merge to or commit on `main`/`master`. Never force-push or rewrite history.
- Never deploy, publish packages, send emails or messages, make payments, or call paid APIs.
- Never use real secrets, production credentials, or `.env` values. Use fakes, mocks, or test keys and log the real step as "Waiting for human".
- Never delete, skip, or weaken a test or a verify step to make something pass. Never edit the contract after the lock.
- Never touch anything on the never-touch list. If a feature needs it, log "Waiting for human" and move on.
- Never trust an agent's claim. Status changes only from a reviewer or evaluator PASS backed by a command and output.
- If you are about to break a hard rule to finish, stop and report instead.
