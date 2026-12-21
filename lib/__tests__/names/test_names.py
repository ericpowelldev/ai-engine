"""Tests of the checks of names: a name that builds a path, and a launcher's name."""

# IMPORTS ---------------------------------------------------------------- #

import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lib.names.names import PATH_HASH_DIGITS, is_valid_path_name, launcher_name, launcher_name_issue, path_hash, path_key, real_path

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


class PathKeyTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def folder(self, relative: str) -> Path:
        """Make a folder under the test's root and give its path."""
        path = self.root / relative
        path.mkdir(parents=True)
        return path

    def test_the_key_is_the_final_name_as_a_path_name_then_the_path_hash(self) -> None:
        folder = self.folder("Seed Library!")
        key = path_key(folder)
        self.assertTrue(key.startswith("seed-library-"))
        self.assertTrue(key.endswith(f"-{path_hash(folder)}"))
        self.assertTrue(is_valid_path_name(key))
        self.assertIsNotNone(re.fullmatch(f"[0-9a-f]{{{PATH_HASH_DIGITS}}}", path_hash(folder)))

    def test_two_folders_with_one_final_name_get_different_keys(self) -> None:
        self.assertNotEqual(path_key(self.folder("a/notes")), path_key(self.folder("b/notes")))

    def test_a_symlink_and_its_target_get_one_key(self) -> None:
        target = self.folder("real/notes")
        link = self.root / "link"
        link.symlink_to(target, target_is_directory=True)
        self.assertEqual(real_path(link), real_path(target))
        self.assertEqual(path_key(link), path_key(target))

    def test_a_hidden_module_folder_gives_its_name_without_the_dot(self) -> None:
        folder = self.folder("atlas/.module")
        self.assertEqual(path_key(folder), f"module-{path_hash(folder)}")

    def test_a_final_name_with_no_letter_or_digit_gives_the_hash_alone(self) -> None:
        folder = self.folder("___")
        self.assertEqual(path_key(folder), path_hash(folder))

    def test_the_home_folder_is_expanded(self) -> None:
        with mock.patch.dict(os.environ, {"HOME": str(self.root), "USERPROFILE": str(self.root)}):
            self.assertEqual(real_path("~/notes"), real_path(self.root / "notes"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
