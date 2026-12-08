# Acceptance Contract

Goal: <one-sentence goal>

## Done when

Each item names the check that proves it. The evaluator runs these checks itself.

1. <outcome>. Check: `<command>` -> <expected result>
2. <outcome>. Check: `<command>` -> <expected result>

## Never touch

- `main` / `master` branch on any remote (no push, no merge, no force)
- Production systems, deploys, and package publishing
- Real secrets, `.env` files, and production credentials
- Billing, payments, and paid APIs
- <project-specific file, folder, or system>

## Human steps

These are done by a person after the run. They are listed in the evidence report, never attempted by agents.

- <merge, deploy, keys, payments, or "none">

## Assumptions

- <assumption made during validation>

## Approval

Approved by: <name>
Date: <YYYY-MM-DD>

After approval this file is locked. Its sha256 lives in `.goal/contract.lock`. Any edit invalidates verification.
