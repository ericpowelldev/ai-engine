"""Tests of the usage ledger's lock: a lock that stays held ends the wait, and a lock left by a gone process or gone stale is taken."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lib.files.lock_folder import LOCK_OWNER_FILE, LOCK_POLL_SECONDS
from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "usage_test_case.py", once=True)

usage_state = kit.usage_state
LOCK_WAIT = kit.LOCK_WAIT

# CORE - LOCK ---------------------------------------------------------------- #


class UsageLockTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name) / "ledger"

    def hold_lock(self, owner: int) -> Path:
        """Make a lock folder that names the process id as its owner."""
        held = self.folder / usage_state.LOCK_FOLDER
        held.mkdir(parents=True)
        (held / LOCK_OWNER_FILE).write_text(str(owner), encoding="ascii")
        return held

    def test_a_lock_that_stays_held_ends_the_wait_without_taking_it(self) -> None:
        held = self.hold_lock(os.getpid())
        moments = {"elapsed": 0.0}
        modified = held.stat().st_mtime

        def sleep(seconds: float) -> None:
            """Move the fake time forward by the seconds, without waiting."""
            moments["elapsed"] += seconds

        self.assertFalse(usage_state.acquire_lock(self.folder, LOCK_WAIT, lambda: modified + moments["elapsed"], sleep))
        self.assertTrue(held.exists())
        self.assertAlmostEqual(moments["elapsed"], LOCK_WAIT, delta=LOCK_POLL_SECONDS)

    def test_a_lock_left_by_a_process_that_is_gone_is_taken_at_once(self) -> None:
        gone = subprocess.Popen([sys.executable, "-c", "pass"])
        gone.wait()
        held = self.hold_lock(gone.pid)
        modified = held.stat().st_mtime
        sleeps = []
        self.assertTrue(usage_state.acquire_lock(self.folder, LOCK_WAIT, lambda: modified, sleeps.append))
        self.assertEqual(sleeps, [])
        self.assertEqual((held / LOCK_OWNER_FILE).read_text(encoding="ascii"), str(os.getpid()))
        usage_state.release_lock(self.folder)
        self.assertFalse(held.exists())

    def test_a_stale_lock_is_removed_and_taken(self) -> None:
        held = self.folder / usage_state.LOCK_FOLDER
        held.mkdir(parents=True)
        modified = held.stat().st_mtime
        self.assertTrue(usage_state.acquire_lock(self.folder, LOCK_WAIT, lambda: modified + usage_state.STALE_LOCK_SECONDS + 1, lambda seconds: None))
        usage_state.release_lock(self.folder)
        self.assertFalse(held.exists())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
