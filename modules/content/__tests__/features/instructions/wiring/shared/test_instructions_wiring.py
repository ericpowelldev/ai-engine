"""Test of wiring a temporary profile that loads this module, a fixture module with instructions, and the agent module of a brand, on a temporary engine root and a temporary home; and of the conditions in the instructions, which follow the options of the module that brought them."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional, Sequence

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, instruction_file_name, stock_brand, wire_temporary_profile
from baseline.features.wiring.wire_profile import WireProfileResult
from lib.documents.documents import read_document

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "instructions" / "wiring" / "shared" / "seed-library"
SHELF_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "instructions" / "wiring" / "shared" / "shelf-library"
LABEL_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "instructions" / "wiring" / "shared" / "label-library"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)
PLAIN_STRETCH = "Label a packet with the plant's name.\n"
DATED_STRETCH = "Label a packet with the plant's name and the harvest year."

# VARIABLES ---------------------------------------------------------------- #

SEED_BODY = read_document(FIXTURE_MODULE / "content" / "instructions" / "instructions.md")[1].strip()
SHELF_BODY = read_document(SHELF_MODULE / "content" / "instructions" / "shelf.md")[1].strip()

# CORE - TESTS ---------------------------------------------------------------- #


class InstructionsWiringTest(unittest.TestCase):
    def wire(self, settings: dict, fixtures: Sequence[Path] = (FIXTURE_MODULE,), limits: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(MODULE_FOLDER, options=settings),
            *(LoadedModule(fixture) for fixture in fixtures),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="seeds", limits=limits).result

    def always_on_text(self, result: WireProfileResult) -> str:
        """Read the brand's always-on file, empty when it is not written."""
        path = result.wired_folder / INSTRUCTION_FILE
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def test_the_body_of_the_instructions_reaches_the_always_on_text_with_no_issue(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        text = self.always_on_text(result)
        self.assertIn(SEED_BODY, text)
        self.assertNotIn("description:", text)

    def test_a_document_over_the_limit_of_its_pieces_is_an_issue_by_its_measured_load_and_stays(self) -> None:
        result = self.wire({}, limits={"instructions": {"always_on": 1}})
        self.assertIn(SEED_BODY, self.always_on_text(result))
        [issue] = result.issues.as_dicts()
        self.assertIn("the always_on of instructions", issue["message"])
        self.assertIn("over the soft cap of 1", issue["message"])

    def test_only_the_instructions_of_the_last_loaded_module_that_brings_any_are_handed(self) -> None:
        for fixtures, last_body, other_body in (((FIXTURE_MODULE, SHELF_MODULE), SHELF_BODY, SEED_BODY), ((SHELF_MODULE, FIXTURE_MODULE), SEED_BODY, SHELF_BODY)):
            with self.subTest(last=last_body.splitlines()[0]):
                result = self.wire({}, fixtures)
                self.assertEqual(result.issues.as_dicts(), [])
                text = self.always_on_text(result)
                self.assertIn(last_body, text)
                self.assertNotIn(other_body, text)


class InstructionsConditionsTest(unittest.TestCase):
    def wire(self, fixture_settings: dict) -> WireProfileResult:
        """Wire the profile with the given settings of the fixture module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(MODULE_FOLDER),
            LoadedModule(LABEL_MODULE, options=fixture_settings),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="labels").result

    def always_on_text(self, result: WireProfileResult) -> str:
        """Read the instruction file of a wiring."""
        return (result.wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8")

    def test_a_condition_on_an_option_at_its_default_keeps_its_stretch(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        text = self.always_on_text(result)
        self.assertIn(PLAIN_STRETCH, text)
        self.assertNotIn(DATED_STRETCH, text)
        self.assertNotIn("<!-- when", text)

    def test_a_condition_on_an_option_set_in_the_profile_keeps_the_other_stretch(self) -> None:
        result = self.wire({"label_style": "dated"})
        self.assertEqual(result.issues.as_dicts(), [])
        text = self.always_on_text(result)
        self.assertIn(DATED_STRETCH, text)
        self.assertNotIn(PLAIN_STRETCH, text)
        self.assertNotIn("<!-- when", text)


if __name__ == "__main__":
    unittest.main()
