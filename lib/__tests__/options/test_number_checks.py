"""Tests of the checks of option values."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.options.number_checks import is_count, is_number, is_positive_number

# CORE - NUMBER CHECKS TESTS ---------------------------------------------------------------- #


class IsNumberTest(unittest.TestCase):
    def test_whole_and_fractional_numbers_of_any_sign_are_numbers(self) -> None:
        for value in (0, -3, 2.5):
            self.assertTrue(is_number(value), value)

    def test_a_boolean_a_text_and_nothing_are_no_number(self) -> None:
        for value in (True, False, "3", None, [1]):
            self.assertFalse(is_number(value), value)


class IsCountTest(unittest.TestCase):
    def test_a_whole_number_at_or_above_the_minimum_is_a_count(self) -> None:
        self.assertTrue(is_count(0))
        self.assertTrue(is_count(5, 5))

    def test_below_the_minimum_a_fraction_a_boolean_or_a_text_is_no_count(self) -> None:
        for value, minimum in ((4, 5), (-1, 0), (1.0, 0), (True, 0), (False, 0), ("3", 0), (None, 0)):
            self.assertFalse(is_count(value, minimum), value)


class IsPositiveNumberTest(unittest.TestCase):
    def test_whole_and_fractional_numbers_above_zero_pass(self) -> None:
        self.assertTrue(is_positive_number(1))
        self.assertTrue(is_positive_number(0.25))

    def test_zero_below_zero_non_finite_boolean_and_text_fail(self) -> None:
        for value in (0, -2, 0.0, float("inf"), float("nan"), True, "5", None):
            self.assertFalse(is_positive_number(value), value)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
