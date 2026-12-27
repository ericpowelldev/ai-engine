"""Tests of the reader of Claude's transcripts: it loads as a transcript reader, fills the neutral model, reads from a cursor, finds a session, reads the skills that an agent sees, and its place is handed in the form of a transcript reader."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.features.wiring.wiring_load import PHASE_HAND
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.writer import Writer
from lib.forms.transcript_reader import transcript_reader_for
from lib.transcripts import model
from lib.transcripts.readers import load_reader, token_weights

from .....wiring_test_kit import BRAND, MODULE_FOLDER, brand_fixtures_folder, brand_wiring_folder, connector_context

# CONSTANTS ---------------------------------------------------------------- #

READER_FILE = brand_wiring_folder("transcripts") / "transcripts.py"
CONFIG_FOLDER = brand_fixtures_folder("transcripts") / "config"
SESSION_ID = "sess1"
TRANSCRIPT = CONFIG_FOLDER / "projects" / "-work-proj" / f"{SESSION_ID}.jsonl"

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

    def test_prompts_and_the_command_a_user_typed_as_a_skill(self) -> None:
        self.assertEqual([prompt.number for prompt in self.main.prompts], [1, 2])
        self.assertEqual([(use.name, use.prompt) for use in self.main.skills], [("wrap", 2)])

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

    def test_a_worker_has_its_type_and_its_launch(self) -> None:
        self.assertEqual(len(self.session.workers), 1)
        worker = self.session.workers[0]
        self.assertEqual(worker.agent_type, "worker-small")
        self.assertEqual(worker.launch_id, self.main.launches[0].tool_use_id)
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
        self.path.write_bytes((complete + self.lines[2][:30]).encode("utf-8"))
        _, cursor = self.reader.read_increment(self.path, model.Cursor())
        self.assertEqual(cursor.offset, len(complete.encode("utf-8")))

    def test_a_file_shorter_than_the_offset_is_read_again_from_the_start(self) -> None:
        self.path.write_text("".join(self.lines), encoding="utf-8")
        _, cursor = self.reader.read_increment(self.path, model.Cursor())
        self.path.write_text(self.lines[0], encoding="utf-8")
        thread, _ = self.reader.read_increment(self.path, cursor)
        self.assertEqual(len(thread.prompts), 1)


# CORE - BACKGROUND TASK TESTS ---------------------------------------------------------------- #


class BackgroundTaskTest(unittest.TestCase):
    def started_tasks(self, *results: object) -> list:
        """Give the background tasks of a transcript whose entries hold these tool results."""
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        path = folder / "session.jsonl"
        blocks = [{"type": "tool_result", "tool_use_id": "u1", "content": "started"}]
        path.write_text("".join(json.dumps({"type": "user", "message": {"content": blocks}, "toolUseResult": result}) + "\n" for result in results), encoding="utf-8")
        return load_reader(READER_FILE).read_thread(path).background_tasks

    def test_a_started_background_task_has_its_identifier_and_its_output_file(self) -> None:
        output_path = "C:\\Temp\\a b\\b1.output"
        [task] = self.started_tasks({"stdout": "", "backgroundTaskId": "b1", "backgroundOutputPath": output_path}, {"stdout": "done"})
        self.assertEqual((task.task_id, task.output_path), ("b1", output_path))

    def test_a_result_with_a_field_missing_or_of_another_type_gives_no_task(self) -> None:
        whole = {"backgroundTaskId": "b1", "backgroundOutputPath": "/b1.output"}
        broken = [{field: whole[field]} for field in whole] + [{**whole, field: value} for field in whole for value in (5, None, "", ["b1"])]
        self.assertEqual(self.started_tasks(*broken, "a text", ["a list"], None), [])


# CORE - FIND TRANSCRIPT TESTS ---------------------------------------------------------------- #


class FindTranscriptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.reader = load_reader(READER_FILE)

    def test_the_worker_files_of_a_session_are_listed(self) -> None:
        listed = self.reader.worker_transcripts(TRANSCRIPT)
        self.assertEqual(listed, [self.reader.worker_transcript(TRANSCRIPT, "a1")])
        self.assertTrue(listed[0].is_file())

    def test_a_text_that_is_no_time_gives_none(self) -> None:
        self.assertIsNone(self.reader.seconds_of("not a time"))
        self.assertIsNone(self.reader.seconds_of(5))


# CORE - LATEST PROMPT TESTS ---------------------------------------------------------------- #


def user_line(content: object, kind: str = "human", **fields: object) -> str:
    """Give the line of a user entry, with no origin when the kind is empty."""
    origin = {"origin": {"kind": kind}} if kind else {}
    return json.dumps({"type": "user", "message": {"content": content}, **origin, **fields}) + "\n"


def queued_line(prompt: object, kind: str = "human") -> str:
    """Give the line of a message queued while the agent worked."""
    attachment = {"type": "queued_command", "prompt": prompt, "origin": {"kind": kind}}
    return json.dumps({"type": "attachment", "attachment": attachment}) + "\n"


class LatestPromptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.reader = load_reader(READER_FILE)

    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)

    def latest(self, *lines: str):
        """Give the latest prompt of a transcript with these lines."""
        path = self.folder / "session.jsonl"
        path.write_bytes("".join(lines).encode("utf-8"))
        return self.reader.latest_prompt(path)

    def test_a_typed_message_is_the_newest_one(self) -> None:
        self.assertEqual(self.latest(user_line("older"), user_line([{"type": "text", "text": "newer"}])), "newer")

    def test_a_queued_message_counts_as_a_text_and_as_blocks(self) -> None:
        self.assertEqual(self.latest(user_line("older"), queued_line("queued")), "queued")
        self.assertEqual(self.latest(queued_line([{"type": "text", "text": "in blocks"}])), "in blocks")

    def test_what_no_person_wrote_is_passed_over(self) -> None:
        later = {
            "a task notice": user_line("notice", "task-notification"),
            "a queued notice": queued_line("notice", "task-notification"),
            "another agent's message": user_line("from a peer", "peer"),
            "the output of a command": user_line("output human", ""),
            "a meta entry": user_line("meta", isMeta=True),
            "a compact summary": user_line("summary", isCompactSummary=True),
            "a sidechain entry": user_line("side", isSidechain=True),
            "a tool result": user_line([{"type": "tool_result", "content": "human"}]),
        }
        for name, line in later.items():
            self.assertEqual(self.latest(user_line("mine"), line), "mine", name)

    def test_a_typed_command_is_given_as_typed(self) -> None:
        command = "<command-message>bake</command-message>\n<command-name>/bake</command-name>"
        self.assertEqual(self.latest(user_line(command)), "/bake")
        self.assertEqual(self.latest(user_line(command + "\n<command-args>two loaves</command-args>")), "/bake two loaves")

    def test_a_message_and_lines_that_span_blocks_are_read_whole(self) -> None:
        long = "rye " * 50
        lines = (user_line(long), user_line("notice " * 20, "task-notification"))
        for size in (1, 7, len(lines[1]), len(lines[1]) + 1):
            with mock.patch.object(self.reader, "TAIL_BLOCK_BYTES", size):
                self.assertEqual(self.latest(*lines), long, size)

    def test_a_half_written_last_line_is_skipped(self) -> None:
        self.assertEqual(self.latest(user_line("whole"), user_line("cut off")[:-10]), "whole")

    def test_no_message_and_no_file_give_none(self) -> None:
        self.assertIsNone(self.latest())
        self.assertIsNone(self.latest(user_line("output", "")))
        self.assertIsNone(self.reader.latest_prompt(self.folder / "missing.jsonl"))


# CORE - SKILL LISTING TESTS ---------------------------------------------------------------- #


class SkillListingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.reader = load_reader(READER_FILE)

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.config = Path(temporary.name)

    def listing(self, names: object, content: object, initial: bool = False, **fields: object) -> dict:
        """Give an entry that lists skills, with more fields of the entry."""
        return {"type": "attachment", "attachment": {"type": self.reader.SKILL_LISTING, "names": names, "content": content, "isInitial": initial}, **fields}

    def write(self, *entries: dict, name: str = "sess1", project: str = "-shop") -> Path:
        """Write a transcript of the entries, after a line that is not JSON."""
        path = self.config / self.reader.PROJECTS_FOLDER / project / f"{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(f"{line}\n" for line in (f'broken "{self.reader.SKILL_LISTING}"', *map(json.dumps, entries))), encoding="utf-8")
        return path

    def test_an_entry_runs_to_the_next_name_also_over_lines_and_with_another_name_beside_its_own(self) -> None:
        entries = {"bake": "- bake: Bakes.\n- not a skill: a line of its own\n\nMore.", "ring-local": "- ring-local (ring): Rings.", "lock": "- lock"}
        listing = self.reader.read_skill_listing(self.write(self.listing([*entries, "gone"], "\n".join(entries.values()), initial=True)))
        self.assertEqual(listing.sizes, {**{name: len(text) for name, text in entries.items()}, "gone": 0})

    def test_a_later_listing_adds_and_an_initial_one_replaces_what_came_before(self) -> None:
        first = [self.listing(["bake", "lock"], "- bake: B\n- lock: L", initial=True, cwd="/shop"), self.listing(["ring"], "- ring: R", cwd="/shop/till")]
        joined = self.reader.read_skill_listing(self.write(*first))
        self.assertEqual((sorted(joined.sizes), joined.folders), (["bake", "lock", "ring"], ["/shop", "/shop/till"]))
        whole = self.reader.read_skill_listing(self.write(*first, self.listing(["bake"], "- bake: B", initial=True, cwd="/yard")))
        self.assertEqual((list(whole.sizes), whole.folders), (["bake"], ["/yard"]))

    def test_a_listing_of_a_side_task_or_out_of_form_counts_as_none(self) -> None:
        entries = [self.listing(["bake"], "- bake: B", isSidechain=True), self.listing("bake", "- bake: B"), self.listing(["bake"], None), {"type": "user", "message": {"content": self.reader.SKILL_LISTING}}]
        self.assertEqual(self.reader.read_skill_listing(self.write(*entries)), self.reader.SkillListing())

    def test_the_sessions_are_given_by_their_last_write_without_their_workers(self) -> None:
        self.assertEqual(self.reader.session_transcripts(self.config), [])
        older, newer = self.write(name="a"), self.write(name="b", project="-yard")
        self.write(name="agent-1", project="-shop/a/subagents")
        (older.parent / "c.jsonl").mkdir()
        os.utime(older, (100, 100))
        os.utime(newer, (200, 200))
        self.assertEqual(self.reader.session_transcripts(self.config), [newer, older])


# CORE - HANDED PLACE TESTS ---------------------------------------------------------------- #


class HandedPlaceTest(unittest.TestCase):
    def test_the_handed_place_names_the_brand_and_loads_this_reader(self) -> None:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        issues = Issues()
        context = connector_context(root, "hand_transcript_reader", PHASE_HAND, Writer(root / "wired", brand=BRAND), issues)
        wiring_file(MODULE_FOLDER, "transcripts", BRAND, "connectors").hand_transcript_reader(context)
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
