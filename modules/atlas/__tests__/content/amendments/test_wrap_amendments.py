"""Tests of the amendments of the skills `wrap` and `cold-wrap` that the module atlas brings, wired in a temporary profile with a fixture module that brings the amended skill."""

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
AMENDMENTS = sorted((MODULE_FOLDER / "content" / "amendments").glob("*.md"))
PART = "Records"

# CORE - TESTS ---------------------------------------------------------------- #


class WrapAmendmentsTest(unittest.TestCase):
    def wire(self, target: str, brings_skill: bool) -> WireProfileResult:
        """Wire a profile with this module, the agent module of the brand, and a fixture module that brings the amended skill or not."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return wire_with_skill(Path(os.path.realpath(temporary.name)), stock_brand(), MODULE_FOLDER, target, PART, brings_skill=brings_skill)

    def test_each_amended_skill_holds_the_text_of_its_amendment_after_its_own_text(self) -> None:
        self.assertEqual([path.stem for path in AMENDMENTS], ["cold-wrap", "wrap"])
        for path in AMENDMENTS:
            with self.subTest(amendment=path.stem):
                result = self.wire(path.stem, brings_skill=True)
                self.assertEqual(result.issues.as_dicts(), [])
                text = wired_skill_text(result, path.stem)
                self.assertLess(text.index(AMENDED_SKILL_BODY), text.index(amendment_added_text(path)))

    def test_without_the_amended_skills_there_is_no_issue(self) -> None:
        self.assertEqual(self.wire("wrap", brings_skill=False).issues.as_dicts(), [])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
