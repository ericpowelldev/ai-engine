"""Tests of the headroom of a limit: the limit less its headroom, and which headroom can be used."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.options.headroom import PERCENT, is_headroom_percent, with_headroom

# CORE - HEADROOM TESTS ---------------------------------------------------------------- #


class WithHeadroomTest(unittest.TestCase):
    def test_a_whole_limit_loses_its_headroom_rounded_down(self) -> None:
        self.assertEqual(with_headroom(100, 10), 90)
        self.assertEqual(with_headroom(325, 10), 292)
        self.assertEqual(with_headroom(1, 10), 0)
        self.assertIsInstance(with_headroom(325, 10), int)

    def test_no_headroom_keeps_the_limit(self) -> None:
        self.assertEqual(with_headroom(100, 0), 100)

    def test_a_limit_that_is_no_whole_number_is_not_rounded(self) -> None:
        self.assertAlmostEqual(with_headroom(2.5, 10), 2.25)


class IsHeadroomPercentTest(unittest.TestCase):
    def test_a_whole_number_from_zero_below_one_hundred_is_a_headroom(self) -> None:
        for value in (0, 10, PERCENT - 1):
            with self.subTest(value=value):
                self.assertTrue(is_headroom_percent(value))

    def test_one_hundred_a_negative_a_fraction_a_boolean_or_a_text_is_no_headroom(self) -> None:
        for value in (PERCENT, -1, 5.5, True, "10", None):
            with self.subTest(value=value):
                self.assertFalse(is_headroom_percent(value))


if __name__ == "__main__":
    unittest.main()
