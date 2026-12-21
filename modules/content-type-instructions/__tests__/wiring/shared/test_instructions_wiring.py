"""Test of wiring a temporary profile that loads content-type-instructions, a fixture module with instructions, and the agent module of a brand, on a temporary engine root and a temporary home; and of the conditions in the instructions, which follow the options of the module that brought them."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path
from typing import Sequence

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, LoadedModule, agent_module_folder, instruction_file_name, stock_brand, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.file_names import MODULES_FOLDER_NAME
from lib.documents.documents import read_document

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "seed-library"
SHELF_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "shelf-library"
LABEL_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "label-library"
PLACEHOLDERS_MODULE_FOLDER = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / "content-placeholders"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)
PLAIN_STRETCH = "Label a packet with the plant's name.\n"
DATED_STRETCH = "Label a packet with the plant's name and the harvest year."

# HELPERS ---------------------------------------------------------------- #


def body_of(module: Path, document: str) -> str:
    """Give the body of a fixture module's instructions document, without the spacing around it."""
    return read_document(module / "content" / "instructions" / document)[1].strip()


# VARIABLES ---------------------------------------------------------------- #

SEED_BODY = body_of(FIXTURE_MODULE, "instructions.md")
SHELF_BODY = body_of(SHELF_MODULE, "shelf.md")

# CORE - TESTS ---------------------------------------------------------------- #


class InstructionsWiringTest(unittest.TestCase):
    def wire(self, settings: dict, fixtures: Sequence[Path] = (FIXTURE_MODULE,)) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(MODULE_FOLDER, options=settings),
            *(LoadedModule(fixture) for fixture in fixtures),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="seeds").result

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

    def test_a_limit_of_the_profile_settings_leaves_out_a_body_over_it_with_an_issue(self) -> None:
        result = self.wire({"limits": {"body_chars": 1}})
        self.assertNotIn(SEED_BODY, self.always_on_text(result))
        added = result.issues.as_dicts()
        self.assertEqual(len(added), 1)
        self.assertIn("over the limit", added[0]["message"])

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
            LoadedModule(PLACEHOLDERS_MODULE_FOLDER),
            LoadedModule(MODULE_FOLDER),
            LoadedModule(LABEL_MODULE, options=fixture_settings),
            LoadedModule(agent_module_folder(BRAND)),
        ]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="labels").result

    def always_on_text(self, result: WireProfileResult) -> str:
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
