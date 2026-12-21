"""Tests of the hang check's neutral watcher, run through `watch_session` with a fake clock over fixture transcripts that a fixture reader reads."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from lib.files.python_file import load_python_file
from lib.sessions.watching import Clock

MODULE_FOLDER = Path(__file__).resolve().parents[3]
HANG_FOLDER = MODULE_FOLDER / "utils" / "hang"

hang_check = load_python_file(HANG_FOLDER / "hang_check.py", once=True)
hang_settings = load_python_file(HANG_FOLDER / "hang_settings.py", once=True)
SessionEvent = hang_check.SessionEvent

# CONSTANTS ---------------------------------------------------------------- #

FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "hang"
READER_FILE = FIXTURES / "reader.py"
ENTRY_NAME = "hang-entry"
# The time each watcher of a test starts at, after the latest entry of every fixture transcript.
START = 1100.0
SESSION = "sess1"
HANG = 600
REPEAT = 1800
GIVE_UP = 7200

# HELPERS ---------------------------------------------------------------- #


class FakeClock:
    """A clock that a test moves: a sleep advances it, so no test waits."""

    def __init__(self, start: float) -> None:
        self.time = start

    def now(self) -> float:
        """Give the fake time."""
        return self.time

    def sleep(self, seconds: float) -> None:
        """Move the fake time forward without waiting."""
        self.time += seconds

    def clock(self) -> Clock:
        """Give a clock that runs on the fake time."""
        return Clock(now=self.now, sleep=self.sleep)


# CORE - WATCHER TESTS ---------------------------------------------------------------- #


class HangCheckTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        self.state, self.wired = root / "state", root / "wired"
        self.transcript = root / "transcripts" / f"{SESSION}.jsonl"
        self.transcript.parent.mkdir(parents=True)
        shutil.copy(FIXTURES / "session.jsonl", self.transcript)
        self.write_settings()
        self.clock = FakeClock(START)
        self.files = hang_check.check_files(str(self.state), SESSION)

    def write_settings(self, give_up: float = GIVE_UP) -> None:
        """Write the settings file that the wiring would write, pointing to the fixture reader."""
        values = {"give_up_seconds": give_up, "hang_seconds": HANG, "repeat_seconds": REPEAT, "state_folder": str(self.state), "transcript_reader": str(READER_FILE)}
        path = self.wired / hang_settings.settings_path(ENTRY_NAME)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(hang_settings.render_hang_settings(values), encoding="utf-8")

    def add_worker_transcript(self, worker: str, fixture: str) -> None:
        """Place a fixture as the transcript of a worker of the session."""
        target = self.transcript.with_suffix("") / "workers" / f"{worker}.jsonl"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(FIXTURES / fixture, target)

    def event(self, **fields) -> SessionEvent:
        """Build a neutral event of the session."""
        return SessionEvent(session_id=SESSION, transcript=str(self.transcript), **fields)

    def watch(self, event: SessionEvent):
        """Run the watcher on an event with the fake clock."""
        return hang_check.watch_session(event, self.wired, ENTRY_NAME, self.clock.clock())

    def note(self, event: SessionEvent, at: float = None) -> None:
        """Keep an event without watching."""
        hang_check.note_event(self.files, event, self.clock.now() if at is None else at)

    def open_workers(self) -> dict:
        """Give the open workers, which needs no reader."""
        return hang_check.SessionWatch(None, self.transcript, self.files).open_workers()

    # Workers //

    def test_a_worker_quiet_for_the_hang_time_in_a_call_wakes_the_session(self) -> None:
        self.add_worker_transcript("a1", "worker-in-a-call.jsonl")
        message = self.watch(self.event(worker_started="a1"))
        self.assertIn("worker a1", message)
        self.assertIn("a call of build", message)
        self.assertGreaterEqual(self.clock.now() - START, HANG)

    def test_a_worker_with_no_transcript_yet_counts_from_its_start(self) -> None:
        message = self.watch(self.event(worker_started="a1"))
        self.assertIn("worker a1", message)
        self.assertIn("a model call", message)

    def test_a_worker_that_stopped_is_not_hung_and_the_watcher_ends_quietly(self) -> None:
        self.add_worker_transcript("a1", "worker-in-a-call.jsonl")
        self.note(self.event(worker_started="a1"))
        self.note(self.event(worker_stopped="a1"))
        self.assertIsNone(self.watch(self.event()))
        self.assertLess(self.clock.now() - START, HANG)

    def test_a_worker_that_waits_for_the_worker_it_started_is_not_hung(self) -> None:
        self.add_worker_transcript("a1", "worker-starting-a-worker.jsonl")
        self.write_settings(give_up=3000)
        self.assertIsNone(self.watch(self.event(worker_started="a1")))
        self.assertGreaterEqual(self.clock.now(), START + 3000)

    def test_a_worker_whose_started_worker_answered_hangs_in_its_next_call(self) -> None:
        self.add_worker_transcript("a1", "worker-launch-answered.jsonl")
        message = self.watch(self.event(worker_started="a1"))
        self.assertIn("a call of build", message)

    def test_starts_and_stops_of_several_workers_in_any_order_keep_each_right(self) -> None:
        now = self.clock.now()
        for at, fields in ((now, {"worker_started": "a1"}), (now, {"worker_started": "a2"}), (now + 1, {"worker_stopped": "a1"}), (now + 2, {"worker_started": "a3"}), (now + 3, {"worker_stopped": "a2"})):
            self.note(self.event(**fields), at)
        self.assertEqual(self.open_workers(), {"a3": now + 2})

    def test_an_unreadable_worker_record_and_an_unsafe_worker_name_are_skipped(self) -> None:
        self.note(self.event(worker_started="a1"))
        self.note(self.event(worker_started="../escape"))
        (self.files.workers / "broken.json").write_text("{not json", encoding="utf-8")
        self.assertEqual(list(self.open_workers()), ["a1"])

    # Background Commands //

    def test_a_background_command_listed_running_for_the_hang_time_wakes_the_session(self) -> None:
        message = self.watch(self.event(running_commands=["t1"]))
        self.assertIn("background command t1", message)
        self.assertGreaterEqual(self.clock.now() - START, HANG)

    def test_a_command_that_the_next_list_leaves_out_is_not_hung(self) -> None:
        self.note(self.event(running_commands=["t1"]))
        self.assertIsNone(self.watch(self.event(running_commands=[])))

    def test_a_hang_is_named_once_and_again_only_after_the_repeat_time(self) -> None:
        event = self.event(running_commands=["t1"])
        self.assertIsNotNone(self.watch(event))
        first = self.clock.now()
        self.assertIsNotNone(self.watch(event))
        self.assertGreaterEqual(self.clock.now() - first, REPEAT)

    # One Watcher Per Session //

    def test_one_watcher_runs_per_session_and_the_event_is_still_kept(self) -> None:
        self.files.newest.parent.mkdir(parents=True)
        self.files.newest.write_text("older-watcher", encoding="utf-8")
        self.files.beat.write_text(json.dumps({"at": self.clock.now()}), encoding="utf-8")
        self.assertIsNone(self.watch(self.event(running_commands=["t1"])))
        self.assertEqual(self.files.newest.read_text(encoding="utf-8"), "older-watcher")
        self.assertEqual(self.clock.now(), START)
        self.assertIn("t1", json.loads(self.files.commands.read_text(encoding="utf-8"))["running"])

    def test_a_new_process_of_the_session_forgets_the_old_workers_and_commands(self) -> None:
        self.note(self.event(worker_started="a1", running_commands=["t1"]))
        self.assertIsNone(self.watch(self.event(new_process=True)))
        self.assertEqual(self.open_workers(), {})
        self.assertEqual(json.loads(self.files.commands.read_text(encoding="utf-8"))["running"], {})

    def test_a_missing_settings_file_an_unsafe_session_and_no_transcript_wake_nobody_at_once(self) -> None:
        (self.wired / hang_settings.settings_path(ENTRY_NAME)).unlink()
        self.assertIsNone(self.watch(self.event(worker_started="a1")))
        self.write_settings()
        self.assertIsNone(self.watch(SessionEvent(session_id="../escape", transcript=str(self.transcript), worker_started="a1")))
        self.assertIsNone(self.watch(SessionEvent(session_id=SESSION, transcript="", worker_started="a1")))
        self.assertEqual(self.clock.now(), START)


if __name__ == "__main__":
    unittest.main()
