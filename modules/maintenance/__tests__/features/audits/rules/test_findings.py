"""Tests of a finding's line."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

findings = import_module_file(RULES_FOLDER / "findings.py")

# CORE - FINDINGS ---------------------------------------------------------------- #


class RenderFindingTest(unittest.TestCase):
    def test_the_place_shows_the_line_only_with_a_path(self) -> None:
        self.assertEqual(findings.render_finding(findings.Finding("layout", "a.md", 3, "bad")), "layout: a.md:3: bad")
        self.assertEqual(findings.render_finding(findings.Finding("layout", "a.md", 0, "bad")), "layout: a.md: bad")
        self.assertEqual(findings.render_finding(findings.Finding("layout", "", 4, "bad")), "layout: bad")


if __name__ == "__main__":
    unittest.main()
