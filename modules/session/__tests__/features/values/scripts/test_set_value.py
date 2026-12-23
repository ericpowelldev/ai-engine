"""Tests of the script `set`: the session's values kept in the sessions folder that the places file of a temporary wired folder names, and each refusal."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from lib.files.python_file import load_python_file
from lib.sessions.folders import make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE, VALUES_FILE_NAME, read_values

kit = load_python_file(Path(__file__).resolve().parent / "value_test_case.py", once=True)

GET_VALUE = kit.GET_VALUE
SET_VALUE = kit.SET_VALUE
OTHER_SESSION_ID = kit.OTHER_SESSION_ID
SESSION_ID = kit.SESSION_ID

# CORE - TESTS ---------------------------------------------------------------- #


class SetValueTest(kit.ValueTestCase):
    def test_a_kept_value_reads_back_by_name_and_among_every_value(self) -> None:
        self.assertEqual(self.run_script(SET_VALUE, ["flow", "build it"])[:2], (0, "flow: build it\n"))
        self.run_script(SET_VALUE, ["alpha", "first"])
        self.assertEqual(self.run_script(GET_VALUE, ["flow"])[:2], (0, "build it\n"))
        self.assertEqual(self.run_script(GET_VALUE, [])[:2], (0, "alpha: first\nflow: build it\n"))

    def test_a_session_given_works_on_that_session_alone(self) -> None:
        self.run_script(SET_VALUE, ["flow", "other", "--session", OTHER_SESSION_ID])
        self.assertEqual(read_values(self.sessions, OTHER_SESSION_ID), {"flow": "other"})
        self.assertEqual(read_values(self.sessions, SESSION_ID), {})

    def test_a_damaged_values_file_fails_a_set_and_a_get_with_a_message_and_is_kept(self) -> None:
        path = make_session_folder(self.sessions, SESSION_ID) / VALUES_FILE_NAME
        path.write_text("{broken", encoding="utf-8")
        for script, argv in ((SET_VALUE, ["flow", "value"]), (GET_VALUE, [])):
            code, output, messages = self.run_script(script, argv)
            self.assertEqual((code, output), (FAILURE_EXIT_CODE, ""))
            self.assertIn(VALUES_FILE_NAME, messages)
        self.assertEqual(path.read_text(encoding="utf-8"), "{broken")

    def test_each_unusable_name_session_or_wired_folder_is_refused_and_keeps_nothing(self) -> None:
        without_session = {WIRED_FOLDER_VARIABLE: str(self.wired)}
        cases = [
            (["Not A Name", "value"], self.environ),
            (["flow", "value"], without_session),
            (["flow", "value", "--session", "../escape"], self.environ),
            (["flow", "value"], {SESSION_ID_VARIABLE: SESSION_ID}),
            (["flow", "value"], {WIRED_FOLDER_VARIABLE: str(self.wired.parent / "missing"), SESSION_ID_VARIABLE: SESSION_ID}),
        ]
        for argv, environ in cases:
            with self.subTest(argv=argv, environ=environ):
                code, output, messages = self.run_script(SET_VALUE, argv, environ)
                self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
                self.assertTrue(messages.strip())
        self.assertFalse(self.sessions.exists())
        self.assertEqual(self.run_script(GET_VALUE, ["Not A Name"])[0], USAGE_EXIT_CODE)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
