"""Tests of the audit `writing`: a line with an em-dash is a finding, with its path relative to the folder."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from lib.audits.writing import AUDIT_NAME, EM_DASH, writing_findings

# CORE - TESTS ---------------------------------------------------------------- #


class WritingTest(unittest.TestCase):
    def test_a_line_with_an_em_dash_is_found_and_a_clean_one_is_not(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "docs").mkdir()
            dirty, clean = folder / "docs" / "dirty.md", folder / "clean.md"
            dirty.write_text(f"fine\none {EM_DASH} two\n", encoding="utf-8")
            clean.write_text("one - two\n", encoding="utf-8")
            findings = writing_findings([dirty, clean], folder)
        self.assertEqual([(finding.audit, finding.path, finding.line) for finding in findings], [(AUDIT_NAME, "docs/dirty.md", 2)])


if __name__ == "__main__":
    unittest.main()
