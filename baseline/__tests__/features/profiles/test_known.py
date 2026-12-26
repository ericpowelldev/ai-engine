"""Tests of the engine's known profiles."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import KNOWN_PROFILES_FILE_NAME, LOCAL_FOLDER_NAME
from baseline.features.profiles.known import add_known_profile, is_known_folder, list_known_profiles, read_known_profiles
from lib.__tests__.links import make_link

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
        add_known_profile(self.root, first)
        add_known_profile(self.root, second)
        profiles, lines = list_known_profiles(self.root)
        self.assertEqual([p.path for p in profiles], [str(first), str(second)])
        self.assertEqual(lines, [])

    def test_adding_the_same_folder_again_keeps_one_entry(self) -> None:
        folder = self.make_profile("one")
        add_known_profile(self.root, folder)
        add_known_profile(self.root, folder)
        profiles, _ = list_known_profiles(self.root)
        self.assertEqual([p.path for p in profiles], [str(folder)])

    def test_a_folder_reached_through_a_link_is_the_same_folder(self) -> None:
        folder = self.make_profile("one")
        link = self.profiles / "link"
        make_link(folder, link)
        add_known_profile(self.root, link)
        profiles, _ = list_known_profiles(self.root)
        self.assertTrue(is_known_folder(profiles, str(folder)))
        add_known_profile(self.root, folder)
        profiles, _ = list_known_profiles(self.root)
        self.assertEqual([p.path for p in profiles], [str(folder)])
        self.assertFalse(is_known_folder(profiles, str(self.make_profile("other"))))

    def test_the_list_holds_only_the_path_of_each_profile(self) -> None:
        a, b = self.make_profile("a"), self.make_profile("b")
        for folder in (a, b):
            write_json(folder / "profile.json", {"name": "same"})
            add_known_profile(self.root, folder)
        self.assertEqual(json.loads(self.list_file().read_text(encoding="utf-8")), {"profiles": [{"path": str(a)}, {"path": str(b)}]})

    def test_a_relative_folder_is_stored_absolute(self) -> None:
        folder = self.make_profile("rel")
        previous = os.getcwd()
        os.chdir(self.profiles)
        self.addCleanup(os.chdir, previous)
        add_known_profile(self.root, Path("rel"))
        profiles, _ = list_known_profiles(self.root)
        self.assertTrue(os.path.isabs(profiles[0].path))
        self.assertTrue(os.path.samefile(profiles[0].path, folder))

    def test_an_entry_whose_folder_is_gone_is_dropped_with_one_line(self) -> None:
        kept, gone_one, gone_two = self.make_profile("kept"), self.make_profile("g1"), self.make_profile("g2")
        for folder in (kept, gone_one, gone_two):
            add_known_profile(self.root, folder)
        gone_one.rmdir()
        gone_two.rmdir()
        profiles, lines = list_known_profiles(self.root)
        self.assertEqual([p.path for p in profiles], [str(kept)])
        self.assertEqual(len(lines), 1)
        self.assertIn(str(gone_one), lines[0])
        self.assertIn(str(gone_two), lines[0])
        again, again_lines = list_known_profiles(self.root)
        self.assertEqual([p.path for p in again], [str(kept)])
        self.assertEqual(again_lines, [])

    def test_reading_keeps_an_entry_whose_folder_is_gone_and_changes_nothing(self) -> None:
        kept, gone = self.make_profile("kept"), self.make_profile("gone")
        for folder in (kept, gone):
            add_known_profile(self.root, folder)
        gone.rmdir()
        stored_text = self.list_file().read_text(encoding="utf-8")
        profiles, lines = read_known_profiles(self.root)
        self.assertEqual(([p.path for p in profiles], lines), ([str(kept), str(gone)], []))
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
                lines = add_known_profile(self.root, folder)
                self.assertEqual(len(lines), 1)
                self.assertEqual(self.list_file().read_text(encoding="utf-8"), text)

    def test_adding_a_known_folder_again_keeps_its_place(self) -> None:
        first, second = self.make_profile("first"), self.make_profile("second")
        add_known_profile(self.root, first)
        add_known_profile(self.root, second)
        self.assertEqual(add_known_profile(self.root, first), [])
        profiles, _ = list_known_profiles(self.root)
        self.assertEqual([p.path for p in profiles], [str(first), str(second)])

    def test_malformed_entries_are_skipped(self) -> None:
        folder = self.make_profile("ok")
        self.list_file().parent.mkdir(parents=True)
        self.list_file().write_text(
            '{"profiles": [1, {"name": "x"}, {"path": %s}]}' % json.dumps(str(folder)),
            encoding="utf-8",
        )
        profiles, _ = list_known_profiles(self.root)
        self.assertEqual([p.path for p in profiles], [str(folder)])


@unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "folder modes do not stop this process")
class TestFailedWrites(KnownTestCase):
    """A list that cannot be written gives a line and no traceback."""

    def lock_local_folder(self) -> None:
        """Make the engine's `.local/` read-only until the test ends."""
        local = self.root / LOCAL_FOLDER_NAME
        os.chmod(local, 0o500)
        self.addCleanup(os.chmod, local, 0o700)

    def test_dropping_a_gone_folder_that_cannot_be_written_gives_a_line(self) -> None:
        folder = self.make_profile("one")
        add_known_profile(self.root, folder)
        folder.rmdir()
        self.lock_local_folder()
        profiles, lines = list_known_profiles(self.root)
        self.assertEqual(profiles, [])
        self.assertEqual(len(lines), 1)
        self.assertIn("could not be written", lines[0])

    def test_adding_a_folder_that_cannot_be_written_gives_a_line(self) -> None:
        (self.root / LOCAL_FOLDER_NAME).mkdir()
        self.lock_local_folder()
        lines = add_known_profile(self.root, self.make_profile("one"))
        self.assertEqual(len(lines), 1)
        self.assertIn("could not be written", lines[0])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
