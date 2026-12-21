"""Tests of the usage ledger: a line per prompt and per worker from a fixture transcript, the read state, a second run that adds nothing, a call that grows between reads, the failure file, the lock, an event collected through the settings file, and the settings file itself."""

# IMPORTS ---------------------------------------------------------------- #

import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from baseline.launching.variables import ENTRY_NAME_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.files.lock_folder import LOCK_OWNER_FILE, LOCK_POLL_SECONDS
from lib.files.python_file import load_python_file
from lib.sessions.values import set_value
from lib.transcripts.model import add_up
from lib.transcripts.readers import load_reader, token_weights

MODULE_FOLDER = Path(__file__).resolve().parents[3]
LEDGER_FOLDER = MODULE_FOLDER / "utils" / "ledger"

collector = load_python_file(LEDGER_FOLDER / "collector.py", once=True)
usage_ledger = load_python_file(LEDGER_FOLDER / "usage_ledger.py", once=True)
usage_settings = load_python_file(LEDGER_FOLDER / "usage_settings.py", once=True)
usage_state = load_python_file(LEDGER_FOLDER / "usage_state.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "ledger"
READER_FILE = FIXTURES / "fixture_reader.py"
READER = load_reader(READER_FILE)
WEIGHTS = token_weights(READER)
TRANSCRIPT = FIXTURES / "sess1.jsonl"
WORKER_TRANSCRIPT = READER.worker_transcript(TRANSCRIPT, "w1")
NOW = datetime(2026, 3, 4, 12, 0, 0, tzinfo=timezone.utc)
LABELS = {"profile": "orchard", "project": "harvest", "flow": "build"}
LOCK_WAIT = 5.0
ENTRY_NAME = "usage-entry"

# HELPERS ---------------------------------------------------------------- #


def make_run(**changes) -> collector.UsageRun:
    """Give a collector run over the fixture session, with the labels and the time fixed."""
    values = {"session": "sess1", "turn_end": True, "transcript": TRANSCRIPT, "labels": LABELS, "now": NOW, "weights": WEIGHTS}
    values.update(changes)
    return collector.UsageRun(**values)


def worker_run(**changes) -> collector.UsageRun:
    """Give a collector run of the fixture worker ending, with its launch named."""
    meta = READER.read_thread(WORKER_TRANSCRIPT)
    values = {"turn_end": False, "worker_transcript": WORKER_TRANSCRIPT, "worker_id": "w1", "worker_type": meta.agent_type, "launch_id": meta.launch_id}
    values.update(changes)
    return make_run(**values)


def ledger_lines(folder: Path) -> list:
    """Give every line that the ledger folder holds, asserting that each parses."""
    lines, skipped = usage_ledger.read_ledger(folder)
    assert skipped == 0
    return lines


def lines_of_kind(folder: Path, kind: str) -> list:
    """Give the lines of one kind that the ledger folder holds."""
    return [line for line in ledger_lines(folder) if line["kind"] == kind]


def copy_lines(source: Path, target: Path, count: int) -> None:
    """Write the first lines of a transcript to another file."""
    lines = source.read_text(encoding="utf-8").splitlines(keepends=True)
    target.write_text("".join(lines[:count]), encoding="utf-8")


# CORE - LINES ---------------------------------------------------------------- #


class CollectLinesTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.folder = self.root / "ledger"
        self.prompts = READER.read_thread(TRANSCRIPT).prompts

    def collect(self, run: collector.UsageRun) -> None:
        """Collect the usage of a run into the test's ledger."""
        collector.collect(run, READER.read_increment, self.folder, LOCK_WAIT)

    def test_a_turn_end_gives_a_line_per_prompt_with_the_labels_in_key_order(self) -> None:
        self.collect(make_run())
        lines = ledger_lines(self.folder)
        self.assertEqual([line["prompt"] for line in lines], [prompt.number for prompt in self.prompts])
        self.assertTrue(all(line["kind"] == usage_ledger.KIND_PROMPT and line["session"] == "sess1" for line in lines))
        self.assertTrue(all({key: line[key] for key in usage_ledger.LABEL_KEYS} == LABELS for line in lines))
        self.assertEqual(list(lines[0]), [key for key in usage_ledger.LINE_KEYS if key not in ("worker", "worker_type")])

    def test_the_lines_hold_the_tokens_procedures_files_and_times_of_the_transcript(self) -> None:
        self.collect(make_run())
        lines = ledger_lines(self.folder)
        whole = READER.read_thread(TRANSCRIPT)
        self.assertEqual(sum(line["output"] for line in lines), sum(call.output_tokens for call in whole.calls))
        self.assertEqual(sum(line["calls"] for line in lines), len(whole.calls))
        self.assertAlmostEqual(sum(line["weighted"] for line in lines), add_up(whole.calls).weighted(WEIGHTS), places=0)
        self.assertEqual(lines[1]["procedures"], [use.name for use in whole.procedures])
        self.assertEqual([entry["path"] for entry in lines[0]["files_read"]], [whole.file_reads[0].path])
        self.assertEqual([line["time"] for line in lines], [prompt.time for prompt in self.prompts])

    def test_a_worker_run_gives_a_line_for_the_worker_under_the_prompt_that_launched_it(self) -> None:
        self.collect(worker_run())
        (worker,) = lines_of_kind(self.folder, usage_ledger.KIND_WORKER)
        launch = READER.read_thread(TRANSCRIPT).launches[0]
        meta = READER.read_thread(WORKER_TRANSCRIPT)
        self.assertEqual((worker["worker"], worker["worker_type"], worker["prompt"]), ("w1", meta.agent_type, launch.prompt))
        self.assertEqual(worker["time"], collector.time_text(NOW))
        self.assertEqual(worker["model"], meta.model)

    def test_a_second_run_adds_nothing(self) -> None:
        self.collect(make_run())
        before = ledger_lines(self.folder)
        self.collect(make_run())
        self.assertEqual(ledger_lines(self.folder), before)

    def test_a_later_run_reads_only_what_is_new_and_the_open_prompt_waits_for_its_turn(self) -> None:
        copy = self.root / "copy.jsonl"
        copy_lines(TRANSCRIPT, copy, 3)
        self.collect(make_run(transcript=copy, turn_end=False))
        self.assertEqual(list(self.folder.glob(f"*{usage_ledger.LEDGER_SUFFIX}")), [])
        copy.write_text(TRANSCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
        self.collect(make_run(transcript=copy))
        lines = ledger_lines(self.folder)
        self.assertEqual([line["prompt"] for line in lines], [prompt.number for prompt in self.prompts])
        self.assertEqual(sum(line["calls"] for line in lines), len(READER.read_thread(TRANSCRIPT).calls))

    def test_a_call_that_grows_between_two_reads_is_counted_once_with_its_last_tokens(self) -> None:
        copy = self.root / "grow.jsonl"
        first = '{"kind": "prompt", "time": "2026-01-01T09:00:00Z"}\n{"kind": "call", "id": "g1", "model": "model-a", "input": 1, "cache_write": 0, "cache_read": 0, "output": 2}\n'
        copy.write_text(first, encoding="utf-8")
        self.collect(make_run(transcript=copy, turn_end=False))
        grown = '{"kind": "call", "id": "g1", "model": "model-a", "input": 1, "cache_write": 0, "cache_read": 0, "output": 30}\n'
        copy.write_text(first + grown, encoding="utf-8")
        self.collect(make_run(transcript=copy))
        (line,) = ledger_lines(self.folder)
        calls = READER.read_thread(copy).calls
        self.assertEqual((line["calls"], line["output"]), (1, calls[0].output_tokens))
        self.assertAlmostEqual(line["weighted"], add_up(calls).weighted(WEIGHTS))

    def test_a_transcript_cut_below_its_stored_offset_is_read_again_without_a_failure(self) -> None:
        copy = self.root / "copy.jsonl"
        copy_lines(TRANSCRIPT, copy, 10)
        self.collect(make_run(transcript=copy, turn_end=False))
        self.assertIsNotNone(usage_state.read_state(self.folder, copy).open)
        copy_lines(TRANSCRIPT, copy, 3)
        self.collect(make_run(transcript=copy, turn_end=False))
        copy_lines(TRANSCRIPT, copy, 10)
        self.collect(make_run(transcript=copy))
        self.assertFalse((self.folder / usage_state.FAILURE_FILE).exists())
        self.assertIsNone(usage_state.read_state(self.folder, copy).open)

    def test_a_run_whose_transcript_is_missing_adds_nothing_and_fails_nothing(self) -> None:
        self.collect(make_run(transcript=self.root / "missing.jsonl"))
        self.assertEqual(list(self.folder.glob(f"*{usage_ledger.LEDGER_SUFFIX}")), [])
        self.assertFalse((self.folder / usage_state.FAILURE_FILE).exists())

    def test_a_state_whose_transcript_is_gone_is_deleted(self) -> None:
        copy = self.root / "copy.jsonl"
        copy.write_text(TRANSCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
        self.collect(make_run(transcript=copy))
        copy.unlink()
        self.collect(make_run())
        states = [usage_state.stored_transcript(path) for path in (self.folder / usage_state.OFFSETS_FOLDER).glob("*.json")]
        self.assertEqual(states, [TRANSCRIPT])

    def test_the_main_transcript_of_a_session_is_found_and_never_a_workers(self) -> None:
        self.collect(worker_run())
        self.assertEqual(usage_state.session_transcript(self.folder, "sess1"), TRANSCRIPT)
        self.assertIsNone(usage_state.session_transcript(self.folder, "sess2"))


# CORE - FAILURE AND LOCK ---------------------------------------------------------------- #


class FailureAndLockTest(unittest.TestCase):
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

    def test_a_failed_run_writes_the_failure_file_and_a_later_success_removes_it(self) -> None:
        def broken(path, cursor):
            """Fail as a reader of a transcript that cannot be read."""
            raise RuntimeError("cannot read")

        collector.collect(make_run(), broken, self.folder, LOCK_WAIT)
        failure = (self.folder / usage_state.FAILURE_FILE).read_text(encoding="utf-8")
        self.assertIn("cannot read", failure)
        self.assertIn(NOW.strftime(usage_state.FAILURE_TIME_FORMAT), failure)
        self.assertFalse((self.folder / usage_state.LOCK_FOLDER).exists())
        collector.collect(make_run(), READER.read_increment, self.folder, LOCK_WAIT)
        self.assertFalse((self.folder / usage_state.FAILURE_FILE).exists())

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


# CORE - EVENTS AND SETTINGS ---------------------------------------------------------------- #


class CollectEventTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.wired = self.root / "wired"
        self.state_folder = self.root / "state"
        set_value(self.state_folder, "sess1", collector.FLOW_VALUE_NAME, "review")

    def settings(self, project: str = "harvest", reader: Path = READER_FILE) -> dict:
        """Write the settings file of the test's wired folder and give what a script reads of it."""
        text = usage_settings.render_usage_settings(self.root / "ledger", str(self.state_folder), str(reader), "orchard", project)
        path = self.wired / usage_settings.settings_path(ENTRY_NAME)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return usage_settings.read_usage_settings(self.wired, ENTRY_NAME)

    def ledger(self) -> Path:
        """Give the ledger's folder of the test's settings."""
        return self.root / "ledger"

    def test_an_event_writes_the_ledger_that_the_settings_name_with_their_labels_and_the_kept_flow(self) -> None:
        collector.collect_event(collector.UsageEvent("sess1", str(TRANSCRIPT)), self.settings(), LOCK_WAIT, NOW)
        lines = ledger_lines(self.ledger())
        self.assertEqual({(line["profile"], line["project"], line["flow"]) for line in lines}, {("orchard", "harvest", "review")})
        self.assertAlmostEqual(sum(line["weighted"] for line in lines), add_up(READER.read_thread(TRANSCRIPT).calls).weighted(WEIGHTS), places=0)

    def test_an_empty_project_is_null_and_a_session_with_no_kept_flow_has_none(self) -> None:
        event = collector.UsageEvent("sess2", str(TRANSCRIPT))
        collector.collect_event(event, self.settings(project=""), LOCK_WAIT, NOW)
        line = ledger_lines(self.ledger())[0]
        self.assertEqual((line["project"], line["flow"]), (None, None))

    def test_a_worker_event_gives_the_worker_line(self) -> None:
        event = collector.UsageEvent("sess1", str(TRANSCRIPT), str(WORKER_TRANSCRIPT), "w1", "worker-sm", "t1")
        collector.collect_event(event, self.settings(), LOCK_WAIT, NOW)
        self.assertEqual([line["worker"] for line in lines_of_kind(self.ledger(), usage_ledger.KIND_WORKER)], ["w1"])

    def test_an_event_of_no_use_writes_nothing(self) -> None:
        settings = self.settings()
        for event in (collector.UsageEvent("", str(TRANSCRIPT)), collector.UsageEvent("../x", str(TRANSCRIPT)), collector.UsageEvent("sess1", ""), None):
            collector.collect_event(event, settings, LOCK_WAIT, NOW)
        collector.collect_event(collector.UsageEvent("sess1", str(TRANSCRIPT)), None, LOCK_WAIT, NOW)
        self.assertFalse(self.ledger().exists())

    def test_a_transcript_reader_that_does_not_exist_writes_the_failure_file(self) -> None:
        collector.collect_event(collector.UsageEvent("sess1", str(TRANSCRIPT)), self.settings(reader=self.root / "none.py"), LOCK_WAIT, NOW)
        self.assertTrue((self.ledger() / usage_state.FAILURE_FILE).is_file())

    def test_a_settings_file_that_lacks_a_key_is_not_read(self) -> None:
        self.settings()
        path = self.wired / usage_settings.settings_path(ENTRY_NAME)
        path.write_text(path.read_text(encoding="utf-8").replace(usage_settings.LEDGER_FOLDER_KEY, "other"), encoding="utf-8")
        self.assertIsNone(usage_settings.read_usage_settings(self.wired, ENTRY_NAME))

    def test_a_script_reads_the_settings_of_the_entry_it_was_started_under(self) -> None:
        written = self.settings()
        self.assertEqual(usage_settings.script_usage_settings(self.wired, {ENTRY_NAME_VARIABLE: ENTRY_NAME}), written)
        for environ in ({}, {ENTRY_NAME_VARIABLE: "other-entry"}):
            with self.subTest(environ=environ):
                self.assertIsNone(usage_settings.script_usage_settings(self.wired, environ))

    def test_the_wired_folder_given_wins_over_the_sessions(self) -> None:
        environ = {WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.assertEqual(usage_settings.wired_folder_of("/given", environ), Path("/given"))
        self.assertEqual(usage_settings.wired_folder_of(None, environ), self.wired)
        self.assertIsNone(usage_settings.wired_folder_of(None, {}))


if __name__ == "__main__":
    unittest.main()
