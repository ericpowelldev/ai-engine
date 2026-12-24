"""Tests of the questions that setup asks: what each answer means, and an end of the input that stops them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import unittest
from typing import List

from baseline.features.setup.questions import Questions, QuestionsStopped

# HELPERS ---------------------------------------------------------------- #


def answering(*answers: str) -> Questions:
    """Give questions that a made-up person answers in this order, after which the input ends."""
    left: List[str] = list(answers)

    def read(_prompt: str) -> str:
        """Give the next answer."""
        if not left:
            raise EOFError()
        return left.pop(0)

    return Questions(True, read, read)


# CORE - QUESTION TESTS ---------------------------------------------------------------- #


class QuestionsTest(unittest.TestCase):
    def setUp(self) -> None:
        shown = contextlib.redirect_stdout(io.StringIO())
        shown.__enter__()
        self.addCleanup(shown.__exit__, None, None, None)

    def test_an_answer_that_is_neither_yes_nor_no_is_asked_again(self) -> None:
        self.assertFalse(answering("maybe", "No").ask_yes("Bake?"))
        self.assertTrue(answering("").ask_yes("Bake?"))

    def test_only_the_number_of_an_option_chooses_it(self) -> None:
        self.assertEqual(answering("0", "3", "rye", "2").ask_choice(["wheat", "rye"]), 1)

    def test_an_empty_choice_counts_only_where_it_has_a_meaning(self) -> None:
        self.assertIsNone(answering("").ask_choice(["wheat"], empty_means="none"))
        self.assertEqual(answering("", "1").ask_choice(["wheat"]), 0)

    def test_the_end_of_the_input_stops_the_questions(self) -> None:
        for ask in (answering().ask_text, answering().ask_secret, answering().ask_yes):
            with self.subTest(ask=ask.__name__), self.assertRaises(QuestionsStopped):
                ask("Bake?")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
