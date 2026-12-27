"""Tests of the amendment of the skill `wrap` that the module authoring brings, wired in a temporary profile with a fixture module that brings the amended skill."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import AMENDED_SKILL_BODY, amendment_added_text, stock_brand, wire_with_skill, wired_skill_text
from baseline.features.wiring.wire_profile import WireProfileResult

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
AMENDMENT = MODULE_FOLDER / "content" / "amendments" / "wrap.md"
SKILL = "wrap"
PART = "Report"

# CORE - TESTS ---------------------------------------------------------------- #


class WrapAmendmentTest(unittest.TestCase):
    def wire(self, brings_skill: bool) -> WireProfileResult:
        """Wire a profile with this module, the agent module of the brand, and a fixture module that brings the amended skill or not."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return wire_with_skill(Path(os.path.realpath(temporary.name)), stock_brand(), MODULE_FOLDER, SKILL, PART, brings_skill=brings_skill)

    def test_the_amended_skill_holds_the_lessons_after_its_own_text(self) -> None:
        text = wired_skill_text(self.wire(brings_skill=True), SKILL)
        self.assertLess(text.index(AMENDED_SKILL_BODY), text.index(amendment_added_text(AMENDMENT)))

    def test_without_the_amended_skill_there_is_no_issue(self) -> None:
        self.assertEqual(self.wire(brings_skill=False).issues.as_dicts(), [])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
