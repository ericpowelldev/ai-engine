"""Tests of the lock folder with an owner and an age: taking it names this process, a held lock ends the wait, and a lock whose owner is gone or that is past its age is broken."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lib.files.lock_folder import LOCK_OWNER_FILE, LOCK_POLL_SECONDS, acquire_lock, release_lock

# CONSTANTS ---------------------------------------------------------------- #

STALE_SECONDS = 30
WAIT_SECONDS = 1

# CORE - LOCK FOLDER TESTS ---------------------------------------------------------------- #


class LockFolderTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.lock = Path(temporary.name) / "file.lock"

    def hold(self, owner: int) -> float:
        """Make the lock folder as its owner leaves it, and give its time of change."""
        self.lock.mkdir()
        (self.lock / LOCK_OWNER_FILE).write_text(str(owner), encoding="ascii")
        return self.lock.stat().st_mtime

    def test_taking_the_lock_names_this_process_and_releasing_removes_it(self) -> None:
        self.assertTrue(acquire_lock(self.lock, 0, STALE_SECONDS))
        self.assertEqual((self.lock / LOCK_OWNER_FILE).read_text(encoding="ascii"), str(os.getpid()))
        self.assertEqual([path.name for path in self.lock.parent.iterdir()], [self.lock.name])
        release_lock(self.lock)
        self.assertFalse(self.lock.exists())
        release_lock(self.lock)

    def test_a_held_lock_ends_the_wait_without_taking_it(self) -> None:
        modified = self.hold(os.getpid())
        moments = {"elapsed": 0.0}

        def sleep(seconds: float) -> None:
            """Move the fake time forward by the seconds, without waiting."""
            moments["elapsed"] += seconds

        self.assertFalse(acquire_lock(self.lock, WAIT_SECONDS, STALE_SECONDS, lambda: modified + moments["elapsed"], sleep))
        self.assertAlmostEqual(moments["elapsed"], WAIT_SECONDS, delta=LOCK_POLL_SECONDS)
        self.assertTrue(self.lock.is_dir())

    def test_a_lock_let_go_while_another_process_tries_for_it_is_waited_for(self) -> None:
        self.hold(os.getpid())
        rename = os.rename

        def rename_as_the_holder_lets_go(source: Path, target: Path) -> None:
            """Move the folder, with the lock let go right after a move that failed."""
            try:
                rename(source, target)
            except OSError:
                release_lock(self.lock)
                raise

        with mock.patch("lib.files.lock_folder.os.rename", rename_as_the_holder_lets_go):
            self.assertTrue(acquire_lock(self.lock, WAIT_SECONDS, STALE_SECONDS, sleep=lambda seconds: None))

    def test_a_lock_whose_owner_is_gone_is_broken_and_taken_at_once(self) -> None:
        gone = subprocess.Popen([sys.executable, "-c", "pass"])
        gone.wait()
        modified = self.hold(gone.pid)
        self.assertTrue(acquire_lock(self.lock, 0, STALE_SECONDS, lambda: modified))
        self.assertEqual((self.lock / LOCK_OWNER_FILE).read_text(encoding="ascii"), str(os.getpid()))

    def test_a_lock_past_its_age_is_broken_even_with_a_live_owner(self) -> None:
        modified = self.hold(os.getpid())
        self.assertFalse(acquire_lock(self.lock, 0, STALE_SECONDS, lambda: modified + STALE_SECONDS - 1))
        self.assertTrue(acquire_lock(self.lock, 0, STALE_SECONDS, lambda: modified + STALE_SECONDS + 1))


if __name__ == "__main__":
    unittest.main()
