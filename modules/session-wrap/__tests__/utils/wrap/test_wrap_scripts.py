"""Tests of the wrap's scripts: the state of a session, with and without a session, and the session's notes."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

from baseline.file_names import PLACES_FILE_NAME, PROJECT_MODULE_FOLDER_NAME, WIRING_LOG_FILE_NAME
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.wired_folder.places import places_of
from lib.files.files import render_json_object
from lib.files.python_file import load_python_file
from lib.sessions.values import SESSION_ID_VARIABLE, set_value

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WRAP_FOLDER = MODULE_FOLDER / "utils" / "wrap"

notes = load_python_file(WRAP_FOLDER / "notes.py", once=True)
wrap_state = load_python_file(WRAP_FOLDER / "wrap_state.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

SESSION = "sess1"

# HELPERS ---------------------------------------------------------------- #


def write(path: Path, text: str = "text") -> Path:
    """Write a file, creating the folders above it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# CORE - TESTS ---------------------------------------------------------------- #


class WrapScriptsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        profile = self.root / "profile"
        places = places_of(profile, self.root / "engine", {})
        self.state = Path(places.state_folder)
        self.wired = write(self.root / "wired" / PLACES_FILE_NAME, render_json_object(places.to_dict())).parent
        (self.state / SESSION).mkdir(parents=True)
        self.work = self.root / "work"
        self.work.mkdir()
        self.environ = {WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: SESSION}
        current = os.getcwd()
        os.chdir(self.work)
        self.addCleanup(os.chdir, current)

    def run_script(self, script, argv, environ=None, stdin_text: str = ""):
        """Run a script's main in this process, giving its exit code, standard output, and standard error."""
        out, error = io.StringIO(), io.StringIO()
        arguments = {"stdin": io.StringIO(stdin_text)} if script is notes else {}
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
            code = script.main(argv, self.environ if environ is None else environ, **arguments)
        return code, out.getvalue(), error.getvalue()

    # The State Of A Session //

    def test_the_state_lists_the_kept_values_and_the_files_changed_in_each_scanned_folder_leaving_out_what_the_scan_skips(self) -> None:
        set_value(self.state, SESSION, "flow", "standard")
        other = self.root / "other"
        expected = [write(self.work / "a.txt"), write(self.work / PROJECT_MODULE_FOLDER_NAME / "log.md"), write(other / "b.txt")]
        write(self.work / ".hidden" / "c.txt")
        write(self.work / "wired" / WIRING_LOG_FILE_NAME)
        write(self.work / "wired" / "d.txt")
        (self.work / "linked").symlink_to(other)
        code, out, _error = self.run_script(wrap_state, ["--folder", str(other)])
        self.assertEqual(code, 0)
        self.assertIn(f"Session: {SESSION}", out)
        self.assertIn("  flow: standard", out)
        listed = sorted(line.split(" (")[0].strip() for line in out.splitlines() if line.startswith(f"  {self.root}"))
        self.assertEqual(listed, sorted(str(path) for path in expected))

    def test_the_scan_of_a_folder_leaves_out_the_state_folder(self) -> None:
        write(self.state / SESSION / "values-note.txt")
        code, out, _error = self.run_script(wrap_state, ["--folder", str(self.state.parent)])
        self.assertEqual(code, 0)
        self.assertNotIn("values-note.txt", out)

    def test_without_a_session_the_state_lists_recent_changes_and_no_values(self) -> None:
        changed = write(self.work / "a.txt")
        code, out, _error = self.run_script(wrap_state, [], {})
        self.assertEqual(code, 0)
        self.assertIn("Session: none", out)
        self.assertNotIn("Kept values", out)
        self.assertIn(str(changed), out)

    def test_a_session_that_cannot_be_used_exits_2_with_its_reason(self) -> None:
        cases = [
            (["--session", "../escape"], self.environ),
            (["--session", "unknown"], self.environ),
            ([], {SESSION_ID_VARIABLE: SESSION}),
        ]
        for argv, environ in cases:
            with self.subTest(argv=argv, environ=environ):
                code, out, error = self.run_script(wrap_state, argv, environ)
                self.assertEqual((code, out), (wrap_state.NO_SESSION_EXIT_CODE, ""))
                self.assertIn("no session", error)

    # The Session's Notes //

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


if __name__ == "__main__":
    unittest.main()
