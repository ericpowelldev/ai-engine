"""Tests of reading the values handed under a name: each in its form is kept in order, and each other is a problem."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import unittest

from lib.__tests__.forms.handed_values import Handed
from lib.forms.handed import folder_problem, handed_forms, name_problem, text_of
from lib.forms.worker_part import WORKER_PART, build_worker_part, worker_part_problem

# CORE - HANDED VALUES ---------------------------------------------------------------- #


class HandedFormsTest(unittest.TestCase):
    def test_values_in_the_form_are_kept_in_order_and_each_other_is_a_problem(self) -> None:
        first, second = build_worker_part("glossary", "a"), build_worker_part("activities", "b")
        handoffs = Handed({WORKER_PART: [first, "text", {"content_type": "x"}, second]})
        values, problems = handed_forms(handoffs, WORKER_PART, worker_part_problem)
        self.assertEqual(values, [first, second])
        self.assertEqual(len(problems), 2)
        self.assertTrue(all(WORKER_PART in problem for problem in problems))

    def test_nothing_handed_gives_nothing(self) -> None:
        self.assertEqual(handed_forms(Handed({}), WORKER_PART, worker_part_problem), ([], []))

    def test_a_text_field_is_given_and_a_missing_or_other_field_gives_an_empty_text(self) -> None:
        self.assertEqual(text_of({"key": "value"}, "key"), "value")
        self.assertEqual(text_of({}, "key"), "")
        self.assertEqual(text_of({"key": 5}, "key"), "")

    def test_a_name_with_a_colon_a_space_a_slash_or_a_dot_is_refused(self) -> None:
        for name in ("a:b", "a b", "a/b", "a.b", ".a"):
            self.assertIsNotNone(name_problem({"name": name}, "name"), name)

    def test_a_name_of_letters_digits_hyphens_and_underscores_passes(self) -> None:
        self.assertIsNone(name_problem({"name": "flow-order--take_2"}, "name"))

    def test_a_folder_with_a_nul_character_is_refused(self) -> None:
        self.assertIsNotNone(folder_problem({"folder": os.path.abspath("till\0drawer")}, "folder"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
