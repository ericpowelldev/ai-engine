"""Tests of the amendment of the skill `entry` and of the skill `measure-loads` that it names, wired in a temporary profile with a fixture module that brings the amended skill, with the feature `budgets` on and off."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import AMENDED_SKILL_BODY, LoadedModule, TemporaryWiring, agent_module_folder, files_under, stock_brand, wire_temporary_profile, wired_skill_text, write_skill_module
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
BRAND = stock_brand()
AMENDED_SKILL = "entry"
PART = "Size of a draft"
MEASURING_SKILL = "measure-loads"
SCRIPT = "loads"

# CORE - TESTS ---------------------------------------------------------------- #


class EntryAmendmentTest(unittest.TestCase):
    def wire(self, budgets: bool) -> TemporaryWiring:
        """Wire a profile with this module, its feature `budgets` on or off, a fixture module that brings the amended skill, and the agent module of the brand."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        modules = [
            LoadedModule(MODULE_FOLDER, options={"features": {"budgets": budgets}}),
            LoadedModule(write_skill_module(root / "fixtures" / "bakery-day", AMENDED_SKILL, PART)),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        return wire_temporary_profile(root / "profile", BRAND, modules)

    def test_with_the_budgets_the_amended_skill_names_the_measuring_skill_which_has_its_script_line(self) -> None:
        wiring = self.wire(budgets=True)
        self.assertEqual(wiring.result.issues.as_dicts(), [])
        text = wired_skill_text(wiring.result, AMENDED_SKILL)
        self.assertLess(text.index(AMENDED_SKILL_BODY), text.index(MEASURING_SKILL))
        line = run_line(str(wiring.engine), wiring.wired_folder, MODULE_FOLDER, SCRIPT)
        self.assertIn(f"`{line}`", wired_skill_text(wiring.result, MEASURING_SKILL))

    def test_without_the_budgets_the_amended_skill_keeps_its_own_text_and_there_is_no_measuring_skill(self) -> None:
        wiring = self.wire(budgets=False)
        self.assertEqual(wiring.result.issues.as_dicts(), [])
        text = wired_skill_text(wiring.result, AMENDED_SKILL)
        self.assertIn(AMENDED_SKILL_BODY, text)
        self.assertNotIn(MEASURING_SKILL, text)
        self.assertFalse([path for path in files_under(wiring.wired_folder) if MEASURING_SKILL in path])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
