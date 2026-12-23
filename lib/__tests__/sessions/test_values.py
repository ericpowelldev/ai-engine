"""Tests of a session's values: the identifier from an environment, the session's folder, and reading and keeping values."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from lib.files.files import write_whole
from lib.files.lock_folder import acquire_lock, release_lock
from lib.sessions.values import (
    SESSION_ID_VARIABLE,
    VALUES_FILE_NAME,
    VALUES_LOCK_NAME,
    VALUES_STALE_LOCK_SECONDS,
    DamagedValuesError,
    given_session_id,
    is_valid_session_id,
    is_valid_value_name,
    read_values,
    session_folder,
    session_id_of,
    set_value,
)

# CONSTANTS ---------------------------------------------------------------- #

UNSAFE_IDS = ("", "../x", "a/b", "a b", "a.b")

# CORE - SESSIONS TESTS ---------------------------------------------------------------- #


class IdentifierTest(unittest.TestCase):
    def test_letters_digits_hyphens_and_underscores_are_a_valid_identifier(self) -> None:
        self.assertTrue(is_valid_session_id("Sess-1_a"))
        for session_id in (*UNSAFE_IDS, None, 5):
            self.assertFalse(is_valid_session_id(session_id), session_id)

    def test_the_environment_gives_a_valid_identifier_or_none(self) -> None:
        self.assertEqual(session_id_of({SESSION_ID_VARIABLE: "s-1"}), "s-1")
        self.assertIsNone(session_id_of({}))
        self.assertIsNone(session_id_of({SESSION_ID_VARIABLE: "../x"}))

    def test_a_given_identifier_wins_over_the_sessions_own_and_none_means_none(self) -> None:
        environ = {SESSION_ID_VARIABLE: "own"}
        self.assertEqual(given_session_id("given", environ), "given")
        self.assertEqual(given_session_id(None, environ), "own")
        self.assertIsNone(given_session_id(None, {}))

    def test_a_given_identifier_that_is_not_valid_raises(self) -> None:
        with self.assertRaises(ValueError):
            given_session_id("../x", {})
        with self.assertRaises(ValueError):
            given_session_id(None, {SESSION_ID_VARIABLE: "a b"})

    def test_a_value_name_is_lower_case(self) -> None:
        self.assertTrue(is_valid_value_name("flow_name-2"))
        for name in ("Flow", "a b", "", None):
            self.assertFalse(is_valid_value_name(name), name)


class SessionFolderTest(unittest.TestCase):
    def test_a_valid_identifier_names_a_folder_in_the_state_folder(self) -> None:
        self.assertEqual(session_folder(Path("state"), "s-1"), Path("state") / "s-1")

    def test_an_unsafe_identifier_gives_none(self) -> None:
        for session_id in UNSAFE_IDS:
            self.assertIsNone(session_folder(Path("state"), session_id), session_id)


class ValuesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.state = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.state, True)

    def test_a_kept_value_reads_back_beside_the_others(self) -> None:
        set_value(self.state, "s1", "flow", "build")
        set_value(self.state, "s1", "mode", "auto")
        set_value(self.state, "s1", "flow", "review")
        self.assertEqual(read_values(self.state, "s1"), {"flow": "review", "mode": "auto"})

    def test_sessions_keep_their_values_apart(self) -> None:
        set_value(self.state, "s1", "flow", "a")
        self.assertEqual(read_values(self.state, "s2"), {})

    def test_a_missing_file_reads_as_no_values(self) -> None:
        self.assertEqual(read_values(self.state, "s1"), {})

    def test_a_damaged_file_is_refused_by_a_read_and_a_write_and_kept(self) -> None:
        (self.state / "s1").mkdir()
        path = self.state / "s1" / VALUES_FILE_NAME
        for text in ("{broken", "[1]"):
            path.write_text(text, encoding="utf-8")
            with self.assertRaises(DamagedValuesError):
                read_values(self.state, "s1")
            with self.assertRaises(DamagedValuesError):
                set_value(self.state, "s1", "flow", "a")
            self.assertEqual(path.read_text(encoding="utf-8"), text)
            self.assertFalse((self.state / "s1" / VALUES_LOCK_NAME).exists())

    def test_entries_that_are_not_text_are_passed_over_by_a_read_and_kept_by_a_write(self) -> None:
        (self.state / "s1").mkdir()
        path = self.state / "s1" / VALUES_FILE_NAME
        path.write_text('{"flow": "a", "count": 3}', encoding="utf-8")
        self.assertEqual(read_values(self.state, "s1"), {"flow": "a"})
        set_value(self.state, "s1", "flow", "b")
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"count": 3, "flow": "b"})

    def test_an_invalid_identifier_or_name_is_refused_and_nothing_is_written(self) -> None:
        with self.assertRaises(ValueError):
            read_values(self.state, "../x")
        with self.assertRaises(ValueError):
            set_value(self.state, "../x", "flow", "a")
        with self.assertRaises(ValueError):
            set_value(self.state, "s1", "Bad Name", "a")
        self.assertEqual(list(self.state.iterdir()), [])


class ValuesLockTest(unittest.TestCase):
    def setUp(self) -> None:
        self.state = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.state, True)
        self.folder = self.state / "s1"
        self.folder.mkdir()
        self.lock = self.folder / VALUES_LOCK_NAME

    def test_a_writer_waits_for_another_writers_change_and_keeps_both_values(self) -> None:
        set_value(self.state, "s1", "kept", "x")
        self.assertTrue(acquire_lock(self.lock, 0, VALUES_STALE_LOCK_SECONDS))
        first_writer_values = read_values(self.state, "s1")
        waits = []

        def finish_first_writer(seconds: float) -> None:
            """Write the first writer's value and release its lock while the second writer waits."""
            waits.append(seconds)
            write_whole(self.folder / VALUES_FILE_NAME, json.dumps({**first_writer_values, "flow": "a"}))
            release_lock(self.lock)

        set_value(self.state, "s1", "mode", "b", sleep=finish_first_writer)
        self.assertEqual(len(waits), 1)
        self.assertEqual(read_values(self.state, "s1"), {"flow": "a", "kept": "x", "mode": "b"})
        self.assertFalse(self.lock.exists())

    def test_a_held_lock_raises_an_os_error_and_writes_nothing(self) -> None:
        self.assertTrue(acquire_lock(self.lock, 0, VALUES_STALE_LOCK_SECONDS))
        with self.assertRaises(OSError):
            set_value(self.state, "s1", "flow", "a", wait_seconds=0)
        self.assertEqual(read_values(self.state, "s1"), {})
        self.assertTrue(self.lock.is_dir())

    def test_a_stale_lock_is_broken_and_the_value_kept(self) -> None:
        self.assertTrue(acquire_lock(self.lock, 0, VALUES_STALE_LOCK_SECONDS))
        modified = self.lock.stat().st_mtime
        set_value(self.state, "s1", "flow", "a", wait_seconds=0, clock=lambda: modified + VALUES_STALE_LOCK_SECONDS + 1)
        self.assertEqual(read_values(self.state, "s1"), {"flow": "a"})
        self.assertFalse(self.lock.exists())


if __name__ == "__main__":
    unittest.main()
