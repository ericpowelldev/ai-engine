"""Tests of the module as a whole: the order of the always-on text, and what each feature that is off leaves out of the wired folder."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, instruction_file_name, stock_brand, wire_temporary_profile
from baseline.features.wired_folder.places import read_places
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.file_names import WIRING_LOG_PATH
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "seed-bank"
READER_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "activities" / "wiring" / "shared" / "form-reader"
MODULE_KEY = path_key(MODULE_FOLDER)
BRAND = stock_brand()

INSTRUCTION = "Lend seeds in spring."
GREETING = "Greet each member."
ALWAYS_ON_ACTIVITY = "## global-keep-it-short"
ACTIVITY_SKILL = "## sowing-space-seeds"
OWN_SKILL = "Write the harvest year on each label."
TERM = "- packet: One envelope of seeds."

# CORE - TESTS ---------------------------------------------------------------- #


class FeaturesTest(unittest.TestCase):
    def wire(self, off: Optional[str] = None) -> WireProfileResult:
        """Wire the profile with one feature of this module off, when one is given."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        options = {"features": {off: False}} if off else {}
        modules = [LoadedModule(MODULE_FOLDER, options=options), LoadedModule(FIXTURE_MODULE), LoadedModule(READER_MODULE), LoadedModule(agent_module_folder(BRAND))]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="seeds").result

    def wired_text(self, result: WireProfileResult) -> str:
        """Join every wired file but the wiring's log."""
        wired = result.wired_folder
        return "\n".join((wired / path).read_text(encoding="utf-8") for path in files_under(wired) if path != WIRING_LOG_PATH)

    def own_files(self, result: WireProfileResult) -> set:
        """Name the files that the module wrote in its own folder."""
        folder = result.wired_folder / read_places(result.wired_folder).wired_module_folder(MODULE_KEY)
        return {path.name for path in folder.iterdir()} if folder.is_dir() else set()

    def own_hooks(self, result: WireProfileResult) -> str:
        """Give the hooks of the written settings that run a script of this module."""
        settings = json.loads((result.wired_folder / "settings.json").read_text(encoding="utf-8"))
        found = [hook["command"] for entries in settings.get("hooks", {}).values() for entry in entries for hook in entry["hooks"]]
        return "\n".join(command for command in found if str(MODULE_FOLDER) in command)

    def content_types_found(self, result: WireProfileResult) -> set:
        """Name the content-types that the definitions file holds."""
        data = json.loads((result.wired_folder / read_places(result.wired_folder).wired_module_file(MODULE_KEY, "definitions.json")).read_text(encoding="utf-8"))
        return {item["content_type"] for item in data["definitions"]}

    def test_the_always_on_text_holds_the_instructions_then_the_handed_piece_then_the_activities(self) -> None:
        result = self.wire()
        self.assertEqual(result.issues.as_dicts(), [])
        text = (result.wired_folder / instruction_file_name(BRAND)).read_text(encoding="utf-8")
        self.assertLess(text.index(INSTRUCTION), text.index(GREETING))
        self.assertLess(text.index(GREETING), text.index(ALWAYS_ON_ACTIVITY))

    def test_a_skill_of_a_module_is_wired_while_the_skills_are_on(self) -> None:
        self.assertIn(OWN_SKILL, self.wired_text(self.wire()))

    def test_a_content_feature_that_is_off_leaves_no_text_and_no_content_type(self) -> None:
        cases = {"activities": (ALWAYS_ON_ACTIVITY, ACTIVITY_SKILL), "glossary": (TERM,), "instructions": (INSTRUCTION,), "skills": (OWN_SKILL,)}
        for feature, texts in cases.items():
            with self.subTest(feature=feature):
                result = self.wire(feature)
                self.assertEqual(result.issues.as_dicts(), [])
                wired = self.wired_text(result)
                for text in texts:
                    self.assertNotIn(text, wired)
                self.assertNotIn(feature, self.content_types_found(result))
                self.assertEqual("activity-patterns.json" in self.own_files(result), feature != "activities")

    def test_the_budgets_and_the_lookup_that_are_off_leave_no_file(self) -> None:
        for feature, file in (("budgets", "loads.json"), ("lookup", "definitions.json")):
            with self.subTest(feature=feature):
                self.assertNotIn(file, self.own_files(self.wire(feature)))

    def test_loading_on_demand_that_is_off_leaves_no_hook_and_no_file(self) -> None:
        self.assertTrue(self.own_hooks(self.wire()))
        result = self.wire("on_demand")
        self.assertEqual(self.own_hooks(result), "")
        self.assertFalse(self.own_files(result) & {"guarded.json", "prompt-line.txt"})


if __name__ == "__main__":
    unittest.main()
