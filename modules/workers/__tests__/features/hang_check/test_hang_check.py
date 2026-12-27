"""Tests of the hang check's neutral watcher, run through `watch_session` with a fake clock over fixture transcripts that a fixture reader reads."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import FakeClock, write_test_places
from baseline.features.modules.module_code import import_module_file
from lib.options.settings_file import SESSIONS_FOLDER_KEY, render_settings

MODULE_FOLDER = Path(__file__).resolve().parents[3]
HANG_FOLDER = MODULE_FOLDER / "features" / "hang_check"

hang_check = import_module_file(HANG_FOLDER / "hang_check.py")
hang_settings = import_module_file(HANG_FOLDER / "hang_settings.py")
SessionEvent = hang_check.SessionEvent

# CONSTANTS ---------------------------------------------------------------- #

FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "hang_check"
READER_FILE = FIXTURES / "reader.py"
MODULE_KEY = "hang-entry"
# The time each watcher of a test starts at, after the latest entry of every fixture transcript.
START = 1100.0
SESSION = "sess1"
HANG = 600
REPEAT = 1800
GIVE_UP = 7200

# CORE - WATCHER TESTS ---------------------------------------------------------------- #


class HangCheckTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        self.sessions, self.wired = root / "sessions", root / "wired"
        self.transcript = root / "transcripts" / f"{SESSION}.jsonl"
        self.transcript.parent.mkdir(parents=True)
        shutil.copy(FIXTURES / "session.jsonl", self.transcript)
        places = write_test_places(self.wired, [MODULE_KEY])
        self.settings_file = self.wired / places.wired_module_file(MODULE_KEY, hang_settings.SETTINGS_FILE_NAME)
        self.write_settings()
        self.clock = FakeClock(START)
        self.files = hang_check.check_files(str(self.sessions), SESSION)

    def write_settings(self, give_up: float = GIVE_UP, repeat: float = REPEAT) -> None:
        """Write the settings file that the wiring would write, pointing to the fixture reader."""
        values = {"give_up_seconds": give_up, "hang_seconds": HANG, "repeat_seconds": repeat, SESSIONS_FOLDER_KEY: str(self.sessions), "transcript_reader": str(READER_FILE)}
        path = self.settings_file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_settings(values), encoding="utf-8")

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
        return hang_check.watch_session(event, self.wired, MODULE_KEY, self.clock.clock())

    def note(self, event: SessionEvent, at: float = None) -> None:
        """Keep an event without watching."""
        hang_check.note_event(self.files, event, self.clock.now() if at is None else at)

    def start_task(self, name: str, transcript: Path = None) -> Path:
        """Give the output file of a background task that a transcript, the session's own by default, tells of, last written now."""
        output = self.transcript.parent / f"{name}.output"
        self.write_output(output, "started\n")
        entry = {"time": self.clock.now(), "result": "c1", "task": name, "output": str(output)}
        transcript = transcript or self.transcript
        transcript.parent.mkdir(parents=True, exist_ok=True)
        with transcript.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
        return output

    def write_output(self, output: Path, text: str) -> None:
        """Add a text to an output file at the time of the fake clock."""
        with output.open("a", encoding="utf-8") as handle:
            handle.write(text)
        os.utime(output, (self.clock.now(), self.clock.now()))

    def open_workers(self) -> dict:
        """Give the open workers, which needs no reader."""
        return hang_check.SessionWatch(None, self.transcript, self.files).open_workers()

    # The Session's Folder //

    def test_an_event_with_no_transcript_makes_no_folder_and_a_folder_that_cannot_be_had_ends_quietly(self) -> None:
        shutil.rmtree(self.sessions)
        self.assertIsNone(self.watch(SessionEvent(session_id=SESSION, transcript="", worker_started="a1")))
        self.assertFalse(self.sessions.exists())
        self.sessions.write_text("", encoding="utf-8")
        self.assertIsNone(self.watch(self.event(worker_started="a1")))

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
        self.assertIsNone(self.watch(self.event(worker_started="a1")))

    def test_the_watcher_ends_at_the_give_up_time_that_is_set(self) -> None:
        self.add_worker_transcript("a1", "worker-starting-a-worker.jsonl")
        give_up = GIVE_UP / 2
        self.write_settings(give_up=give_up)
        self.assertIsNone(self.watch(self.event(worker_started="a1")))
        self.assertGreaterEqual(self.clock.now() - START, give_up)
        self.assertLess(self.clock.now() - START, give_up + HANG)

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

    def test_a_background_task_listed_running_for_the_hang_time_wakes_the_session(self) -> None:
        message = self.watch(self.event(running_tasks={"t1": "npm run dev"}))
        self.assertIn("background task t1 (npm run dev) has been running", message)
        self.assertGreaterEqual(self.clock.now() - START, HANG)

    def test_a_task_that_the_next_list_leaves_out_is_not_hung(self) -> None:
        self.note(self.event(running_tasks={"t1": ""}))
        self.assertIsNone(self.watch(self.event(running_tasks={})))

    def test_a_background_task_with_no_known_output_file_is_named_again_only_after_the_repeat_time_that_is_set(self) -> None:
        for number, repeat in enumerate((REPEAT, REPEAT * 2)):
            with self.subTest(repeat=repeat):
                self.write_settings(repeat=repeat)
                event = self.event(running_tasks={f"t{number}": ""})
                self.assertIsNotNone(self.watch(event))
                first = self.clock.now()
                self.assertIsNotNone(self.watch(event))
                self.assertGreaterEqual(self.clock.now() - first, repeat)
                self.assertLess(self.clock.now() - first, repeat + HANG)

    def test_a_state_file_with_no_commands_still_names_its_task(self) -> None:
        self.files.tasks.parent.mkdir(parents=True)
        self.files.tasks.write_text(json.dumps({"at": START, "running": {"t1": START}}), encoding="utf-8")
        self.assertIn("background task t1 has been running", self.watch(self.event()))

    def test_a_command_that_still_prints_is_never_named(self) -> None:
        output = self.start_task("t1")
        self.clock.on_sleep = lambda: self.write_output(output, "line\n")
        self.assertIsNone(self.watch(self.event(running_tasks={"t1": "npm run build"})))
        self.assertGreaterEqual(self.clock.now() - START, GIVE_UP)

    def test_a_command_that_printed_its_last_line_long_after_its_start_hangs_from_that_line(self) -> None:
        output, stops = self.start_task("t1"), START + HANG * 2
        self.clock.on_sleep = lambda: self.write_output(output, "line\n") if self.clock.now() <= stops else None
        self.assertIn("background task t1 (npm run build) has written nothing", self.watch(self.event(running_tasks={"t1": "npm run build"})))
        self.assertGreaterEqual(self.clock.now() - stops, HANG)

    def test_a_silent_server_is_named_once_and_again_only_after_it_printed_and_fell_silent(self) -> None:
        output, event = self.start_task("t1"), self.event(running_tasks={"t1": "npm run dev"})
        self.assertIn("(npm run dev)", self.watch(event))
        self.assertIsNone(self.watch(event))
        self.write_output(output, "GET /\n")
        printed = self.clock.now()
        self.assertIn("(npm run dev)", self.watch(event))
        self.assertGreaterEqual(self.clock.now() - printed, HANG)

    def test_a_task_that_started_while_the_watcher_ran_is_judged_by_its_output(self) -> None:
        self.start_task("t1")
        starts = {START + HANG / 2: "t2"}

        def start_second() -> None:
            """Start the second task once its time has come."""
            for at in [at for at in starts if self.clock.now() >= at]:
                self.start_task(starts.pop(at))
                self.note(self.event(running_tasks={"t2": "npm test"}))

        self.clock.on_sleep = start_second
        self.assertIn("background task t2 (npm test) has written nothing", self.watch(self.event(running_tasks={"t1": "npm run build"})))

    def test_the_output_of_a_task_that_a_running_or_a_stopped_worker_started_is_found(self) -> None:
        for number, stopped in enumerate(("", "a1")):
            with self.subTest(stopped=stopped):
                name, worker = f"t{number}", f"a{number}"
                self.note(self.event(worker_started=worker))
                self.note(self.event(worker_stopped=worker if stopped else ""))
                self.start_task(name, self.transcript.with_suffix("") / "workers" / f"{worker}.jsonl")
                self.assertIn(f"background task {name} (npm test) has written nothing", self.watch(self.event(running_tasks={name: "npm test"})))

    # One Watcher Per Session //

    def test_one_watcher_runs_per_session_and_the_event_is_still_kept(self) -> None:
        self.files.newest.parent.mkdir(parents=True)
        self.files.newest.write_text("older-watcher", encoding="utf-8")
        self.files.beat.write_text(json.dumps({"at": self.clock.now()}), encoding="utf-8")
        self.assertIsNone(self.watch(self.event(running_tasks={"t1": "npm test"})))
        self.assertEqual(self.files.newest.read_text(encoding="utf-8"), "older-watcher")
        self.assertEqual(self.clock.now(), START)
        kept = json.loads(self.files.tasks.read_text(encoding="utf-8"))
        self.assertEqual((kept["running"], kept["commands"]), ({"t1": START}, {"t1": "npm test"}))

    def test_a_new_process_of_the_session_forgets_the_old_workers_and_tasks(self) -> None:
        self.note(self.event(worker_started="a1", running_tasks={"t1": "npm test"}))
        self.assertIsNone(self.watch(self.event(new_process=True)))
        self.assertEqual(self.open_workers(), {})
        self.assertEqual(json.loads(self.files.tasks.read_text(encoding="utf-8"))["running"], {})

    def test_a_missing_settings_file_an_unsafe_session_and_no_transcript_wake_nobody_at_once(self) -> None:
        self.settings_file.unlink()
        self.assertIsNone(self.watch(self.event(worker_started="a1")))
        self.write_settings()
        self.assertIsNone(self.watch(SessionEvent(session_id="../escape", transcript=str(self.transcript), worker_started="a1")))
        self.assertIsNone(self.watch(SessionEvent(session_id=SESSION, transcript="", worker_started="a1")))
        self.assertEqual(self.clock.now(), START)


if __name__ == "__main__":
    unittest.main()
