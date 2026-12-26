"""Tests of the checks of names: a name that builds a path, and a launcher's name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lib.__tests__.links import make_link
from lib.names.names import ENGINE_MODULE_PREFIX, PATH_HASH_DIGITS, is_inside, is_valid_path_name, launcher_name, launcher_name_issue, module_names, path_hash, path_key, real_path, relative_path, same_folder, stays_inside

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
        """Create an executable file of a name in a folder, on the path when the folder is the programs folder. Windows finds it by its suffix."""
        folder.mkdir(parents=True, exist_ok=True)
        program = folder / (f"{name}.cmd" if os.name == "nt" else name)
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
        self.assertIn(os.path.normcase(str(program)), os.path.normcase(issue))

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
        make_link(target, link)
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


class OtherSpellingTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.folder = self.root / "Seed Library"
        self.folder.mkdir()
        self.other = self.root / "sEED lIBRARY"
        self.ignores_case = self.other.exists()

    def test_the_spelling_on_disk_is_kept_as_it_is(self) -> None:
        self.assertEqual(real_path(self.folder), os.path.normcase(str(self.folder)))
        self.assertEqual(real_path(self.folder / "New" / "Leaf"), os.path.normcase(str(self.folder / "New" / "Leaf")))

    def test_two_spellings_give_one_key_only_where_the_disk_ignores_case(self) -> None:
        self.assertEqual(path_key(self.other) == path_key(self.folder), self.ignores_case)
        self.assertEqual(same_folder(self.other, self.folder), self.ignores_case)
        self.assertEqual(is_inside(self.other / "leaf", self.folder), self.ignores_case)

    def test_the_part_that_exists_takes_the_spelling_on_disk_and_the_rest_stays_as_typed(self) -> None:
        if not self.ignores_case:
            self.skipTest("the disk tells cases apart")
        self.assertEqual(real_path(self.other / "New" / "Leaf"), real_path(self.folder / "New" / "Leaf"))

    def test_a_file_with_two_names_keeps_the_name_it_is_reached_by(self) -> None:
        first, second = self.folder / "First.txt", self.root / "Second.txt"
        first.write_text("x", encoding="utf-8")
        os.link(first, second)
        self.assertEqual([real_path(path) for path in (first, second)], [os.path.normcase(str(path)) for path in (first, second)])

    def test_a_folder_that_cannot_be_opened_keeps_its_name_as_typed(self) -> None:
        self.folder.chmod(0)
        self.addCleanup(self.folder.chmod, 0o700)
        self.assertEqual(real_path(self.folder), os.path.normcase(str(self.folder)))


class StaysInsideTest(unittest.TestCase):
    def test_a_relative_path_without_a_step_up_stays_inside(self) -> None:
        self.assertTrue(stays_inside("docs/a.md"))

    def test_an_absolute_path_or_a_step_up_leaves_the_folder(self) -> None:
        for relative in ("/etc/a", "../a", "docs\\..\\..\\a"):
            self.assertFalse(stays_inside(relative), relative)

    def test_only_windows_reads_a_drive_in_a_path(self) -> None:
        for relative in ("C:/shelf/a.md", "C:a.md"):
            with self.subTest(relative=relative):
                self.assertEqual(stays_inside(relative), os.name != "nt")


class FolderRelationTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def folder(self, relative: str) -> Path:
        """Make a folder under the test's root and give its path."""
        path = self.root / relative
        path.mkdir(parents=True)
        return path

    def test_a_path_below_a_folder_is_inside_it(self) -> None:
        outer = self.folder("outer")
        inner = self.folder("outer/inner/deep")
        self.assertTrue(is_inside(inner, outer))
        self.assertTrue(is_inside(inner, outer, same_counts=False))

    def test_the_folder_itself_is_inside_only_when_the_same_counts(self) -> None:
        outer = self.folder("outer")
        self.assertTrue(is_inside(outer, outer))
        self.assertFalse(is_inside(outer, outer, same_counts=False))

    def test_a_path_outside_a_folder_is_not_inside_it(self) -> None:
        two = self.folder("two")
        self.assertFalse(is_inside(self.folder("one"), two))
        self.assertFalse(is_inside(self.root, two))

    def test_a_folder_whose_name_starts_another_folders_name_is_not_inside_it(self) -> None:
        self.assertFalse(is_inside(self.folder("outer-more"), self.folder("outer")))

    def test_a_path_reached_through_a_link_is_inside_the_linked_folder(self) -> None:
        outer = self.folder("outer")
        inner = self.folder("outer/inner")
        link = self.root / "link"
        make_link(outer, link)
        self.assertTrue(is_inside(link / "inner", outer, same_counts=False))
        self.assertTrue(is_inside(inner, link, same_counts=False))

    def test_a_relative_path_follows_the_links_of_both_ends(self) -> None:
        outer = self.folder("outer")
        self.folder("outer/inner/deep")
        link = self.root / "link"
        make_link(outer, link)
        self.assertEqual(relative_path(link / "inner" / "deep", outer), "inner/deep")
        self.assertEqual(relative_path(outer / "inner" / "deep", link), "inner/deep")

    @unittest.skipUnless(os.name == "nt", "only Windows has drives")
    def test_a_path_on_another_drive_is_given_whole(self) -> None:
        self.assertEqual(relative_path("C:\\shelf\\a.md", "Q:\\work"), "C:/shelf/a.md")

    def test_two_spellings_of_one_folder_are_the_same_folder(self) -> None:
        target = self.folder("real")
        link = self.root / "link"
        make_link(target, link)
        self.assertTrue(same_folder(link, target))
        self.assertTrue(same_folder(target, self.root / "real" / ".." / "real"))

    def test_two_different_folders_are_not_the_same_folder(self) -> None:
        self.assertFalse(same_folder(self.folder("one"), self.folder("two")))


class ModuleFilePathTest(unittest.TestCase):
    def test_a_module_is_named_by_the_words_of_its_folder_and_by_its_key_on_a_clash_or_with_no_words(self) -> None:
        folders = {"shop-1": "/a/Shop", "shop-2": "/b/shop", "oven-3": "/a/Oven Watch", "4": "/a/++"}
        self.assertEqual(module_names(folders), {"shop-1": "shop-1", "shop-2": "shop-2", "oven-3": "oven-watch", "4": "4"})

    def test_a_module_of_the_engine_stands_beside_another_of_its_folder_name_or_of_its_name(self) -> None:
        folders = {"own": "/e/modules/till", "plain": "/a/till", "taken": "/a/engine-till", "other": "/a/oven"}
        names = module_names(folders, {"own"})
        self.assertEqual(names, {"own": f"{ENGINE_MODULE_PREFIX}till", "plain": "till", "taken": "taken", "other": "oven"})


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
