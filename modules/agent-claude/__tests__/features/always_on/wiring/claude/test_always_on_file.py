"""Tests of the instruction file of Claude: the always-on text written whole, and no file for an empty text."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.features.wiring.wiring_load import PHASE_WRITE
from baseline.features.content.collect import ALWAYS_ON_TEXT_TYPE, AlwaysOnPiece, SessionTexts
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.mark import has_mark
from baseline.features.wired_folder.writer import PART_ALWAYS_ON, Writer

from .....wiring_test_kit import BRAND, MODULE_FOLDER, PROFILE_NAME, connector_context

# CORE - ALWAYS ON FILE TESTS ---------------------------------------------------------------- #


class AlwaysOnFileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = wiring_file(MODULE_FOLDER, "always_on", BRAND, "always_on_file")

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.wired = self.root / "wired"
        self.issues = Issues()
        self.writer = Writer(self.wired, brand=BRAND, profile=PROFILE_NAME)

    def write(self, *pieces: AlwaysOnPiece) -> None:
        """Run the write connector over the pieces of an always-on text in a write-phase context, then finish the writer."""
        texts = SessionTexts({}, pieces, {})
        self.files.write_always_on(connector_context(self.root, "write_always_on", PHASE_WRITE, self.writer, self.issues, texts=texts))
        self.loads = self.writer.measured_loads()
        self.writer.finish(self.issues)
        self.assertEqual(self.issues.as_dicts(), [])

    def test_the_always_on_text_is_written_whole_with_each_piece_measured_for_its_module(self) -> None:
        greet = AlwaysOnPiece("kitchen", "Greet each customer.", 0, "instructions")
        count = AlwaysOnPiece("counter", "Count the till at the end of the day.", 1)
        self.write(greet, count)
        text = f"{greet.text}\n\n{count.text}"
        written = (self.wired / self.files.INSTRUCTION_FILE).read_text(encoding="utf-8")
        self.assertTrue(has_mark(written))
        self.assertTrue(written.endswith(text + "\n"))
        self.assertEqual(
            [(load.module, load.content_type, load.part, load.size) for load in self.loads],
            [("kitchen", "instructions", PART_ALWAYS_ON, len(greet.text)), ("counter", ALWAYS_ON_TEXT_TYPE, PART_ALWAYS_ON, len(count.text))],
        )

    def test_an_empty_always_on_text_writes_no_file_and_no_load(self) -> None:
        self.write()
        self.assertFalse((self.wired / self.files.INSTRUCTION_FILE).exists())
        self.assertEqual(self.loads, [])


if __name__ == "__main__":
    unittest.main()
