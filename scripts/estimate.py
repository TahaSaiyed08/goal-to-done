"""
estimate.py -- read a contract file and print a rough cost estimate.

Usage:
    python scripts/estimate.py <contract-file>

Output (one line per estimate band):
    Estimated build: N–M sessions, P–Q minutes
"""

import re
import sys


# Rough heuristics
# Each contract "Done when" item is assumed to need 1 builder session.
# Two live runs averaged about 2 and 5 minutes per session.
_MINUTES_LOW_PER_SESSION = 2
_MINUTES_HIGH_PER_SESSION = 6


def count_contract_items(text: str) -> int:
    """Return the number of numbered items in the 'Done when' section."""
    in_section = False
    count = 0
    for line in text.splitlines():
        stripped = line.strip()
        if re.match(r"^##\s+Done when", stripped, re.IGNORECASE):
            in_section = True
            continue
        if in_section and re.match(r"^##", stripped):
            break
        if in_section and re.match(r"^\d+\.", stripped):
            count += 1
    return count


def estimate(contract_path: str) -> str:
    """Return a one-line estimate string for the given contract file."""
    with open(contract_path, encoding="utf-8") as fh:
        text = fh.read()

    items = count_contract_items(text)
    if items == 0:
        items = 1  # fall back to at least 1 session

    sessions_low = items
    sessions_high = items + max(1, items // 2)

    minutes_low = sessions_low * _MINUTES_LOW_PER_SESSION
    minutes_high = sessions_high * _MINUTES_HIGH_PER_SESSION

    return (
        f"Estimated build: {sessions_low}–{sessions_high} sessions, "
        f"{minutes_low}–{minutes_high} minutes"
    )


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/estimate.py <contract-file>", file=sys.stderr)
        sys.exit(1)

    contract_path = sys.argv[1]
    try:
        line = estimate(contract_path)
    except FileNotFoundError:
        print(f"Error: file not found: {contract_path}", file=sys.stderr)
        sys.exit(1)

    print(line)


if __name__ == "__main__":
    main()
