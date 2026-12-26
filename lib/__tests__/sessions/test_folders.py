"""Tests of the folders of sessions: the form of a name, finding one by its identifier, and making it once."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from lib.__tests__.links import make_link
from lib.files.lock_folder import acquire_lock, release_lock
from lib.sessions.folders import (
    SESSION_FOLDER_LOCK_NAME,
    SESSION_FOLDER_STALE_LOCK_SECONDS,
    find_session_folder,
    is_valid_session_id,
    make_session_folder,
    session_folders,
    started_of,
)

# CONSTANTS ---------------------------------------------------------------- #

UNSAFE_IDS = ("", "../x", "a/b", "a b", "a.b", "a\n")

# CORE - SESSION FOLDERS TESTS ---------------------------------------------------------------- #


class SessionFoldersTest(unittest.TestCase):
    def setUp(self) -> None:
        self.parent = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.parent, True)

    def folder(self, name: str) -> Path:
        """Make a folder of the parent."""
        folder = self.parent / name
        folder.mkdir()
        return folder

    def test_letters_digits_hyphens_and_underscores_are_a_valid_identifier(self) -> None:
        self.assertTrue(is_valid_session_id("Sess-1_a"))
        for session_id in (*UNSAFE_IDS, None, 5):
            self.assertFalse(is_valid_session_id(session_id), session_id)

    def test_an_unsafe_identifier_finds_and_makes_nothing(self) -> None:
        for session_id in UNSAFE_IDS:
            self.assertIsNone(find_session_folder(self.parent, session_id), session_id)
            self.assertIsNone(make_session_folder(self.parent, session_id), session_id)
        self.assertEqual(list(self.parent.iterdir()), [])

    def test_a_folder_is_made_with_its_start_once_and_found_by_its_identifier(self) -> None:
        parent = self.parent / "sessions"
        self.assertIsNone(find_session_folder(parent, "s-1"))
        self.assertFalse(parent.exists())
        folder = make_session_folder(parent, "s-1", started=100.9)
        self.assertEqual(folder, parent / "100-s-1")
        self.assertEqual(started_of(folder), 100)
        self.assertEqual(make_session_folder(parent, "s-1", started=200), folder)
        self.assertEqual(find_session_folder(parent, "s-1"), folder)

    def test_without_a_start_given_the_folder_takes_the_time_now(self) -> None:
        self.assertEqual(make_session_folder(self.parent, "a", clock=lambda: 50).name, "50-a")

    def test_an_identifier_that_ends_another_identifier_is_not_it(self) -> None:
        longer = self.folder("100-5-abc")
        self.assertIsNone(find_session_folder(self.parent, "abc"))
        self.assertEqual(find_session_folder(self.parent, "5-abc"), longer)

    def test_of_two_folders_of_one_session_the_earliest_start_wins(self) -> None:
        self.folder("1000-s")
        earliest = self.folder("999-s")
        self.assertEqual(find_session_folder(self.parent, "s"), earliest)
        self.assertEqual(make_session_folder(self.parent, "s"), earliest)

    def test_a_maker_that_waits_for_another_gives_the_folder_the_other_made(self) -> None:
        lock = self.parent / SESSION_FOLDER_LOCK_NAME.format(session_id="s")
        self.assertTrue(acquire_lock(lock, 0, SESSION_FOLDER_STALE_LOCK_SECONDS))

        def finish_other_maker(_seconds: float) -> None:
            """Make the other maker's folder and release its lock while this maker waits."""
            self.folder("7-s")
            release_lock(lock)

        self.assertEqual(make_session_folder(self.parent, "s", started=8, sleep=finish_other_maker), self.parent / "7-s")
        self.assertEqual(sorted(os.listdir(self.parent)), ["7-s"])

    def test_only_folders_of_the_form_are_listed_and_no_link(self) -> None:
        second, first = self.folder("20-b"), self.folder("3-a")
        self.folder("plain")
        self.folder(".s.lock")
        (self.parent / "4-file").write_text("x", encoding="utf-8")
        make_link(first, self.parent / "5-link")
        self.assertEqual(session_folders(self.parent), [first, second])
        self.assertEqual(session_folders(self.parent / "missing"), [])
        self.assertIsNone(started_of(self.parent / "plain"))

    def test_a_folder_that_cannot_be_made_raises_an_os_error(self) -> None:
        blocked = self.parent / "file"
        blocked.write_text("x", encoding="utf-8")
        with self.assertRaises(OSError):
            make_session_folder(blocked, "s")


if __name__ == "__main__":
    unittest.main()
