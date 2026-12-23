"""Tests of loaded_log.py: the per-session log of the skills a session loaded, its lock, and its clearing."""

from __future__ import annotations

# IMPORTS ---------------------------------------------------------------- #

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file
from lib.files.lock_folder import LOCK_OWNER_FILE
from lib.sessions.folders import find_session_folder, make_session_folder, session_folders

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
CODE_FOLDER = MODULE_FOLDER / "features" / "on_demand"

loaded_log = import_module_file(CODE_FOLDER / "loaded_log.py")

SESSION_ID = "session-1"

# CORE - TESTS ---------------------------------------------------------------- #


class LoadedLogTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.sessions = Path(temporary.name)

    def folder(self, session_id: str = SESSION_ID) -> Path:
        """Give the folder of a session that has one."""
        return find_session_folder(self.sessions, session_id)

    def test_a_name_is_added_once_in_order_and_each_session_has_its_own_log(self) -> None:
        for name in ("b", "a", "b"):
            self.assertTrue(loaded_log.add_loaded(self.sessions, SESSION_ID, name))
        loaded_log.add_loaded(self.sessions, "session-2", "c")
        self.assertEqual(loaded_log.read_loaded(self.folder()), ["b", "a"])
        self.assertEqual(loaded_log.read_loaded(self.folder("session-2")), ["c"])
        self.assertEqual(sorted(path.name for path in self.folder().iterdir()), [loaded_log.LOADED_LOG_FILE_NAME])

    def leftover_lock(self, owner: int) -> Path:
        """Make the session's lock folder as a process that still holds it, or was killed holding it, leaves it."""
        lock = make_session_folder(self.sessions, SESSION_ID) / loaded_log.LOCK_FOLDER_NAME
        lock.mkdir()
        (lock / LOCK_OWNER_FILE).write_text(str(owner), encoding="ascii")
        return lock

    def test_an_invalid_session_an_empty_name_and_a_lock_that_cannot_be_had_write_nothing(self) -> None:
        self.assertFalse(loaded_log.add_loaded(self.sessions, "../x", "a"))
        self.assertFalse(loaded_log.add_loaded(self.sessions, SESSION_ID, ""))
        self.assertEqual(session_folders(self.sessions), [])
        lock = self.leftover_lock(os.getpid())
        self.assertFalse(loaded_log.add_loaded(self.sessions, SESSION_ID, "a", wait_seconds=0))
        self.assertEqual(loaded_log.read_loaded(self.folder()), [])
        self.assertTrue(lock.is_dir())

    def test_a_lock_left_by_a_process_that_is_gone_or_past_its_age_is_broken(self) -> None:
        gone = subprocess.Popen([sys.executable, "-c", "pass"])
        gone.wait()
        lock = self.leftover_lock(gone.pid)
        self.assertTrue(loaded_log.add_loaded(self.sessions, SESSION_ID, "a", wait_seconds=0))
        self.leftover_lock(os.getpid())
        aged = lock.stat().st_mtime + loaded_log.STALE_LOCK_SECONDS + 1
        self.assertTrue(loaded_log.add_loaded(self.sessions, SESSION_ID, "b", wait_seconds=0, clock=lambda: aged))
        self.assertEqual(loaded_log.read_loaded(self.folder()), ["a", "b"])
        self.assertFalse(lock.exists())

    def test_clearing_a_sessions_log_removes_a_leftover_lock(self) -> None:
        self.assertTrue(loaded_log.add_loaded(self.sessions, SESSION_ID, "a"))
        lock = self.leftover_lock(os.getpid())
        loaded_log.clear_session_log(self.sessions, SESSION_ID)
        self.assertFalse(lock.exists())
        self.assertTrue(loaded_log.add_loaded(self.sessions, SESSION_ID, "b", wait_seconds=0))
        self.assertEqual(loaded_log.read_loaded(self.folder()), ["b"])

    def test_a_name_keeps_only_letters_digits_colons_hyphens_and_underscores(self) -> None:
        self.assertEqual(loaded_log.clean_name('we"ird name/../x:y_z-1'), "weirdnamex:y_z-1")
        self.assertEqual(loaded_log.clean_name(None), "")

    def test_clearing_removes_a_sessions_log_or_the_logs_older_than_the_days_kept(self) -> None:
        for session in ("old", "new"):
            loaded_log.add_loaded(self.sessions, session, "a")
        old_log = self.folder("old") / loaded_log.LOADED_LOG_FILE_NAME
        now = time.time()
        os.utime(old_log, (now - 3 * loaded_log.SECONDS_PER_DAY, now - 3 * loaded_log.SECONDS_PER_DAY))
        loaded_log.clear_old_logs(self.sessions, 2, now)
        self.assertFalse(old_log.exists())
        self.assertEqual(loaded_log.read_loaded(self.folder("new")), ["a"])
        loaded_log.clear_session_log(self.sessions, "new")
        self.assertEqual(loaded_log.read_loaded(self.folder("new")), [])


if __name__ == "__main__":
    unittest.main()
