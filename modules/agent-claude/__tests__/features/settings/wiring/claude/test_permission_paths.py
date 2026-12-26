"""Tests of the paths of Claude's permission rules."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from baseline.__tests__.engine_test_helpers import wiring_file

from .....wiring_test_kit import BRAND, MODULE_FOLDER

# VARIABLES ---------------------------------------------------------------- #

PATHS = wiring_file(MODULE_FOLDER, "settings", BRAND, "permission_paths")

# CORE - TESTS ---------------------------------------------------------------- #


class PermissionPathsTest(unittest.TestCase):
    def test_a_path_on_a_drive_becomes_an_absolute_path_that_starts_with_the_drive(self) -> None:
        for rule in ("Read(/D:/Work/**)", "Read(//D:\\Work/**)", "Read(d:/Work/**)"):
            with self.subTest(rule=rule):
                self.assertEqual(PATHS.permission_rule(rule), "Read(//d/Work/**)")

    def test_a_rule_without_a_drive_path_stays(self) -> None:
        for rule in ("Read(//work/**)", "Edit(/src/**)", "Read(~/a:/b)", "Bash('D:\\python.exe' *)", "WebFetch(domain:a.example)", 3):
            with self.subTest(rule=rule):
                self.assertEqual(PATHS.permission_rule(rule), rule)

    def test_only_the_permission_lists_of_the_settings_change(self) -> None:
        settings = {"model": "D:/a", "permissions": {"deny": ["Edit(/D:/a/**)"], "defaultMode": "plan"}}
        self.assertEqual(PATHS.with_permission_paths(settings), {"model": "D:/a", "permissions": {"deny": ["Edit(//d/a/**)"], "defaultMode": "plan"}})
        self.assertEqual(PATHS.with_permission_paths({"permissions": None}), {"permissions": None})


if __name__ == "__main__":
    unittest.main()
