"""Tests of wiring a temporary profile that loads the glossary, a fixture module with a glossary, a reader of the handed forms, and the agent module of a brand, on a temporary engine root and a temporary home, and of the terms that go to each agent role."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, instruction_file_name, stock_brand, wire_temporary_profile, wiring_file
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.features.content.entry import Entry

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "glossary" / "wiring" / "shared" / "seed-library"
READER_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "activities" / "wiring" / "shared" / "form-reader"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)

# VARIABLES ---------------------------------------------------------------- #

GLOSSARY_TEXT = wiring_file(MODULE_FOLDER, "glossary", "shared", "glossary_text")

# CORE - TESTS ---------------------------------------------------------------- #


class GlossaryWiringTest(unittest.TestCase):
    def wire(self) -> WireProfileResult:
        """Wire the profile with this module, the fixture module, and the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [LoadedModule(MODULE_FOLDER), LoadedModule(FIXTURE_MODULE), LoadedModule(READER_MODULE), LoadedModule(agent_module_folder(BRAND))]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="seeds").result

    def test_the_terms_for_the_main_agent_reach_the_report_part_glossary_and_not_the_always_on_text(self) -> None:
        result = self.wire()
        handed = json.loads((result.wired_folder / "form-reader" / "handed.json").read_text(encoding="utf-8"))
        [glossary] = [part for part in handed["orientation_report_part"] if part["name"] == GLOSSARY_TEXT.GLOSSARY_PART_NAME]
        self.assertIn("- packet (also: packets): One paper envelope of seeds of a single variety and harvest year.", glossary["text"])
        self.assertIn("- swap day: The day each spring when members trade packets.", glossary["text"])
        self.assertNotIn("donor card", glossary["text"])
        instruction = result.wired_folder / INSTRUCTION_FILE
        self.assertNotIn("packet", instruction.read_text(encoding="utf-8") if instruction.exists() else "")


class TermsForRoleTest(unittest.TestCase):
    def test_a_term_goes_to_the_roles_it_names_and_a_term_with_no_roles_to_every_role(self) -> None:
        entries = [
            Entry("weeding", "seeds", {"also": [], "meaning": "Pulling weeds.", "wiring": {"agent_roles": ["workers"]}}),
            Entry("bed", "seeds", {"also": [], "meaning": "A raised bed.", "wiring": {}}),
            Entry("plan", "seeds", {"also": [], "meaning": "The season's plan.", "wiring": {"agent_roles": ["main"]}}),
        ]
        self.assertEqual([entry.name for entry in GLOSSARY_TEXT.terms_for_role(entries, "workers")], ["bed", "weeding"])
        self.assertEqual([entry.name for entry in GLOSSARY_TEXT.terms_for_role(entries, "main")], ["bed", "plan"])


if __name__ == "__main__":
    unittest.main()
