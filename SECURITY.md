# Security policy

## Reporting a vulnerability

Please report security issues privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue.

Include what you ran, what happened, and how to reproduce it. A bypass of the safety hook (a way for an agent to push, deploy, or edit a locked contract) counts as a security issue.

You should get a first reply within 7 days.

## Scope

The safety hook (`hooks/hooks.json`, `scripts/guard.py`, `scripts/guard.sh`) matches commands as written. It is a guard rail, not a sandbox, and known limits are described in the README. Reports that show a realistic bypass are still welcome.

## Supported versions

Only the latest release gets fixes.
