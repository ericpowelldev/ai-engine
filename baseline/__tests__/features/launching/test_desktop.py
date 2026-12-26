"""Tests of the desktop-app line: given from the launch facts, and written nowhere."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.launching.desktop import (
    DEFAULT_APP_LABEL,
    POSIX_DESKTOP_INTRO,
    WINDOWS_DESKTOP_INTRO,
    DesktopRefusal,
    desktop_lines,
)
from baseline.features.launching.launch_facts import DesktopFacts
from baseline.features.launching.machine import WINDOWS
from baseline.features.launching.shell_lines import escape_double_quoted

# CONSTANTS ---------------------------------------------------------------- #

FOLDER = Path("/wired/brandx")

# CORE - DESKTOP LINES TESTS ---------------------------------------------------------------- #


class TestDesktopLines(unittest.TestCase):
    """The lines that point a desktop app at a wired folder."""

    def test_the_posix_lines_name_the_variable_and_the_wired_folder(self) -> None:
        lines = desktop_lines(DesktopFacts(variable="BRANDX_CONFIG_DIR", app_label="Brandx"), "brandx", FOLDER, "mac")
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], POSIX_DESKTOP_INTRO.format(variable="BRANDX_CONFIG_DIR", app="Brandx"))
        self.assertTrue(lines[1].startswith("export BRANDX_CONFIG_DIR="))
        self.assertIn(escape_double_quoted(str(FOLDER)), lines[1])

    def test_the_windows_lines_set_a_user_variable(self) -> None:
        lines = desktop_lines(DesktopFacts(variable="BRANDX_CONFIG_DIR", app_label="Brandx"), "brandx", FOLDER, WINDOWS)
        self.assertEqual(lines[0], WINDOWS_DESKTOP_INTRO.format(app="Brandx"))
        self.assertTrue(lines[1].startswith("[Environment]::SetEnvironmentVariable("))
        self.assertIn(str(FOLDER), lines[1])
        self.assertTrue(lines[1].endswith("'User')"))

    def test_a_missing_app_label_names_the_default(self) -> None:
        lines = desktop_lines(DesktopFacts(variable="BRANDX_CONFIG_DIR", app_label=None), "brandx", FOLDER, "mac")
        self.assertIn(DEFAULT_APP_LABEL, lines[0])

    def test_a_brand_with_no_variable_is_refused(self) -> None:
        with self.assertRaises(DesktopRefusal):
            desktop_lines(DesktopFacts(variable=None, app_label="Brandx"), "brandx", FOLDER, "mac")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
