"""Tests of cleanup.py: which session folders the cleanup removes, and which it leaves, at a time that each test gives."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file
from lib.__tests__.links import make_link
from lib.names.system_paths import is_link
from lib.sessions.folders import make_session_folder

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]

cleanup = import_module_file(MODULE_FOLDER / "features" / "cleanup" / "cleanup.py")

UNUSED_DAYS = 3
NOW = 1_000_000_000
LIMIT = NOW - UNUSED_DAYS * cleanup.SECONDS_PER_DAY
OLD = LIMIT - 100
RECENT = LIMIT + 100
OWN_ID = "own-session"

# CORE - TESTS ---------------------------------------------------------------- #


class CleanupTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sessions = self.root / "sessions"
        self.sessions.mkdir()

    def folder(self, session_id: str, started: int = OLD) -> Path:
        """Give a session's folder, made with the start time."""
        return make_session_folder(self.sessions, session_id, started)

    def file(self, path: Path, written: int = OLD) -> Path:
        """Write a file, creating the folders above it, and set the time it was written."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("kept", encoding="utf-8")
        os.utime(path, (written, written))
        return path

    def clean(self, session_id: str = OWN_ID, now: int = NOW) -> None:
        """Run the cleanup of a session's start at the test's time."""
        cleanup.clean_session_folders(self.sessions, session_id, UNUSED_DAYS, now)

    def test_only_an_old_folder_with_no_file_written_since_the_limit_is_removed(self) -> None:
        unused, empty, resumed, recent = (self.folder(name, started) for name, started in (("unused", OLD), ("empty", OLD), ("resumed", OLD), ("recent", RECENT)))
        self.file(unused / "deep" / "er" / "values.json")
        self.file(resumed / "deep" / "er" / "values.json", RECENT)
        self.file(recent / "values.json")
        self.clean()
        self.assertEqual([folder.exists() for folder in (unused, empty, resumed, recent)], [False, False, True, True])

    def test_the_times_of_folders_do_not_count(self) -> None:
        cleared = self.folder("cleared")
        log = self.file(cleared / "loaded-log.json")
        self.file(cleared / "values.json")
        log.unlink()
        self.clean()
        self.assertFalse(cleared.exists())

    def test_the_sessions_own_folder_is_marked_and_stays(self) -> None:
        own = self.folder(OWN_ID)
        self.clean()
        self.assertTrue((own / cleanup.USED_FILE_NAME).is_file())

    def test_a_folder_or_a_file_of_another_form_stays(self) -> None:
        other = self.file(self.sessions / "notes" / "a.txt")
        loose = self.file(self.sessions / f"{OLD}-loose")
        self.clean()
        self.assertTrue(other.exists() and loose.exists())

    def test_no_link_is_followed(self) -> None:
        # A time far ahead makes the links made now old, as no system call of every system sets a link's own time
        later = int(time.time()) + 10 * UNUSED_DAYS * cleanup.SECONDS_PER_DAY
        outside = self.file(self.root / "outside" / "new.txt", later)
        unused = self.folder("unused")
        make_link(outside.parent, unused / "linked")
        linked_folder = self.sessions / f"{OLD}-linked"
        make_link(outside.parent, linked_folder)
        self.clean(now=later)
        self.assertFalse(unused.exists())
        self.assertTrue(is_link(linked_folder) and outside.exists())

    def test_an_identifier_that_is_not_valid_or_a_missing_sessions_folder_removes_nothing(self) -> None:
        unused = self.folder("unused")
        self.clean("../escape")
        self.assertTrue(unused.exists())
        cleanup.clean_session_folders(self.root / "missing", OWN_ID, UNUSED_DAYS, NOW)
        self.assertFalse((self.root / "missing").exists())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
