"""Tests of the amendment of the procedure `cold-wrap` that project-atlas brings, wired in a temporary profile with a fixture module that brings a procedure `cold-wrap`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import WRAP_PROCEDURE_BODY, amendment_added_text, stock_brand, wire_with_wrap_procedure, wired_procedure_text
from baseline.connectors.wire_profile import WireProfileResult

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
AMENDMENTS_MODULE_FOLDER = MODULE_FOLDER.parent / "content-type-amendments"
AMENDMENT_FILE = MODULE_FOLDER / "content" / "amendments" / "cold-wrap.md"
BRAND = stock_brand()
TARGET = "cold-wrap"
PART = "Records"

# CORE - TESTS ---------------------------------------------------------------- #


class ColdWrapAmendmentTest(unittest.TestCase):
    def wire(self, brings_target: bool, with_amendments_module: bool = True) -> WireProfileResult:
        """Wire a profile with this module, the fixture module, and the amendments module and the agent module of the brand."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        return wire_with_wrap_procedure(
            root, BRAND, MODULE_FOLDER, AMENDMENTS_MODULE_FOLDER, TARGET, PART, brings_wrap=brings_target, with_amendments_module=with_amendments_module
        )

    def amendment_text(self) -> str:
        """Read the text that the amendment adds to the part."""
        return amendment_added_text(AMENDMENT_FILE)

    def test_the_wired_cold_wrap_holds_the_text_of_the_amendment_after_its_own_text(self) -> None:
        result = self.wire(brings_target=True)
        self.assertEqual(result.issues.as_dicts(), [])
        text = wired_procedure_text(result, TARGET)
        self.assertIn(self.amendment_text(), text)
        self.assertLess(text.index(WRAP_PROCEDURE_BODY), text.index(self.amendment_text()))

    def test_without_a_cold_wrap_text_the_amendment_is_passed_over_with_no_issue(self) -> None:
        result = self.wire(brings_target=False)
        self.assertEqual(result.issues.as_dicts(), [])

    def test_without_a_module_that_handles_amendments_the_wiring_has_no_issue(self) -> None:
        result = self.wire(brings_target=True, with_amendments_module=False)
        self.assertEqual(result.issues.as_dicts(), [])
        self.assertNotIn(self.amendment_text(), wired_procedure_text(result, TARGET))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
