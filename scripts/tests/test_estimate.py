"""
test_estimate.py -- unit tests for scripts/estimate.py

Run:
    python scripts/tests/test_estimate.py
"""

import os
import sys
import tempfile
import unittest

# Allow importing estimate from scripts/ regardless of cwd
_SCRIPTS_DIR = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.abspath(_SCRIPTS_DIR))

from estimate import count_contract_items, estimate  # noqa: E402


_SAMPLE_CONTRACT = """\
# Acceptance Contract

Goal: example goal.

## Done when

1. First item. Check: `some check` -> exit 0.
2. Second item. Check: `other check` -> exit 0.
3. Third item. Check: `third check` -> exit 0.

## Never touch

- main branch
"""

_EMPTY_SECTION_CONTRACT = """\
# Acceptance Contract

## Done when

## Never touch

- main
"""

_NO_SECTION_CONTRACT = """\
# Acceptance Contract

No done-when section here.
"""


class TestCountContractItems(unittest.TestCase):
    def test_counts_numbered_items(self):
        self.assertEqual(count_contract_items(_SAMPLE_CONTRACT), 3)

    def test_empty_section_returns_zero(self):
        self.assertEqual(count_contract_items(_EMPTY_SECTION_CONTRACT), 0)

    def test_no_section_returns_zero(self):
        self.assertEqual(count_contract_items(_NO_SECTION_CONTRACT), 0)


class TestEstimate(unittest.TestCase):
    def _write_tmp(self, content: str) -> str:
        fh = tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        )
        fh.write(content)
        fh.close()
        return fh.name

    def test_output_contains_session_word(self):
        path = self._write_tmp(_SAMPLE_CONTRACT)
        try:
            result = estimate(path)
            self.assertIn("session", result)
        finally:
            os.unlink(path)

    def test_output_contains_minute_word(self):
        path = self._write_tmp(_SAMPLE_CONTRACT)
        try:
            result = estimate(path)
            self.assertIn("minute", result)
        finally:
            os.unlink(path)

    def test_output_contains_numbers(self):
        import re
        path = self._write_tmp(_SAMPLE_CONTRACT)
        try:
            result = estimate(path)
            self.assertTrue(
                re.search(r"\d+", result),
                f"No digits found in output: {result!r}",
            )
        finally:
            os.unlink(path)

    def test_output_matches_grep_pattern(self):
        """Verify the output satisfies the contract verify grep pattern."""
        import re
        path = self._write_tmp(_SAMPLE_CONTRACT)
        try:
            result = estimate(path)
            self.assertTrue(
                re.search(r"[0-9]+ (session|minute)", result),
                f"Output does not match grep pattern: {result!r}",
            )
        finally:
            os.unlink(path)

    def test_fallback_when_no_items(self):
        """A contract with no items should still produce a valid estimate."""
        import re
        path = self._write_tmp(_NO_SECTION_CONTRACT)
        try:
            result = estimate(path)
            self.assertTrue(
                re.search(r"[0-9]+ (session|minute)", result),
                f"Fallback output does not match pattern: {result!r}",
            )
        finally:
            os.unlink(path)

    def test_sessions_scale_with_item_count(self):
        """More items → higher session numbers."""
        big_contract = "## Done when\n\n" + "\n".join(
            f"{i}. Item {i}." for i in range(1, 11)
        )
        small_contract = "## Done when\n\n1. Only item."
        path_big = self._write_tmp(big_contract)
        path_small = self._write_tmp(small_contract)
        try:
            import re

            def extract_first_number(s):
                m = re.search(r"(\d+)", s)
                return int(m.group(1)) if m else 0

            big_result = estimate(path_big)
            small_result = estimate(path_small)
            self.assertGreater(
                extract_first_number(big_result),
                extract_first_number(small_result),
            )
        finally:
            os.unlink(path_big)
            os.unlink(path_small)

    def test_file_not_found_raises(self):
        with self.assertRaises(FileNotFoundError):
            estimate("/nonexistent/path/contract.md")


if __name__ == "__main__":
    unittest.main(verbosity=2)
