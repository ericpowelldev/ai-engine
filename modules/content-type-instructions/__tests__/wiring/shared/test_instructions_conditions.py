"""Test of wiring a temporary profile that loads content-placeholders, content-type-instructions, a fixture module whose instructions hold a condition on its own option, and the agent module of a brand: the condition follows the options of the module that brought the instructions."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, LoadedModule, agent_module_folder, instruction_file_name, stock_brand, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.file_names import MODULES_FOLDER_NAME

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "label-library"
PLACEHOLDERS_MODULE_FOLDER = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / "content-placeholders"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)
PLAIN_STRETCH = "Label a packet with the plant's name.\n"
DATED_STRETCH = "Label a packet with the plant's name and the harvest year."

# CORE - TESTS ---------------------------------------------------------------- #


class InstructionsConditionsTest(unittest.TestCase):
    def wire(self, fixture_settings: dict) -> WireProfileResult:
        """Wire the profile with the given settings of the fixture module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [
            LoadedModule(PLACEHOLDERS_MODULE_FOLDER),
            LoadedModule(MODULE_FOLDER),
            LoadedModule(FIXTURE_MODULE, settings=fixture_settings),
            LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False}),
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
