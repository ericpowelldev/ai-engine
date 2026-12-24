"""Tests of the usage collector: a line per prompt and per worker from a fixture transcript, the read state, a second run that adds nothing, a call that grows between reads, the failure file, and an event collected through the settings file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from lib.files.python_file import load_python_file
from lib.sessions.folders import find_session_folder, make_session_folder, started_of
from lib.transcripts.model import add_up

kit = load_python_file(Path(__file__).resolve().parent / "usage_test_case.py", once=True)

collector = kit.collector
usage_ledger = kit.usage_ledger
usage_state = kit.usage_state
LABELS = kit.LABELS
LOCK_WAIT = kit.LOCK_WAIT
NOW = kit.NOW
READER = kit.READER
TRANSCRIPT = kit.TRANSCRIPT
WEIGHTS = kit.WEIGHTS
WORKER_TRANSCRIPT = kit.WORKER_TRANSCRIPT
copy_lines = kit.copy_lines
ledger_lines = kit.ledger_lines
lines_of_kind = kit.lines_of_kind
make_run = kit.make_run
worker_run = kit.worker_run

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

    def state_of(self, transcript: Path) -> usage_state.TranscriptState:
        """Give the stored state of a transcript in the test's ledger."""
        return usage_state.read_state(usage_state.sweep_states(self.folder), transcript)

    def reads(self, session: str) -> dict:
        """Give the transcript that each state file of a session names, by the file's name."""
        files = usage_state.state_files(find_session_folder(self.folder, session))
        return {path.name: usage_state.transcript_of(usage_state.stored_data(path)) for path in files}

    def copy_of_transcript(self, place: str) -> Path:
        """Write a copy of the fixture transcript at a place under the test's folder."""
        copy = self.root / place
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(TRANSCRIPT, copy)
        return copy

    def test_a_turn_end_gives_a_line_per_prompt_with_the_labels_in_key_order(self) -> None:
        self.collect(make_run())
        lines = ledger_lines(self.folder)
        self.assertEqual([line["prompt"] for line in lines], [prompt.number for prompt in self.prompts])
        self.assertTrue(all(line["kind"] == usage_ledger.KIND_PROMPT and line["session"] == "sess1" for line in lines))
        self.assertTrue(all({key: line[key] for key in usage_ledger.LABEL_KEYS} == LABELS for line in lines))
        self.assertEqual(list(lines[0]), [key for key in usage_ledger.LINE_KEYS if key not in ("worker", "worker_type")])

    def test_the_lines_hold_the_tokens_skills_files_and_times_of_the_transcript(self) -> None:
        self.collect(make_run())
        lines = ledger_lines(self.folder)
        whole = READER.read_thread(TRANSCRIPT)
        self.assertEqual(sum(line["output"] for line in lines), sum(call.output_tokens for call in whole.calls))
        self.assertEqual(sum(line["calls"] for line in lines), len(whole.calls))
        self.assertAlmostEqual(sum(line["weighted"] for line in lines), add_up(whole.calls).weighted(WEIGHTS), places=0)
        self.assertEqual(lines[1]["skills"], [use.name for use in whole.skills])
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
        self.assertEqual(list(self.folder.glob(f"*/{usage_ledger.LEDGER_FILE_NAME}")), [])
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
        self.assertIsNotNone(self.state_of(copy).open)
        copy_lines(TRANSCRIPT, copy, 3)
        self.collect(make_run(transcript=copy, turn_end=False))
        copy_lines(TRANSCRIPT, copy, 10)
        self.collect(make_run(transcript=copy))
        self.assertFalse((self.folder / usage_state.FAILURE_FILE).exists())
        self.assertIsNone(self.state_of(copy).open)

    def test_a_run_whose_transcript_is_missing_adds_nothing_and_fails_nothing(self) -> None:
        self.collect(make_run(transcript=self.root / "missing.jsonl"))
        self.assertIsNone(find_session_folder(self.folder, "sess1"))
        self.assertFalse((self.folder / usage_state.FAILURE_FILE).exists())

    def test_a_state_whose_transcript_is_gone_is_deleted_in_every_sessions_folder(self) -> None:
        copy = self.root / "copy.jsonl"
        copy.write_text(TRANSCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
        self.collect(make_run(transcript=copy))
        copy.unlink()
        self.collect(make_run(session="sess2"))
        self.assertEqual(self.reads("sess1"), {})
        self.assertEqual(list(self.reads("sess2").values()), [TRANSCRIPT])

    def test_two_transcripts_of_one_file_name_keep_a_state_each(self) -> None:
        first, second = self.copy_of_transcript("a/same.jsonl"), self.copy_of_transcript("b/same.jsonl")
        for transcript in (first, second):
            self.collect(make_run(transcript=transcript))
        before = ledger_lines(self.folder)
        for transcript in (first, second):
            self.collect(make_run(transcript=transcript))
        self.assertEqual(ledger_lines(self.folder), before)
        self.assertEqual(self.reads("sess1"), {"same.json": first, "same-2.json": second})

    def test_a_transcript_under_another_session_is_not_read_again_and_its_state_moves(self) -> None:
        self.collect(make_run())
        before = ledger_lines(self.folder)
        self.collect(make_run(session="sess2"))
        self.assertEqual(ledger_lines(self.folder), before)
        self.assertEqual(self.reads("sess1"), {})
        self.assertEqual(list(self.reads("sess2").values()), [TRANSCRIPT])

    def test_the_folder_takes_the_sessions_start_and_is_reused_when_the_sessions_folder_is_gone(self) -> None:
        sessions = self.root / "sessions"
        make_session_folder(sessions, "sess1", 100)
        copy = self.root / "copy.jsonl"
        copy_lines(TRANSCRIPT, copy, 3)
        self.collect(make_run(transcript=copy, sessions_folder=sessions))
        made = find_session_folder(self.folder, "sess1")
        self.assertEqual(started_of(made), 100)
        shutil.rmtree(sessions)
        copy.write_text(TRANSCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
        self.collect(make_run(transcript=copy, sessions_folder=sessions))
        self.assertEqual([path for path in self.folder.iterdir() if path.is_dir()], [made])
        self.assertEqual(sum(line["calls"] for line in ledger_lines(self.folder)), len(READER.read_thread(TRANSCRIPT).calls))

    def test_a_session_with_no_folder_in_the_sessions_folder_starts_at_the_runs_time(self) -> None:
        self.collect(make_run(sessions_folder=self.root / "sessions"))
        self.assertEqual(started_of(find_session_folder(self.folder, "sess1")), int(NOW.timestamp()))

    def test_of_several_main_transcripts_of_a_session_the_one_read_last_is_found(self) -> None:
        first, second = self.copy_of_transcript("a.jsonl"), self.copy_of_transcript("b.jsonl")
        for transcript in (first, second):
            self.collect(make_run(transcript=transcript))
        reads = find_session_folder(self.folder, "sess1") / usage_state.READS_FOLDER
        os.utime(reads / "a.json", (200, 200))
        os.utime(reads / "b.json", (100, 100))
        self.assertEqual(usage_state.session_transcript(self.folder, "sess1"), first)

    def test_the_main_transcript_of_a_session_is_found_and_never_a_workers(self) -> None:
        self.collect(worker_run())
        self.assertEqual(usage_state.session_transcript(self.folder, "sess1"), TRANSCRIPT)
        self.assertIsNone(usage_state.session_transcript(self.folder, "sess2"))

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


# CORE - EVENTS ---------------------------------------------------------------- #


class CollectEventTest(kit.UsageSettingsTestCase):
    def test_an_event_writes_the_ledger_that_the_settings_name_with_their_labels_and_the_kept_flow(self) -> None:
        collector.collect_event(collector.UsageEvent("sess1", str(TRANSCRIPT)), self.settings(), LOCK_WAIT, NOW)
        lines = ledger_lines(self.ledger())
        self.assertEqual({(line["profile"], line["project"], line["flow"]) for line in lines}, {("orchard", "harvest", "review")})
        self.assertAlmostEqual(sum(line["weighted"] for line in lines), add_up(READER.read_thread(TRANSCRIPT).calls).weighted(WEIGHTS), places=0)

    def test_a_starting_flow_labels_a_session_that_selected_none_and_gives_way_to_a_kept_flow(self) -> None:
        settings = self.settings(starting_flow="bake")
        for session, flow in (("sess1", "review"), ("sess2", "bake")):
            with self.subTest(session=session):
                run = collector.run_of(collector.UsageEvent(session, str(TRANSCRIPT)), settings, NOW)
                self.assertEqual(run.labels["flow"], flow)

    def test_an_empty_project_is_null_and_a_session_with_no_kept_and_no_starting_flow_has_none(self) -> None:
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


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
