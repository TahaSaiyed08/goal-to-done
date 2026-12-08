# FAQ

**Do I need anything besides Claude Code?**
No. Your project's own tools (Node, Python, Gradle, and so on) must be installed for the agents to run them.

**How many times will it ask me things?**
At most one round of questions from the validator, then one contract approval. After that it runs on its own.

**What if my goal is vague?**
The validator flags it and proposes checkable criteria. You can accept, edit, or answer its questions before approving.

**Can I change the contract after approving it?**
Yes, but the hash no longer matches and verification stops. Start a new run with the new contract.

**What does "blocked" mean?**
A feature failed review three times. It is listed in the report and the loop moves on instead of burning tokens.

**Will it push or deploy my code?**
No. It commits to a working branch only. Merges, deploys, real keys, and payments go under "Waiting for human".

**Does it work outside web apps?**
Yes. Anything with checkable outcomes: backends, CLIs, Android apps, data pipelines.

**The command `/goal-to-done` isn't found.**
Run `/reload-plugins` or restart Claude Code. The namespaced form `/goal-to-done:goal-to-done` also works.

**How do I see progress mid-run?**
Read `.goal/progress.md`, or run `scripts/run-loop.sh --check` from the plugin folder to see the lock status and feature counts.
