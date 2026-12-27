"""Tests of the notes script: dated entries appended to the session's notes, the open notes that show, their closing, and its refusals."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import unittest
from pathlib import Path

from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.modules.module_code import import_module_file
from lib.files.python_file import load_python_file
from lib.sessions.folders import make_session_folder

kit = load_python_file(Path(__file__).resolve().parents[2] / "wrap" / "scripts" / "wrap_test_case.py", once=True)

SESSION = kit.SESSION
notes = kit.notes
SESSION_ORIGIN = import_module_file(Path(__file__).resolve().parents[5] / "features" / "values" / "session_origin.py")

# CORE - TESTS ---------------------------------------------------------------- #


class NotesTest(kit.WrapTestCase):
    def test_notes_append_dated_entries_from_the_argument_and_from_standard_input(self) -> None:
        self.assertEqual(self.run_script(notes, ["append", "decided the layout"])[0], 0)
        self.assertEqual(self.run_script(notes, ["append"], stdin_text="next: write the tests\n")[0], 0)
        text = (self.session_folder / notes.NOTES_FILE_NAME).read_text(encoding="utf-8")
        self.assertEqual(text.count("## "), 2)
        self.assertLess(text.index("decided the layout"), text.index("next: write the tests"))

    def test_notes_refuse_an_empty_text_and_a_missing_session(self) -> None:
        self.assertEqual(self.run_script(notes, ["append", "  "])[0], notes.EMPTY_TEXT_EXIT_CODE)
        self.assertEqual(self.run_script(notes, ["append", "text"], {WIRED_FOLDER_VARIABLE: str(self.wired)})[0], notes.NO_SESSION_EXIT_CODE)
        self.assertEqual(self.run_script(notes, ["append", "text", "--session", "unknown"])[0], notes.NO_SESSION_EXIT_CODE)
        self.assertFalse((self.session_folder / notes.NOTES_FILE_NAME).exists())


class ShownNotesTest(kit.WrapTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.project = self.session_folder.parent.parent / "project"
        self.project.mkdir()
        self.environ = {WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.project)

    def earlier_session(self, session_id: str, started: int, folder: Path, text: str) -> Path:
        """Make a session that started at the time given in the folder given, with one note, and give its folder."""
        session_folder = make_session_folder(self.session_folder.parent, session_id, started)
        SESSION_ORIGIN.write_origin(session_folder, SESSION_ORIGIN.SessionOrigin(str(folder), ""))
        (session_folder / notes.NOTES_FILE_NAME).write_text(text, encoding="utf-8")
        return session_folder

    def show(self, *arguments: str) -> str:
        """Run `show` in the project's folder and give what it prints."""
        code, output = self.run_script(notes, ["show", *arguments], self.environ)[:2]
        self.assertEqual(code, 0)
        return output

    def test_show_prints_the_own_notes_or_else_the_latest_of_an_earlier_session_in_this_folder(self) -> None:
        self.assertEqual(self.show("--session", SESSION), "")
        older = self.earlier_session("older", 100, self.project, "older note")
        latest = self.earlier_session("latest", 200, Path(os.path.join(str(self.project), ".")), "latest note")
        self.earlier_session("elsewhere", 300, self.project.parent, "note of another folder")
        no_origin = make_session_folder(self.session_folder.parent, "bare", 400)
        (no_origin / notes.NOTES_FILE_NAME).write_text("note without an origin", encoding="utf-8")
        shown = self.show("--session", SESSION)
        self.assertLess(shown.index("latest"), shown.index(str(latest / notes.NOTES_FILE_NAME)))
        self.assertTrue(shown.rstrip().endswith("latest note"))
        self.assertNotIn(str(older), shown)
        self.assertEqual(self.show(), shown)
        self.run_script(notes, ["append", "own note", "--session", SESSION], self.environ)
        self.assertIn("own note", self.show("--session", SESSION))

    def test_a_session_whose_working_folder_moved_still_shows_the_notes_of_the_folder_it_started_in(self) -> None:
        self.earlier_session("older", 100, self.project, "older note")
        SESSION_ORIGIN.write_origin(self.session_folder, SESSION_ORIGIN.SessionOrigin(str(self.project), ""))
        os.chdir(self.project.parent)
        self.assertIn("older note", self.show("--session", SESSION))

    def test_the_newest_entry_shows_first_and_an_entry_keeps_its_own_headings(self) -> None:
        for text in ("first note", "## A heading of the note\n\nsecond note"):
            self.run_script(notes, ["append", text, "--session", SESSION], self.environ)
        shown = self.show("--session", SESSION)
        self.assertLess(shown.index("## A heading of the note"), shown.index("second note"))
        self.assertLess(shown.index("second note"), shown.index("first note"))

    def test_closed_notes_show_no_more_and_no_closed_file_is_written_over(self) -> None:
        earlier = self.earlier_session("older", 100, self.project, "first round")
        close = ["close", "--session", "older"]
        self.assertEqual(self.run_script(notes, close, self.environ)[0], 0)
        self.assertEqual(self.show(), "")
        self.assertEqual(self.run_script(notes, close, self.environ)[0], notes.NO_NOTES_EXIT_CODE)
        (earlier / notes.NOTES_FILE_NAME).write_text("second round", encoding="utf-8")
        self.assertEqual(self.run_script(notes, close, self.environ)[0], 0)
        closed = sorted(earlier.glob(notes.CLOSED_FILE_NAME.format(number="*")))
        self.assertEqual([path.read_text(encoding="utf-8") for path in closed], ["first round", "second round"])
        self.assertEqual(self.run_script(notes, ["close", "--session", "unknown"], self.environ)[0], notes.NO_SESSION_EXIT_CODE)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
