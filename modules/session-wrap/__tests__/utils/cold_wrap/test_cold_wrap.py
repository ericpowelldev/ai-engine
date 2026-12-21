"""Tests of the cold wrap's neutral watcher, run through `watch_session` with a fake clock over fixture transcripts that a fixture reader reads."""

# IMPORTS ---------------------------------------------------------------- #

import os
import tempfile
import unittest
from pathlib import Path

from lib.files.python_file import load_python_file
from lib.sessions import watching
from lib.sessions.watching import Clock

MODULE_FOLDER = Path(__file__).resolve().parents[3]
COLD_WRAP_FOLDER = MODULE_FOLDER / "utils" / "cold_wrap"

cold_wrap = load_python_file(COLD_WRAP_FOLDER / "cold_wrap.py", once=True)
cold_wrap_settings = load_python_file(COLD_WRAP_FOLDER / "cold_wrap_settings.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "cold_wrap"
READER = FIXTURES / "reader.py"
ENTRY_NAME = "wrap-entry"
# The time of the latest entry of `wrote-a-file.jsonl`, and the time each watcher of a test starts at.
LAST_ENTRY = 1020.0
START = LAST_ENTRY + 40
LATER_START = 1400.0
SESSION = "sess1"
IDLE = 600
GIVE_UP = 3000

# HELPERS ---------------------------------------------------------------- #


class FakeClock:
    """A clock that a test moves: a sleep advances it, so no test waits. Each sleep calls the test's hook, when there is one."""

    def __init__(self, start: float, on_sleep=None) -> None:
        self.time = start
        self.on_sleep = on_sleep

    def now(self) -> float:
        """Give the fake time."""
        return self.time

    def sleep(self, seconds: float) -> None:
        """Move the fake time forward without waiting, and run the test's hook."""
        self.time += seconds
        if self.on_sleep:
            self.on_sleep()

    def clock(self) -> Clock:
        """Give a clock that runs on the fake time."""
        return Clock(now=self.now, sleep=self.sleep)


# CORE - WATCHER TESTS ---------------------------------------------------------------- #


class ColdWrapWatcherTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        self.state, self.wired = root / "state", root / "wired"
        self.transcript = root / "transcripts" / f"{SESSION}.jsonl"
        self.transcript.parent.mkdir(parents=True)
        self.write_settings()
        self.clock = FakeClock(START)

    def write_settings(self, idle: float = IDLE) -> None:
        """Write the settings file that the wiring would write, pointing to the fixture reader."""
        values = {"give_up_seconds": GIVE_UP, "idle_seconds": idle, "state_folder": str(self.state), "transcript_reader": str(READER)}
        path = self.wired / cold_wrap_settings.settings_path(ENTRY_NAME)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(cold_wrap_settings.render_cold_wrap_settings(values), encoding="utf-8")

    def use_transcript(self, *fixtures: str) -> None:
        """Make the fixtures, one after the other, the session's transcript."""
        self.transcript.write_text("", encoding="utf-8")
        self.append_transcript(*fixtures)

    def append_transcript(self, *fixtures: str) -> None:
        """Add the lines of fixtures to the end of the session's transcript."""
        with self.transcript.open("a", encoding="utf-8") as handle:
            for fixture in fixtures:
                handle.write((FIXTURES / fixture).read_text(encoding="utf-8"))

    def watch(self, clock: FakeClock = None, session: str = SESSION, transcript: str = None):
        """Run the watcher on a prompt of the session with the fake clock."""
        self.clock = clock or self.clock
        given = str(self.transcript) if transcript is None else transcript
        return cold_wrap.watch_session(session, given, self.wired, ENTRY_NAME, self.clock.clock())

    def files(self) -> tuple:
        """Give the newest-runner file and the progress file of the session."""
        return cold_wrap.state_files(str(self.state), SESSION)

    def test_a_session_that_wrote_a_file_is_woken_once_it_has_been_idle_for_the_idle_time_from_the_start(self) -> None:
        self.use_transcript("wrote-a-file.jsonl")
        message = self.watch()
        self.assertIn(f"`{cold_wrap.COLD_WRAP_PROCEDURE}`", message)
        waited = self.clock.now() - START
        self.assertGreaterEqual(waited, IDLE)
        self.assertLess(waited, IDLE + watching.step_seconds(IDLE, cold_wrap.STEP_SECONDS) + 1)

    def test_a_session_that_wrote_nothing_is_never_woken_and_the_watcher_ends_at_the_give_up_time(self) -> None:
        self.use_transcript("wrote-nothing.jsonl")
        self.assertIsNone(self.watch())
        self.assertGreaterEqual(self.clock.now(), START + GIVE_UP)

    def test_the_same_work_is_named_once(self) -> None:
        self.use_transcript("wrote-a-file.jsonl")
        self.assertIsNotNone(self.watch())
        self.assertIsNone(self.watch(FakeClock(self.clock.now())))

    def test_a_file_written_in_a_later_prompt_makes_the_session_due_again_and_the_read_goes_on_from_the_saved_place(self) -> None:
        self.use_transcript("wrote-a-file.jsonl")
        self.assertIsNotNone(self.watch())
        self.assertEqual(cold_wrap.read_progress(self.files()[1]).cursor.offset, self.transcript.stat().st_size)
        self.append_transcript("later-prompt-writes.jsonl")
        self.assertIsNotNone(self.watch(FakeClock(LATER_START)))
        progress = cold_wrap.read_progress(self.files()[1])
        self.assertEqual((progress.cursor.offset, progress.cursor.prompts), (self.transcript.stat().st_size, 2))

    def test_work_that_a_wrap_covers_is_not_named_and_files_written_in_the_wrap_belong_to_it(self) -> None:
        self.use_transcript("wrote-then-wrapped.jsonl")
        self.assertIsNone(self.watch())
        self.append_transcript("later-prompt-writes.jsonl")
        self.assertIsNotNone(self.watch(FakeClock(LATER_START)))

    def test_a_session_with_a_call_waiting_for_its_result_is_not_idle(self) -> None:
        self.use_transcript("write-in-a-call.jsonl")
        self.assertIsNone(self.watch())
        self.assertGreaterEqual(self.clock.now(), START + GIVE_UP)

    def test_a_new_prompt_ends_the_wait_of_the_watcher_before_it(self) -> None:
        self.use_transcript("wrote-a-file.jsonl")
        newest = self.files()[0]
        self.assertIsNone(self.watch(FakeClock(START, on_sleep=lambda: watching.take_over(newest))))
        self.assertLess(self.clock.now(), START + IDLE)

    def test_a_missing_transcript_file_wakes_nobody_and_does_not_fail(self) -> None:
        self.assertIsNone(self.watch())
        self.assertGreaterEqual(self.clock.now(), START + GIVE_UP)

    def test_settings_that_are_missing_or_wrong_an_unsafe_session_and_no_transcript_wake_nobody_at_once(self) -> None:
        self.use_transcript("wrote-a-file.jsonl")
        self.write_settings(idle=0)
        self.assertIsNone(self.watch())
        (self.wired / cold_wrap_settings.settings_path(ENTRY_NAME)).unlink()
        self.assertIsNone(self.watch())
        self.write_settings()
        self.assertIsNone(self.watch(session="../escape"))
        self.assertIsNone(self.watch(transcript=""))
        self.assertEqual(self.clock.now(), START)

    def test_a_namespaced_name_of_a_wrap_procedure_counts_as_a_wrap(self) -> None:
        self.assertTrue(all(cold_wrap.is_wrap_name(prefix + name) for name in cold_wrap.WRAP_PROCEDURES for prefix in ("", "engine:")))
        self.assertFalse(cold_wrap.is_wrap_name("wrapper"))


if __name__ == "__main__":
    unittest.main()
