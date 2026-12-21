"""Tests of the neutral parts of loading on demand: the loaded log, the guard's check of the pieces file, and the script that prints the line added to each prompt."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from lib.files.lock_folder import LOCK_OWNER_FILE

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "loading"

# The scripts import their siblings by name, as they do when they run from their own folder. No bytecode is written into the module's folder.
sys.path.insert(0, str(UTILS_FOLDER))
_writes_bytecode = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import loaded_log  # noqa: E402
import pieces  # noqa: E402
import prompt_line  # noqa: E402

sys.dont_write_bytecode = _writes_bytecode

SESSION_ID = "session-1"

# CORE - TESTS ---------------------------------------------------------------- #


class LoadedLogTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state = Path(temporary.name)

    def test_a_name_is_added_once_in_order_and_each_session_has_its_own_log(self) -> None:
        for name in ("b", "a", "b"):
            self.assertTrue(loaded_log.add_loaded(self.state, SESSION_ID, name))
        loaded_log.add_loaded(self.state, "session-2", "c")
        self.assertEqual(loaded_log.read_loaded(self.state / SESSION_ID), ["b", "a"])
        self.assertEqual(loaded_log.read_loaded(self.state / "session-2"), ["c"])
        self.assertEqual(sorted(path.name for path in (self.state / SESSION_ID).iterdir()), [loaded_log.LOADED_LOG_FILE_NAME])

    def leftover_lock(self, owner: int) -> Path:
        """Make the session's lock folder as a process that still holds it, or was killed holding it, leaves it."""
        lock = self.state / SESSION_ID / loaded_log.LOCK_FOLDER_NAME
        lock.mkdir(parents=True)
        (lock / LOCK_OWNER_FILE).write_text(str(owner), encoding="ascii")
        return lock

    def test_an_invalid_session_an_empty_name_and_a_lock_that_cannot_be_had_write_nothing(self) -> None:
        self.assertFalse(loaded_log.add_loaded(self.state, "../x", "a"))
        self.assertFalse(loaded_log.add_loaded(self.state, SESSION_ID, ""))
        lock = self.leftover_lock(os.getpid())
        self.assertFalse(loaded_log.add_loaded(self.state, SESSION_ID, "a", wait_seconds=0))
        self.assertEqual(loaded_log.read_loaded(self.state / SESSION_ID), [])
        self.assertTrue(lock.is_dir())

    def test_a_lock_left_by_a_process_that_is_gone_or_past_its_age_is_broken(self) -> None:
        gone = subprocess.Popen([sys.executable, "-c", "pass"])
        gone.wait()
        lock = self.leftover_lock(gone.pid)
        self.assertTrue(loaded_log.add_loaded(self.state, SESSION_ID, "a", wait_seconds=0))
        self.leftover_lock(os.getpid())
        aged = lock.stat().st_mtime + loaded_log.STALE_LOCK_SECONDS + 1
        self.assertTrue(loaded_log.add_loaded(self.state, SESSION_ID, "b", wait_seconds=0, clock=lambda: aged))
        self.assertEqual(loaded_log.read_loaded(self.state / SESSION_ID), ["a", "b"])
        self.assertFalse(lock.exists())

    def test_clearing_a_sessions_log_removes_a_leftover_lock(self) -> None:
        self.assertTrue(loaded_log.add_loaded(self.state, SESSION_ID, "a"))
        lock = self.leftover_lock(os.getpid())
        loaded_log.clear_session_log(self.state, SESSION_ID)
        self.assertFalse(lock.exists())
        self.assertTrue(loaded_log.add_loaded(self.state, SESSION_ID, "b", wait_seconds=0))
        self.assertEqual(loaded_log.read_loaded(self.state / SESSION_ID), ["b"])

    def test_a_name_keeps_only_letters_digits_colons_hyphens_and_underscores(self) -> None:
        self.assertEqual(loaded_log.clean_name('we"ird name/../x:y_z-1'), "weirdnamex:y_z-1")
        self.assertEqual(loaded_log.clean_name(None), "")

    def test_clearing_removes_a_sessions_log_or_the_logs_older_than_the_days_kept(self) -> None:
        for session in ("old", "new"):
            loaded_log.add_loaded(self.state, session, "a")
        old_log = self.state / "old" / loaded_log.LOADED_LOG_FILE_NAME
        now = time.time()
        os.utime(old_log, (now - 3 * loaded_log.SECONDS_PER_DAY, now - 3 * loaded_log.SECONDS_PER_DAY))
        loaded_log.clear_old_logs(self.state, 2, now)
        self.assertFalse(old_log.exists())
        self.assertEqual(loaded_log.read_loaded(self.state / "new"), ["a"])
        loaded_log.clear_session_log(self.state, "new")
        self.assertEqual(loaded_log.read_loaded(self.state / "new"), [])


class GuardCheckTest(unittest.TestCase):
    def test_the_path_is_taken_relative_to_the_base_with_both_names_of_a_private_folder_alike(self) -> None:
        self.assertEqual(pieces.relative_path("/private/tmp/work/a/b.csv", "/tmp/work/", False), "a/b.csv")
        self.assertEqual(pieces.relative_path("/elsewhere/a.csv", "/tmp/work", False), "elsewhere/a.csv")
        self.assertEqual(pieces.relative_path("/TMP/Work/a.csv", "/tmp/work", True), "a.csv")
        self.assertEqual(pieces.relative_path("/TMP/Work/a.csv", "/tmp/work", False), "TMP/Work/a.csv")

    def test_a_piece_is_missing_when_a_pattern_matches_and_the_log_does_not_list_it(self) -> None:
        found = {"cataloguing": ["catalogue/**/*.csv"], "pricing": ["**/prices.csv"], "notes": ["*.md"]}
        self.assertEqual(pieces.missing_pieces(found, ["pricing"], "catalogue/old/prices.csv", False), ["cataloguing"])
        self.assertEqual(pieces.missing_pieces(found, [], "catalogue/a.md", False), [])
        self.assertEqual(pieces.missing_pieces(found, [], "CATALOGUE/a.csv", True), ["cataloguing"])

    def test_the_pieces_file_reads_back_what_it_renders_and_a_bad_file_reads_as_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "pieces.json"
            path.write_text(pieces.render_pieces([("cataloguing", ("a/*.csv",))]), encoding="utf-8")
            self.assertEqual(pieces.read_pieces(path), {"cataloguing": ["a/*.csv"]})
            path.write_text(json.dumps({"pieces": ["a"]}), encoding="utf-8")
            self.assertEqual(pieces.read_pieces(path), {})


class PromptLineTest(unittest.TestCase):
    def printed(self, argv) -> str:
        """Run the script with the given arguments, giving what it prints."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(prompt_line.main(argv), 0)
        return output.getvalue()

    def test_the_line_of_the_file_is_printed_and_a_missing_or_empty_file_prints_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            line = Path(temporary) / "line.txt"
            line.write_text("Load the piece first.\n", encoding="utf-8")
            self.assertEqual(self.printed([str(line)]), "Load the piece first.\n")
            line.write_text("", encoding="utf-8")
            self.assertEqual(self.printed([str(line)]), "")
            self.assertEqual(self.printed([str(Path(temporary) / "missing.txt")]), "")
            self.assertEqual(self.printed([]), "")


if __name__ == "__main__":
    unittest.main()
