"""Tests of wiring a temporary profile that loads content-type-glossary, a fixture module with a glossary, the orientation report's module, and the agent module of a brand, on a temporary engine root and a temporary home, and of the terms that go to each agent role."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, instruction_file_name, stock_brand, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.connectors.wiring_load import PHASE_HAND, load_wiring
from baseline.content.entry import Entry
from baseline.issues.issues import Issues
from lib.files.python_file import load_python_file
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "seed-library"
ORIENTATION_MODULE = MODULE_FOLDER.parent / "session-orientation"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)

# VARIABLES ---------------------------------------------------------------- #

GLOSSARY_TEXT = load_python_file(MODULE_FOLDER / "wiring" / "shared" / "glossary_text.py", "content_type_glossary_glossary_text")
PARTS_FILE = load_python_file(ORIENTATION_MODULE / "utils" / "report" / "parts_file.py", once=True)

# CORE - TESTS ---------------------------------------------------------------- #


class GlossaryWiringTest(unittest.TestCase):
    def wire(self, settings: dict) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the fixture module, the orientation report's module, and the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [LoadedModule(MODULE_FOLDER, options=settings), LoadedModule(FIXTURE_MODULE), LoadedModule(ORIENTATION_MODULE), LoadedModule(agent_module_folder(BRAND))]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="seeds").result

    def test_the_terms_for_the_main_agent_reach_the_report_part_glossary_and_not_the_always_on_text(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        parts = PARTS_FILE.read_parts(result.wired_folder / PARTS_FILE.parts_file_path(path_key(ORIENTATION_MODULE))).parts
        glossary = [part for part in parts if part["name"] == GLOSSARY_TEXT.GLOSSARY_PART_NAME]
        self.assertEqual(len(glossary), 1)
        self.assertIn("- packet (also: packets): One paper envelope of seeds of a single variety and harvest year.", glossary[0]["text"])
        self.assertIn("- swap day: The day each spring when members trade packets. (see: packet)", glossary[0]["text"])
        self.assertNotIn("donor card", glossary[0]["text"])
        instruction = result.wired_folder / INSTRUCTION_FILE
        self.assertNotIn("packet", instruction.read_text(encoding="utf-8") if instruction.exists() else "")

    def test_a_see_that_names_no_entry_of_the_named_content_type_is_an_issue(self) -> None:
        result = self.wire({"see_content_type": "glossary"})
        unknown = result.issues.as_dicts()
        self.assertEqual(len(unknown), 1)
        self.assertIn("frost date", unknown[0]["source"])
        self.assertIn("planting-calendar", unknown[0]["message"])

class TermsForRoleTest(unittest.TestCase):
    def test_a_term_goes_to_the_roles_it_names_and_a_term_with_no_roles_to_every_role(self) -> None:
        wirings = load_wiring([SimpleNamespace(key=path_key(MODULE_FOLDER), folder=str(MODULE_FOLDER))], BRAND, Issues())
        glossary_text = importlib.import_module(wirings[0].connectors[PHASE_HAND][0].function.__module__)
        entries = [
            Entry("weeding", "seeds", {"also": [], "meaning": "Pulling weeds.", "see": "", "wiring": {"agent_roles": ["workers"]}}),
            Entry("bed", "seeds", {"also": [], "meaning": "A raised bed.", "see": "", "wiring": {}}),
            Entry("plan", "seeds", {"also": [], "meaning": "The season's plan.", "see": "", "wiring": {"agent_roles": ["main"]}}),
        ]
        self.assertEqual([entry.name for entry in glossary_text.terms_for_role(entries, "workers")], ["bed", "weeding"])
        self.assertEqual([entry.name for entry in glossary_text.terms_for_role(entries, "main")], ["bed", "plan"])


if __name__ == "__main__":
    unittest.main()
