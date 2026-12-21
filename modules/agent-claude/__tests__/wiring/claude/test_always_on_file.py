"""Tests of the instruction file of Claude: the always-on text written whole, and no file for an empty text."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path
from types import MappingProxyType

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.connectors.wire_profile import Contributions
from baseline.connectors.wiring_load import PHASE_WRITE
from baseline.issues.issues import Issues
from baseline.wired_folder.mark import has_mark
from baseline.wired_folder.writer import Writer

from .wiring_test_kit import BRAND, MODULE_FOLDER, PROFILE_NAME, connector_context

# CORE - ALWAYS ON FILE TESTS ---------------------------------------------------------------- #


class AlwaysOnFileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = wiring_file(MODULE_FOLDER, BRAND, "always_on_file")

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.wired = self.root / "wired"
        self.issues = Issues()
        self.writer = Writer(self.wired, brand=BRAND, profile=PROFILE_NAME)

    def write(self, always_on: str) -> None:
        """Run the write connector over an always-on text in a write-phase context, then finish the writer."""
        contributions = Contributions(MappingProxyType({}), always_on, (), MappingProxyType({}))
        self.files.write_always_on(connector_context(self.root, "write_always_on", PHASE_WRITE, self.writer, self.issues, contributions=contributions))
        self.loads = self.writer.measured_loads()
        self.writer.finish(self.issues)
        self.assertEqual(self.issues.as_dicts(), [])

    def test_the_always_on_text_is_written_whole(self) -> None:
        text = "Greet each customer.\n\nCount the till at the end of the day."
        self.write(f"\n{text}\n\n")
        written = (self.wired / self.files.INSTRUCTION_FILE).read_text(encoding="utf-8")
        self.assertTrue(has_mark(written))
        self.assertTrue(written.endswith(text + "\n"))

    def test_an_empty_always_on_text_writes_no_file_and_no_load(self) -> None:
        self.write(" \n\n ")
        self.assertFalse((self.wired / self.files.INSTRUCTION_FILE).exists())
        self.assertEqual(self.loads, [])


if __name__ == "__main__":
    unittest.main()
