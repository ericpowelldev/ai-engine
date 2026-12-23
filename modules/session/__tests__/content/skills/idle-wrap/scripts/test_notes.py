"""Tests of the wrap notes script: dated entries appended to the session's notes, and its refusals."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parents[2] / "wrap" / "scripts" / "wrap_test_case.py", once=True)

SESSION = kit.SESSION
notes = kit.notes

# CORE - TESTS ---------------------------------------------------------------- #


class NotesTest(kit.WrapTestCase):
    def test_notes_append_dated_entries_from_the_argument_and_from_standard_input(self) -> None:
        self.assertEqual(self.run_script(notes, ["append", "decided the layout"])[0], 0)
        self.assertEqual(self.run_script(notes, ["append"], stdin_text="next: write the tests\n")[0], 0)
        text = (self.state / SESSION / notes.NOTES_FILE_NAME).read_text(encoding="utf-8")
        self.assertEqual(text.count("## "), 2)
        self.assertLess(text.index("decided the layout"), text.index("next: write the tests"))

    def test_notes_refuse_an_empty_text_and_a_missing_session(self) -> None:
        self.assertEqual(self.run_script(notes, ["append", "  "])[0], notes.EMPTY_TEXT_EXIT_CODE)
        self.assertEqual(self.run_script(notes, ["append", "text"], {WIRED_FOLDER_VARIABLE: str(self.wired)})[0], notes.NO_SESSION_EXIT_CODE)
        self.assertEqual(self.run_script(notes, ["append", "text", "--session", "unknown"])[0], notes.NO_SESSION_EXIT_CODE)
        self.assertFalse((self.state / SESSION / notes.NOTES_FILE_NAME).exists())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
