"""Tests of the reader of Claude's transcripts: it loads as a transcript reader, fills the neutral model, reads from a cursor, finds a session, and its place is handed in the form of a transcript reader."""

# IMPORTS ---------------------------------------------------------------- #

import shutil
import tempfile
import unittest
from pathlib import Path

from baseline.connectors.wiring_load import PHASE_HAND
from baseline.issues.issues import Issues
from baseline.wired_folder.writer import Writer
from lib.forms.transcript_reader import transcript_reader_for
from lib.transcripts import model
from lib.transcripts.readers import load_reader, token_weights

from .wiring_test_kit import BRAND, FIXTURES_FOLDER, WIRING_FOLDER, connector_context, wiring_file

# CONSTANTS ---------------------------------------------------------------- #

READER_FILE = WIRING_FOLDER / "transcripts.py"
CONFIG_FOLDER = FIXTURES_FOLDER / "config"
SESSION_ID = "sess1"
TRANSCRIPT = CONFIG_FOLDER / "projects" / "-work-proj" / f"{SESSION_ID}.jsonl"
CONFIG_VARIABLE = wiring_file("launch_facts").CONFIG_FOLDER_VARIABLE

# HELPERS ---------------------------------------------------------------- #


def fixture_lines() -> list:
    """Give the lines of the fixture transcript, each with its newline."""
    return TRANSCRIPT.read_text(encoding="utf-8").splitlines(keepends=True)


# CORE - READ SESSION TESTS ---------------------------------------------------------------- #


class ReadSessionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.reader = load_reader(READER_FILE)
        cls.session = cls.reader.read_session(TRANSCRIPT)
        cls.main = cls.session.main

    def test_entries_of_one_message_are_one_call_and_the_last_usage_counts(self) -> None:
        first = self.main.calls[0]
        self.assertEqual(first.message_id, "m1")
        self.assertEqual(first.output_tokens, 50)
        self.assertEqual(len(self.main.calls), 3)

    def test_a_line_that_is_not_json_is_skipped(self) -> None:
        self.assertEqual(len(self.main.prompts), 2)

    def test_prompts_and_the_command_a_user_typed_as_a_procedure(self) -> None:
        self.assertEqual([prompt.number for prompt in self.main.prompts], [1, 2])
        self.assertEqual([(use.name, use.prompt) for use in self.main.procedures], [("wrap", 2)])

    def test_tool_calls_and_results(self) -> None:
        self.assertEqual([item.path for item in self.main.file_reads], ["/a.txt"])
        self.assertEqual([item.path for item in self.main.written_files], ["/b.txt"])
        results = {item.tool: item for item in self.main.tool_results}
        self.assertEqual(results["Read"].chars, len("abcde"))
        self.assertEqual(results["Read"].path, "/a.txt")
        self.assertEqual(results["Agent"].chars, len("done"))

    def test_a_background_command_is_marked(self) -> None:
        self.assertEqual([command.background for command in self.main.commands], [True])

    def test_times_are_seconds_since_the_epoch(self) -> None:
        self.assertEqual(self.main.calls[0].timestamp, self.reader.seconds_of("2026-01-01T10:00:05Z"))
        self.assertEqual(self.main.last_timestamp, self.main.calls[-1].timestamp)
        self.assertGreater(self.main.calls[2].timestamp, self.main.calls[1].timestamp)

    def test_a_worker_has_its_type_launch_and_parent_prompt(self) -> None:
        self.assertEqual(len(self.session.workers), 1)
        worker = self.session.workers[0]
        self.assertEqual(worker.agent_type, "worker-small")
        self.assertEqual(worker.launch_id, self.main.launches[0].tool_use_id)
        self.assertEqual(model.parent_prompt(self.session, worker), self.main.launches[0].prompt)
        self.assertEqual(worker.model, "model-small")

    def test_a_session_with_no_model_call_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty.jsonl"
            path.write_text('{"type":"user","message":{"content":"hi"}}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                self.reader.read_session(path)


# CORE - READ FROM A CURSOR TESTS ---------------------------------------------------------------- #


class ReadFromCursorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.reader = load_reader(READER_FILE)
        cls.lines = fixture_lines()

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "copy.jsonl"

    def append(self, text: str) -> None:
        """Add text to the end of the copied transcript."""
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(text)

    def test_a_read_from_the_cursor_adds_only_what_is_new(self) -> None:
        self.path.write_text("".join(self.lines[:3]), encoding="utf-8")
        first, cursor = self.reader.read_increment(self.path, model.Cursor())
        self.append("".join(self.lines[3:]))
        second, final = self.reader.read_increment(self.path, cursor)
        self.assertEqual(len(first.prompts), 1)
        self.assertEqual([prompt.number for prompt in second.prompts], [2])
        self.assertEqual(final.offset, self.path.stat().st_size)
        self.assertEqual(final.prompts, 2)

    def test_the_call_that_continues_the_last_one_is_marked_as_replacing_it(self) -> None:
        self.path.write_text("".join(self.lines[:2]), encoding="utf-8")
        _, cursor = self.reader.read_increment(self.path, model.Cursor())
        self.append(self.lines[2])
        thread, _ = self.reader.read_increment(self.path, cursor)
        self.assertEqual(thread.replaces_call, cursor.last_call)
        self.assertGreater(thread.calls[0].output_tokens, thread.replaces_call.output_tokens)

    def test_a_pending_call_waits_for_its_result_in_a_later_read(self) -> None:
        self.path.write_text("".join(self.lines[:3]), encoding="utf-8")
        thread, cursor = self.reader.read_increment(self.path, model.Cursor())
        self.assertEqual(thread.tool_results, [])
        self.assertEqual([use.tool for use in cursor.pending.values()], ["Read"])
        self.append(self.lines[3] + self.lines[4])
        later, cursor = self.reader.read_increment(self.path, cursor)
        self.assertEqual([result.tool for result in later.tool_results], ["Read"])
        self.assertEqual(cursor.pending, {})

    def test_a_line_still_being_written_is_left_for_the_next_read(self) -> None:
        complete = "".join(self.lines[:2])
        self.path.write_text(complete + self.lines[2][:30], encoding="utf-8")
        _, cursor = self.reader.read_increment(self.path, model.Cursor())
        self.assertEqual(cursor.offset, len(complete.encode("utf-8")))

    def test_a_file_shorter_than_the_offset_is_read_again_from_the_start(self) -> None:
        self.path.write_text("".join(self.lines), encoding="utf-8")
        _, cursor = self.reader.read_increment(self.path, model.Cursor())
        self.path.write_text(self.lines[0], encoding="utf-8")
        thread, _ = self.reader.read_increment(self.path, cursor)
        self.assertEqual(len(thread.prompts), 1)


# CORE - FIND TRANSCRIPT TESTS ---------------------------------------------------------------- #


class FindTranscriptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.reader = load_reader(READER_FILE)

    def test_a_session_is_found_by_its_id(self) -> None:
        self.assertEqual(self.reader.find_session_transcript(CONFIG_FOLDER, SESSION_ID), TRANSCRIPT)
        self.assertEqual(self.reader.session_id_of(TRANSCRIPT), SESSION_ID)

    def test_an_unknown_id_and_an_id_with_a_separator_find_nothing(self) -> None:
        for session_id in ("nope", "../sess1", ""):
            with self.subTest(session_id=session_id):
                self.assertIsNone(self.reader.find_session_transcript(CONFIG_FOLDER, session_id))

    def test_the_current_transcript_is_the_newest_of_the_working_folder_else_of_all(self) -> None:
        environ = {CONFIG_VARIABLE: str(CONFIG_FOLDER)}
        for folder in ("/work/proj", "/elsewhere"):
            with self.subTest(folder=folder):
                self.assertEqual(self.reader.find_current_transcript(Path(folder), environ), TRANSCRIPT)

    def test_a_missing_config_folder_variable_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            self.reader.find_current_transcript(Path("/work/proj"), {})

    def test_the_worker_files_of_a_session_are_listed(self) -> None:
        listed = self.reader.worker_transcripts(TRANSCRIPT)
        self.assertEqual(listed, [self.reader.worker_transcript(TRANSCRIPT, "a1")])
        self.assertTrue(listed[0].is_file())

    def test_the_start_of_a_session_is_its_first_time(self) -> None:
        self.assertEqual(self.reader.session_start(TRANSCRIPT), self.reader.seconds_of("2026-01-01T10:00:00Z"))

    def test_a_text_that_is_no_time_gives_none(self) -> None:
        self.assertIsNone(self.reader.seconds_of("not a time"))
        self.assertIsNone(self.reader.seconds_of(5))


# CORE - HANDED PLACE TESTS ---------------------------------------------------------------- #


class HandedPlaceTest(unittest.TestCase):
    def test_the_handed_place_names_the_brand_and_loads_this_reader(self) -> None:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        issues = Issues()
        context = connector_context(root, "hand_transcript_reader", PHASE_HAND, Writer(root / "wired", brand=BRAND), issues)
        wiring_file("transcript_reader_handoff").hand_transcript_reader(context)
        place, problem = transcript_reader_for(context.handoffs, BRAND)
        self.assertIsNone(problem)
        self.assertEqual(issues.as_dicts(), [])
        self.assertIs(load_reader(place["path"]), load_reader(READER_FILE))

    def test_the_reader_states_weights_where_an_output_token_weighs_more_than_an_input_token_and_a_cache_read_less(self) -> None:
        weights = token_weights(load_reader(READER_FILE))
        self.assertGreater(weights.output, weights.input)
        self.assertLess(weights.cache_read, weights.input)


if __name__ == "__main__":
    unittest.main()
