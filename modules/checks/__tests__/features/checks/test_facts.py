"""Tests of the facts that a check asks for: what a script reads of them, a fact that is not known, and how often each is read."""

# IMPORTS ---------------------------------------------------------------- #

import json
import unittest
from pathlib import Path

from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "checks_test_case.py", once=True)

# VARIABLES ---------------------------------------------------------------- #

FACTS = kit.checks_file("facts")
Action = kit.checks_file("action").Action

# CORE - TESTS ---------------------------------------------------------------- #


class FactsTest(kit.ChecksTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.read = []

    def source(self, name: str, value):
        """Give the source of a fact that records each read."""
        return lambda: self.read.append(name) or value

    def test_a_script_reads_only_the_facts_that_its_check_lists_and_each_is_read_once(self) -> None:
        action = Action(fact_sources={name: self.source(name, f"{name}: Größe \U0001f345\n") for name in FACTS.FACTS})
        checks = [kit.declared("show_input.py", needs=[FACTS.NEW_TEXT]), kit.declared("show_input.py", needs=[FACTS.NEW_TEXT, FACTS.PROMPT]), kit.declared("show_input.py")]
        first, second, third = self.run_all(checks, action)
        self.assertEqual(json.loads(first.message), {FACTS.NEW_TEXT: "new_text: Größe \U0001f345\n"})
        self.assertEqual(sorted(json.loads(second.message)), sorted([FACTS.NEW_TEXT, FACTS.PROMPT]))
        self.assertEqual(third.message, "no input")
        self.assertEqual(sorted(self.read), sorted([FACTS.NEW_TEXT, FACTS.PROMPT]))

    def test_a_fact_is_not_read_for_a_check_that_does_not_apply(self) -> None:
        action = Action(file="/w/notes.md", project_folder="/w", fact_sources={FACTS.PROMPT: self.source(FACTS.PROMPT, "hello")})
        self.assertEqual(self.run_all([kit.declared("finds.py", needs=[FACTS.PROMPT], patterns=[r"^labels/.*$"])], action), [])
        self.assertEqual(self.read, [])

    def test_a_fact_without_a_source_or_whose_source_fails_or_gives_no_text_is_null(self) -> None:
        def fails() -> str:
            """Fail as a source can."""
            raise ImportError("no reader")

        action = Action(fact_sources={FACTS.NEW_TEXT: fails, FACTS.PROMPT: self.source(FACTS.PROMPT, 7)})
        [outcome] = self.run_all([kit.declared("show_input.py", needs=list(FACTS.FACTS))], action)
        self.assertEqual(json.loads(outcome.message), dict.fromkeys(FACTS.FACTS))

    def test_a_script_that_leaves_a_large_input_unread_answers_and_is_stopped_as_any_other(self) -> None:
        action = Action(fact_sources={FACTS.NEW_TEXT: lambda: "tomato " * 1_000_000})
        self.assertEqual(self.kinds([kit.declared("passes.py", needs=[FACTS.NEW_TEXT])], action), ["pass"])
        [stopped] = self.run_all([kit.declared("runs_long.py", needs=[FACTS.NEW_TEXT])], action, timeout_seconds=1)
        self.assertIn("time limit", stopped.message)

    def test_the_latest_message_is_not_known_without_a_reader_or_a_transcript(self) -> None:
        self.assertIsNone(FACTS.latest_prompt("", "/transcript.jsonl"))
        self.assertIsNone(FACTS.latest_prompt("/reader.py", ""))


if __name__ == "__main__":
    unittest.main()
