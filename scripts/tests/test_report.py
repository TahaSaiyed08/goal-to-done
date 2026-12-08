#!/usr/bin/env python3
"""
test_report.py -- Tests for scripts/report.py

Checks:
  1. report.py writes valid HTML to the output path
  2. Every contract item is listed in the HTML
  3. Text is HTML-escaped (no raw < or > from user content)
  4. Nothing loads from the internet (no http/https src or href attributes)
  5. Before and After columns are present in the report
  6. When an item already passed before the build, the report says so

Run: python scripts/tests/test_report.py
"""

import os
import sys
import tempfile
import html as html_module

# Resolve repo root so we can import report.py from anywhere
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_HERE))
sys.path.insert(0, os.path.join(_REPO_ROOT, "scripts"))

import report  # noqa: E402  (import after path manipulation)

PASS = 0
FAIL = 0


def _pass(name):
    global PASS
    print(f"[PASS] {name}")
    PASS += 1


def _fail(name, detail=""):
    global FAIL
    msg = f"[FAIL] {name}"
    if detail:
        msg += f"\n       {detail}"
    print(msg, file=sys.stderr)
    FAIL += 1


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

CONTRACT_TEXT = """\
# Acceptance Contract

Goal: Test goal with <special> & characters.

## Done when

1. The first item passes. Check: true -> exit 0.
2. The second item passes after build. Check: true -> exit 0.
3. The third item already passed before the build. Check: true -> exit 0.

## Assumptions

- Docs only.
"""

BASELINE_TEXT = """\
# Baseline

Result: 1 of 3 items DONE (baseline before first build)

## Contract items

| # | Criterion | Status | Proof |
|---|-----------|--------|-------|
| 1 | The first item passes. | NOT VERIFIED | check not run |
| 2 | The second item passes after build. | NOT VERIFIED | check not run |
| 3 | The third item already passed before the build. | DONE | true -> exit 0 |

Captured before any builder call.
"""

EVIDENCE_TEXT = """\
# Evidence Report

Goal: Test goal with <special> & characters.
Result: 2 of 3 items DONE

## Contract items

| # | Criterion | Before | After | Proof |
|---|-----------|--------|-------|-------|
| 1 | The first item passes. | NOT VERIFIED | DONE | true -> exit 0 |
| 2 | The second item passes after build. | NOT VERIFIED | NOT VERIFIED | check failed |
| 3 | The third item already passed before the build. | ALREADY PASSED | ALREADY PASSED | already passed before build |
"""

EVIDENCE_TEXT_OLD_FORMAT = """\
# Evidence Report

Result: 1 of 3 items DONE

## Contract items

| # | Criterion | Status | Proof |
|---|-----------|--------|-------|
| 1 | The first item passes. | DONE | true -> exit 0 |
| 2 | The second item passes after build. | NOT VERIFIED | check failed |
| 3 | The third item. | NOT VERIFIED | not checked |
"""


def _generate_html(contract=CONTRACT_TEXT, baseline=BASELINE_TEXT, evidence=EVIDENCE_TEXT):
    """Call build_html and return the result."""
    return report.build_html(contract, baseline, evidence)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_writes_valid_html_file():
    """report.py writes a file containing an <html tag to the given output path."""
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = os.path.join(tmpdir, "REPORT.html")
        # Simulate CLI invocation via main() with sys.argv
        contract_path = os.path.join(tmpdir, "CONTRACT.md")
        baseline_path = os.path.join(tmpdir, "BASELINE.md")
        evidence_path = os.path.join(tmpdir, "EVIDENCE.md")

        with open(contract_path, "w", encoding="utf-8") as f:
            f.write(CONTRACT_TEXT)
        with open(baseline_path, "w", encoding="utf-8") as f:
            f.write(BASELINE_TEXT)
        with open(evidence_path, "w", encoding="utf-8") as f:
            f.write(EVIDENCE_TEXT)

        old_argv = sys.argv[:]
        sys.argv = ["report.py", contract_path, baseline_path, evidence_path, out_path]
        try:
            report.main()
        except SystemExit as e:
            if e.code != 0:
                _fail("writes_valid_html_file: main() exited non-zero", str(e.code))
                return
        finally:
            sys.argv = old_argv

        if not os.path.isfile(out_path):
            _fail("writes_valid_html_file: output file not created")
            return

        content = open(out_path, encoding="utf-8").read()
        if "<html" in content.lower():
            _pass("writes_valid_html_file: file exists and contains <html tag")
        else:
            _fail("writes_valid_html_file: file missing <html tag", content[:200])


