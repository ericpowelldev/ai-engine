"""Tests of the usage ledger's lock and failure file: a lock that stays held ends the wait, a lock left by a gone process or gone stale is taken, and a failure is read back as it was written, also from a damaged file."""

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
NOW = kit.NOW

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


# CORE - FAILURE FILE ---------------------------------------------------------------- #


class FailureFileTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.file = self.folder / usage_state.FAILURE_FILE

    def test_a_recorded_failure_is_read_back_with_its_time_and_the_first_line_of_its_error(self) -> None:
        usage_state.record_failure(self.folder, RuntimeError("cannot read a=b\ntime=never\nerror=another"), NOW)
        failure = usage_state.read_failure(self.folder)
        self.assertEqual(failure, usage_state.CollectorFailure(NOW.strftime(usage_state.FAILURE_TIME_FORMAT), "RuntimeError: cannot read a=b"))

    def test_no_file_and_no_folder_are_no_failure(self) -> None:
        self.assertIsNone(usage_state.read_failure(self.folder))
        self.assertIsNone(usage_state.read_failure(self.folder / "none"))

    def test_a_damaged_file_is_a_failure_with_only_what_it_still_tells(self) -> None:
        cases = ((b"", ""), (b"\xff\xfe\x00", ""), (b"time=soon\nerror=OSError: full\n", "OSError: full"))
        for content, error in cases:
            with self.subTest(content=content):
                self.file.write_bytes(content)
                self.assertEqual(usage_state.read_failure(self.folder), usage_state.CollectorFailure("", error))

    def test_a_file_that_cannot_be_opened_is_a_failure_of_which_nothing_is_known(self) -> None:
        self.file.mkdir()
        self.assertEqual(usage_state.read_failure(self.folder), usage_state.CollectorFailure())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
