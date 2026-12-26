"""Tests of the wrap state script: the state of a session, with and without a session."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_stock_profile
from baseline.file_names import PROFILE_FILE_NAME, PROJECT_MODULE_FOLDER_NAME, WIRING_LOG_PATH
from lib.__tests__.links import make_link
from lib.files.python_file import load_python_file
from lib.sessions.folders import make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE, VALUES_FILE_NAME, set_value

kit = load_python_file(Path(__file__).resolve().parent / "wrap_test_case.py", once=True)

SESSION = kit.SESSION
wrap_state = kit.wrap_state
write = kit.write

# CORE - TESTS ---------------------------------------------------------------- #


class WrapStateTest(kit.WrapTestCase):
    def test_the_state_lists_the_kept_values_and_the_files_changed_in_each_scanned_folder_leaving_out_what_the_scan_skips(self) -> None:
        set_value(self.sessions, SESSION, "flow", "standard")
        other = self.root / "other"
        expected = [write(self.work / "a.txt"), write(self.work / PROJECT_MODULE_FOLDER_NAME / "log.md"), write(other / "b.txt")]
        write(self.work / ".hidden" / "c.txt")
        write(self.work / "wired" / WIRING_LOG_PATH)
        write(self.work / "wired" / "d.txt")
        make_link(other, self.work / "linked")
        code, out, _error = self.run_script(wrap_state, ["--folder", str(other)])
        self.assertEqual(code, 0)
        self.assertIn(f"Session: {SESSION}", out)
        self.assertIn("  flow: standard", out)
        listed = sorted(line.split(" (")[0].strip() for line in out.splitlines() if line.startswith(f"  {self.root}"))
        self.assertEqual(listed, sorted(str(path) for path in expected))

    def test_the_session_began_at_the_time_in_its_folders_name(self) -> None:
        started = 1_000_000
        self.session_folder.rmdir()
        make_session_folder(self.sessions, SESSION, started)
        code, out, _error = self.run_script(wrap_state, [])
        self.assertEqual(code, 0)
        self.assertIn(f"Began: {wrap_state.stamp(started)}", out)

    def test_a_damaged_values_file_is_named_and_the_state_goes_on(self) -> None:
        write(self.session_folder / VALUES_FILE_NAME).write_text("{broken", encoding="utf-8")
        changed = write(self.work / "a.txt")
        code, out, _error = self.run_script(wrap_state, [])
        self.assertEqual(code, 0)
        self.assertIn(VALUES_FILE_NAME, out)
        self.assertIn(str(changed), out)

    def test_the_scan_of_a_folder_leaves_out_the_sessions_folder(self) -> None:
        write(self.session_folder / "values-note.txt")
        code, out, _error = self.run_script(wrap_state, ["--folder", str(self.sessions.parent)])
        self.assertEqual(code, 0)
        self.assertNotIn("values-note.txt", out)

    def test_without_a_session_the_state_lists_recent_changes_and_no_values(self) -> None:
        changed = write(self.work / "a.txt")
        environ = {name: value for name, value in self.environ.items() if name != SESSION_ID_VARIABLE}
        code, out, _error = self.run_script(wrap_state, [], environ)
        self.assertEqual(code, 0)
        self.assertIn("Session: none", out)
        self.assertNotIn("Kept values", out)
        self.assertIn(str(changed), out)

    def test_a_list_stops_at_the_profiles_limit_of_lines_and_counts_the_rest(self) -> None:
        write_stock_profile(self.engine, limits={"script_output": {"wrap_lines": 2}})
        for name in ("a.txt", "b.txt", "c.txt"):
            write(self.work / name)
        code, out, _error = self.run_script(wrap_state, [])
        self.assertEqual(code, 0)
        self.assertEqual(sum(line.startswith(f"  {self.root}") for line in out.splitlines()), 2)
        self.assertIn("  and 1 more", out)

    def test_a_profile_that_cannot_be_resolved_exits_2_and_prints_no_state(self) -> None:
        (self.root / "profile" / PROFILE_FILE_NAME).unlink()
        code, out, error = self.run_script(wrap_state, [])
        self.assertEqual((code, out), (wrap_state.NO_SESSION_EXIT_CODE, ""))
        self.assertIn("wrap_state.py", error)
        self.assertNotIn("no session", error)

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


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