def test_all_contract_items_listed():
    """Every contract item text appears in the HTML output."""
    content = _generate_html()
    items = report.extract_contract_items(CONTRACT_TEXT)
    if not items:
        _fail("all_contract_items_listed: no items extracted from contract")
        return
    all_ok = True
    for num, text in items:
        # The text will be HTML-escaped in the output
        escaped = html_module.escape(text)
        if escaped not in content:
            _fail(f"all_contract_items_listed: item {num} text not found in HTML", f"Looking for: {escaped!r}")
            all_ok = False
    if all_ok:
        _pass(f"all_contract_items_listed: all {len(items)} items present")


def test_html_escaped_content():
    """User content with < > & is HTML-escaped; raw angle brackets from content do not appear unescaped."""
    # The goal contains '<special>' which must be escaped to &lt;special&gt;
    content = _generate_html()
    # The raw string '<special>' should not appear literally in the output
    # (it appears only as &lt;special&gt;)
    if "<special>" in content:
        _fail("html_escaped_content: raw <special> found in HTML output (not escaped)")
    else:
        _pass("html_escaped_content: <special> is properly escaped")

    if "&amp;" in content or "&lt;" in content or "&gt;" in content:
        _pass("html_escaped_content: HTML entities present (escaping working)")
    else:
        # The goal has &, which should be &amp;
        _fail("html_escaped_content: no HTML entities found, escaping may be broken")


def test_no_internet_loads():
    """The HTML output must not contain src= or href= pointing to http/https URLs."""
    content = _generate_html()
    import re
    # Find all src= and href= attribute values
    matches = re.findall(r'(?:src|href)\s*=\s*["\']([^"\']*)["\']', content, re.IGNORECASE)
    bad = [m for m in matches if m.startswith("http://") or m.startswith("https://")]
    if bad:
        _fail("no_internet_loads: found external src/href", str(bad))
    else:
        _pass("no_internet_loads: no external src/href attributes found")


def test_before_after_columns_present():
    """The HTML table has both a 'Before' and an 'After' column header."""
    content = _generate_html()
    if "<th>Before</th>" in content or ">Before<" in content:
        _pass("before_after_columns: 'Before' column header present")
    else:
        _fail("before_after_columns: 'Before' column header NOT found in HTML")

    if "<th>After</th>" in content or ">After<" in content:
        _pass("before_after_columns: 'After' column header present")
    else:
        _fail("before_after_columns: 'After' column header NOT found in HTML")


def test_before_after_values_in_rows():
    """The Before and After status values from EVIDENCE.md appear in the rows."""
    content = _generate_html()

    # Item 1: Before=NOT VERIFIED, After=DONE
    if "NOT VERIFIED" in content:
        _pass("before_after_values: NOT VERIFIED status appears in table")
    else:
        _fail("before_after_values: NOT VERIFIED not found in HTML")

    if "DONE" in content:
        _pass("before_after_values: DONE status appears in table")
    else:
        _fail("before_after_values: DONE not found in HTML")


def test_already_passed_note():
    """When an item already passed before the build (ALREADY PASSED in Before), the report says so."""
    content = _generate_html()
    # Item 3 has Before=ALREADY PASSED; the report should indicate this
    if "already passed" in content.lower():
        _pass("already_passed_note: 'already passed' phrase present for pre-passing items")
    else:
        _fail("already_passed_note: no 'already passed' note found for item 3 (ALREADY PASSED)")


