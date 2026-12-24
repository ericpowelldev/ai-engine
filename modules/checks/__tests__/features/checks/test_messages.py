"""Tests of the limit on the message of a check: where a longer one is cut, and the file that has all of it."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "checks_test_case.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

MESSAGE = "Two labels lack a year.\ntomato\npepper"

# VARIABLES ---------------------------------------------------------------- #

MESSAGES = kit.checks_file("messages")
Action = kit.checks_file("action").Action

# CORE - TESTS ---------------------------------------------------------------- #


class MessagesTest(kit.ChecksTestCase):
    def shown(self, message: str, limit: int, check_name: str = "label-year", worker_id: str = "") -> str:
        """Give what the agent sees of a message, with a folder for the whole."""
        return MESSAGES.shown_message(message, limit, check_name, worker_id, lambda: self.root)

    def test_a_message_is_cut_at_the_end_of_a_line_else_of_a_word_else_at_the_limit(self) -> None:
        cases = (
            (MESSAGE, len(MESSAGE) - 1, "Two labels lack a year.\ntomato"),
            (MESSAGE, len("Two labels lack a year."), "Two labels lack a year."),
            (MESSAGE, len("Two labels la"), "Two labels"),
            ("tomatoes", 3, "tom"),
        )
        for message, limit, start in cases:
            with self.subTest(limit=limit):
                self.assertEqual(MESSAGES.message_start(message, limit), start)

    def test_a_message_within_the_limit_or_without_one_is_given_whole_and_writes_nothing(self) -> None:
        for limit in (len(MESSAGE), 0):
            self.assertEqual(self.shown(MESSAGE, limit), MESSAGE)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_a_longer_message_is_its_start_and_the_path_of_the_whole(self) -> None:
        start, path = self.shown(MESSAGE, len(MESSAGE) - 1).rsplit("\n", 1)
        self.assertEqual(start, "Two labels lack a year.\ntomato")
        whole = Path(path[path.index(str(self.root)) :])
        self.assertEqual(whole.read_text(encoding="utf-8").rstrip("\n"), MESSAGE)

    def test_two_checks_two_agents_and_two_messages_have_files_of_their_own(self) -> None:
        limit = len(MESSAGE) - 1
        given = [self.shown(MESSAGE, limit), self.shown(MESSAGE, limit, "label-size"), self.shown(MESSAGE, limit, worker_id="../w1"), self.shown(MESSAGE + " 2026", limit)]
        self.assertEqual(len({text.rsplit("\n", 1)[1] for text in given}), len(given))
        self.assertEqual(len(list((self.root / MESSAGES.MESSAGES_SUBFOLDER).iterdir())), len(given))

    def test_the_whole_message_is_given_where_no_file_can_be_written(self) -> None:
        blocked = self.blocked_path()
        for folder in (None, blocked):
            self.assertEqual(MESSAGES.shown_message(MESSAGE, 5, "label-year", "", lambda: folder), MESSAGE)

    def test_the_limit_holds_for_a_finding_and_for_a_failure_of_a_run(self) -> None:
        checks = [kit.declared("finds.py"), kit.declared("crashes.py", name="label-broken")]
        for outcome in self.run_all(checks, Action(session_id=kit.SESSION_ID), message_limit=10):
            self.assertLessEqual(len(outcome.message.split("\n")[0]), 10)
            self.assertIn(str(self.sessions), outcome.message)


if __name__ == "__main__":
    unittest.main()
