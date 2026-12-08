"""
check_readme.py - Verify README.md meets contract item 7 requirements.

Checks:
  1. README has a '## Quickstart' section before '## Install'
  2. The Quickstart section has exactly 3 numbered steps
  3. There is a 'what is different' paragraph that mentions 'define-done' and 'build-it'

Usage: python scripts/tests/check_readme.py README.md
Exit 0 on success, 1 on failure.
"""

import sys
import re


def fail(msg):
    print("FAIL:", msg)
    sys.exit(1)


def main():
    if len(sys.argv) < 2:
        fail("Usage: check_readme.py <path-to-README.md>")

    path = sys.argv[1]
    try:
        with open(path, encoding="utf-8") as f:
            content = f.read()
    except OSError as e:
        fail(f"Cannot read {path}: {e}")

    lines = content.splitlines()

    # Find positions of ## Quickstart and ## Install (any heading starting with ## Install)
    quickstart_line = None
    install_line = None

    for i, line in enumerate(lines):
        stripped = line.strip()
        if re.match(r'^##\s+Quickstart\s*$', stripped):
            quickstart_line = i
        if re.match(r'^##\s+Install', stripped):
            if install_line is None:
                install_line = i

    # Check 1: ## Quickstart exists
    if quickstart_line is None:
        fail("README does not contain a '## Quickstart' section")

    # Check 2: ## Install exists
    if install_line is None:
        fail("README does not contain a '## Install' section")

    # Check 3: ## Quickstart appears before ## Install
    if quickstart_line >= install_line:
        fail(
            f"'## Quickstart' (line {quickstart_line + 1}) must appear before "
            f"'## Install' (line {install_line + 1})"
        )

    # Check 4: Quickstart section has exactly 3 numbered steps
    # Collect lines between ## Quickstart and the next ## heading
    quickstart_body = []
    for i in range(quickstart_line + 1, len(lines)):
        if re.match(r'^##\s+', lines[i].strip()):
            break
        quickstart_body.append(lines[i])

    # Count numbered list items: lines starting with "1.", "2.", "3.", etc.
    numbered_steps = [
        l for l in quickstart_body if re.match(r'^\s*\d+\.\s+\S', l)
    ]
    if len(numbered_steps) != 3:
        fail(
            f"Quickstart section must have exactly 3 numbered steps, "
            f"found {len(numbered_steps)}: {numbered_steps}"
        )

    # Check 5: 'what is different' paragraph mentions 'define-done' and 'build-it'
    # Find a heading or paragraph containing 'what is different' (case-insensitive)
    content_lower = content.lower()
    if "what is different" not in content_lower:
        fail("README does not contain a 'what is different' paragraph or heading")

    # Find the section with 'what is different' and check for define-done and build-it
    # Locate the heading line
    what_line = None
    for i, line in enumerate(lines):
        if "what is different" in line.lower():
            what_line = i
            break

    # Collect that section's text (up to next ## heading or end of file)
    section_lines = []
    for i in range(what_line, len(lines)):
        if i > what_line and re.match(r'^##\s+', lines[i].strip()):
            break
        section_lines.append(lines[i])

    section_text = " ".join(section_lines).lower()

    if "define-done" not in section_text:
        fail("The 'what is different' section must mention 'define-done'")

    if "build-it" not in section_text:
        fail("The 'what is different' section must mention 'build-it'")

    print("OK: README passes all checks")
    print(f"  - '## Quickstart' found at line {quickstart_line + 1}")
    print(f"  - '## Install' found at line {install_line + 1} (after Quickstart)")
    print(f"  - Quickstart has {len(numbered_steps)} numbered steps")
    print(f"  - 'what is different' section mentions 'define-done' and 'build-it'")
    sys.exit(0)


if __name__ == "__main__":
    main()