def test_baseline_before_fallback():
    """When evidence has no Before column (old format), baseline table data is used for Before."""
    content = report.build_html(CONTRACT_TEXT, BASELINE_TEXT, EVIDENCE_TEXT_OLD_FORMAT)
    # Baseline has item 3 as DONE; it should appear as Before status even in old-format evidence
    if "Before" in content:
        _pass("baseline_before_fallback: Before column present even with old-format evidence")
    else:
        _fail("baseline_before_fallback: Before column missing with old-format evidence")

    # The baseline shows item 3 as DONE; it should appear somewhere as a Before value
    if "DONE" in content:
        _pass("baseline_before_fallback: DONE from baseline appears in report")
    else:
        _fail("baseline_before_fallback: DONE from baseline not found in report")


def test_missing_evidence_file():
    """report.py handles a missing evidence file gracefully (no crash, still writes HTML)."""
    content = report.build_html(CONTRACT_TEXT, BASELINE_TEXT, "")
    if "<html" in content.lower():
        _pass("missing_evidence_file: HTML still generated when evidence is empty")
    else:
        _fail("missing_evidence_file: no HTML generated when evidence is empty")


def test_missing_baseline_file():
    """report.py handles a missing baseline file gracefully."""
    content = report.build_html(CONTRACT_TEXT, "", EVIDENCE_TEXT)
    if "<html" in content.lower():
        _pass("missing_baseline_file: HTML still generated when baseline is empty")
    else:
        _fail("missing_baseline_file: no HTML generated when baseline is empty")

    # Before column should still be present even without baseline
    if "Before" in content:
        _pass("missing_baseline_file: Before column still present without baseline")
    else:
        _fail("missing_baseline_file: Before column missing without baseline")


def test_extract_evidence_rows_new_format():
    """extract_evidence_rows correctly parses new Before/After format."""
    rows = report.extract_evidence_rows(EVIDENCE_TEXT)
    if 1 in rows:
        before, after, proof = rows[1]
        if before == "NOT VERIFIED" and after == "DONE":
            _pass("extract_evidence_rows_new_format: item 1 parsed correctly")
        else:
            _fail("extract_evidence_rows_new_format: item 1 wrong",
                  f"got before={before!r} after={after!r}")
    else:
        _fail("extract_evidence_rows_new_format: item 1 not found in rows")

    if 3 in rows:
        before, after, proof = rows[3]
        if "ALREADY PASSED" in before.upper():
            _pass("extract_evidence_rows_new_format: item 3 Before=ALREADY PASSED")
        else:
            _fail("extract_evidence_rows_new_format: item 3 Before not ALREADY PASSED", f"got {before!r}")
    else:
        _fail("extract_evidence_rows_new_format: item 3 not found in rows")


def test_extract_evidence_rows_old_format():
    """extract_evidence_rows correctly parses old Status format (no Before column)."""
    rows = report.extract_evidence_rows(EVIDENCE_TEXT_OLD_FORMAT)
    if 1 in rows:
        before, after, proof = rows[1]
        if after == "DONE" and before == "":
            _pass("extract_evidence_rows_old_format: item 1 parsed correctly (before empty, after=DONE)")
        else:
            _fail("extract_evidence_rows_old_format: item 1 wrong",
                  f"got before={before!r} after={after!r}")
    else:
        _fail("extract_evidence_rows_old_format: item 1 not found")


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=== test_report.py ===\n")

    test_writes_valid_html_file()
    test_all_contract_items_listed()
    test_html_escaped_content()
    test_no_internet_loads()
    test_before_after_columns_present()
    test_before_after_values_in_rows()
    test_already_passed_note()
    test_baseline_before_fallback()
    test_missing_evidence_file()
    test_missing_baseline_file()
    test_extract_evidence_rows_new_format()
    test_extract_evidence_rows_old_format()

    print(f"\n{PASS} passed, {FAIL} failed")
    sys.exit(0 if FAIL == 0 else 1)
