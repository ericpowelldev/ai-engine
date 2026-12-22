"""Tests of the usage settings file: a file that lacks a key is not read, a script reads the settings of the module it was started for, and the wired folder is the session's or none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "usage_test_case.py", once=True)

usage_settings = kit.usage_settings
MODULE_FOLDER = kit.MODULE_FOLDER
MODULE_KEY = kit.MODULE_KEY

# CORE - TESTS ---------------------------------------------------------------- #


class UsageSettingsTest(kit.UsageSettingsTestCase):
    def test_a_settings_file_that_lacks_a_key_is_not_read(self) -> None:
        self.settings()
        path = self.wired / f"{kit.WIRED_MODULE}/{usage_settings.SETTINGS_FILE_NAME}"
        path.write_text(path.read_text(encoding="utf-8").replace(usage_settings.LEDGER_FOLDER_KEY, "other"), encoding="utf-8")
        self.assertIsNone(usage_settings.read_usage_settings(self.wired, MODULE_KEY))

    def test_a_script_reads_the_settings_of_the_module_it_was_started_for(self) -> None:
        written = self.settings()
        self.assertEqual(usage_settings.script_usage_settings(self.wired, {MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER)}), written)
        for environ in ({}, {MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER.parent / "other-module")}):
            with self.subTest(environ=environ):
                self.assertIsNone(usage_settings.script_usage_settings(self.wired, environ))

    def test_the_wired_folder_is_the_sessions_or_none(self) -> None:
        environ = {WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.assertEqual(usage_settings.session_wired_folder(environ), self.wired)
        self.assertIsNone(usage_settings.session_wired_folder({}))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
