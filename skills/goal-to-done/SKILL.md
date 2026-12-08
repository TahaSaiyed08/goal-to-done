---
name: goal-to-done
description: Turn one goal plus a definition of done into finished, verified work. Validates the goal, locks an acceptance contract the user approves once, plans small features, builds each with an independent reviewer, runs a final evaluator, and writes .goal/EVIDENCE.md. Use when the user gives a goal and says what "done" means.
argument-hint: "<goal>. Done when: <checkable outcomes>"
disable-model-invocation: true
---

# goal-to-done

Goal from the user: $ARGUMENTS

Run the pipeline in order. Keep all state in `.goal/` at the project root.

1. Goal validation: delegate to the `goal-validator` agent. Ask the user at most one round of questions.
2. Contract: write `.goal/CONTRACT.md` from `${CLAUDE_PLUGIN_ROOT}/templates/CONTRACT.md`. Ask the user to approve it once. On approval, store its sha256 in `.goal/contract.lock`.
3. Plan: delegate to the `planner` agent to write `.goal/features.json`.
4. Build loop: for each feature, one `builder` run, then one `reviewer` run. Three failures mark it blocked.
5. Final check: delegate to the `evaluator` agent. Failures become new features and go back to step 4.
6. Report: write `.goal/EVIDENCE.md` from `${CLAUDE_PLUGIN_ROOT}/templates/EVIDENCE.md`.

Never push to main, deploy, use real keys, or make payments. Log those under "Waiting for human" and keep going.
