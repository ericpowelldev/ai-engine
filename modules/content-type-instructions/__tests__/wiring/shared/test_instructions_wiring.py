"""Test of wiring a temporary profile that loads content-type-instructions, a fixture module with instructions, and the agent module of a brand, on a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, instruction_file_name, stock_brand, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "seed-library"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)

# CORE - TESTS ---------------------------------------------------------------- #


class InstructionsWiringTest(unittest.TestCase):
    def wire(self, settings: dict) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [LoadedModule(MODULE_FOLDER, settings=settings), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="seeds").result

    def test_the_body_of_the_instructions_reaches_the_always_on_text_with_no_issue(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        text = (result.wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8")
        self.assertIn("# Seed library\n\nEvery packet carries its variety", text)
        self.assertNotIn("description:", text)

    def test_a_limit_of_the_profile_settings_leaves_out_a_body_over_it_with_an_issue(self) -> None:
        result = self.wire({"limits": {"max_chars": 1}})
        self.assertFalse((result.wired_folder / INSTRUCTION_FILE).exists())
        added = result.issues.as_dicts()
        self.assertEqual(len(added), 1)
        self.assertIn("over the limit", added[0]["message"])


if __name__ == "__main__":
    unittest.main()
