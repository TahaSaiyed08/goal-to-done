---
name: run
description: Start or resume the headless goal-to-done runner for this project after the contract is locked. Shows progress with --check when asked for status.
argument-hint: "[cap | status]"
disable-model-invocation: true
allowed-tools: Read Bash("${CLAUDE_PLUGIN_ROOT}/scripts/run-loop.sh" *)
---

# goal-to-done: run

Argument: $ARGUMENTS

1. If `.goal/contract.lock` does not exist in the current folder, tell the user to start with `/goal-to-done <goal>. Done when: ...` and stop.
2. If the argument is `status`, run `"${CLAUDE_PLUGIN_ROOT}/scripts/run-loop.sh" --check` and show its output. Stop.
3. Otherwise run `"${CLAUDE_PLUGIN_ROOT}/scripts/run-loop.sh" $ARGUMENTS` from the project root with the Bash tool in the background (`run_in_background: true`). Use exactly that quoted path.
4. Tell the user in one or two lines that it is running and that you will summarize when it ends. To run it in a terminal instead, they can paste:

```
"${CLAUDE_PLUGIN_ROOT}/scripts/run-loop.sh"
```

5. When it ends, read `.goal/EVIDENCE.md` and the runner's last line, and reply in at most 8 lines: items DONE out of total, branch, blocked count, top "Waiting for human" items, and the path `.goal/EVIDENCE.md`.
