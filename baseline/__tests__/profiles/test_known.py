"""Tests of the engine's known profiles and its record."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from baseline.file_names import KNOWN_PROFILES_FILE_NAME, LOCAL_FOLDER_NAME, RECORD_FILE_NAME
from baseline.profiles.known import add_known_profile, is_known_folder, list_known_profiles, read_known_profiles, read_record, write_record

# CORE - KNOWN TESTS ---------------------------------------------------------------- #


class KnownTestCase(unittest.TestCase):
    """Each test has a temporary engine root and a temporary place for profile folders."""

    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        base = Path(self._temporary.name)
        self.root = base / "engine"
        self.root.mkdir()
        self.profiles = base / "profiles"

    def make_profile(self, name: str) -> Path:
        """Make an empty profile folder."""
        folder = self.profiles / name
        folder.mkdir(parents=True)
        return folder

    def list_file(self) -> Path:
        """Give the path of the stored list."""
        return self.root / LOCAL_FOLDER_NAME / KNOWN_PROFILES_FILE_NAME


class TestKnownProfiles(KnownTestCase):
    """The list of known profiles."""

    def test_no_file_is_an_empty_list(self) -> None:
        self.assertEqual(list_known_profiles(self.root), ([], []))
        self.assertFalse(self.list_file().exists())

    def test_added_profiles_are_listed_in_order(self) -> None:
        first, second = self.make_profile("first"), self.make_profile("second")
        add_known_profile(self.root, "first", first)
        add_known_profile(self.root, "second", second)
        profiles, lines = list_known_profiles(self.root)
        self.assertEqual([(p.name, p.path) for p in profiles], [("first", str(first)), ("second", str(second))])
        self.assertEqual(lines, [])

    def test_adding_the_same_folder_again_replaces_its_entry(self) -> None:
        folder = self.make_profile("one")
        add_known_profile(self.root, "old", folder)
        add_known_profile(self.root, "new", folder)
        profiles, _ = list_known_profiles(self.root)
        self.assertEqual([p.name for p in profiles], ["new"])

    def test_a_folder_reached_through_a_link_is_the_same_folder(self) -> None:
        folder = self.make_profile("one")
        link = self.profiles / "link"
        link.symlink_to(folder, target_is_directory=True)
        add_known_profile(self.root, "linked", link)
        profiles, _ = list_known_profiles(self.root)
        self.assertTrue(is_known_folder(profiles, str(folder)))
        add_known_profile(self.root, "direct", folder)
        profiles, _ = list_known_profiles(self.root)
        self.assertEqual([p.name for p in profiles], ["direct"])
        self.assertFalse(is_known_folder(profiles, str(self.make_profile("other"))))

    def test_two_folders_may_share_a_name(self) -> None:
        add_known_profile(self.root, "same", self.make_profile("a"))
        add_known_profile(self.root, "same", self.make_profile("b"))
        profiles, _ = list_known_profiles(self.root)
        self.assertEqual(len(profiles), 2)

    def test_a_relative_folder_is_stored_absolute(self) -> None:
        folder = self.make_profile("rel")
        previous = os.getcwd()
        os.chdir(self.profiles)
        self.addCleanup(os.chdir, previous)
        add_known_profile(self.root, "rel", Path("rel"))
        profiles, _ = list_known_profiles(self.root)
        self.assertTrue(os.path.isabs(profiles[0].path))
        self.assertTrue(os.path.samefile(profiles[0].path, folder))

    def test_an_entry_whose_folder_is_gone_is_dropped_with_one_line(self) -> None:
        kept, gone_one, gone_two = self.make_profile("kept"), self.make_profile("g1"), self.make_profile("g2")
        for folder in (kept, gone_one, gone_two):
            add_known_profile(self.root, folder.name, folder)
        gone_one.rmdir()
        gone_two.rmdir()
        profiles, lines = list_known_profiles(self.root)
        self.assertEqual([p.name for p in profiles], ["kept"])
        self.assertEqual(len(lines), 1)
        self.assertIn(str(gone_one), lines[0])
        self.assertIn(str(gone_two), lines[0])
        again, again_lines = list_known_profiles(self.root)
        self.assertEqual([p.name for p in again], ["kept"])
        self.assertEqual(again_lines, [])

    def test_reading_keeps_an_entry_whose_folder_is_gone_and_changes_nothing(self) -> None:
        kept, gone = self.make_profile("kept"), self.make_profile("gone")
        for folder in (kept, gone):
            add_known_profile(self.root, folder.name, folder)
        gone.rmdir()
        stored_text = self.list_file().read_text(encoding="utf-8")
        profiles, lines = read_known_profiles(self.root)
        self.assertEqual(([p.name for p in profiles], lines), (["kept", "gone"], []))
        self.assertEqual(self.list_file().read_text(encoding="utf-8"), stored_text)
        self.assertEqual(read_known_profiles(self.root / "elsewhere"), ([], []))

    def test_an_unusable_list_is_empty_with_a_line_and_stays_on_disk(self) -> None:
        self.list_file().parent.mkdir(parents=True)
        self.list_file().write_text("{not json", encoding="utf-8")
        profiles, lines = list_known_profiles(self.root)
        self.assertEqual(profiles, [])
        self.assertEqual(len(lines), 1)
        self.assertEqual(self.list_file().read_text(encoding="utf-8"), "{not json")

    def test_adding_to_an_unusable_list_leaves_it_with_a_line(self) -> None:
        self.list_file().parent.mkdir(parents=True)
        folder = self.make_profile("one")
        for text in ("[]", '{"profiles": 3}'):
            with self.subTest(text=text):
                self.list_file().write_text(text, encoding="utf-8")
                lines = add_known_profile(self.root, "one", folder)
                self.assertEqual(len(lines), 1)
                self.assertEqual(self.list_file().read_text(encoding="utf-8"), text)

    def test_adding_a_known_folder_again_keeps_its_place(self) -> None:
        first, second = self.make_profile("first"), self.make_profile("second")
        add_known_profile(self.root, "bakery", first)
        add_known_profile(self.root, "bakery", second)
        self.assertEqual(add_known_profile(self.root, "bakery", first), [])
        profiles, _ = list_known_profiles(self.root)
        self.assertEqual([p.path for p in profiles], [str(first), str(second)])

    def test_malformed_entries_are_skipped(self) -> None:
        folder = self.make_profile("ok")
        self.list_file().parent.mkdir(parents=True)
        self.list_file().write_text(
            '{"profiles": [1, {"name": "x"}, {"name": "ok", "path": %s}]}' % ('"' + str(folder) + '"'),
            encoding="utf-8",
        )
        profiles, _ = list_known_profiles(self.root)
        self.assertEqual([p.name for p in profiles], ["ok"])


class TestRecord(KnownTestCase):
    """The record of what was written outside the engine."""

    def test_no_record_reads_as_empty(self) -> None:
        self.assertEqual(read_record(self.root), {})

    def test_a_written_record_reads_back_and_is_replaced_whole(self) -> None:
        write_record(self.root, {"a": 1, "b": {"c": [1, 2]}})
        self.assertEqual(read_record(self.root), {"a": 1, "b": {"c": [1, 2]}})
        write_record(self.root, {"d": True})
        self.assertEqual(read_record(self.root), {"d": True})

    def test_an_unreadable_record_raises(self) -> None:
        (self.root / LOCAL_FOLDER_NAME).mkdir()
        (self.root / LOCAL_FOLDER_NAME / RECORD_FILE_NAME).write_text("[1]", encoding="utf-8")
        with self.assertRaises(ValueError):
            read_record(self.root)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
