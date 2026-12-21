"""Tests of the checks of names: a name that builds a path, and a launcher's name."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lib.names.names import is_valid_path_name, launcher_name, launcher_name_issue

# CORE - NAMES TESTS ---------------------------------------------------------------- #


class IsValidPathNameTest(unittest.TestCase):
    def test_lowercase_letters_and_digits_joined_by_single_hyphens_are_valid(self) -> None:
        for name in ("a", "work", "work-2", "a1-b2-c3", "9"):
            with self.subTest(name=name):
                self.assertTrue(is_valid_path_name(name))

    def test_other_forms_are_not_valid(self) -> None:
        for name in ("", "Work", "-a", "a-", "a--b", "a_b", "a.b", "a/b", "..", "a b", None, 3):
            with self.subTest(name=name):
                self.assertFalse(is_valid_path_name(name))


class LauncherNameTest(unittest.TestCase):
    def test_joins_the_brand_and_the_profile_name_with_a_hyphen(self) -> None:
        self.assertEqual(launcher_name("brand", "work"), "brand-work")


class LauncherNameIssueTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.folder = Path(self._temp.name).resolve()
        self.programs = self.folder / "programs"
        self.programs.mkdir()
        patcher = mock.patch.dict(os.environ, {"PATH": str(self.programs)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def put_program(self, name: str, folder: Path) -> Path:
        """Create an executable file of a name in a folder, on the path when the folder is the programs folder."""
        folder.mkdir(parents=True, exist_ok=True)
        program = folder / name
        program.write_text("#!/bin/sh\n", encoding="utf-8")
        program.chmod(0o755)
        return program

    def test_a_free_name_has_no_issue(self) -> None:
        self.assertIsNone(launcher_name_issue("brand", "work"))

    def test_a_bad_form_of_either_part_is_refused_and_named(self) -> None:
        self.assertIn("brand", launcher_name_issue("Brand", "work"))
        self.assertIn("profile name", launcher_name_issue("brand", "a_b"))

    def test_a_program_of_the_machine_that_the_name_would_shadow_is_refused(self) -> None:
        program = self.put_program("brand-work", self.programs)
        issue = launcher_name_issue("brand", "work")
        self.assertIn("brand-work", issue)
        self.assertIn(str(program), issue)

    def test_a_program_in_an_exempt_folder_is_not_a_shadow(self) -> None:
        self.put_program("brand-work", self.programs)
        self.assertIsNone(launcher_name_issue("brand", "work", [self.programs]))

    def test_a_program_outside_every_exempt_folder_is_still_a_shadow(self) -> None:
        self.put_program("brand-work", self.programs)
        other = self.folder / "other"
        other.mkdir()
        self.assertIsNotNone(launcher_name_issue("brand", "work", [other]))

    def test_a_program_of_another_name_does_not_shadow(self) -> None:
        self.put_program("brand-play", self.programs)
        self.assertIsNone(launcher_name_issue("brand", "work"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
