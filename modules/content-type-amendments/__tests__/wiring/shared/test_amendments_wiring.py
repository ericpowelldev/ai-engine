"""Tests of wiring a temporary profile that loads content-type-amendments, a fixture module with a procedure and amendments, and the agent module of a brand, on a temporary engine root and a temporary home."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, files_under, instruction_file_name, module_source, stock_brand, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "order-book"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)
PROCEDURE_NAME = "wrap"

# The issues of this wiring: the fixture's amendment of a text that no module brings, and of a part that its text does not mark.
LISTED_ISSUES = [
    {"source": f"{module_source(FIXTURE_MODULE)} amendments/opening", "message": "amends the part Intro of opening, and no loaded module brings a text named opening"},
    {"source": f"{module_source(FIXTURE_MODULE)} amendments/wrap", "message": "amends the part Deliveries, which wrap does not mark as amendable"},
]

# CORE - TESTS ---------------------------------------------------------------- #


class AmendmentsWiringTest(unittest.TestCase):
    def wire(self, settings: dict) -> WireProfileResult:
        """Wire the profile with the given settings of this module, the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        modules = [LoadedModule(MODULE_FOLDER, settings=settings), LoadedModule(FIXTURE_MODULE), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        return wire_temporary_profile(Path(os.path.realpath(temporary.name)), BRAND, modules).result

    def procedure_text(self, result: WireProfileResult) -> str:
        """Read the wired file of the fixture's procedure."""
        found = [path for path in files_under(result.wired_folder) if PROCEDURE_NAME in Path(path).parts or Path(path).stem == PROCEDURE_NAME]
        self.assertEqual(len(found), 1)
        return (result.wired_folder / found[0]).read_text(encoding="utf-8")

    def test_amendments_add_replace_and_remove_marked_parts_and_reach_the_compaction_text(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), LISTED_ISSUES)
        text = self.procedure_text(result)
        self.assertLess(text.index("Bring the till sheet up to date."), text.index("Bring the order book up to date."))
        self.assertIn("how many were taken", text)
        self.assertNotIn("how many were sold", text)
        self.assertNotIn("morning shift", text)
        self.assertNotIn("deliveries of tomorrow", text)
        self.assertIn("Keep the order book numbers of the session.", (result.wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8"))

    def test_a_section_over_the_limit_is_an_issue_of_its_validator_and_is_not_applied(self) -> None:
        result = self.wire({"limits": {"part_chars": len("Bring the order book up to date.")}})
        over = [issue for issue in result.issues.as_dicts() if "part_chars" in issue["message"]]
        self.assertEqual(sorted(issue["message"].split("the part ", 1)[1].split()[0] for issue in over), ["Compaction", "Report"])
        text = self.procedure_text(result)
        self.assertIn("Bring the order book up to date.", text)
        self.assertIn("how many were sold", text)

    def test_a_compaction_place_that_is_no_whole_number_is_an_issue_and_hands_no_compaction_text(self) -> None:
        result = self.wire({"compaction_place": "last"})
        self.assertTrue(any("compaction_place" in issue["message"] for issue in result.issues.as_dicts()))
        self.assertNotIn(INSTRUCTION_FILE, files_under(result.wired_folder))


if __name__ == "__main__":
    unittest.main()
