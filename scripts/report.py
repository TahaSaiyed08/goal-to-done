#!/usr/bin/env python3
"""
report.py -- Generate a self-contained HTML proof page from contract, baseline, and evidence.

Usage:
    python scripts/report.py CONTRACT.md BASELINE.md EVIDENCE.md OUTPUT.html

All user content is HTML-escaped. No external resources are loaded.
"""

import sys
import os
import html
import re
from datetime import datetime, timezone


def read_file(path):
    """Read a file and return its contents, or an empty string if it does not exist."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except (OSError, IOError):
        return ""


def extract_contract_items(contract_text):
    """Return a list of (number, text) for each numbered done-when item."""
    items = []
    in_done_when = False
    item_pattern = re.compile(r"^(\d+)\.\s+(.+)")
    for line in contract_text.splitlines():
        if re.match(r"^##\s+Done when", line):
            in_done_when = True
            continue
        if in_done_when and re.match(r"^##\s+", line):
            break
        if in_done_when:
            m = item_pattern.match(line.strip())
            if m:
                items.append((int(m.group(1)), m.group(2)))
    return items


def extract_evidence_rows(evidence_text):
    """
    Parse the contract-items table in EVIDENCE.md.
    Returns a dict mapping item number -> (before_status, after_status, proof).

    Supports both old-style (# | Criterion | Status | Proof) and
    new-style (# | Criterion | Before | After | Proof) tables.
    """
    rows = {}
    in_table = False
    has_before_after = False
    for line in evidence_text.splitlines():
        line = line.strip()
        if line.startswith("| #") and "Criterion" in line:
            in_table = True
            has_before_after = "Before" in line and "After" in line
            continue
        if in_table and line.startswith("|---"):
            continue
        if in_table and line.startswith("|"):
            parts = split_row(line)
            if len(parts) >= 3:
                try:
                    num = int(parts[0])
                    if has_before_after and len(parts) >= 5:
                        # # | Criterion | Before | After | Proof
                        before_status = parts[2] if len(parts) > 2 else ""
                        after_status = parts[3] if len(parts) > 3 else ""
                        proof = parts[4] if len(parts) > 4 else ""
                    else:
                        # # | Criterion | Status | Proof (old format)
                        before_status = ""
                        after_status = parts[2] if len(parts) > 2 else ""
                        proof = parts[3] if len(parts) > 3 else ""
                    rows[num] = (before_status, after_status, proof)
                except (ValueError, IndexError):
                    pass
        elif in_table and not line.startswith("|"):
            break
    return rows


def split_row(line):
    """Split a markdown table row into cells, keeping escaped pipes inside a cell."""
    cells = re.split(r"(?<!\\)\|", line.strip("|"))
    return [c.strip().replace("\\|", "|") for c in cells]


def extract_baseline_rows(baseline_text):
    """
    Parse the contract-items table in BASELINE.md (if present).
    Returns a dict mapping item number -> status string.
    """
    rows = {}
    in_table = False
    for line in baseline_text.splitlines():
        line = line.strip()
        if line.startswith("| #") and "Criterion" in line:
            in_table = True
            continue
        if in_table and line.startswith("|---"):
            continue
        if in_table and line.startswith("|"):
            parts = split_row(line)
            if len(parts) >= 3:
                try:
                    num = int(parts[0])
                    status = parts[2] if len(parts) > 2 else ""
                    rows[num] = status
                except (ValueError, IndexError):
                    pass
        elif in_table and not line.startswith("|"):
            break
    # The runner saves raw evaluator output: "ITEM 1: PASS|FAIL|HUMAN".
    words = {"PASS": "ALREADY PASSED", "FAIL": "NOT VERIFIED", "HUMAN": "NOT VERIFIED"}
    for num, status in re.findall(r"^\s*ITEM\s+(\d+):\s*(PASS|FAIL|HUMAN)\b", baseline_text, re.MULTILINE):
        rows.setdefault(int(num), words[status])
    return rows


def extract_result(text):
    """Extract the Result: line from an evidence or baseline file."""
    for line in text.splitlines():
        if line.strip().startswith("Result:"):
            return line.strip()[len("Result:"):].strip()
    return ""


def extract_goal(contract_text):
    """Extract the Goal: line from the contract."""
    for line in contract_text.splitlines():
        if line.strip().startswith("Goal:"):
            return line.strip()[len("Goal:"):].strip()
    return ""


def status_class(status):
    """Return a CSS class name for a status string."""
    s = status.upper()
    if "DONE" in s:
        return "done"
    if "NOT VERIFIED" in s or "FAIL" in s or "BLOCKED" in s:
        return "fail"
    return "unknown"


def build_html(contract_text, baseline_text, evidence_text):
    """Return a complete, self-contained HTML string."""
    goal = extract_goal(contract_text)
    contract_items = extract_contract_items(contract_text)
    evidence_rows = extract_evidence_rows(evidence_text)
    baseline_rows = extract_baseline_rows(baseline_text)
    baseline_result = extract_result(baseline_text)
    if not baseline_result and baseline_rows:
        passed = sum(1 for s in baseline_rows.values() if s == "ALREADY PASSED")
        baseline_result = f"{passed} of {len(contract_items)} items passed before the build"
    evidence_result = extract_result(evidence_text)
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # Build the contract items table rows with Before and After columns
    item_rows_html = []
    for num, text in contract_items:
        ev_before, ev_after, ev_proof = evidence_rows.get(num, ("", "", ""))

        # Determine Before status: prefer evidence Before column, fall back to baseline table, then unknown
        if ev_before:
            before_status = ev_before
        elif num in baseline_rows and baseline_rows[num]:
            before_status = baseline_rows[num]
        else:
            before_status = "Not captured"

        # Determine After status
        after_status = ev_after if ev_after else "Not evaluated"

        # Check if item already passed before the build
        already_passed = "ALREADY PASSED" in before_status.upper() or (
            "DONE" in before_status.upper() and "DONE" in after_status.upper()
        )

        before_css = status_class(before_status)
        after_css = status_class(after_status)

        already_note = ""
        if already_passed:
            already_note = ' <span class="already-passed">(already passed before build)</span>'

        item_rows_html.append(
            "<tr>"
            f'<td class="num">{num}</td>'
            f'<td class="criterion">{html.escape(text)}</td>'
            f'<td class="status {before_css}">{html.escape(before_status)}</td>'
            f'<td class="status {after_css}">{html.escape(after_status)}{already_note}</td>'
            f'<td class="proof">{html.escape(ev_proof)}</td>'
            "</tr>"
        )

    items_html = "\n".join(item_rows_html)
    if not items_html:
        items_html = '<tr><td colspan="5">No contract items found.</td></tr>'

    baseline_html = html.escape(baseline_result) if baseline_result else "Not captured"
    evidence_html = html.escape(evidence_result) if evidence_result else "Not available"

    # Encode the raw markdown sections for the detail view (HTML-escaped, no external load)
    baseline_raw = html.escape(baseline_text) if baseline_text else "(file not found)"
    evidence_raw = html.escape(evidence_text) if evidence_text else "(file not found)"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Goal-to-Done Report</title>
<style>
  body {{
    font-family: system-ui, -apple-system, sans-serif;
    max-width: 1000px;
    margin: 2em auto;
    padding: 0 1em;
    background: #fff;
    color: #111;
    line-height: 1.5;
  }}
  h1 {{ font-size: 1.6em; margin-bottom: 0.2em; }}
  h2 {{ font-size: 1.2em; margin-top: 2em; border-bottom: 1px solid #ddd; padding-bottom: 0.3em; }}
  .meta {{ color: #555; font-size: 0.9em; margin-bottom: 1.5em; }}
  table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
  th, td {{ border: 1px solid #ccc; padding: 0.5em 0.75em; text-align: left; vertical-align: top; }}
  th {{ background: #f5f5f5; font-weight: 600; }}
  td.num {{ width: 2.5em; text-align: center; }}
  td.criterion {{ width: 35%; }}
  td {{ overflow-wrap: anywhere; }}
  td.status {{ width: 10em; font-weight: 600; }}
  td.done {{ color: #1a7a2e; }}
  td.fail {{ color: #c0392b; }}
  td.unknown {{ color: #666; }}
  .already-passed {{ font-weight: normal; font-style: italic; color: #1a7a2e; font-size: 0.85em; }}
  .summary-box {{
    background: #f9f9f9;
    border: 1px solid #ddd;
    border-radius: 4px;
    padding: 1em 1.25em;
    margin-bottom: 1.5em;
  }}
  .summary-box p {{ margin: 0.3em 0; }}
  details {{ margin-top: 1.5em; }}
  summary {{ cursor: pointer; font-weight: 600; color: #333; }}
  pre {{
    background: #f4f4f4;
    border: 1px solid #e0e0e0;
    border-radius: 3px;
    padding: 1em;
    overflow-x: auto;
    white-space: pre-wrap;
    word-break: break-word;
    font-size: 0.85em;
  }}
  .label {{ font-weight: 600; }}
</style>
</head>
<body>
<h1>Goal-to-Done Report</h1>
<div class="meta">Generated: {generated}</div>

<div class="summary-box">
  <p><span class="label">Goal:</span> {html.escape(goal) if goal else "(not found)"}</p>
  <p><span class="label">Before (baseline):</span> {baseline_html}</p>
  <p><span class="label">After (evidence):</span> {evidence_html}</p>
</div>

<h2>Contract Items</h2>
<table>
  <thead>
    <tr>
      <th>#</th>
      <th>Criterion</th>
      <th>Before</th>
      <th>After</th>
      <th>Proof</th>
    </tr>
  </thead>
  <tbody>
{items_html}
  </tbody>
</table>

<h2>Raw Files</h2>

<details>
  <summary>Baseline (before build)</summary>
  <pre>{baseline_raw}</pre>
</details>

<details>
  <summary>Evidence (after build)</summary>
  <pre>{evidence_raw}</pre>
</details>

</body>
</html>
"""


def main():
    if len(sys.argv) != 5:
        print(
            "Usage: python scripts/report.py CONTRACT.md BASELINE.md EVIDENCE.md OUTPUT.html",
            file=sys.stderr,
        )
        sys.exit(1)

    contract_path = sys.argv[1]
    baseline_path = sys.argv[2]
    evidence_path = sys.argv[3]
    output_path = sys.argv[4]

    contract_text = read_file(contract_path)
    if not contract_text:
        print(f"Error: could not read contract file: {contract_path}", file=sys.stderr)
        sys.exit(1)

    baseline_text = read_file(baseline_path)
    evidence_text = read_file(evidence_path)

    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    html_content = build_html(contract_text, baseline_text, evidence_text)

    with open(output_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html_content)

    print(f"Report written to {output_path}")


if __name__ == "__main__":
    main()
