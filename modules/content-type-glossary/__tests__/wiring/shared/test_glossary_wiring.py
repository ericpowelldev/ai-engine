"""Tests of wiring a temporary profile that loads content-type-glossary, a fixture module with a glossary, and the agent module of a brand, on a temporary engine root and a temporary home, and of the terms that go to each agent role."""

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
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "seed-library"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)

# The issues of this wiring: the form that this module hands and no module of the run reads.
LISTED_ISSUES = [{"source": "handoff worker_part", "message": f"handed by {path_key(MODULE_FOLDER)}, and no loaded module reads it"}]

# CORE - TESTS ---------------------------------------------------------------- #


class GlossaryWiringTest(unittest.TestCase):
    def wire(self, settings: dict) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [LoadedModule(MODULE_FOLDER, settings=settings), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules, profile_name="seeds").result

    def test_the_terms_for_the_main_agent_reach_the_always_on_text_with_only_the_listed_issues(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), LISTED_ISSUES)
        text = (result.wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8")
        self.assertIn("- packet (also: packets): One paper envelope of seeds of a single variety and harvest year.", text)
        self.assertIn("- swap day: The day each spring when members trade packets. (see: packet)", text)
        self.assertNotIn("donor card", text)

    def test_a_see_that_names_no_entry_of_the_named_content_type_is_an_issue(self) -> None:
        result = self.wire({"see_content_type": "glossary"})
        unknown = [issue for issue in result.issues.as_dicts() if issue not in LISTED_ISSUES]
        self.assertEqual(len(unknown), 1)
        self.assertIn("frost date", unknown[0]["source"])
        self.assertIn("planting-calendar", unknown[0]["message"])

    def test_an_option_place_that_is_no_whole_number_hands_no_always_on_text_with_an_issue(self) -> None:
        result = self.wire({"place": "first"})
        self.assertFalse((result.wired_folder / INSTRUCTION_FILE).exists())
        self.assertEqual(len([issue for issue in result.issues.as_dicts() if issue not in LISTED_ISSUES]), 1)


class TermsForRoleTest(unittest.TestCase):
    def test_a_term_goes_to_the_roles_it_names_and_a_term_with_no_roles_to_every_role(self) -> None:
        wirings = load_wiring([SimpleNamespace(name=path_key(MODULE_FOLDER), folder=str(MODULE_FOLDER))], BRAND, Issues())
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
