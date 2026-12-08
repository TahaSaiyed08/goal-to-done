# Changelog

All notable changes are listed here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `hooks/hooks.json` and `scripts/guard.py`: while a contract is locked, block `git push`, common deploy and publish commands, and edits to `.goal/CONTRACT.md`, `.goal/contract.lock`, and `.goal/allow`.
- Contract section "Commands the run may use", copied to `.goal/allow` and passed to every headless session with `--allowedTools`.
- `/goal-to-done:run` to resume a run or show status without looking up the plugin path.
- `llms.txt`, `CITATION.cff`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, and `.github/repo-metadata.md`.
- README sections: status and unverified items, demo transcript, FAQ, roadmap.

### Changed
- One approval now locks the contract and starts the runner in the background.
- The runner always writes `.goal/EVIDENCE.md` before a non-zero exit, and only prints "Done" when it exists.
- The runner counts iterations from `.goal/progress.md` headings, uses Python for JSON counts, and skips `--plugin-dir` when the plugin is installed.
- The evaluator builds in `.goal/.eval/` and prefixes every check with `cd .goal/.eval && `.
- README: clearer first lines, honest comparison, `/reload-plugins` in install steps.

## [0.1.0] - 2026-12-07

### Added
- Plugin and marketplace manifests.
- `goal-to-done` skill and five subagents: goal-validator, planner, builder, reviewer, evaluator.
- Templates for CONTRACT.md, features.json, progress.md, EVIDENCE.md.
- `scripts/run-loop.sh` to check the contract lock and feature status.
- Todo CLI example, docs, and issue templates.
