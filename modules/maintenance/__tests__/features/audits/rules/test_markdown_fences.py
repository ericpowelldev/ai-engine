"""Tests of the audit `markdown_fences`: only a fence that opens after indentation is a finding, and lines inside an open fence are never fences."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

markdown_fences = import_module_file(RULES_FOLDER / "markdown_fences.py")

# CONSTANTS ---------------------------------------------------------------- #

FENCE = "`" * 3
DOCUMENT = ["- Step:", "", f"  {FENCE}", "  indented", f"  {FENCE}", "", "`" * 4, f"  {FENCE}", "`" * 4]

# CORE - TESTS ---------------------------------------------------------------- #


class MarkdownFencesTest(unittest.TestCase):
    def test_only_the_indented_opening_fence_is_found_and_nothing_inside_a_longer_fence(self) -> None:
        self.assertEqual(markdown_fences.indented_fences(DOCUMENT), [3])

    def test_the_finding_names_the_file_relative_to_the_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            path = folder / "a.md"
            path.write_text("\n".join(DOCUMENT) + "\n", encoding="utf-8")
            findings = markdown_fences.markdown_fence_findings([path], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("a.md", 3)])
        self.assertIn("indented", findings[0].message.split("before the line")[1])


if __name__ == "__main__":
    unittest.main()
