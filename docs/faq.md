# goal-to-done FAQ

Questions about goal-to-done, the Claude Code plugin that turns one goal and a definition of done into verified work.

## How do I make Claude Code finish a whole project autonomously?

Install goal-to-done, run `/goal-to-done <goal>. Done when: <checks>`, approve the contract once, and the runner builds and verifies in the background.

Each feature gets a fresh `claude -p` builder session and a separate reviewer. A final evaluator then checks every contract item on a clean copy of the code and writes `.goal/EVIDENCE.md`. The run stops at 60 iterations unless your goal sets another cap, and `/goal-to-done:run` resumes it.

## How is goal-to-done different from a Ralph loop?

A Ralph loop reruns an agent until it decides it is done; goal-to-done stops only when an independent evaluator proves each item of a contract you approved.

It borrows the Ralph idea of a fresh session per step. It adds a feasibility check before any build tokens are spent, a sha256 lock on the finish line with a hook that blocks edits to it, a reviewer per feature, a 3-strike `blocked` rule, and a per-item evidence report.

## How do I stop an AI coding agent from saying done too early?

Write "done" as checkable acceptance criteria, lock them, and have a separate agent with no write access verify each one by running commands.

goal-to-done does this for you. The reviewer and evaluator have no Write or Edit tools, so they cannot fix what they judge. The evaluator never reads the builder's claims; it runs the checks itself. Any item without a command and its output is reported as `NOT VERIFIED`, never `DONE`.

## Does it work with my stack?

Yes, if "done" can be proven by commands on your machine: web, backend, CLI, library, or data projects in any language.

The validator reads your repo and puts your stack's install, build, and test commands in the contract. UI-heavy and mobile goals work only as far as commands prove them (unit tests, a Gradle build, a screenshot tool); other items come back `NOT VERIFIED`. You need git, Python 3, and your project's own toolchain.

## Is it safe to leave running?

It is built for it: work stays on a `goal/...` branch, and a hook blocks pushes, deploys, and contract edits, but it is a guard rail, not a sandbox.

Headless sessions only get the commands listed in the contract you approved. The run stops at its iteration cap, after three runs with no progress, or when over half the features are blocked. Real keys and payments are kept out by instruction, not enforcement: they are logged under "Waiting for human". The hook matches commands as written, so a script that pushes could get past it. Use a repo you can reset, and review the branch before you merge. The project is early and has not yet been validated with a live run.

## Do I need anything besides Claude Code?

git and Python 3. Your project's own tools (Node, Python, Gradle, and so on) must be installed for the agents to run them.

## How many times will it ask me things?

At most one round of questions from the validator, then one contract approval. The approval also covers the commands listed in the contract, so the background run does not stop for permission prompts. If your organization's settings deny some of those commands, the run cannot use them and the features that need them end up blocked.

## Claude Code asked me to allow `run-loop.sh`. Is that expected?

Only if you approved by typing a new message instead of picking "Approve and start". Choose Yes; it is the plugin's own runner.

## What if my goal is vague?

The validator flags it and proposes checkable criteria. You can accept, edit, or answer its questions before approving.

## Can I change the contract after approving it?

Not through Claude: the hook blocks edits to `.goal/CONTRACT.md`, `.goal/contract.lock`, and `.goal/allow`. If you edit it by hand, the hash no longer matches and the run stops. To change the goal, move `.goal/` away and start a new run.

## What does "blocked" mean?

A feature failed review three times. It is listed in the report and the loop moves on instead of burning tokens.

## Will it push or deploy my code?

It commits to a `goal/...` branch. While the contract is locked, a hook blocks `git push` and common deploy and publish commands, and the agents are told to log merges, deploys, real keys, and payments under "Waiting for human". The hook matches commands as written, so treat it as a guard rail, not a sandbox.

## Can Claude push for me after the run?

The hook stays on while `.goal/contract.lock` exists. Push yourself from a terminal, or move `.goal/` away, or start Claude Code with `GTD_GUARD=off`.

## The command `/goal-to-done` isn't found.

Run `/reload-plugins` or restart Claude Code. The namespaced form `/goal-to-done:goal-to-done` also works.

## How do I see progress mid-run?

`/goal-to-done:run status`, or read `.goal/progress.md`.

## The run stopped. How do I continue?

`/goal-to-done:run`. It picks up from `.goal/`. If it stopped at the iteration cap, pass a higher cap: `/goal-to-done:run 100`.

## Can I run it in a terminal instead of a chat?

Yes. `/goal-to-done:run` prints the exact command with the plugin's path. Run it from your project root.
