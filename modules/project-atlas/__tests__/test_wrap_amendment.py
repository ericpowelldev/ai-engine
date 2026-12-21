"""Tests of the amendment of the procedure `wrap` that project-atlas brings, wired in a temporary profile with a fixture module that brings a procedure `wrap`."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import WRAP_PROCEDURE_BODY, amendment_added_text, stock_brand, wire_with_wrap_procedure, wired_procedure_text
from baseline.connectors.wire_profile import WireProfileResult
from baseline.content.entry import entry_source
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
AMENDMENTS_MODULE_FOLDER = MODULE_FOLDER.parent / "content-type-amendments"
AMENDMENT_FILE = MODULE_FOLDER / "content" / "amendments" / "wrap.md"
BRAND = stock_brand()
TARGET = "wrap"
PART = "Records"

# The issue that every wiring of this module has when no loaded module reads its part for the orientation report.
PART_ISSUE = {"source": "handoff orientation_report_part", "message": f"handed by {path_key(MODULE_FOLDER)}, and no loaded module reads it"}
# The wording of the amendments module for an amendment of a text that no loaded module brings.
ABSENT_TARGET_ISSUE = {
    "source": entry_source(path_key(MODULE_FOLDER), "amendments", TARGET),
    "message": f"amends the part {PART} of {TARGET}, and no loaded module brings a text named {TARGET}",
}
IGNORED_ISSUE = {"source": "content-type amendments", "message": f"no loaded module handles it, so the content of {path_key(MODULE_FOLDER)} is ignored"}

# CORE - TESTS ---------------------------------------------------------------- #


class WrapAmendmentTest(unittest.TestCase):
    def wire(self, brings_wrap: bool, with_amendments_module: bool = True) -> WireProfileResult:
        """Wire a profile with this module, the fixture module, and the amendments module and the agent module of the brand."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        return wire_with_wrap_procedure(
            root, BRAND, MODULE_FOLDER, AMENDMENTS_MODULE_FOLDER, TARGET, PART, brings_wrap=brings_wrap, with_amendments_module=with_amendments_module
        )

    def amendment_text(self) -> str:
        """Read the text that the amendment adds to the part."""
        return amendment_added_text(AMENDMENT_FILE)

    def test_the_wired_wrap_holds_the_text_of_the_amendment_after_its_own_text(self) -> None:
        result = self.wire(brings_wrap=True)
        self.assertEqual(result.issues.as_dicts(), [PART_ISSUE])
        text = wired_procedure_text(result, TARGET)
        self.assertIn(self.amendment_text(), text)
        self.assertLess(text.index(WRAP_PROCEDURE_BODY), text.index(self.amendment_text()))

    def test_without_a_wrap_text_the_wiring_reports_the_absent_target(self) -> None:
        result = self.wire(brings_wrap=False)
        self.assertCountEqual(result.issues.as_dicts(), [PART_ISSUE, ABSENT_TARGET_ISSUE])

    def test_without_a_module_that_handles_amendments_the_wiring_reports_the_content_as_ignored(self) -> None:
        result = self.wire(brings_wrap=True, with_amendments_module=False)
        self.assertCountEqual(result.issues.as_dicts(), [PART_ISSUE, IGNORED_ISSUE])
        self.assertNotIn(self.amendment_text(), wired_procedure_text(result, TARGET))


if __name__ == "__main__":
    unittest.main()
