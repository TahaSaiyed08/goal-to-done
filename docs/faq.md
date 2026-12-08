# FAQ

**Do I need anything besides Claude Code?**
git and Python 3. Your project's own tools (Node, Python, Gradle, and so on) must be installed for the agents to run them.

**How many times will it ask me things?**
At most one round of questions from the validator, then one contract approval. The approval also covers the commands listed in the contract, so the background run does not stop for permission prompts. If your organization's settings deny some of those commands, the run cannot use them and the features that need them end up blocked.

**Claude Code asked me to allow `run-loop.sh`. Is that expected?**
Only if you approved by typing a new message instead of picking "Approve and start". Choose Yes; it is the plugin's own runner.

**What if my goal is vague?**
The validator flags it and proposes checkable criteria. You can accept, edit, or answer its questions before approving.

**Can I change the contract after approving it?**
Not through Claude: the hook blocks edits to `.goal/CONTRACT.md`, `.goal/contract.lock`, and `.goal/allow`. If you edit it by hand, the hash no longer matches and the run stops. To change the goal, move `.goal/` away and start a new run.

**What does "blocked" mean?**
A feature failed review three times. It is listed in the report and the loop moves on instead of burning tokens.

**Will it push or deploy my code?**
It commits to a `goal/...` branch. While the contract is locked, a hook blocks `git push` and common deploy and publish commands, and the agents are told to log merges, deploys, real keys, and payments under "Waiting for human". The hook matches commands as written, so treat it as a guard rail, not a sandbox.

**Can Claude push for me after the run?**
The hook stays on while `.goal/contract.lock` exists. Push yourself from a terminal, or move `.goal/` away, or start Claude Code with `GTD_GUARD=off`.

**Does it work outside web apps?**
It works for anything whose "done" can be proven by commands on your machine: backends, CLIs, libraries, data pipelines. UI-heavy or mobile goals only work as far as there are commands that prove them (unit tests, a Gradle build, a screenshot tool); otherwise those items come back NOT VERIFIED.

**The command `/goal-to-done` isn't found.**
Run `/reload-plugins` or restart Claude Code. The namespaced form `/goal-to-done:goal-to-done` also works.

**How do I see progress mid-run?**
`/goal-to-done:run status`, or read `.goal/progress.md`.

**The run stopped. How do I continue?**
`/goal-to-done:run`. It picks up from `.goal/`. If it stopped at the iteration cap, pass a higher cap: `/goal-to-done:run 100`.

**Can I run it in a terminal instead of a chat?**
Yes. `/goal-to-done:run` prints the exact command with the plugin's path. Run it from your project root.
